#!/usr/bin/env bash
# ==============================================================================
# Sauvegarde quotidienne de PostgreSQL (voir docs/DEPLOIEMENT_AZURE.md, « Sauvegardes »).
#
# Seule la base PostgreSQL est sauvegardée : ChromaDB et l'index BM25 se reconstruisent
# à partir d'elle (POST /api/jobs/reindex).
#
# Usage :
#   ./scripts/backup_db.sh                       # dump dans ./backups, garde 7 jours
#   BACKUP_DIR=/srv/backups BACKUP_RETENTION_DAYS=7 ./scripts/backup_db.sh
#
# RGPD : les dumps contiennent des profils de candidats. Ils ne sont lisibles que par
# leur propriétaire (umask 077) et gardés peu de temps (BACKUP_RETENTION_DAYS, 7 par défaut),
# ce qui reste bien en dessous de DATA_RETENTION_DAYS (30 jours).
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${PROJECT_ROOT}"

BACKUP_DIR="${BACKUP_DIR:-${PROJECT_ROOT}/backups}"
BACKUP_RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-7}"

umask 077
mkdir -p "${BACKUP_DIR}"

stamp="$(date +%Y%m%d-%H%M%S)"
target="${BACKUP_DIR}/pg_${stamp}.dump"
partial="${target}.partial"
# Si pg_dump échoue, ne pas laisser traîner un fichier incomplet
trap 'rm -f "${partial}"' EXIT

# Format « custom » (-Fc) : compressé, restaurable table par table avec pg_restore.
# Connexion par socket local dans le conteneur : pas besoin du mot de passe.
docker compose exec -T postgres \
  sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc --no-owner' > "${partial}"

# Un dump vide ou tronqué ne doit jamais remplacer une bonne sauvegarde
if [ ! -s "${partial}" ]; then
  rm -f "${partial}"
  echo "[backup] ERREUR : dump vide, sauvegarde abandonnée." >&2
  exit 1
fi
mv "${partial}" "${target}"
echo "[backup] $(date -Is) sauvegarde créée : ${target} ($(du -h "${target}" | cut -f1))"

# Rotation : supprime les dumps plus anciens que BACKUP_RETENTION_DAYS
find "${BACKUP_DIR}" -maxdepth 1 -name 'pg_*.dump' -type f -mtime +"$((BACKUP_RETENTION_DAYS - 1))" -print -delete \
  | sed 's/^/[backup] supprimé (trop ancien) : /'
