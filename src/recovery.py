import logging

from database import get_connection


def recuperar_trabajos_interrumpidos():
    conn = get_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        recuperados = conn.execute("""
            UPDATE jobs
            SET status = 'pending',
                started_at = NULL,
                completed_at = NULL,
                result_path = NULL,
                error_message = 'Trabajo interrumpido. Recuperado automaticamente.',
                updated_at = CURRENT_TIMESTAMP
            WHERE status = 'running'
              AND attempts < max_attempts
        """).rowcount

        fallidos = conn.execute("""
            UPDATE jobs
            SET status = 'failed',
                completed_at = CURRENT_TIMESTAMP,
                result_path = NULL,
                error_message = 'Trabajo interrumpido. Intentos agotados.',
                updated_at = CURRENT_TIMESTAMP
            WHERE status = 'running'
              AND attempts >= max_attempts
        """).rowcount

        conn.commit()

        logging.info(
            "Recuperacion: %s recuperados, %s fallidos",
            recuperados,
            fallidos
        )

        return {
            "recuperados": recuperados,
            "fallidos": fallidos
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()
