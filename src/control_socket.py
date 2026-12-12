import os
import json
import stat
import socket
import logging

from config import SOCKET_PATH, SOCKET_TIMEOUT

MAX_MESSAGE_SIZE = 4096

EVENTOS_PERMITIDOS = {
    "job_created",
    "daemon_ready"
}


def recibir_mensaje(conexion):

    datos = bytearray()

    while True:

        bloque = conexion.recv(1024)

        if not bloque:
            raise ValueError("Mensaje incompleto")

        datos.extend(bloque)

        if len(datos) > MAX_MESSAGE_SIZE:
            raise ValueError("Mensaje demasiado grande")

        if b"\n" in datos:
            linea = datos.split(b"\n", 1)[0]
            mensaje = json.loads(linea.decode("utf-8"))

            if not isinstance(mensaje, dict):
                raise ValueError("Formato JSON invalido")

            return mensaje


def enviar_mensaje(conexion, mensaje):

    datos = (
        json.dumps(mensaje, ensure_ascii=False) + "\n"
    ).encode("utf-8")

    if len(datos) > MAX_MESSAGE_SIZE:
        raise ValueError("Mensaje demasiado grande")

    conexion.sendall(datos)


def enviar_notificacion(mensaje):

    with socket.socket(
        socket.AF_UNIX,
        socket.SOCK_STREAM
    ) as cliente:

        cliente.settimeout(SOCKET_TIMEOUT)
        cliente.connect(SOCKET_PATH)

        enviar_mensaje(cliente, mensaje)

        return recibir_mensaje(cliente)


def validar_mensaje(mensaje):

    evento = mensaje.get("event")

    if not isinstance(evento, str):
        raise ValueError("Evento invalido")

    if evento not in EVENTOS_PERMITIDOS:
        raise ValueError("Evento no permitido")

    if evento == "job_created":

        job_id = mensaje.get("job_id")

        if type(job_id) is not int or job_id <= 0:
            raise ValueError("Identificador de trabajo invalido")


def iniciar_servidor_socket(callback):

    if os.path.lexists(SOCKET_PATH):

        if not stat.S_ISSOCK(os.lstat(SOCKET_PATH).st_mode):
            raise RuntimeError("La ruta no corresponde a un socket")

        with socket.socket(
            socket.AF_UNIX,
            socket.SOCK_STREAM
        ) as prueba:

            prueba.settimeout(SOCKET_TIMEOUT)

            try:
                prueba.connect(SOCKET_PATH)
            except ConnectionRefusedError:
                os.unlink(SOCKET_PATH)
            else:
                raise RuntimeError("El socket ya esta activo")

    with socket.socket(
        socket.AF_UNIX,
        socket.SOCK_STREAM
    ) as servidor:

        servidor.bind(SOCKET_PATH)
        os.chmod(SOCKET_PATH, 0o660)

        servidor.listen(10)

        print("Socket preparado correctamente.", flush=True)

        logging.info("Socket UNIX iniciado: %s", SOCKET_PATH)

        try:

            while True:

                conexion, _ = servidor.accept()

                with conexion:

                    conexion.settimeout(SOCKET_TIMEOUT)

                    try:

                        mensaje = recibir_mensaje(conexion)

                        validar_mensaje(mensaje)

                        callback(mensaje)

                        enviar_mensaje(
                            conexion,
                            {"status": "received"}
                        )

                    except (ValueError, OSError) as error:

                        logging.warning(
                            "Error IPC: %s", error
                        )

                        try:
                            enviar_mensaje(
                                conexion,
                                {
                                    "status": "error",
                                    "error": "Mensaje invalido"
                                }
                            )
                        except OSError:
                            pass

        finally:

            if os.path.exists(SOCKET_PATH):
                os.unlink(SOCKET_PATH)
