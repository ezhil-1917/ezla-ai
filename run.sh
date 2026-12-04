#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ -f .env ]; then
  set -a
  . ./.env
  set +a
fi
if [ ! -d .venv ]; then
  python3 -m venv .venv || { echo "Install python3-venv, then retry."; exit 1; }
fi
. .venv/bin/activate
python -m pip install -r requirements.txt
TLS=""
if [ -n "${EZLA_SSL_CERTFILE:-}" ] && [ -n "${EZLA_SSL_KEYFILE:-}" ]; then
  TLS="--ssl-certfile ${EZLA_SSL_CERTFILE} --ssl-keyfile ${EZLA_SSL_KEYFILE}"
  export EZLA_FORCE_HTTPS=1
fi
# shellcheck disable=SC2086
exec uvicorn main:app --host 127.0.0.1 --port "${EZLA_PORT:-8765}" $TLS
