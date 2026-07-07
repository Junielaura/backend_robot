#!/bin/bash
# ============================================================================
# Dental AI - Sauvegarde complete
# ============================================================================
# Usage: sudo bash backup.sh
# ============================================================================
set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

log()  { echo -e "${GREEN}[OK]${NC} $1"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
err()  { echo -e "${RED}[ERROR]${NC} $1"; exit 1; }

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/home/pi/backups/${TIMESTAMP}"
RETENTION_DAYS=14

mkdir -p "${BACKUP_DIR}"

echo "=== Sauvegarde Dental AI - ${TIMESTAMP} ==="

# 1. Base de donnees
echo "--- [1/5] Base de donnees ---"
DB_URL="${DATABASE_URL:-postgresql://dental_user:dental_pass@localhost:5432/dental_db}"
parts="${DB_URL#postgresql://}"
user_pass="${parts%%@*}"
host_db="${parts#*@}"
user="${user_pass%%:*}"
password="${user_pass#*:}"
host_port="${host_db%%/*}"
dbname="${host_db#*/}"
host="${host_port%:*}"
port="${host_port#*:}"
export PGPASSWORD="${password}"
pg_dump -h "${host}" -p "${port}" -U "${user}" -d "${dbname}" -F c -f "${BACKUP_DIR}/dental_db.dump"
log "Base sauvegardee: ${BACKUP_DIR}/dental_db.dump"

# 2. Uploads
echo "--- [2/5] Fichiers uploades ---"
if [ -d /home/pi/uploads ]; then
    tar czf "${BACKUP_DIR}/uploads.tar.gz" -C /home/pi uploads
    log "Uploads sauvegardes"
else
    warn "Pas d'uploads"
fi

# 3. Captures
echo "--- [3/5] Captures ---"
if [ -d /home/pi/captures ]; then
    tar czf "${BACKUP_DIR}/captures.tar.gz" -C /home/pi captures
    log "Captures sauvegardees"
else
    warn "Pas de captures"
fi

# 4. Configuration
echo "--- [4/5] Configuration ---"
tar czf "${BACKUP_DIR}/config.tar.gz" \
    -C /home/pi/backend_robot .env 2>/dev/null || true
cp -r /etc/nginx/conf.d/ "${BACKUP_DIR}/nginx/" 2>/dev/null || true
cp -r /etc/systemd/system/dental-*.service "${BACKUP_DIR}/systemd/" 2>/dev/null || true
log "Configuration sauvegardee"

# 5. Nettoyage anciens backups
echo "--- [5/5] Nettoyage ---"
find /home/pi/backups -maxdepth 1 -type d -mtime +${RETENTION_DAYS} -exec rm -rf {} \; 2>/dev/null
log "Backups plus vieux que ${RETENTION_DAYS} jours supprimes"

# Resume
BACKUP_SIZE=$(du -sh "${BACKUP_DIR}" | cut -f1)
echo ""
echo "=== Sauvegarde terminee ==="
echo "Destination: ${BACKUP_DIR}"
echo "Taille:      ${BACKUP_SIZE}"
echo ""
echo "Pour restaurer:"
echo "  pg_restore -d dental_db ${BACKUP_DIR}/dental_db.dump"
echo "  tar xzf ${BACKUP_DIR}/uploads.tar.gz -C /"
echo "  tar xzf ${BACKUP_DIR}/config.tar.gz -C /"