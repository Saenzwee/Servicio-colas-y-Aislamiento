from resultados import registrar_resultado
import os
import json
import time
import signal
import argparse
import logging
from isolation import preparar_proceso_hijo, terminar_proceso
from metrics import registrar_metricas
from config import (
    TIMEOUT_SECONDS,
    TERMINATION_GRACE_SECONDS,
    POLL_INTERVAL
)

from worker import (
    HANDLERS,
    obtener_trabajo,
    actualizar_trabajo,
    recibir_notificacion
)

from database import initialize_database
from retry import gestionar_fallo
from recovery import recuperar_trabajos_interrumpidos

from control_socket import (
    iniciar_servidor_socket,
    enviar_notificacion,
    SOCKET_PATH
)

def procesar_con_fork(job):
    job_id = job["id"]

    logging.info("Creando proceso hijo para trabajo %s", job_id)

    read_fd, write_fd = os.pipe()

    try:
        pid = os.fork()
    except OSError as error:
        os.close(read_fd)
        os.close(write_fd)
        gestionar_fallo(job_id, str(error), reintentable=True)
        return

    if pid == 0:
        os.close(read_fd)

        try:
            preparar_proceso_hijo()

            handler = HANDLERS.get(job["job_type"])

            if handler is None:
                raise ValueError(
                    f"Tipo de trabajo no permitido: {job['job_type']}"
                )

            payload = json.loads(job["payload"])
            resultado = handler(payload, job_id)

            print(
                f"Trabajo {job_id} ejecutado por proceso hijo.",
                flush=True
            )
            print(resultado, flush=True)

            os.close(write_fd)
            os._exit(0)

        except BaseException as error:
            try:
                mensaje = str(error).encode(
                    "utf-8", errors="replace"
                )[:4000]
                os.write(write_fd, mensaje)
            finally:
                os.close(write_fd)
                os._exit(
                    2 if isinstance(error, (ValueError, TypeError, MemoryError))
                    else 1
                )

    os.close(write_fd)

    inicio = time.monotonic()
    estado = None
    uso = None
    terminado = False
    expirado = False

    while time.monotonic() - inicio < TIMEOUT_SECONDS:
        resultado, estado, uso = os.wait4(pid, os.WNOHANG)

        if resultado == pid:
            terminado = True
            break

        time.sleep(0.1)

    if not terminado:
        expirado = True
        logging.warning(
            "Timeout del trabajo %s. Enviando SIGTERM.",
            job_id
        )

        try:
            terminar_proceso(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass

        limite = time.monotonic() + TERMINATION_GRACE_SECONDS

        while time.monotonic() < limite:
            resultado, estado, uso = os.wait4(pid, os.WNOHANG)

            if resultado == pid:
                terminado = True
                break

            time.sleep(0.1)

        if not terminado:
            logging.warning(
                "Trabajo %s no terminó. Enviando SIGKILL.",
                job_id
            )

            try:
                terminar_proceso(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

            _, estado, uso = os.wait4(pid, 0)

    duracion = time.monotonic() - inicio

    registrar_metricas(job_id, duracion, uso, estado)

    error = os.read(read_fd, 4096).decode(
        "utf-8", errors="replace"
    )
    os.close(read_fd)

    if expirado:
        error = (
            f"Timeout: el trabajo superó {TIMEOUT_SECONDS} segundos."
        )
        gestionar_fallo(job_id, error, reintentable=False)
        logging.error("Trabajo %s terminado por timeout.", job_id)
        print(f"Trabajo {job_id} terminado por timeout.")
        return

    if os.WIFEXITED(estado) and os.WEXITSTATUS(estado) == 0:
        try:
            registrar_resultado(job_id)

        except (OSError, ValueError) as excepcion:
            error = f"Error al registrar resultado: {excepcion}"

            estado_final = gestionar_fallo(
                job_id,
                error,
                reintentable=True
            )

            logging.error(
                "Trabajo %s: %s | %s",
                job_id,
                estado_final,
                error
            )

            print(
                f"Trabajo {job_id}: {estado_final} | {error}",
                flush=True
            )

            return

        logging.info(
            "Trabajo %s completado. PID hijo: %s",
            job_id,
            pid
        )
        print(f"Trabajo {job_id} completado.")
    else:
        if not error:
            error = f"Proceso hijo terminó anormalmente: {estado}"

        permanente = (
            os.WIFEXITED(estado)
            and os.WEXITSTATUS(estado) == 2
        ) or (
            os.WIFSIGNALED(estado)
            and os.WTERMSIG(estado) == signal.SIGXCPU
        )

        estado_final = gestionar_fallo(
            job_id, error, reintentable=not permanente
        )
        logging.error("Trabajo %s: %s | %s", job_id, estado_final, error)
        print(f"Trabajo {job_id}: {estado_final} | {error}")


def iniciar_socket_proceso():
    pid = os.fork()

    if pid == 0:
        try:
            iniciar_servidor_socket(recibir_notificacion)
            os._exit(0)
        except BaseException:
            os._exit(1)

    return pid


def esperar_socket():
    for intento in range(30):
        try:
            respuesta = enviar_notificacion({
                "event": "daemon_ready"
            })

            if respuesta.get("status") == "received":
                print("Socket preparado correctamente.")
                return

        except (OSError, ValueError):
            time.sleep(0.1)

    raise RuntimeError("No se pudo iniciar el servidor socket.")


def detener_socket_proceso(pid):
    if pid is None:
        return

    try:
        terminado, _ = os.waitpid(pid, os.WNOHANG)

        if terminado == 0:
            try:
                os.kill(pid, signal.SIGTERM)
            except ProcessLookupError:
                pass

            os.waitpid(pid, 0)

    except ChildProcessError:
        pass


def iniciar_socket_supervisado():
    pid = iniciar_socket_proceso()

    try:
        esperar_socket()
        return pid

    except BaseException:
        detener_socket_proceso(pid)
        raise


def supervisar_socket(pid):
    terminado, estado = os.waitpid(pid, os.WNOHANG)

    if terminado == 0:
        return pid

    logging.warning(
        "Proceso socket PID %s terminado. Estado: %s",
        pid,
        estado
    )

    nuevo_pid = iniciar_socket_supervisado()

    logging.info(
        "Socket recuperado automaticamente. Nuevo PID: %s",
        nuevo_pid
    )

    print(
        f"Socket recuperado automaticamente. PID: {nuevo_pid}",
        flush=True
    )

    return nuevo_pid


def ejecutar_worker(una_vez=False):
    initialize_database()

    socket_pid = None

    try:
        if not una_vez:
            socket_pid = iniciar_socket_supervisado()

            recuperacion = recuperar_trabajos_interrumpidos()
            print("Recuperacion inicial:", recuperacion, flush=True)

        print("Worker Daemon con fork iniciado.", flush=True)

        while True:

            if socket_pid is not None:
                socket_pid = supervisar_socket(socket_pid)

            job = obtener_trabajo()

            if job is not None:
                procesar_con_fork(job)

                if una_vez:
                    break
            else:
                if una_vez:
                    print("No hay trabajos pendientes.")
                    break

                time.sleep(POLL_INTERVAL)

    except KeyboardInterrupt:
        print("Deteniendo Worker Daemon...")

    finally:
        if socket_pid is not None:
            detener_socket_proceso(socket_pid)
            print("Proceso del socket detenido.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--once",
        action="store_true",
        help="Procesar un solo trabajo y finalizar"
    )

    args = parser.parse_args()

    ejecutar_worker(una_vez=args.once)
