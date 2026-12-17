#!/bin/sh
# Point d'entrée du conteneur backend.
# 1) Crée les tables PostgreSQL si elles n'existent pas (idempotent, create_all).
# 2) Lance la commande passée (gunicorn par défaut).
#
# Un seul worker gunicorn : le suivi des tâches /api/recommend (JobStore) est en mémoire.
set -e

if [ "${SKIP_DB_INIT:-0}" != "1" ]; then
  python -c "import sys; from src.database.init_db import init_relational_tables; sys.exit(0 if init_relational_tables() else 1)" \
    || echo "[entrypoint] Avertissement : création des tables impossible (voir les logs ci-dessus)."
fi

# Purge RGPD au démarrage (en plus de la tâche quotidienne) : rien ne dépasse DATA_RETENTION_DAYS
if [ "${SKIP_DB_INIT:-0}" != "1" ]; then
  python -m src.database.retention || echo "[entrypoint] Avertissement : purge RGPD impossible (voir les logs ci-dessus)."
fi

exec "$@"
