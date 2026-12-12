#!/usr/bin/env bash

set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

INSTALL_DIR="/opt/workerd"
DATA_DIR="/var/lib/workerd"
RESULTS_DIR="/var/lib/workerd/results"
LOG_DIR="/var/log/workerd"
CONFIG_DIR="/etc/workerd"
CONFIG_FILE="$CONFIG_DIR/workerd.env"

echo "=========================================="
echo " INSTALADOR DEL WORKER DAEMON"
echo "=========================================="

if [[ "$EUID" -ne 0 ]]; then
    echo "Ejecute el instalador mediante sudo."
    exit 1
fi

echo "[1/8] Verificando dependencias..."

apt-get update
apt-get install -y python3 python3-venv curl ufw

echo "[2/8] Verificando usuario del servicio..."

if ! getent group workerd >/dev/null; then
    groupadd --system workerd
fi

if ! id workerd >/dev/null 2>&1; then
    useradd \
        --system \
        --gid workerd \
        --no-create-home \
        --shell /usr/sbin/nologin \
        workerd
fi

echo "[3/8] Preparando directorios..."

install -d -o root -g root -m 755 "$INSTALL_DIR"
install -d -o root -g root -m 755 "$INSTALL_DIR/src"

install -d -o workerd -g workerd -m 750 "$DATA_DIR"
install -d -o workerd -g workerd -m 750 "$RESULTS_DIR"
install -d -o workerd -g workerd -m 750 "$LOG_DIR"

install -d -o root -g root -m 700 "$CONFIG_DIR"

echo "[4/8] Copiando codigo fuente..."

while IFS= read -r -d '' archivo; do

    relativo="${archivo#"$PROJECT_DIR/src/"}"

    install -D -o root -g root -m 644 \
        "$archivo" "$INSTALL_DIR/src/$relativo"

done < <(
    find "$PROJECT_DIR/src" -type f -name '*.py' -print0
)

install -m 644 \
    "$PROJECT_DIR/requirements.txt" \
    "$INSTALL_DIR/requirements.txt"

echo "[5/8] Preparando entorno virtual..."

python3 -m venv "$INSTALL_DIR/venv"

"$INSTALL_DIR/venv/bin/python" -m pip install \
    -r "$INSTALL_DIR/requirements.txt"

echo "[6/8] Preparando configuracion..."

if [[ ! -f "$CONFIG_FILE" ]]; then

    umask 077

    python3 - "$CONFIG_FILE" "$PROJECT_DIR/.env" <<'PY'
import sys
import secrets
import re
from pathlib import Path

destino = Path(sys.argv[1])
origen = Path(sys.argv[2])

claves = {}

if origen.is_file():
    for linea in origen.read_text().splitlines():
        nombre, separador, valor = linea.partition("=")

        if separador and nombre in {
            "WORKERD_API_KEY_G10",
            "WORKERD_API_KEY_G11"
        }:
            claves[nombre] = valor.strip()

for nombre in (
    "WORKERD_API_KEY_G10",
    "WORKERD_API_KEY_G11"
):
    if nombre not in claves:
        claves[nombre] = secrets.token_hex(32)

    if not re.fullmatch(r"[a-f0-9]{64}", claves[nombre]):
        raise SystemExit("Formato de credencial invalido")

if claves["WORKERD_API_KEY_G10"] == claves["WORKERD_API_KEY_G11"]:
    raise SystemExit("Las credenciales deben ser diferentes")

contenido = (
    f"WORKERD_API_KEY_G10={claves['WORKERD_API_KEY_G10']}\n"
    f"WORKERD_API_KEY_G11={claves['WORKERD_API_KEY_G11']}\n"
    "WORKERD_HOST=127.0.0.1\n"
    "WORKERD_PORT=8085\n"
    "WORKERD_DATA_DIR=/var/lib/workerd\n"
    "WORKERD_RESULTS_DIR=/var/lib/workerd/results\n"
    "WORKERD_LOGS_DIR=/var/log/workerd\n"
    "WORKERD_SOCKET=/run/workerd/ctl.sock\n"
)

destino.write_text(contenido)

print("Configuracion generada correctamente")
PY

else
    echo "Se conserva la configuracion existente."
fi

chown root:root "$CONFIG_FILE"
chmod 600 "$CONFIG_FILE"

echo "[7/8] Verificando codigo fuente..."

"$INSTALL_DIR/venv/bin/python" -m compileall \
    -q "$INSTALL_DIR/src"

echo "[8/8] Preparando unidades systemd..."

install -d -m 755 "$INSTALL_DIR/systemd"

install -m 644 \
    "$PROJECT_DIR/systemd/workerd.service" \
    "$INSTALL_DIR/systemd/workerd.service"

install -m 644 \
    "$PROJECT_DIR/systemd/workerd-api.service" \
    "$INSTALL_DIR/systemd/workerd-api.service"

systemd-analyze verify \
    "$INSTALL_DIR/systemd/workerd.service" \
    "$INSTALL_DIR/systemd/workerd-api.service"

echo "=========================================="
echo " INSTALACION PREPARADA CORRECTAMENTE"
echo "=========================================="
echo "Codigo: $INSTALL_DIR/src"
echo "Datos: $DATA_DIR"
echo "Logs: $LOG_DIR"
echo "Configuracion: $CONFIG_FILE"
echo ""
echo "Los servicios existentes no fueron detenidos."
echo "Instalacion nueva: sudo bash scripts/deploy.sh"
echo "Instalacion anterior: revisar migracion antes del despliegue."
