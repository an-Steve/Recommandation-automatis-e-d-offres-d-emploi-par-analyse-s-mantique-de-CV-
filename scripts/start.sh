#!/usr/bin/env bash
# ==============================================================================
# Lanceur auto-adaptatif CPU / GPU NVIDIA pour le Projet CV Sémantique.
# Usage :
#   ./scripts/start.sh              # démarre la stack adaptée à la machine
#   ./scripts/start.sh --build      # reconstruit puis démarre
#   FORCE_CPU=1 ./scripts/start.sh  # force le mode CPU même si un GPU est présent
# ==============================================================================
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${PROJECT_ROOT}"

if [ "${FORCE_CPU:-0}" != "1" ] \
   && command -v nvidia-smi >/dev/null 2>&1 \
   && nvidia-smi >/dev/null 2>&1 \
   && docker info 2>/dev/null | grep -qi "nvidia"; then
    echo "[start.sh] GPU NVIDIA + runtime Docker détectés -> démarrage en mode CUDA (docker-compose.gpu.yml)"
    exec docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d "$@"
else
    echo "[start.sh] Mode CPU standard -> démarrage avec docker-compose.yml"
    exec docker compose up -d "$@"
fi
