"""Centralized, fail-closed account capability checks for EZLA."""
from __future__ import annotations
import os

def current_email() -> str:
    try:
        from memory import database as db
        return str(db.current_user() or "").strip().casefold()
    except Exception:
        return ""

def is_owner() -> bool:
    try:
        from security import rbac
        return rbac.is_owner(current_email())
    except Exception:
        return False

def require_owner() -> None:
    if not is_owner():
        raise PermissionError("This capability is restricted to the active EZLA Owner account.")
