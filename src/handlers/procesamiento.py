import json
import hashlib
import time
import resource

from config import RESULTS_DIR


def ejecutar_procesamiento(payload, job_id):

    if not isinstance(payload, dict):
        raise ValueError("Payload invalido")

    iteraciones = payload.get("iteraciones", 100000)

    if (
        type(iteraciones) is not int
        or not 1 <= iteraciones <= 50000000
    ):
        raise ValueError("Cantidad de iteraciones invalida")

    inicio = time.monotonic()
    uso_inicial = resource.getrusage(resource.RUSAGE_SELF)

    valor = b"Worker Daemon"

    for _ in range(iteraciones):
        valor = hashlib.sha256(valor).digest()

    uso_final = resource.getrusage(resource.RUSAGE_SELF)
    fin = time.monotonic()

    cpu_segundos = (
        uso_final.ru_utime - uso_inicial.ru_utime
        + uso_final.ru_stime - uso_inicial.ru_stime
    )

    resultado = {
        "job_id": job_id,
        "algoritmo": "SHA-256",
        "iteraciones": iteraciones,
        "resultado": valor.hex(),
        "tiempo_segundos": round(fin - inicio, 6),
        "cpu_segundos": round(cpu_segundos, 6)
    }

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    ruta = RESULTS_DIR / f"procesamiento_{job_id}.json"
    temporal = ruta.with_suffix(".tmp")

    with temporal.open("w", encoding="utf-8") as archivo:
        json.dump(resultado, archivo, indent=4)

    temporal.replace(ruta)

    return str(ruta)
