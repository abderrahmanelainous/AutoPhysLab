#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 scripts/check_environment.py
python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install -r requirements.txt
(cd frontend && npm ci && npm run build)
