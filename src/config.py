import os

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = Path(
    os.getenv("WORKERD_DATA_DIR", str(BASE_DIR))
)

DATABASE_PATH = DATA_DIR / "workerd.db"

RESULTS_DIR = Path(
    os.getenv(
        "WORKERD_RESULTS_DIR",
        str(DATA_DIR / "results")
    )
)

LOGS_DIR = Path(
    os.getenv(
        "WORKERD_LOGS_DIR",
        str(DATA_DIR / "logs")
    )
)

API_HOST = os.getenv("WORKERD_HOST", "0.0.0.0")
API_PORT = int(os.getenv("WORKERD_PORT", "8085"))

MAX_REQUEST_SIZE = 5 * 1024 * 1024

DATABASE_TIMEOUT = 30
DATABASE_BUSY_TIMEOUT = 30000

DEFAULT_PRIORITY = 1
MIN_PRIORITY = 1
MAX_PRIORITY = 10

DEFAULT_MAX_ATTEMPTS = 3

POLL_INTERVAL = 2

TIMEOUT_SECONDS = 15
TERMINATION_GRACE_SECONDS = 5

CPU_SOFT_LIMIT = 10
CPU_HARD_LIMIT = 12

MEMORY_LIMIT = 256 * 1024 * 1024
MAX_OPEN_FILES = 64

SOCKET_PATH = os.getenv(
    "WORKERD_SOCKET",
    "/run/workerd/ctl.sock"
)

SOCKET_TIMEOUT = 2


def initialize_directories():

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
