#!/usr/bin/env bash

set -euo pipefail

if [[ "$EUID" -ne 0 ]]; then
    echo "Ejecute este script mediante sudo."
    exit 1
fi

echo "=========================================="
echo " CONFIGURACION DEL FIREWALL WORKER DAEMON"
echo "=========================================="

echo "[1/4] Permitiendo conexiones SSH..."

ufw allow 22/tcp comment 'Administracion SSH'

echo "[2/4] Configurando politicas predeterminadas..."

ufw default deny incoming
ufw default allow outgoing

echo "[3/4] Activando firewall..."

ufw --force enable

echo "[4/4] Verificando configuracion..."

ufw status verbose

echo "FIREWALL CONFIGURADO CORRECTAMENTE"
