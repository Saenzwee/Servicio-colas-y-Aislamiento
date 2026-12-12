import base64
import binascii
import hashlib
import json
import time
import resource

from config import RESULTS_DIR

MAX_BYTES = 3 * 1024 * 1024
MAX_BASE64 = 4 * ((MAX_BYTES + 2) // 3)


def ejecutar_hash_documento(payload, job_id):

    if not isinstance(payload, dict):
        raise ValueError("Payload invalido")

    contenido = payload.get("contenido_base64")

    if not isinstance(contenido, str) or not contenido:
        raise ValueError("Contenido Base64 requerido")

    if len(contenido) > MAX_BASE64:
        raise ValueError("Documento supera el limite permitido")

    inicio = time.monotonic()
    uso_inicial = resource.getrusage(resource.RUSAGE_SELF)

    try:
        datos = base64.b64decode(
            contenido,
            validate=True
        )
    except (binascii.Error, ValueError):
        raise ValueError("Contenido Base64 invalido")

    if not datos or len(datos) > MAX_BYTES:
        raise ValueError("Tamano de documento invalido")

    hash_documento = hashlib.sha256(
        datos
    ).hexdigest().upper()

    uso_final = resource.getrusage(resource.RUSAGE_SELF)
    fin = time.monotonic()

    cpu_segundos = (
        uso_final.ru_utime - uso_inicial.ru_utime
        + uso_final.ru_stime - uso_inicial.ru_stime
    )

    resultado = {
        "job_id": job_id,
        "algoritmo": "SHA-256",
        "bytes": len(datos),
        "hash": hash_documento,
        "modo": "worker_aislado",
        "tiempo_ms": round((fin - inicio) * 1000, 6),
        "cpu_ms": round(cpu_segundos * 1000, 6)
    }

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    ruta = RESULTS_DIR / f"hash_documento_{job_id}.json"
    temporal = ruta.with_suffix(".tmp")

    with temporal.open("w", encoding="utf-8") as archivo:
        json.dump(resultado, archivo, indent=4)

    temporal.replace(ruta)

    return str(ruta)
