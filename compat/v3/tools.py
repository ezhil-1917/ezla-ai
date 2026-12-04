"""Read-only tool registry for agents. Agents can look things up; they cannot send, delete or run commands."""
import datetime as dt, json
from memory import database as db, long_term
from . import docs_index, skills


class Tool:
    def __init__(self, name, desc, fn, gate=None):
        self.name, self.desc, self.fn, self.gate = name, desc, fn, gate


async def _web(arg):
    from research import web_search
    res = await web_search.search(arg, 5)
    return "\n".join(f"- {t} ({u}): {s}" for t, u, s in res) or "No web results."


async def _calc(arg):
    from science import physics
    return str(physics.calc(arg))


async def _memory(arg):
    return "\n".join("- " + m for m in long_term.relevant(arg, 6)) or "No matching memories."


async def _docs(arg):
    hits = docs_index.search(arg, 4)
    return "\n\n".join(f"[{h['path']}]\n{h['text'][:600]}" for h in hits) or "No matching documents. Index a folder first (/index <folder>)."


async def _read_file(arg):
    from files import file_manager as fm
    return fm.read(arg.strip())[:3000]


async def _events(arg):
    today = dt.datetime.now().replace(hour=0, minute=0, second=0).isoformat()
    rows = db.q("SELECT title,start FROM calendar_events WHERE start >= ? ORDER BY start LIMIT 10", (today,))
    return "\n".join(f"- {r['start']} {r['title']}" for r in rows) or "No upcoming events."


async def _tasks(arg):
    rows = db.q("SELECT id,name,due FROM tasks WHERE status='scheduled' ORDER BY due LIMIT 10")
    return "\n".join(f"- #{r['id']} {r['name']}" for r in rows) or "No scheduled reminders."


async def _skill(arg):
    s = skills.get(arg.strip())
    return s["instructions"] if s else "Unknown skill. Available: " + ", ".join(x["name"] for x in skills.list_skills())


async def _inbox(arg):
    from integrations import mailbox
    msgs = mailbox.list_messages(8)
    return "\n".join(f"- {m['from']}: {m['subject']}" for m in msgs) or "Inbox is empty."


TOOLS = {t.name: t for t in [
    Tool("web_search", "search the web; arg = query", _web, "web"),
    Tool("calculator", "math/physics; arg = expression", _calc),
    Tool("memory_search", "search saved personal memories; arg = query", _memory, "memory"),
    Tool("docs_search", "search the user's indexed documents; arg = query", _docs, "files"),
    Tool("read_file", "read a file in EZLA_Files; arg = file name", _read_file, "files"),
    Tool("calendar", "list upcoming calendar events; arg = ignored", _events),
    Tool("reminders", "list scheduled reminders; arg = ignored", _tasks),
    Tool("use_skill", "load a skill's instructions; arg = skill name", _skill),
    Tool("gmail_inbox", "list recent inbox messages (needs SMTP/IMAP configured); arg = ignored", _inbox),
]}


def describe(names=None):
    return "\n".join(f"- {t.name}: {t.desc}" for t in TOOLS.values() if not names or t.name in names)


async def call(name, arg):
    t = TOOLS.get(name)
    if not t: return f"Unknown tool '{name}'."
    if t.gate and db.get_setting("cap_" + t.gate, "1") != "1":
        return f"Tool '{name}' is turned off in Settings > Capabilities."
    try:
        return (await t.fn(str(arg or "")))[:4000]
    except Exception as e:
        return f"Tool error: {e.__class__.__name__}: {str(e)[:200]}"
