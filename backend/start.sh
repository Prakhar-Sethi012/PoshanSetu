#!/usr/bin/env bash
set -euo pipefail

alembic upgrade head

if [ "${AUTO_SEED_SANDBOXES:-false}" = "true" ]; then
  python -m scripts.seed_sandboxes
fi

exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
