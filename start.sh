#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then python3 -m venv .venv; fi
.venv/bin/python -m pip install -r requirements.txt
echo "Open http://127.0.0.1:8513"
exec .venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8513
