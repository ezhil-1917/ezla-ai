#!/usr/bin/env bash
# EZLA V5.2.0 installer — run from the extracted ezla_v5 folder:  ./install.sh [--minimal] [--no-ollama]
# Local only: no analytics, no telemetry, nothing is sent anywhere. Never run as root.
set -euo pipefail
MINIMAL=0; NO_OLLAMA=0
for a in "$@"; do case "$a" in --minimal) MINIMAL=1;; --no-ollama) NO_OLLAMA=1;; *) echo "unknown arg: $a" >&2; exit 2;; esac; done
[[ "$(id -u)" -ne 0 ]] || { echo "Don't run as root (no sudo)."; exit 1; }
cd "$(dirname "$0")"
command -v python3 >/dev/null || { echo "python3 is required (sudo apt install python3 python3-venv)."; exit 1; }
echo "[1/6] Python environment"
[[ -d .venv ]] || python3 -m venv .venv || { echo "Install python3-venv, then re-run."; exit 1; }
.venv/bin/python -m pip install -q --upgrade pip
.venv/bin/python -m pip install -q -r requirements.txt
echo "[2/6] Security sandbox"
if ! command -v bwrap >/dev/null; then
  echo "  WARNING: bubblewrap (bwrap) is not installed. Python code execution will remain unavailable until installed."
  echo "  On Linux Mint/Ubuntu: sudo apt install bubblewrap"
fi
echo "[3/6] Ollama"
if [[ "$NO_OLLAMA" -eq 0 ]] && ! command -v ollama >/dev/null; then
  echo "  Ollama not found. Install it from https://ollama.com/download (this script won't pipe unknown scripts to a shell for you)."
fi
echo "[4/6] Recommended model for this PC"
MODEL="$(.venv/bin/python -c 'from compat.v3 import hardware; print(hardware.recommend_model())')"
echo "  recommended: $MODEL"
if [[ "$MINIMAL" -eq 0 && "$NO_OLLAMA" -eq 0 ]] && command -v ollama >/dev/null; then
  ollama list 2>/dev/null | grep -q "^$MODEL" || ollama pull "$MODEL" || echo "  (pull failed — run: ollama pull $MODEL)"
fi
echo "[5/6] 'ezla' command"
mkdir -p "$HOME/.local/bin"
printf '#!/bin/sh\nexec "%s/.venv/bin/python" "%s/ezla_cli.py" "$@"\n' "$PWD" "$PWD" > "$HOME/.local/bin/ezla"; chmod +x "$HOME/.local/bin/ezla"
case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) echo "  Add to PATH:  export PATH=\"\$HOME/.local/bin:\$PATH\"";; esac
echo "[6/6] Health check"
.venv/bin/python ezla_cli.py doctor || true
echo; echo "Done. Start the app with ./start.sh  ·  CLI: ezla ask \"hello\"  ·  ezla doctor"
