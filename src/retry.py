import logging

from database import get_connection


def gestionar_fallo(job_id, error, reintentable=True):
    conn = get_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        job = conn.execute("""
            SELECT attempts, max_attempts, status
            FROM jobs
            WHERE id = ?
        """, (job_id,)).fetchone()

        if job is None:
            raise ValueError("Trabajo no encontrado")

        if job["status"] != "running":
            raise ValueError("El trabajo no esta en ejecucion")

        puede_reintentar = (
            reintentable
            and job["attempts"] < job["max_attempts"]
        )

        if puede_reintentar:
            conn.execute("""
                UPDATE jobs
                SET status = 'pending',
                    started_at = NULL,
                    completed_at = NULL,
                    result_path = NULL,
                    error_message = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (str(error), job_id))

            estado = "pending"

        else:
            conn.execute("""
                UPDATE jobs
                SET status = 'failed',
                    completed_at = CURRENT_TIMESTAMP,
                    result_path = NULL,
                    error_message = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (str(error), job_id))

            estado = "failed"

        conn.commit()

        logging.warning(
            "Trabajo %s | Intento %s/%s | Estado: %s | Error: %s",
            job_id,
            job["attempts"],
            job["max_attempts"],
            estado,
            error
        )

        return estado

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()
