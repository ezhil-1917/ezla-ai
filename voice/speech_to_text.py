"""Offline speech recognition.

Prefer the user's separately installed whisper.cpp Base model. If it is not
available, fall back to faster-whisper Base (if installed in EZLA's venv).
"""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

_m = None

def _whisper_cpp_paths():
    repo = Path(os.environ.get("WHISPER_CPP_DIR", str(Path.home() / "whisper.cpp"))).expanduser()
    binary = Path(os.environ.get("WHISPER_CPP_BIN", str(repo / "build" / "bin" / "whisper-cli"))).expanduser()
    model = Path(os.environ.get("WHISPER_CPP_MODEL", str(repo / "models" / "ggml-base.bin"))).expanduser()
    return binary, model

def _transcribe_cpp(path, lang):
    binary, model = _whisper_cpp_paths()
    ffmpeg = shutil.which("ffmpeg")
    if not binary.is_file() or not model.is_file() or not ffmpeg:
        return None
    with tempfile.TemporaryDirectory(prefix="ezla-whisper-") as tmp:
        wav = Path(tmp) / "audio.wav"
        converted = subprocess.run(
            [ffmpeg, "-nostdin", "-y", "-i", str(path), "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", str(wav)],
            capture_output=True, text=True, timeout=90
        )
        if converted.returncode:
            raise RuntimeError("Could not convert uploaded audio to WAV: " + converted.stderr[-500:])
        language = (lang or "auto").split("-")[0].lower()
        if language in ("", "auto", "und"):
            language = "auto"
        result = subprocess.run(
            [str(binary), "-m", str(model), "-f", str(wav), "-l", language, "-nt"],
            capture_output=True, text=True, timeout=180
        )
        if result.returncode:
            raise RuntimeError("whisper.cpp failed: " + result.stderr[-500:])
        return result.stdout.strip()

def transcribe(path, lang="auto"):
    """Transcribe uploaded audio offline; supports Tamil and English via multilingual Base."""
    global _m
    result = _transcribe_cpp(path, lang)
    if result is not None:
        return result
    try:
        from faster_whisper import WhisperModel
        _m = _m or WhisperModel("base", compute_type="int8")
        language = (lang or "auto").split("-")[0].lower()
        segments, _ = _m.transcribe(path, language=None if language in ("", "auto", "und") else language)
        return " ".join(segment.text for segment in segments).strip()
    except ImportError:
        raise RuntimeError(
            "Whisper is not configured. Install whisper.cpp at ~/whisper.cpp "
            "with models/ggml-base.bin, or install faster-whisper in EZLA's environment."
        )
