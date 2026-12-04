"""One-command starter configurations (like `jarvis init --preset`)."""
from memory import database as db
from . import hardware

PRESETS = {
    "chat-simple": {"desc": "Lightweight local chat, no web or file tools", "settings": {"cap_web": "0", "cap_files": "0", "low_memory": "1", "personality": "Concise"}},
    "companion": {"desc": "Friendly companion with memory (default feel)", "settings": {"cap_web": "1", "cap_memory": "1", "personality": "Companion"}},
    "deep-research": {"desc": "Web + documents on, bigger context", "settings": {"cap_web": "1", "cap_files": "1", "low_memory": "0", "personality": "Scientist"}},
    "morning-digest": {"desc": "Daily briefing at ~every 24h", "settings": {"cap_web": "1", "digest_topics": "technology news,science news"}, "schedule": ("morning_digest", "", 1440)},
    "code-assistant": {"desc": "Coding-focused replies", "settings": {"cap_code": "1", "personality": "Concise", "low_memory": "0"}},
    "low-ram": {"desc": "For 4-8 GB RAM laptops", "settings": {"low_memory": "1"}},
}


def apply(name, set_model=True):
    p = PRESETS.get(name)
    if not p: raise KeyError("Unknown preset. Available: " + ", ".join(PRESETS))
    for k, v in p["settings"].items(): db.set_setting(k, v)
    rec = None
    if set_model:
        rec = hardware.recommend_model(); db.set_setting("recommended_model", rec)  # recommendation only; you choose what to pull
    if p.get("schedule"):
        from . import agents
        if not any(s["agent"] == p["schedule"][0] for s in agents.list_schedules()):
            agents.add_schedule(*p["schedule"])
    return {"preset": name, "applied": p["settings"], "recommended_model": rec}


def listing():
    return [{"name": k, "description": v["desc"]} for k, v in PRESETS.items()]
