"""Read-only self-awareness and diagnostics for EZLA. Never modifies the installation."""
from pathlib import Path
import importlib.util, platform, shutil, subprocess, sys
ROOT = Path(__file__).resolve().parent.parent
try: VERSION = (ROOT / "VERSION").read_text().strip() or "3.2.0"
except OSError: VERSION = "3.2.0"
def identity():
    return {"name":"EZLA","creator":"Ezhil Nilavan","creator_short":"Ezhil",
            "purpose":"Personal AI assistant and companion","platform":platform.platform(),
            "version":VERSION,"root":str(ROOT),"model_runtime":"Ollama",
            "identity_note":"EZLA was created by Ezhil Nilavan. BOSS Linux is its operating environment, not its creator."}
def _ollama():
    try:
        import urllib.request
        from ai_engine.ollama_client import URL
        with urllib.request.urlopen(URL + "/api/tags", timeout=2) as r: return r.status == 200
    except Exception: return False
def diagnostics():
    checks=[]
    def add(name,status,detail): checks.append({"name":name,"status":status,"detail":str(detail)[:240]})
    add("Python runtime","ok",sys.version.split()[0])
    add("Ollama executable","ok" if shutil.which("ollama") else "warning",shutil.which("ollama") or "Not found")
    up=_ollama()
    add("Ollama service","ok" if up else "warning","Local API reachable" if up else "Cannot reach local Ollama API")
    for module in ("fastapi","uvicorn","httpx","edge_tts","faster_whisper","sympy"):
        found=importlib.util.find_spec(module) is not None
        add("Python package: "+module,"ok" if found else "warning","Installed" if found else "Not installed")
    for rel in ("frontend/index.html","core/orchestrator.py","companion_window.py","memory/database.py","voice/text_to_speech.py","ai_engine/ollama_client.py"):
        f=ROOT/rel
        add("Project file: "+rel,"ok" if f.is_file() else "error",f"{f.stat().st_size} bytes" if f.is_file() else "Missing")
    return {"identity":identity(),"checks":checks,"summary":{"ok":sum(x["status"]=="ok" for x in checks),
            "warnings":sum(x["status"]=="warning" for x in checks),"errors":sum(x["status"]=="error" for x in checks)},
            "update_policy":"Read-only diagnostics. No self-update occurs without explicit approval and a verified backup."}
