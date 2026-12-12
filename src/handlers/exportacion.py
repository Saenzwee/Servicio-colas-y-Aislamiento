import csv

from config import RESULTS_DIR


def celda_segura(valor):

    if isinstance(valor, str):
        if valor.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + valor

    return valor


def ejecutar_exportacion(payload, job_id):

    if not isinstance(payload, dict):
        raise ValueError("Payload invalido")

    columnas = payload.get("columnas")
    registros = payload.get("registros")

    if not isinstance(columnas, list) or not columnas:
        raise ValueError("Columnas invalidas")

    if len(columnas) > 100:
        raise ValueError("Demasiadas columnas")

    if not all(isinstance(c, str) and c for c in columnas):
        raise ValueError("Los nombres de columnas deben ser textos")

    if not isinstance(registros, list):
        raise ValueError("Registros invalidos")

    if len(registros) > 50000:
        raise ValueError("Maximo 50000 registros")

    for fila in registros:
        if not isinstance(fila, list):
            raise ValueError("Cada registro debe ser una lista")

        if len(fila) != len(columnas):
            raise ValueError("Cantidad de columnas incorrecta")

        if not all(
            v is None or isinstance(v, (str, int, float, bool))
            for v in fila
        ):
            raise ValueError("Valor de celda invalido")

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    ruta = RESULTS_DIR / f"exportacion_{job_id}.csv"
    temporal = ruta.with_suffix(".tmp")

    with temporal.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as archivo:

        escritor = csv.writer(archivo)

        escritor.writerow(
            [celda_segura(c) for c in columnas]
        )

        for fila in registros:
            escritor.writerow(
                [celda_segura(v) for v in fila]
            )

    temporal.replace(ruta)

    return str(ruta)
