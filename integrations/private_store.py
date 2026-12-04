"""Per-user encrypted storage helpers for optional connector credentials."""
import hashlib, os
from pathlib import Path
from cryptography.fernet import Fernet
from memory import database as db

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

def account_data(email=None):
    identity = (email or db.current_user() or "").strip().casefold()
    if not identity or "@" not in identity:
        raise RuntimeError("Verified EZLA account context is missing.")
    folder = DATA / "users" / hashlib.sha256(identity.encode()).hexdigest()
    folder.mkdir(parents=True, exist_ok=True)
    try:
        DATA.chmod(0o700); folder.parent.chmod(0o700); folder.chmod(0o700)
    except OSError: pass
    return folder

def fernet():
    folder = account_data()
    identity = (db.current_user() or "").strip().casefold()
    service_user = hashlib.sha256(identity.encode()).hexdigest()
    key = folder / "connector.key"
    # Use Linux Secret Service only when the active backend is actually SecretService.
    try:
        import keyring
        from keyring.backends.SecretService import Keyring as SecretServiceKeyring
        backend = keyring.get_keyring()
        if not isinstance(backend, SecretServiceKeyring):
            raise RuntimeError("No secure Linux Secret Service backend is active.")
        stored = keyring.get_password("EZLA", service_user)
        if stored:
            key_bytes = stored.encode("ascii")
        elif key.exists():
            key_bytes = key.read_bytes()
            keyring.set_password("EZLA", service_user, key_bytes.decode("ascii"))
            # Retain the restricted file as a recovery fallback if the desktop keyring is locked.
        else:
            key_bytes = Fernet.generate_key()
            keyring.set_password("EZLA", service_user, key_bytes.decode("ascii"))
        return Fernet(key_bytes)
    except ImportError:
        pass
    except RuntimeError as exc:
        if "No secure Linux Secret Service" not in str(exc):
            # Do not silently replace a key if the keyring exists but is locked/unavailable.
            raise
    except Exception:
        # A Secret Service backend that exists but cannot unlock must fail closed.
        try:
            import keyring
            from keyring.backends.SecretService import Keyring as SecretServiceKeyring
            if isinstance(keyring.get_keyring(), SecretServiceKeyring) and not key.exists():
                raise RuntimeError("Linux Secret Service is unavailable; unlock the desktop keyring and retry.")
        except ImportError:
            pass
        except RuntimeError:
            raise
        except Exception:
            pass
    # Fallback: same-account private key file, restrictive permissions.
    legacy = folder / "oauth.key"
    if not key.exists() and legacy.exists():
        key.write_bytes(legacy.read_bytes()); key.chmod(0o600)
    if not key.exists():
        fd = os.open(str(key), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as handle:
            handle.write(Fernet.generate_key())
            handle.flush(); os.fsync(handle.fileno())
    else:
        try: key.chmod(0o600)
        except OSError: pass
    return Fernet(key.read_bytes())

def encrypt_secret(value: str) -> str:
    """Encrypt a per-account secret before it is persisted in SQLite."""
    if value is None or value == "":
        return ""
    return "enc:v1:" + fernet().encrypt(str(value).encode("utf-8")).decode("ascii")

def decrypt_secret(value: str) -> str:
    """Read encrypted values and transparently migrate legacy plaintext values."""
    if not value:
        return ""
    value = str(value)
    if not value.startswith("enc:v1:"):
        # One-way migration of legacy plaintext mailbox credentials.
        encrypted = encrypt_secret(value)
        db.set_setting("mail_pw", encrypted)
        return value
    try:
        return fernet().decrypt(value[7:].encode("ascii")).decode("utf-8")
    except Exception as exc:
        raise RuntimeError("Stored mailbox credential cannot be decrypted. Restore the account connector key from backup.") from exc
