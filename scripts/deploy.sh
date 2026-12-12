#!/usr/bin/env bash

set -euo pipefail

INSTALL_DIR="/opt/workerd"
DATA_DIR="/var/lib/workerd"
CONFIG_FILE="/etc/workerd/workerd.env"

if [[ "$EUID" -ne 0 ]]; then
    echo "Ejecute mediante sudo."
    exit 1
fi

if [[ ! -x "$INSTALL_DIR/venv/bin/python" ]]; then
    echo "Entorno virtual no encontrado."
    exit 1
fi

if [[ ! -f "$CONFIG_FILE" ]]; then
    echo "Configuracion no encontrada."
    exit 1
fi

echo "=========================================="
echo " DESPLIEGUE DEFINITIVO DEL WORKER DAEMON"
echo "=========================================="

echo "[1/6] Verificando unidades systemd..."

systemd-analyze verify \
    "$INSTALL_DIR/systemd/workerd-api.service" \
    "$INSTALL_DIR/systemd/workerd.service"

echo "[2/6] Instalando unidades systemd..."

for unidad in workerd.service workerd-api.service; do

    if [[ "$(systemctl show "$unidad" -p LoadState --value)" == "loaded" ]]; then
        systemctl stop "$unidad"
    else
        echo "Instalacion nueva: $unidad no instalada."
    fi

done

if [[ ! -f "$DATA_DIR/workerd.db" ]]; then

    echo "Inicializando base de datos nueva..."

    (
        umask 077

        runuser -u workerd -- env \
            WORKERD_DATA_DIR="$DATA_DIR" \
            WORKERD_RESULTS_DIR="$DATA_DIR/results" \
            WORKERD_LOGS_DIR="/var/log/workerd" \
            PYTHONDONTWRITEBYTECODE=1 \
            "$INSTALL_DIR/venv/bin/python" \
            "$INSTALL_DIR/src/database.py"
    )

else

    echo "Se conserva la base de datos existente."

fi

install -m 644 \
    "$INSTALL_DIR/systemd/workerd-api.service" \
    /etc/systemd/system/workerd-api.service

install -m 644 \
    "$INSTALL_DIR/systemd/workerd.service" \
    /etc/systemd/system/workerd.service

echo "[3/6] Recargando systemd..."

systemctl daemon-reload

echo "[4/6] Habilitando inicio automatico..."

systemctl enable workerd-api.service
systemctl enable workerd.service

echo "[5/6] Iniciando servicios..."

systemctl start workerd-api.service
systemctl start workerd.service

echo "[6/6] Verificando funcionamiento..."

for intento in $(seq 1 30); do

    if systemctl is-active --quiet workerd-api.service \
        && systemctl is-active --quiet workerd.service \
        && test -S /run/workerd/ctl.sock \
        && curl --max-time 2 -fsS \
            http://127.0.0.1:8085/health; then

        echo ""
        echo "=========================================="
        echo " DESPLIEGUE COMPLETADO CORRECTAMENTE"
        echo "=========================================="

        exit 0
    fi

    sleep 1
done

echo "No se pudo verificar el funcionamiento."

journalctl -u workerd-api.service -n 20 --no-pager
journalctl -u workerd.service -n 20 --no-pager

exit 1
