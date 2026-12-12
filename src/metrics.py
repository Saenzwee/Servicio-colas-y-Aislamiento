import os

from database import get_connection


def registrar_metricas(job_id, duracion, uso, estado):

    cpu_ms = (
        uso.ru_utime + uso.ru_stime
    ) * 1000

    exit_code = None
    termination_signal = None

    if os.WIFEXITED(estado):
        exit_code = os.WEXITSTATUS(estado)

    elif os.WIFSIGNALED(estado):
        termination_signal = os.WTERMSIG(estado)

    conn = get_connection()

    try:
        conn.execute("""
            UPDATE jobs
            SET execution_time_ms = ?,
                cpu_time_ms = ?,
                memory_peak_kb = ?,
                exit_code = ?,
                termination_signal = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (
            round(duracion * 1000, 3),
            round(cpu_ms, 3),
            uso.ru_maxrss,
            exit_code,
            termination_signal,
            job_id
        ))

        conn.commit()

    finally:
        conn.close()
