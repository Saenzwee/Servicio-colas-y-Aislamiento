import sqlite3

from config import (
    DATABASE_PATH,
    DATABASE_TIMEOUT,
    DATABASE_BUSY_TIMEOUT,
    DEFAULT_MAX_ATTEMPTS,
    initialize_directories
)


def get_connection():
    conn = sqlite3.connect(
        DATABASE_PATH,
        timeout=DATABASE_TIMEOUT
    )

    conn.row_factory = sqlite3.Row

    conn.execute(
        f"PRAGMA busy_timeout = {DATABASE_BUSY_TIMEOUT}"
    )

    conn.execute("PRAGMA foreign_keys = ON")

    return conn


def migrate_database(conn):
    columns = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(jobs)")
    }

    new_columns = {
        "client_id": "TEXT NOT NULL DEFAULT 'legacy'",
        "max_attempts": (
            f"INTEGER NOT NULL DEFAULT {DEFAULT_MAX_ATTEMPTS}"
        ),
        "result_path": "TEXT",
        "execution_time_ms": "REAL",
        "cpu_time_ms": "REAL",
        "memory_peak_kb": "INTEGER",
        "exit_code": "INTEGER",
        "termination_signal": "INTEGER",
        "updated_at": "DATETIME"
    }

    for name, definition in new_columns.items():
        if name not in columns:
            conn.execute(
                f"ALTER TABLE jobs ADD COLUMN {name} {definition}"
            )
            print(f"Columna incorporada: {name}")

    conn.execute("""
        UPDATE jobs
        SET updated_at = COALESCE(
            completed_at,
            started_at,
            created_at,
            CURRENT_TIMESTAMP
        )
        WHERE updated_at IS NULL
    """)


def initialize_database():
    initialize_directories()

    conn = get_connection()

    try:
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("BEGIN IMMEDIATE")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_type TEXT NOT NULL,
                payload TEXT NOT NULL,
                priority INTEGER DEFAULT 1,
                status TEXT DEFAULT 'pending',
                attempts INTEGER DEFAULT 0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                started_at DATETIME,
                completed_at DATETIME,
                error_message TEXT
            )
        """)

        migrate_database(conn)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_jobs_queue
            ON jobs(status, priority DESC, id ASC)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_jobs_client
            ON jobs(client_id, id)
        """)

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    initialize_database()
    print("Base de datos inicializada correctamente.")
