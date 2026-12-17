#!/usr/bin/env bash
# ==============================================================================
# Tâche Cron quotidienne de collecte et d'indexation automatique d'offres (Cloud)
# Exécutée chaque nuit à 01h00 (Europe/Paris) sur le serveur distant.
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${PROJECT_ROOT}"

LOG_FILE="${PROJECT_ROOT}/logs/daily_scraper.log"
mkdir -p "$(dirname "${LOG_FILE}")"

# Rotation simple : au-delà de 5 Mo, le journal devient .1 (l'ancien .1 est écrasé)
if [ -f "${LOG_FILE}" ] && [ "$(stat -c %s "${LOG_FILE}")" -gt $((5 * 1024 * 1024)) ]; then
  mv -f "${LOG_FILE}" "${LOG_FILE}.1"
fi

echo "============================================================" >> "${LOG_FILE}"

# Sauvegarde de PostgreSQL en premier : un échec du scraping ne doit pas l'empêcher
"${SCRIPT_DIR}/backup_db.sh" >> "${LOG_FILE}" 2>&1 \
  || echo "[$(date -Is)] ERREUR : sauvegarde PostgreSQL échouée (voir ci-dessus)" >> "${LOG_FILE}"

echo "[$(date -Is)] Démarrage du scraping quotidien automatique" >> "${LOG_FILE}"

docker compose -f docker-compose.yml -f docker-compose.prod.yml exec -T backend \
  python scripts/scrape_all_sectors.py \
  --api-url http://127.0.0.1:5000 \
  --limit-per-source 20 \
  --no-linkedin >> "${LOG_FILE}" 2>&1

echo "[$(date -Is)] Scraping quotidien terminé avec succès" >> "${LOG_FILE}"

# Purge RGPD : CV, profils, recommandations et lettres plus anciens que DATA_RETENTION_DAYS (30 jours par défaut)
docker compose -f docker-compose.yml -f docker-compose.prod.yml exec -T backend \
  python -m src.database.retention >> "${LOG_FILE}" 2>&1
