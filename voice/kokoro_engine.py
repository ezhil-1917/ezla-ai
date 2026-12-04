"""Local Kokoro-82M ONNX TTS backend for EZLA.

Model files are installed separately under models/kokoro:
  kokoro-v1.0.int8.onnx
  voices-v1.0.bin
"""
from __future__ import annotations
import io
import os
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = Path(os.environ.get("EZLA_KOKORO_DIR", ROOT / "models" / "kokoro")).expanduser()
MODEL_PATH = MODEL_DIR / os.environ.get("EZLA_KOKORO_MODEL", "kokoro-v1.0.int8.onnx")
VOICES_PATH = MODEL_DIR / "voices-v1.0.bin"
VOICES = [
    "af_bella", "af_nicole", "af_sarah", "af_sky", "af_nova",
    "af_jessica", "af_kore", "af_alloy", "am_adam", "am_michael",
    "am_echo", "am_eric", "am_liam", "am_onyx", "am_puck",
    "bf_emma", "bf_alice", "bf_isabella", "bf_lily",
    "bm_george", "bm_daniel", "bm_fable", "bm_lewis",
]
_engine = None
_lock = threading.Lock()

def status():
    missing = [str(p) for p in (MODEL_PATH, VOICES_PATH) if not p.is_file()]
    return {
        "available": not missing,
        "engine": "kokoro-onnx",
        "model": str(MODEL_PATH),
        "voices": str(VOICES_PATH),
        "missing": missing,
    }

def get_engine():
    global _engine
    if _engine is not None:
        return _engine
    info = status()
    if not info["available"]:
        raise RuntimeError("Kokoro model files are missing. Run ./install_kokoro.sh")
    with _lock:
        if _engine is None:
            try:
                from kokoro_onnx import Kokoro
            except ImportError as exc:
                raise RuntimeError("Kokoro package is not installed. Run ./install_kokoro.sh") from exc
            _engine = Kokoro(str(MODEL_PATH), str(VOICES_PATH))
    return _engine

def synth_wav(text: str, voice: str = "af_bella", speed: float = 1.0) -> bytes:
    if voice not in VOICES:
        raise ValueError(f"Unsupported Kokoro voice: {voice}")
    text = str(text).strip()[:4000]
    if not text:
        raise ValueError("Text is empty")
    import soundfile as sf
    import numpy as np
    samples, sample_rate = get_engine().create(text, voice=voice, speed=max(0.7, min(1.3, float(speed))), lang="en-us")
    buffer = io.BytesIO()
    sf.write(buffer, np.asarray(samples, dtype=np.float32), sample_rate, format="WAV", subtype="PCM_16")
    return buffer.getvalue()
