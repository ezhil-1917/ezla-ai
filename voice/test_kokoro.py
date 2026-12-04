#!/usr/bin/env python3
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from voice import kokoro_engine

print("Kokoro status:", kokoro_engine.status())
if not kokoro_engine.status()["available"]:
    try:
        import pytest
        pytest.skip("Optional Kokoro model weights are not installed", allow_module_level=True)
    except ImportError:
        raise SystemExit("Model files missing. Run ./install_kokoro.sh")
audio = kokoro_engine.synth_wav(
    "Hello Ezhil. This is the local Kokoro voice test.",
    voice="af_bella",
    speed=1.0,
)
out = ROOT / "kokoro_test.wav"
out.write_bytes(audio)
print(f"Success: generated {out} ({len(audio)} bytes)")
