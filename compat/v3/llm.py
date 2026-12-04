"""Thin wrapper so every V3 feature talks to the same local Ollama model EZLA already uses."""
from memory import database as db
from ai_engine import ollama_client as ol


def default_model():
    return db.get_setting("model", "qwen3.5:4b")


def is_error(text):
    """ollama_client reports problems as '[Ollama ...]' / '[Cannot reach Ollama ...]' strings."""
    t = (text or "").strip()
    return t.startswith("[") and ("Ollama" in t[:40])


async def complete(messages, model=None, low=None):
    if low is None:
        low = db.get_setting("low_memory", "1") == "1"
    out = []
    async for chunk in ol.chat_stream(model or default_model(), messages, low):
        out.append(chunk)
    return "".join(out).strip()


async def ask(system, user, model=None):
    return await complete([{"role": "system", "content": system}, {"role": "user", "content": user}], model)
