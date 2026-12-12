from contextlib import closing

from flask import (
    Blueprint,
    jsonify,
    g,
    send_file
)

from database import get_connection
from security import autenticar_cliente
from resultados import resolver_resultado

resultados_api = Blueprint(
    "resultados_api", __name__
)


@resultados_api.route(
    "/jobs/<int:job_id>/result",
    methods=["GET"]
)
@autenticar_cliente
def descargar_resultado(job_id):

    with closing(get_connection()) as conn:

        job = conn.execute("""
            SELECT *
            FROM jobs
            WHERE id = ? AND client_id = ?
        """, (job_id, g.client_id)).fetchone()

    if job is None:
        return jsonify({
            "error": "Trabajo no encontrado"
        }), 404

    if job["status"] != "completed":
        return jsonify({
            "error": "El trabajo no esta completado",
            "status": job["status"]
        }), 409

    try:
        ruta = resolver_resultado(job)

    except (ValueError, FileNotFoundError):

        return jsonify({
            "error": "Resultado no disponible"
        }), 404

    respuesta = send_file(
        ruta,
        as_attachment=True,
        download_name=ruta.name
    )

    respuesta.headers["Cache-Control"] = "no-store"

    return respuesta


@resultados_api.route(
    "/jobs/<int:job_id>/metrics",
    methods=["GET"]
)
@autenticar_cliente
def metricas_trabajo(job_id):

    with closing(get_connection()) as conn:

        job = conn.execute("""
            SELECT id,
                   job_type,
                   status,
                   attempts,
                   max_attempts,
                   execution_time_ms,
                   cpu_time_ms,
                   memory_peak_kb,
                   exit_code,
                   termination_signal
            FROM jobs
            WHERE id = ? AND client_id = ?
        """, (job_id, g.client_id)).fetchone()

    if job is None:
        return jsonify({
            "error": "Trabajo no encontrado"
        }), 404

    return jsonify(dict(job)), 200


@resultados_api.route("/metrics", methods=["GET"])
@autenticar_cliente
def metricas_cliente():

    with closing(get_connection()) as conn:

        estados = conn.execute("""
            SELECT status, COUNT(*) AS cantidad
            FROM jobs
            WHERE client_id = ?
            GROUP BY status
        """, (g.client_id,)).fetchall()

        recursos = conn.execute("""
            SELECT
                AVG(execution_time_ms) AS tiempo_promedio_ms,
                AVG(cpu_time_ms) AS cpu_promedio_ms,
                MAX(memory_peak_kb) AS memoria_maxima_kb
            FROM jobs
            WHERE client_id = ?
              AND status = 'completed'
        """, (g.client_id,)).fetchone()

    cantidades = {
        "pending": 0,
        "running": 0,
        "completed": 0,
        "failed": 0
    }

    for fila in estados:
        cantidades[fila["status"]] = fila["cantidad"]

    total = sum(cantidades.values())

    return jsonify({
        "client_id": g.client_id,
        "total_jobs": total,
        "estados": cantidades,
        "recursos": dict(recursos)
    }), 200
