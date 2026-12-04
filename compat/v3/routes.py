"""REST API for V3 features. Mounted under /api/v3 and protected by the same login + localhost guards."""
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from . import agents, skills, docs_index, connectors, doctor, presets, digest, hardware

router = APIRouter(prefix="/api/v3")


def _err(e, code=400):
    return JSONResponse({"error": str(e)[:300]}, status_code=code)


@router.get("/status")
def status():
    return {"hardware": hardware.detect_hardware(), "recommended_model": hardware.recommend_model(),
            "skills": len(skills.list_skills()), "agents": len(agents.AGENTS), "docs": docs_index.stats(), "connectors": connectors.status()}


@router.get("/doctor")
async def api_doctor(): return await doctor.run()


@router.get("/skills")
def api_skills(): return {"skills": [{k: v for k, v in s.items() if k != "instructions"} for s in skills.list_skills()]}


@router.post("/skills/install")
async def api_skill_install(r: Request):
    b = await r.json(); src = str(b.get("source", ""))
    try:
        s = await skills.install_url(src) if src.startswith("https://") else skills.install(src)
        return {"ok": True, "skill": s["name"]}
    except Exception as e: return _err(e)


@router.delete("/skills/{name}")
def api_skill_remove(name: str):
    try: skills.remove(name); return {"ok": True}
    except Exception as e: return _err(e)


@router.post("/skills/run")
async def api_skill_run(r: Request):
    b = await r.json()
    try: return {"answer": await skills.run(str(b.get("name", "")), str(b.get("task", ""))[:8000])}
    except Exception as e: return _err(e)


@router.get("/agents")
def api_agents(): return {"agents": agents.list_agents(), "schedules": agents.list_schedules()}


@router.post("/agents/run")
async def api_agent_run(r: Request):
    b = await r.json()
    try: return await agents.run_agent(str(b.get("agent", "")), str(b.get("task", "")))
    except Exception as e: return _err(e)


@router.get("/agents/runs")
def api_runs(): return {"runs": agents.recent_runs()}


@router.post("/agents/schedules")
async def api_schedule_add(r: Request):
    b = await r.json()
    try: return {"id": agents.add_schedule(str(b.get("agent", "")), str(b.get("task", "")), int(b.get("every_min", 1440)))}
    except Exception as e: return _err(e)


@router.delete("/agents/schedules/{i}")
def api_schedule_del(i: int): agents.remove_schedule(i); return {"ok": True}


@router.post("/docs/index")
async def api_docs_index(r: Request):
    b = await r.json()
    try: return docs_index.index_path(str(b.get("path", "")))
    except Exception as e: return _err(e)


@router.get("/docs/search")
def api_docs_search(q: str = "", k: int = 5): return {"results": docs_index.search(q, k)}


@router.get("/docs/stats")
def api_docs_stats(): return docs_index.stats()


@router.delete("/docs")
def api_docs_clear(): docs_index.clear(); return {"ok": True}


@router.post("/digest")
async def api_digest(r: Request):
    try: b = await r.json()
    except Exception: b = {}
    return await digest.build(b.get("topics"))


@router.get("/connectors")
def api_connectors(): return {"connectors": connectors.status()}


@router.post("/connectors/dropbox")
async def api_dropbox(r: Request):
    b = await r.json(); tok = str(b.get("token", "")).strip()
    if not tok: connectors.dropbox_disconnect(); return {"ok": True, "connected": False}
    connectors.dropbox_save(tok); return {"ok": True, "connected": True}


@router.get("/connectors/dropbox/files")
async def api_dropbox_files(path: str = ""):
    try: return {"files": await connectors.dropbox_list(path)}
    except Exception as e: return _err(e)


@router.post("/connectors/telegram")
async def api_telegram(r: Request):
    b = await r.json(); tok, chat = str(b.get("token", "")).strip(), b.get("chat_id")
    if not tok: connectors.telegram_disconnect(); return {"ok": True, "connected": False}
    try: connectors.telegram_save(tok, int(chat))
    except (TypeError, ValueError): return _err("chat_id must be the numeric Telegram chat id that may talk to EZLA.")
    return {"ok": True, "connected": True}


@router.get("/presets")
def api_presets(): return {"presets": presets.listing()}


@router.post("/presets/apply")
async def api_preset_apply(r: Request):
    b = await r.json()
    try: return presets.apply(str(b.get("name", "")))
    except Exception as e: return _err(e)
