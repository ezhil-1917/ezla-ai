"""Slash commands added in V3. Returns (text, use_llm) or None when the command is not ours."""
from memory import database as db
from . import agents, skills, docs_index, connectors, doctor, presets, digest, hardware

HELP_V3 = ("\n/skills  /skill <name> | <task>  /skill-install <folder or GitHub SKILL.md URL>"
           "\n/agents  /agent <name> | <task>  /research <topic>  /monitor <topic>  /digest"
           "\n/index <folder in your home>  /docs <question>  /schedule <agent> every <minutes> | <task>  /unschedule <id>"
           "\n/connectors  /doctor  /preset <name>")
OURS = {"skills", "skill", "skill-install", "agents", "agent", "research", "monitor", "digest", "index", "docs", "schedule",
        "unschedule", "connectors", "doctor", "preset", "presets"}
GATE = {"research": "web", "monitor": "web", "index": "files", "docs": "files"}


async def run(cmd, arg):
    if cmd not in OURS: return None
    g = GATE.get(cmd)
    if g and db.get_setting("cap_" + g, "1") != "1": return "That capability is turned off in Settings > Capabilities.", False
    try:
        if cmd == "skills":
            return "\n".join(f"- **{s['name']}** ({s['source']}): {s['description']}" for s in skills.list_skills()) or "No skills.", False
        if cmd == "skill":
            name, sep, task = arg.partition("|")
            if not (sep and name.strip() and task.strip()): return "Use: /skill <name> | <your text>. See /skills.", False
            return await skills.run(name.strip(), task.strip()), False
        if cmd == "skill-install":
            s = await skills.install_url(arg.strip()) if arg.strip().startswith("https://") else skills.install(arg)
            return f"Installed skill '{s['name']}'. Skills are plain instructions and cannot run code.", False
        if cmd == "agents":
            return "\n".join(f"- **{a['name']}** [{a['mode']}] {a['description']}" for a in agents.list_agents()), False
        if cmd == "agent":
            name, sep, task = arg.partition("|")
            if not name.strip(): return "Use: /agent <name> | <task>. See /agents.", False
            return (await agents.run_agent(name.strip(), task))["answer"], False
        if cmd == "research":
            if not arg.strip(): return "Use: /research <topic>", False
            return (await agents.run_agent("deep_research", arg))["answer"], False
        if cmd == "monitor":
            if not arg.strip(): return "Use: /monitor <topic>", False
            return (await agents.run_agent("monitor_operative", arg))["answer"], False
        if cmd == "digest": return (await digest.build())["text"], False
        if cmd == "index":
            if not arg.strip(): return "Use: /index <folder inside your home directory>", False
            r = docs_index.index_path(arg.strip())
            return f"Indexed {r['indexed_files']} files ({r['chunks']} passages); skipped {r['skipped']}. Ask with /docs <question>.", False
        if cmd == "docs":
            if not arg.strip(): return "Use: /docs <question>", False
            return (await agents.run_agent("doc_qa", arg))["answer"], False
        if cmd == "schedule":
            head, _, task = arg.partition("|")
            parts = head.split()
            if len(parts) != 3 or parts[1].lower() != "every" or not parts[2].isdigit():
                return "Use: /schedule <agent> every <minutes> | <task>   e.g. /schedule morning_digest every 1440", False
            sid = agents.add_schedule(parts[0], task.strip(), int(parts[2]))
            return f"Scheduled #{sid}: {parts[0]} every {max(5, int(parts[2]))} min. Remove with /unschedule {sid}.", False
        if cmd == "unschedule":
            if not arg.strip().isdigit(): return "Use: /unschedule <id>", False
            agents.remove_schedule(arg.strip()); return "Schedule removed.", False
        if cmd == "connectors":
            parts = arg.split(None, 1)
            if parts and parts[0] == "dropbox" and len(parts) > 1:
                connectors.dropbox_save(parts[1]); return "Dropbox token saved (encrypted).", False
            return "\n".join(f"{'✅' if c['connected'] else '⚪'} {c['name']}" for c in connectors.status()) + "\n\nSet up: /connectors dropbox <token>", False
        if cmd == "doctor": return doctor.render(await doctor.run()), False
        if cmd == "presets": return "\n".join(f"- **{p['name']}**: {p['description']}" for p in presets.listing()), False
        if cmd == "preset":
            r = presets.apply(arg.strip()); return f"Preset '{r['preset']}' applied. Recommended model for this PC: {r['recommended_model']}.", False
    except Exception as e:
        return f"Error: {e}", False
    return None
