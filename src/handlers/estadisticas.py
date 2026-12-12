import json
import math
import statistics

from config import RESULTS_DIR


def ejecutar_estadisticas(payload, job_id):

    if not isinstance(payload, dict):
        raise ValueError("Payload invalido")

    datos = payload.get("datos")

    if not isinstance(datos, list) or not datos:
        raise ValueError("Se requiere una lista de datos")

    if len(datos) > 100000:
        raise ValueError("Maximo 100000 datos")

    for valor in datos:
        if (
            isinstance(valor, bool)
            or not isinstance(valor, (int, float))
            or abs(valor) > 10**12
            or not math.isfinite(valor)
        ):
            raise ValueError("Todos los datos deben ser numeros validos")

    resultado = {
        "job_id": job_id,
        "cantidad": len(datos),
        "suma": sum(datos),
        "promedio": statistics.mean(datos),
        "mediana": statistics.median(datos),
        "minimo": min(datos),
        "maximo": max(datos),
        "varianza": statistics.pvariance(datos),
        "desviacion_estandar": statistics.pstdev(datos)
    }

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    ruta = RESULTS_DIR / f"estadisticas_{job_id}.json"
    temporal = ruta.with_suffix(".tmp")

    with temporal.open("w", encoding="utf-8") as archivo:
        json.dump(resultado, archivo, indent=4, ensure_ascii=False)

    temporal.replace(ruta)

    return str(ruta)
