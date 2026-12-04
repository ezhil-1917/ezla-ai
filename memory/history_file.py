"""Durable JSONL and Markdown conversation backups with idempotent restore."""
import json, os, time, threading
from pathlib import Path
from . import database as db

BASE_DIR = Path(os.environ.get("EZLA_MEMORY_DIR", str(Path.home() / "EZLA_Memory"))).expanduser()
# Legacy CLI/test paths remain available only when no authenticated tenant is bound.
DIR = BASE_DIR
DIR.mkdir(parents=True, exist_ok=True)
MD, JL = DIR / "chat_history.md", DIR / "chat_history.jsonl"
_lock = threading.RLock()

def _paths():
    user = db.current_user()
    if not user:
        return DIR, MD, JL
    import hashlib
    folder = BASE_DIR / "users" / hashlib.sha256(user.encode()).hexdigest()
    folder.mkdir(parents=True, exist_ok=True)
    try: folder.parent.chmod(0o700); folder.chmod(0o700)
    except OSError: pass
    return folder, folder / "chat_history.md", folder / "chat_history.jsonl"

def _read_rows():
    _, _, jl = _paths()
    if not jl.exists(): return []
    rows = []
    with jl.open(encoding="utf-8") as f:
        for no, line in enumerate(f, 1):
            if not line.strip(): continue
            try:
                row = json.loads(line)
                if isinstance(row, dict) and row.get("role") in ("user", "assistant") and "content" in row:
                    rows.append(row)
            except (json.JSONDecodeError, TypeError):
                # Ignore a truncated final line rather than failing the entire restore.
                continue
    return rows

def append(conv, user, assistant):
    folder, md, jl = _paths()
    title_row = db.q("SELECT title FROM conversations WHERE id=?", (conv,))
    title = title_row[0]["title"] if title_row else ""
    now = time.time()
    with _lock:
        with jl.open("a", encoding="utf-8") as f:
            for role, content in (("user", user), ("assistant", assistant)):
                f.write(json.dumps({"ts": now, "conv": int(conv), "title": title,
                                    "role": role, "content": str(content)}, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
        with md.open("a", encoding="utf-8") as f:
            f.write(f"\n## {time.strftime('%Y-%m-%d %H:%M', time.localtime(now))} · {title} (chat {conv})\n"
                    f"**You:** {user}\n\n**EZLA:** {assistant}\n")

def info():
    folder, md, jl = _paths()
    rows = _read_rows()
    return {"folder": str(folder), "messages": len(rows), "jsonl": str(jl), "markdown": str(md),
            "healthy": True, "backup_exists": jl.exists()}

def rebuild():
    folder, md, jl = _paths()
    with _lock:
        tmp = jl.with_suffix(".jsonl.tmp")
        with tmp.open("w", encoding="utf-8") as f:
            for c in db.q("SELECT * FROM conversations ORDER BY id"):
                for m in db.q("SELECT role,content,ts FROM messages WHERE conv=? ORDER BY id", (c["id"],)):
                    f.write(json.dumps({"ts":m["ts"],"conv":c["id"],"title":c["title"],
                                        "role":m["role"],"content":m["content"]}, ensure_ascii=False) + "\n")
        os.replace(tmp, jl)
        lines = ["# EZLA chat history\n"]
        for c in db.q("SELECT * FROM conversations ORDER BY id"):
            ms = db.q("SELECT role,content FROM messages WHERE conv=? ORDER BY id", (c["id"],))
            lines.append(f"\n## {c['title']} (chat {c['id']})\n")
            lines.extend(f"**{'You' if m['role']=='user' else 'EZLA'}:** {m['content']}\n\n" for m in ms)
        md.write_text("".join(lines), encoding="utf-8")
    return info()

def restore():
    """Restore missing messages into original conversation IDs where possible."""
    rows = _read_rows()
    restored = 0
    conv_map = {}
    with _lock:
        for r in rows:
            try:
                old_conv = int(r.get("conv") or 0)
                role = r["role"]
                content = str(r.get("content", ""))
                ts = float(r.get("ts") or time.time())
                title = str(r.get("title") or "Restored conversation")[:200]
            except (TypeError, ValueError, KeyError):
                continue
            if not content: continue
            key = (old_conv, title)
            if key in conv_map:
                conv = conv_map[key]
            else:
                existing = db.q("SELECT id,title FROM conversations WHERE id=?", (old_conv,)) if old_conv else []
                if existing and existing[0]["title"] == title:
                    conv = old_conv
                elif existing:
                    conv = db.run("INSERT INTO conversations(title,created) VALUES(?,?)", (title, ts))
                elif old_conv:
                    # Preserve original IDs on an empty/new database, avoiding repeated
                    # creation of one conversation per message in the same backup chat.
                    db.run("INSERT INTO conversations(id,title,created) VALUES(?,?,?)", (old_conv, title, ts))
                    conv = old_conv
                else:
                    conv = db.run("INSERT INTO conversations(title,created) VALUES(?,?)", (title, ts))
                conv_map[key] = conv
            exists = db.q("SELECT id FROM messages WHERE conv=? AND role=? AND content=? AND ABS(ts-?)<0.01 LIMIT 1",
                          (conv, role, content, ts))
            if exists: continue
            db.run("INSERT INTO messages(conv,role,content,ts) VALUES(?,?,?,?)", (conv, role, content, ts))
            restored += 1
    return restored
