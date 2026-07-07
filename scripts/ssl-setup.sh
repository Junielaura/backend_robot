#!/bin/bash
# ============================================================================
# Dental AI - Configuration SSL Let's Encrypt
# ============================================================================
# Usage: sudo bash ssl-setup.sh [domain]
# Exemple: sudo bash ssl-setup.sh api.dental-ai.com
# ============================================================================
set -euo pipefail

DOMAIN="${1:-}"
if [ -z "${DOMAIN}" ]; then
    echo "Usage: $0 <domain>"
    echo "Exemple: $0 api.dental-ai.com"
    exit 1
fi

echo "=== Configuration SSL pour ${DOMAIN} ==="

# Verifier que nginx est installe et configure
if [ ! -f /etc/nginx/conf.d/default.conf ] && [ ! -f /etc/nginx/sites-enabled/default ]; then
    echo "Configuration nginx non trouvee"
    echo "Copiez d'abord backend_robot/nginx.conf vers /etc/nginx/conf.d/"
    exit 1
fi

# Installer certbot si absent
if ! command -v certbot &> /dev/null; then
    apt-get update -qq
    apt-get install -y -qq certbot python3-certbot-nginx
fi

# Obtenir certificat
certbot --nginx -d "${DOMAIN}" --non-interactive --agree-tos --email admin@${DOMAIN} || {
    # Mode interactif si non-interactive echoue
    certbot --nginx -d "${DOMAIN}"
}

# Verifier le renouvellement
certbot renew --dry-run

# Ajouter au crontab pour renouvellement automatique
CRON_JOB="0 3 * * * /usr/bin/certbot renew --quiet"
(crontab -l 2>/dev/null | grep -v "certbot renew"; echo "${CRON_JOB}") | crontab -

echo ""
echo "=== SSL configure avec succes ==="
echo "Domaine:  https://${DOMAIN}"
echo "Certificat: /etc/letsencrypt/live/${DOMAIN}/"
echo "Renouvellement automatique: tous les jours a 3h du matin"
echo ""
echo "Tester: curl -I https://${DOMAIN}/api/health"