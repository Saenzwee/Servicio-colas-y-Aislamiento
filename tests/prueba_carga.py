
import os
import json
import time
import statistics
import urllib.request

from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from pathlib import Path

BASE_URL = "http://127.0.0.1:8085"
TOTAL = 20

CLAVES = {
    "G10": os.environ["WORKERD_API_KEY_G10"],
    "G11": os.environ["WORKERD_API_KEY_G11"]
}


def solicitar(cliente, ruta, datos=None):
    cuerpo = None

    if datos is not None:
        cuerpo = json.dumps(datos).encode("utf-8")

    peticion = urllib.request.Request(
        BASE_URL + ruta,
        data=cuerpo,
        headers={
            "Content-Type": "application/json",
            "X-API-Key": CLAVES[cliente]
        },
        method="POST" if datos is not None else "GET"
    )

    with urllib.request.urlopen(peticion, timeout=15) as respuesta:
        return json.load(respuesta)


def enviar(numero):
    cliente = "G10" if numero % 2 == 0 else "G11"

    datos = {
        "job_type": "estadisticas",
        "payload": {
            "datos": list(range(1, 10001))
        },
        "priority": 5
    }

    inicio = time.perf_counter()

    respuesta = solicitar(cliente, "/jobs", datos)

    latencia = (time.perf_counter() - inicio) * 1000

    return {
        "id": respuesta["job_id"],
        "cliente": cliente,
        "latencia_ms": round(latencia, 3)
    }


print("=== PRUEBA DE CARGA CONCURRENTE ===")
print(f"Solicitudes: {TOTAL}")
print("Clientes: G10 y G11")
print("Registros por trabajo: 10000")

inicio_total = time.perf_counter()

with ThreadPoolExecutor(max_workers=20) as ejecutor:
    trabajos = list(ejecutor.map(enviar, range(TOTAL)))

tiempo_registro = time.perf_counter() - inicio_total

print("\n=== TRABAJOS REGISTRADOS ===")

for trabajo in trabajos:
    print(
        f"ID: {trabajo['id']} | "
        f"Cliente: {trabajo['cliente']} | "
        f"Latencia: {trabajo['latencia_ms']} ms"
    )

print("\n=== SUPERVISION DE LA COLA ===")

while True:
    estados = []

    for trabajo in trabajos:
        detalle = solicitar(
            trabajo["cliente"],
            f"/jobs/{trabajo['id']}"
        )

        estados.append(detalle)

    conteo = Counter(t["status"] for t in estados)

    print(dict(conteo), flush=True)

    if all(
        t["status"] in ("completed", "failed")
        for t in estados
    ):
        break

    if time.perf_counter() - inicio_total > 120:
        print("Tiempo maximo de observacion alcanzado.")
        break

    time.sleep(1)

tiempo_total = time.perf_counter() - inicio_total

latencias = [t["latencia_ms"] for t in trabajos]

completados = [
    t for t in estados if t["status"] == "completed"
]

fallidos = [
    t for t in estados if t["status"] == "failed"
]

resumen = {
    "solicitudes": TOTAL,
    "registrados": len(trabajos),
    "completados": len(completados),
    "fallidos": len(fallidos),
    "sin_finalizar": TOTAL - len(completados) - len(fallidos),
    "tiempo_registro_segundos": round(tiempo_registro, 3),
    "tiempo_total_observado_segundos": round(tiempo_total, 3),
    "latencia_promedio_ms": round(statistics.mean(latencias), 3),
    "latencia_minima_ms": min(latencias),
    "latencia_maxima_ms": max(latencias),
    "latencia_mediana_ms": round(statistics.median(latencias), 3),
    "rendimiento_trabajos_segundo": round(
        len(completados) / tiempo_total, 3
    )
}

if completados:
    resumen.update({
        "ejecucion_promedio_ms": round(
            statistics.mean(
                t["execution_time_ms"] for t in completados
            ), 3
        ),
        "cpu_promedio_ms": round(
            statistics.mean(
                t["cpu_time_ms"] for t in completados
            ), 3
        ),
        "memoria_pico_kib": max(
            t["memory_peak_kb"] for t in completados
        )
    })

print("\n=== RESULTADOS FINALES ===")
print(json.dumps(resumen, indent=4))

archivo = Path("tests/resultados_carga.json")

archivo.write_text(
    json.dumps({
        "resumen": resumen,
        "solicitudes": trabajos,
        "trabajos": estados
    }, indent=4),
    encoding="utf-8"
)

print(f"\nEvidencia guardada en: {archivo}")
