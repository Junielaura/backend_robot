#!/bin/bash
# ============================================================================
# Dental AI - Script de mise a jour
# ============================================================================
# Usage: sudo bash update.sh
# ============================================================================
set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
NC='\033[0m'

log()  { echo -e "${GREEN}[OK]${NC} $1"; }
err()  { echo -e "${RED}[ERROR]${NC} $1"; exit 1; }

BACKEND_DIR="/home/pi/backend_robot"
VENV_DIR="${BACKEND_DIR}/.venv"

echo "=== Mise a jour Dental AI ==="

# Pull dernier code
cd "${BACKEND_DIR}"
git fetch origin
LOCAL=$(git rev-parse @)
REMOTE=$(git rev-parse @{u})

if [ "${LOCAL}" = "${REMOTE}" ]; then
    log "Deja a jour"
    exit 0
fi

git pull origin main
log "Code mis a jour"

# Mettre a jour les dependances
source "${VENV_DIR}/bin/activate"
pip install -r "${BACKEND_DIR}/requirements.txt" -q
pip install -r "${BACKEND_DIR}/rpi_service/requirements.txt" -q
log "Dependances mises a jour"

# Migrations
cd "${BACKEND_DIR}"
flask db upgrade 2>/dev/null || python manage.py init_db 2>/dev/null || warn "Echec migrations"
log "Migrations effectuees"

# Redemarrer les services
for svc in dental-flask dental-celery dental-celery-beat dental-ai; do
    systemctl restart "${svc}.service" || true
    sleep 2
done
log "Services redemarres"

echo "=== Mise a jour terminee ==="