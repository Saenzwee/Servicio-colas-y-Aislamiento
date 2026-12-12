import json
import sqlite3

from contextlib import closing
from flask import Flask, request, jsonify, g

from config import (
    API_HOST,
    API_PORT,
    MAX_REQUEST_SIZE,
    DEFAULT_MAX_ATTEMPTS
)

from database import get_connection, initialize_database
from control_socket import enviar_notificacion
from security import autenticar_cliente
from validators import validar_trabajo

from result_routes import resultados_api

app = Flask(__name__)
app.register_blueprint(resultados_api)

app.config["MAX_CONTENT_LENGTH"] = MAX_REQUEST_SIZE


@app.errorhandler(413)
def solicitud_demasiado_grande(error):

    return jsonify({
        "error": "Solicitud demasiado grande"
    }), 413


@app.errorhandler(sqlite3.Error)
def error_base_datos(error):

    app.logger.exception("Error de base de datos")

    return jsonify({
        "error": "Error interno del servicio"
    }), 500


@app.route("/health", methods=["GET"])
def health():

    try:
        with closing(get_connection()) as conn:
            conn.execute("SELECT 1").fetchone()

        return jsonify({
            "service": "Worker Daemon API",
            "status": "ok",
            "database": "ok"
        }), 200

    except sqlite3.Error:

        return jsonify({
            "service": "Worker Daemon API",
            "status": "unavailable"
        }), 503


@app.route("/jobs", methods=["POST"])
@autenticar_cliente
def create_job():

    data = request.get_json(silent=True)

    try:
        job_type, payload, priority = validar_trabajo(data)

        payload_json = json.dumps(
            payload,
            ensure_ascii=False,
            allow_nan=False
        )

    except (ValueError, TypeError) as error:

        return jsonify({
            "error": str(error)
        }), 400

    with closing(get_connection()) as conn:

        with conn:

            cursor = conn.execute("""
                INSERT INTO jobs (
                    job_type,
                    payload,
                    priority,
                    client_id,
                    max_attempts,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (
                job_type,
                payload_json,
                priority,
                g.client_id,
                DEFAULT_MAX_ATTEMPTS
            ))

            job_id = cursor.lastrowid

    try:

        respuesta = enviar_notificacion({
            "event": "job_created",
            "job_id": job_id
        })

        notification = respuesta.get("status", "unknown")

    except (OSError, ValueError):

        notification = "unavailable"

    return jsonify({
        "message": "Trabajo registrado correctamente",
        "job_id": job_id,
        "client_id": g.client_id,
        "status": "pending",
        "notification": notification
    }), 201


@app.route("/jobs", methods=["GET"])
@autenticar_cliente
def get_jobs():

    with closing(get_connection()) as conn:

        jobs = conn.execute("""
            SELECT *
            FROM jobs
            WHERE client_id = ?
            ORDER BY priority DESC, id ASC
        """, (g.client_id,)).fetchall()

    return jsonify([dict(job) for job in jobs]), 200


@app.route("/jobs/<int:job_id>", methods=["GET"])
@autenticar_cliente
def get_job(job_id):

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

    return jsonify(dict(job)), 200


@app.route("/jobs/<int:job_id>", methods=["DELETE"])
@autenticar_cliente
def delete_job(job_id):

    with closing(get_connection()) as conn:

        with conn:

            cursor = conn.execute("""
                DELETE FROM jobs
                WHERE id = ?
                  AND client_id = ?
                  AND status = 'pending'
            """, (job_id, g.client_id))

            eliminados = cursor.rowcount

    if eliminados == 0:

        return jsonify({
            "error": "Trabajo no encontrado o no pendiente"
        }), 404

    return jsonify({
        "message": "Trabajo eliminado correctamente"
    }), 200


if __name__ == "__main__":

    initialize_database()

    app.run(
        host=API_HOST,
        port=API_PORT,
        debug=False
    )
