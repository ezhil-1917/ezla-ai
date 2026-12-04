#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ -f .env ]; then
  set -a
  . ./.env
  set +a
fi
if [ ! -d .venv ]; then
  python3 -m venv .venv || {
    echo "Python venv support is missing. Install python3-venv with your package manager, then run ./start.sh again."
    exit 1
  }
  NEED_INSTALL=1
else
  NEED_INSTALL=0
  .venv/bin/python -c "import fastapi, uvicorn, httpx, multipart, edge_tts, faster_whisper, sympy, kokoro_onnx, soundfile" >/dev/null 2>&1 || NEED_INSTALL=1
fi
if [ "$NEED_INSTALL" -eq 1 ]; then
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install -r requirements.txt
fi
exec .venv/bin/python ezla_app.py "$@"
