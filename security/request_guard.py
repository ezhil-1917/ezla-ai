"""Strict same-origin request validation for the localhost EZLA web UI."""
from __future__ import annotations
from urllib.parse import urlsplit


def is_same_origin(origin: str | None, host: str | None, scheme: str | None) -> bool:
    """Accept only an exact origin match; localhost on another port is NOT trusted."""
    if not origin or not host or not scheme:
        return False
    try:
        parsed = urlsplit(str(origin))
        if parsed.username is not None or parsed.password is not None:
            return False
        if parsed.path not in ("", "/") or parsed.query or parsed.fragment:
            return False
        return (
            parsed.scheme.casefold() == str(scheme).casefold()
            and parsed.netloc.casefold() == str(host).casefold()
            and parsed.scheme.casefold() in ("http", "https")
        )
    except Exception:
        return False
