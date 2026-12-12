#!/usr/bin/env bash

set -euo pipefail

OLD_DIR="/home/saenz/workerd"
NEW_DIR="/var/lib/workerd"
LOG_DIR="/var/log/workerd"
INSTALL_DIR="/opt/workerd"

BACKUP_DIR="/var/backups/workerd/$(date +%Y%m%d_%H%M%S)"

if [[ "$EUID" -ne 0 ]]; then
    echo "Ejecute mediante sudo."
    exit 1
fi

if [[ ! -f "$OLD_DIR/workerd.db" ]]; then
    echo "No se encontro la base de datos anterior."
    exit 1
fi

if [[ -e "$NEW_DIR/workerd.db" ]]; then
    echo "Ya existe una base de datos en el destino."
    echo "Migracion cancelada para evitar sobrescritura."
    exit 1
fi

umask 077

echo "=========================================="
echo " MIGRACION DE DATOS WORKER DAEMON"
echo "=========================================="

echo "[1/7] Preparando respaldo..."

install -d -m 700 "$BACKUP_DIR"

cp /etc/systemd/system/workerd.service "$BACKUP_DIR/"
cp /etc/systemd/system/workerd-api.service "$BACKUP_DIR/"

recuperar_servicios() {
    echo "Error durante la migracion."
    echo "Reactivando servicios anteriores..."
    systemctl start workerd-api.service workerd.service
}

trap recuperar_servicios ERR

echo "[2/7] Deteniendo servicios anteriores..."

systemctl stop workerd.service workerd-api.service

echo "[3/7] Respaldando base de datos SQLite..."

python3 - "$OLD_DIR" "$BACKUP_DIR" <<'PY'
import sqlite3
import sys
from pathlib import Path

origen = Path(sys.argv[1]) / "workerd.db"
destino = Path(sys.argv[2]) / "workerd.db"

with sqlite3.connect(
    f"file:{origen}?mode=ro", uri=True
) as conn_origen:
    with sqlite3.connect(destino) as conn_destino:

        conn_origen.backup(conn_destino)

        integridad = conn_destino.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        if integridad != "ok":
            raise RuntimeError("Respaldo no integro")

        total = conn_destino.execute(
            "SELECT COUNT(*) FROM jobs"
        ).fetchone()[0]

        print("Integridad del respaldo:", integridad)
        print("Trabajos respaldados:", total)
PY

cp -a "$OLD_DIR/results" "$BACKUP_DIR/"
cp -a "$OLD_DIR/logs" "$BACKUP_DIR/"

echo "[4/7] Migrando base de datos..."

install -o workerd -g workerd -m 600 \
    "$BACKUP_DIR/workerd.db" \
    "$NEW_DIR/workerd.db"

echo "[5/7] Migrando resultados y registros..."

cp -a "$BACKUP_DIR/results/." "$NEW_DIR/results/"
cp -a "$BACKUP_DIR/logs/." "$LOG_DIR/"

chown -R workerd:workerd "$NEW_DIR" "$LOG_DIR"

find "$NEW_DIR" "$LOG_DIR" \
    -type d -exec chmod 750 {} +

find "$NEW_DIR" "$LOG_DIR" \
    -type f -exec chmod 600 {} +

echo "[6/7] Actualizando estructura SQLite..."

sudo -u workerd env \
    WORKERD_DATA_DIR="$NEW_DIR" \
    WORKERD_RESULTS_DIR="$NEW_DIR/results" \
    WORKERD_LOGS_DIR="$LOG_DIR" \
    PYTHONDONTWRITEBYTECODE=1 \
    "$INSTALL_DIR/venv/bin/python" \
    "$INSTALL_DIR/src/database.py"

echo "[7/7] Verificando datos migrados..."

python3 - "$BACKUP_DIR" "$NEW_DIR" <<'PY'
import sqlite3
import sys
from pathlib import Path

respaldo = Path(sys.argv[1]) / "workerd.db"
destino = Path(sys.argv[2]) / "workerd.db"

with sqlite3.connect(respaldo) as anterior:
    with sqlite3.connect(destino) as nueva:

        total_anterior = anterior.execute(
            "SELECT COUNT(*) FROM jobs"
        ).fetchone()[0]

        total_nuevo = nueva.execute(
            "SELECT COUNT(*) FROM jobs"
        ).fetchone()[0]

        integridad = nueva.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        assert total_anterior == total_nuevo
        assert integridad == "ok"

        print("Trabajos anteriores:", total_anterior)
        print("Trabajos migrados:", total_nuevo)
        print("Integridad:", integridad)

        print("\nTrabajos por estado:")

        for fila in nueva.execute("""
            SELECT status, COUNT(*)
            FROM jobs
            GROUP BY status
        """):
            print(fila)

        print("\nTrabajos por cliente:")

        for fila in nueva.execute("""
            SELECT client_id, COUNT(*)
            FROM jobs
            GROUP BY client_id
        """):
            print(fila)

        print("\nColumnas de la nueva tabla:")

        for fila in nueva.execute(
            "PRAGMA table_info(jobs)"
        ):
            print(fila[1])
PY

trap - ERR

echo "=========================================="
echo " MIGRACION COMPLETADA CORRECTAMENTE"
echo "=========================================="

echo "Respaldo: $BACKUP_DIR"
echo "Base de datos: $NEW_DIR/workerd.db"
echo "Resultados: $NEW_DIR/results"
echo "Registros: $LOG_DIR"

echo ""
echo "Los servicios anteriores permanecen detenidos."
echo "Pendiente: activacion de las nuevas unidades systemd."
