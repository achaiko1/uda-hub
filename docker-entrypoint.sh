#!/bin/sh

set -eu

echo "[UDA-Hub] Initializing databases..."

python -m scripts.init_databases

echo "[UDA-Hub] Database initialization complete."

echo "[UDA-Hub] Starting application..."

exec "$@"