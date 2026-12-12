from pathlib import Path
from contextlib import closing

from config import RESULTS_DIR
from database import get_connection


ARCHIVOS_RESULTADO = {
    "reporte": ("reporte", ".txt"),
    "estadisticas": ("estadisticas", ".json"),
    "exportar_csv": ("exportacion", ".csv"),
    "procesamiento_cpu": ("procesamiento", ".json"),
    "hash_documento": ("hash_documento", ".json")
}


def obtener_ruta_resultado(job_type, job_id):

    formato = ARCHIVOS_RESULTADO.get(job_type)

    if formato is None:
        raise ValueError("Tipo de resultado no permitido")

    prefijo, extension = formato

    return Path(RESULTS_DIR) / (
        f"{prefijo}_{int(job_id)}{extension}"
    )


def registrar_resultado(job_id):

    with closing(get_connection()) as conn:

        with conn:

            job = conn.execute("""
                SELECT job_type, status
                FROM jobs
                WHERE id = ?
            """, (job_id,)).fetchone()

            if job is None or job["status"] != "running":
                raise ValueError("Trabajo no disponible")

            ruta = obtener_ruta_resultado(
                job["job_type"], job_id
            )

            if not ruta.is_file() or ruta.is_symlink():
                raise FileNotFoundError(
                    "No se encontro el resultado generado"
                )

            conn.execute("""
                UPDATE jobs
                SET result_path = ?,
                    status = 'completed',
                    completed_at = CURRENT_TIMESTAMP,
                    error_message = NULL,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND status = 'running'
            """, (ruta.name, job_id))

    return ruta.name


def resolver_resultado(job):

    ruta = obtener_ruta_resultado(
        job["job_type"], job["id"]
    )

    if job["result_path"] != ruta.name:
        raise ValueError("Resultado no registrado")

    if ruta.is_symlink() or not ruta.is_file():
        raise FileNotFoundError("Resultado no disponible")

    if ruta.resolve().parent != Path(RESULTS_DIR).resolve():
        raise ValueError("Ruta no permitida")

    return ruta
