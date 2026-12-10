#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then python3 -m venv .venv; fi
.venv/bin/python -m pip install -r requirements.txt
export SEED_DEMO=true COOKIE_SECURE=false DATABASE_URL=sqlite:///./questlab.db
printf '%s\n' 'Open http://127.0.0.1:8000 ; Ctrl+C to stop.'
exec .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
