"""Tenant-scoped profile helpers. Email local-part is only a first-login fallback."""
import re
from memory import database as db

def fallback_name(email: str) -> str:
    local = (email or '').split('@', 1)[0]
    # Strip common numeric suffixes and separators, then title-case readable tokens.
    local = re.sub(r'\d+$', '', local)
    words = [x for x in re.split(r'[._+\-]+', local) if x]
    if not words:
        words = [(email or 'User').split('@', 1)[0]]
    return ' '.join(w[:1].upper() + w[1:] for w in words)[:48] or 'User'

def get_profile(email: str):
    name = db.get_setting('display_name', '')
    if not name:
        name = fallback_name(email)
        db.set_setting('display_name', name)
    return {'email': email, 'display_name': name}

def update_display_name(name: str):
    name = ' '.join(str(name or '').split())
    if not name or len(name) > 48 or any(ord(c) < 32 for c in name):
        raise ValueError('Display name must be 1–48 readable characters.')
    db.set_setting('display_name', name)
    return name
