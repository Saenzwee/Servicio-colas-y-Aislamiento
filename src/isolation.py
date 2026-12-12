import os
import signal
import resource

from config import (
    CPU_SOFT_LIMIT,
    CPU_HARD_LIMIT,
    MEMORY_LIMIT,
    MAX_OPEN_FILES
)


def aplicar_limites():

    resource.setrlimit(
        resource.RLIMIT_CPU,
        (CPU_SOFT_LIMIT, CPU_HARD_LIMIT)
    )

    resource.setrlimit(
        resource.RLIMIT_AS,
        (MEMORY_LIMIT, MEMORY_LIMIT)
    )

    resource.setrlimit(
        resource.RLIMIT_NOFILE,
        (MAX_OPEN_FILES, MAX_OPEN_FILES)
    )

    resource.setrlimit(
        resource.RLIMIT_CORE,
        (0, 0)
    )

    os.umask(0o077)


def preparar_proceso_hijo():

    os.setsid()
    aplicar_limites()


def terminar_proceso(pid, senal=signal.SIGTERM):

    try:
        os.killpg(pid, senal)

    except ProcessLookupError:
        try:
            os.kill(pid, senal)
        except ProcessLookupError:
            pass
