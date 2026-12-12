from config import (
    DEFAULT_PRIORITY,
    MIN_PRIORITY,
    MAX_PRIORITY
)

TIPOS_PERMITIDOS = {
    "reporte",
    "estadisticas",
    "exportar_csv",
    "procesamiento_cpu",
    "hash_documento"
}


def validar_trabajo(data):

    if not isinstance(data, dict):
        raise ValueError("Se requiere un objeto JSON")

    job_type = data.get("job_type")
    payload = data.get("payload")
    priority = data.get("priority", DEFAULT_PRIORITY)

    if (
        not isinstance(job_type, str)
        or job_type not in TIPOS_PERMITIDOS
    ):
        raise ValueError("Tipo de trabajo no permitido")

    if not isinstance(payload, dict):
        raise ValueError("Payload debe ser un objeto JSON")

    if type(priority) is not int:
        raise ValueError("Prioridad debe ser un entero")

    if not MIN_PRIORITY <= priority <= MAX_PRIORITY:
        raise ValueError("Prioridad fuera del rango permitido")

    return job_type, payload, priority
