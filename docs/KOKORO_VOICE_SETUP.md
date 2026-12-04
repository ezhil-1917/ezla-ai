# EZLA V4.0.4 — Kokoro Voice Setup

## Architecture
- English TTS: Kokoro-82M through `kokoro-onnx` (local ONNX Runtime CPU).
- Tamil/multilingual TTS: existing Edge neural voices when online; existing `espeak-ng`
  fallback when offline. Kokoro's standard v1.0 voice pack is not a Tamil TTS model.
- Speech recognition: reuse EZLA's existing Whisper.cpp Base integration, with the
  existing faster-whisper fallback.
- Audio is returned as WAV for Kokoro and MP3 for Edge TTS.

## Install on Linux Mint
From the extracted `ezla_v4` folder:

```bash
sudo apt update
sudo apt install -y python3-venv python3-dev build-essential curl ffmpeg espeak-ng libespeak-ng1
./start.sh
./install_kokoro.sh
```

The installer downloads the INT8 ONNX model and voice pack into `models/kokoro/`.
Approximate download size: 114 MB model + 27 MB voice pack. The model files are
separate from the Python package and are not included in this source ZIP.

## Verify
```bash
.venv/bin/python voice/test_kokoro.py
```
This creates `kokoro_test.wav` in the project folder. Play it with:
```bash
xdg-open kokoro_test.wav
```

## Use
1. Start EZLA with `./start.sh`.
2. Open Settings → Voice and dictation.
3. Choose `Kokoro ONNX · Local English`.
4. Select a voice card and press its preview.
5. For Tamil, keep Auto language enabled: EZLA routes Tamil text to its existing Tamil-capable
   Edge neural voice when online and browser speech synthesis / `espeak-ng` fallback when offline.

## Notes
- Kokoro is lazy-loaded on first speech, not at app startup.
- CPU inference is the default. No CUDA installation is required.
- This is incremental: existing chat, memory, UI, Whisper, and Edge voice paths remain.
- For multilingual Tamil-English text, EZLA routes the whole utterance by detected script.
  A sentence containing both scripts may need a future segment-level language router for
  the most natural code-switching.
- If the model is not installed, the backend reports a clear error; the existing Edge
  engine remains selectable in Voice settings.
