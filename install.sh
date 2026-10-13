#!/usr/bin/env bash
# Installation d'Automation Flow Studio (conteneur Docker autonome).
# Usage :  ./install.sh          (depuis le dossier du projet)
set -euo pipefail

cd "$(dirname "$0")"

if ! command -v docker >/dev/null 2>&1; then
    echo "Docker absent. Installe-le d'abord :"
    echo "  sudo apt-get update && sudo apt-get install -y docker.io docker-compose-v2"
    exit 1
fi

if [ ! -f .env ]; then
    cp env.example .env
    chmod 600 .env
    echo "[AFS] .env créé depuis env.example (mode 'file')."
fi

mkdir -p data ha-config
docker compose up -d --build
sleep 4
echo
docker compose ps
echo
curl -s http://127.0.0.1:8099/api/health || echo "Health-check indisponible"
echo
echo "[AFS] Interface : http://$(hostname -I | awk '{print $1}'):8099/"
