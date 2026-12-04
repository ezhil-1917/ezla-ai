"""`doctor`: one-screen health check of the V3 stack (read-only)."""
import shutil
from memory import database as db
from . import hardware, skills, docs_index, connectors, store


async def run():
    checks = []
    add = lambda n, ok, d: checks.append({"name": n, "status": "ok" if ok is True else "warning" if ok is False else "info", "detail": str(d)[:240]})
    hw = hardware.detect_hardware()
    add("Hardware", None, f"{hw['cpus']} CPU · {hw['ram_gb']} GB RAM" + (f" · {hw['gpu']} {hw['vram_gb']} GB" if hw["gpu"] else " · no NVIDIA GPU"))
    installed = []
    try:
        from ai_engine import ollama_client as ol
        installed = await ol.models(); add("Ollama", True, f"running, {len(installed)} model(s)")
    except Exception:
        add("Ollama", False, "not reachable — start it with: ollama serve")
    rec, cur = hardware.recommend_model(hw), db.get_setting("model", "qwen3.5:4b")
    add("Chat model", cur in installed if installed else False, f"{cur} {'installed' if cur in installed else 'not installed (ollama pull ' + cur + ')'} · recommended for this PC: {rec}")
    add("Document search", store.FTS, "SQLite FTS5 available" if store.FTS else "FTS5 missing — using slower LIKE search")
    ds = docs_index.stats(); add("Indexed documents", None, f"{ds['files']} files, {ds['chunks']} passages")
    add("Skills", None, f"{len(skills.list_skills())} available")
    for c in connectors.status(): add("Connector: " + c["name"], None, "connected" if c["connected"] else "not connected")
    add("pdftotext (PDF indexing)", bool(shutil.which("pdftotext")), "found" if shutil.which("pdftotext") else "install poppler-utils to index PDFs")
    try:
        from system import alarm as A
        c = A.capabilities()
        add("Desktop alarms", c["notify"] and c["sound"], f"pop-ups: {'yes' if c['notify'] else 'no (apt install libnotify-bin)'} · sound: {c['player'] or 'no player (apt install pulseaudio-utils)'}")
    except Exception as e: add("Desktop alarms", False, e)
    return {"checks": checks, "ok": all(c["status"] != "warning" for c in checks)}


def render(result):
    icon = {"ok": "✅", "warning": "⚠️", "info": "•"}
    return "\n".join(f"{icon[c['status']]} {c['name']}: {c['detail']}" for c in result["checks"])
