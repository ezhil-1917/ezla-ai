"""Fail-closed, account-bound permission and one-time confirmation policy."""
from __future__ import annotations
import secrets, time, threading
from memory import database as db

COMMAND_ALLOWLIST = frozenset({
    "date", "uptime", "free", "df", "whoami", "uname", "lsblk",
    "pwd", "id", "hostname", "lscpu", "lsusb", "lspci"
})
SAFE_READ_ONLY = COMMAND_ALLOWLIST
_PENDING = {}
_LOCK = threading.Lock()
_CONFIRM_TTL = 90
_MAX_PENDING = 256

def _account() -> str:
    return str(db.current_user() or "").strip().casefold()

def allowed(action: str) -> bool:
    name = str(action or "").strip()
    if name not in COMMAND_ALLOWLIST or not _account():
        return False
    # Explicit revocation is effective; allowlisted commands remain enabled by default.
    return str(db.get_setting(f"perm:{name}", "1")) == "1"

def grant(action: str) -> bool:
    name = str(action or "").strip()
    if name not in COMMAND_ALLOWLIST or not _account():
        return False
    db.set_setting(f"perm:{name}", "1")
    return True

def revoke(action: str) -> None:
    name = str(action or "").strip()
    if name in COMMAND_ALLOWLIST and _account():
        db.set_setting(f"perm:{name}", "0")

def issue_confirmation(action: str, command: str) -> str:
    name = str(action or "").strip()
    account = _account()
    if not account or not allowed(name):
        raise PermissionError("This command is not permitted for the active account.")
    token = secrets.token_urlsafe(32)
    now = time.time()
    with _LOCK:
        for key in list(_PENDING):
            if _PENDING[key]["expires"] < now:
                _PENDING.pop(key, None)
        if len(_PENDING) >= _MAX_PENDING:
            oldest = min(_PENDING, key=lambda k: _PENDING[k]["created"])
            _PENDING.pop(oldest, None)
        _PENDING[token] = {"account": account, "action": name, "command": str(command),
                           "created": now, "expires": now + _CONFIRM_TTL}
    return token

def consume_confirmation(token: str, action: str, command: str) -> bool:
    account = _account()
    with _LOCK:
        item = _PENDING.pop(str(token or ""), None)
    if not item or not account or item["expires"] < time.time() or item["account"] != account:
        return False
    return (item["action"] == str(action) and
            secrets.compare_digest(item["command"], str(command)) and allowed(action))
