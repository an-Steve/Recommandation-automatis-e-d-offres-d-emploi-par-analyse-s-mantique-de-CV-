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

echo "============================================================" >> "${LOG_FILE}"
echo "[$(date -Is)] Démarrage du scraping quotidien automatique" >> "${LOG_FILE}"

docker compose -f docker-compose.yml -f docker-compose.prod.yml exec -T backend \
  python scripts/scrape_all_sectors.py \
  --api-url http://127.0.0.1:5000 \
  --limit-per-source 20 \
  --no-linkedin >> "${LOG_FILE}" 2>&1

echo "[$(date -Is)] Scraping quotidien terminé avec succès" >> "${LOG_FILE}"
