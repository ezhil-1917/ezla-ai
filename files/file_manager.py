"""Per-email-account private EZLA file workspace."""
from pathlib import Path
import hashlib
from memory import database as db

BASE = Path.home() / "EZLA_Files"

def user_root():
    email = db.current_user()
    if not email:
        raise PermissionError("Sign in with a verified email to access your private EZLA files.")
    digest = hashlib.sha256(email.casefold().encode("utf-8")).hexdigest()
    root = BASE / "users" / digest
    root.mkdir(parents=True, exist_ok=True)
    try:
        BASE.chmod(0o700); (BASE / "users").chmod(0o700); root.chmod(0o700)
    except OSError:
        pass
    return root.resolve()

def _p(name):
    root = user_root()
    path = (root / name).resolve()
    if root not in path.parents and path != root:
        raise PermissionError("Outside your private EZLA_Files workspace")
    return path

def list_files():
    return [f.name for f in user_root().iterdir()]

def read(name):
    return _p(name).read_text(errors="ignore")[:20000]

def write(name, text):
    path = _p(name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    try: path.chmod(0o600)
    except OSError: pass
