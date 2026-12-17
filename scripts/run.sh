#!/usr/bin/env bash
# Sirve la app en la red de casa: http://<IP-del-equipo>:8000
cd "$(dirname "$0")/.." && exec uv run uvicorn app.main:create_app --factory --host 0.0.0.0 --port "${PORT:-8000}"
