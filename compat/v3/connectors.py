"""Optional connectors: Dropbox and Telegram."""
import json
import httpx
from integrations import private_store

def _private_file(name):
    return private_store.account_data() / name

def dropbox_save(token):
    path = _private_file("dropbox.enc")
    path.write_bytes(private_store.fernet().encrypt(token.strip().encode())); path.chmod(0o600)


def dropbox_token():
    try: return private_store.fernet().decrypt(_private_file("dropbox.enc").read_bytes()).decode()
    except Exception: return None


def dropbox_disconnect():
    try: _private_file("dropbox.enc").unlink()
    except FileNotFoundError: pass


async def dropbox_list(path=""):
    tok = dropbox_token()
    if not tok: raise ValueError("Dropbox is not connected. Use /connectors dropbox <access token>.")
    async with httpx.AsyncClient(timeout=25) as c:
        r = await c.post("https://api.dropboxapi.com/2/files/list_folder", headers={"Authorization": "Bearer " + tok}, json={"path": "" if path in ("", "/") else path, "limit": 25})
    if r.is_error: raise ValueError("Dropbox rejected the request. Check the access token.")
    return [{"name": e["name"], "type": e[".tag"]} for e in r.json().get("entries", [])]


# ---- Telegram channel: talk to EZLA from your phone ----
# Commands that can change the machine or send things are never accepted from a chat channel.
CHANNEL_SAFE = {"help", "search", "calc", "remind", "tasks", "events", "event", "brief", "notes", "note", "docs", "skills",
                "skill", "agents", "agent", "research", "digest", "forget", "stats", "doctor"}


def telegram_save(token, chat_id):
    path = _private_file("telegram.enc")
    path.write_bytes(private_store.fernet().encrypt(json.dumps({"token": token.strip(), "chat_id": int(chat_id)}).encode())); path.chmod(0o600)


def telegram_cfg():
    try: return json.loads(private_store.fernet().decrypt(_private_file("telegram.enc").read_bytes()))
    except Exception: return None


def telegram_disconnect():
    try: _private_file("telegram.enc").unlink()
    except FileNotFoundError: pass


def channel_allowed(text):
    """True if a chat-channel message may be handled (plain chat or a safe slash command)."""
    t = (text or "").strip()
    if not t.startswith("/"): return True
    return t[1:].split(" ", 1)[0].lower() in CHANNEL_SAFE


async def telegram_loop():
    """Poll each tenant's private Telegram bot configuration independently."""
    import asyncio
    from core import orchestrator
    offsets = {}
    while True:
        active = False
        for email in db.list_users():
            db.set_user(email)
            try:
                cfg = telegram_cfg()
                if not cfg: continue
                active = True
                offset = offsets.get(email, 0)
                async with httpx.AsyncClient(timeout=12) as c:
                    r = await c.get(
                        f"https://api.telegram.org/bot{cfg['token']}/getUpdates",
                        params={"timeout": 5, "offset": offset},
                    )
                    for u in r.json().get("result", []):
                        offsets[email] = u["update_id"] + 1
                        m = u.get("message") or {}
                        if (m.get("chat") or {}).get("id") != cfg["chat_id"] or not m.get("text"):
                            continue
                        if not channel_allowed(m["text"]):
                            reply = "That command is not available over chat for safety."
                        else:
                            _, gen = orchestrator.handle(None, m["text"][:4000])
                            reply = "".join([x async for x in gen]) or "(no reply)"
                        await c.post(
                            f"https://api.telegram.org/bot{cfg['token']}/sendMessage",
                            json={"chat_id": cfg["chat_id"], "text": reply[:4000]},
                        )
            except Exception:
                await asyncio.sleep(2)
            finally:
                db.clear_user()
        if not active:
            await asyncio.sleep(20)


def status():
    return [
        {"id": "dropbox", "name": "Dropbox", "connected": dropbox_token() is not None},
        {"id": "telegram", "name": "Telegram", "connected": telegram_cfg() is not None},
    ]
