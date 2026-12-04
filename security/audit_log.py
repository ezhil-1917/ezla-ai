"""Privacy-conscious per-account security audit log."""
from __future__ import annotations
import json, os, time, hashlib
from pathlib import Path

def record(event: str, outcome: str = "ok", details: dict | None = None) -> None:
    try:
        from memory import database as db
        email = str(db.current_user() or "").strip().casefold()
        if not email:
            return
        root = Path(__file__).resolve().parent.parent / "data" / "users" / hashlib.sha256(email.encode()).hexdigest()
        root.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            root.chmod(0o700)
        except OSError:
            pass
        path = root / "security_audit.jsonl"
        item = {"ts": int(time.time()), "event": str(event)[:80], "outcome": str(outcome)[:32],
                "details": {str(k)[:40]: str(v)[:160] for k, v in (details or {}).items()}}
        if path.exists() and path.stat().st_size > 5 * 1024 * 1024:
            rotated = root / "security_audit.jsonl.1"
            try: rotated.unlink(missing_ok=True)
            except OSError: pass
            os.replace(path, rotated)
        fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as f:
            f.write(json.dumps(item, ensure_ascii=True) + "\\n")
    except Exception:
        # Audit failure must not leak request data or crash unrelated app features.
        return
