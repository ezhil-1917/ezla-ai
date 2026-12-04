#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

MODEL_DIR="models/kokoro"
mkdir -p "$MODEL_DIR"

if [[ ! -x ".venv/bin/python" ]]; then
  echo "EZLA virtual environment not found. Run ./start.sh once first, or create .venv."
  exit 1
fi

echo "[1/3] Installing Kokoro ONNX Python packages..."
.venv/bin/python -m pip install --upgrade kokoro-onnx soundfile

echo "[2/3] Downloading the INT8 CPU model (about 114 MB)..."
curl -fL --retry 3 --retry-delay 2 \
  "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/kokoro-v1.0.int8.onnx" \
  -o "$MODEL_DIR/kokoro-v1.0.int8.onnx"

echo "[3/3] Downloading the multi-voice pack..."
curl -fL --retry 3 --retry-delay 2 \
  "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/voices-v1.0.bin" \
  -o "$MODEL_DIR/voices-v1.0.bin"

echo
echo "Kokoro files installed in $MODEL_DIR"
echo "Restart EZLA, open Settings > Voice and dictation, and select Kokoro ONNX."
