"""EZLA role-based access control and global account registry.

Roles: Owner, Admin, User, Guest. This module stores only account metadata globally;
personal data remains in the existing per-account tenant databases.
"""
from __future__ import annotations
import os, time, hashlib, sqlite3, shutil
from pathlib import Path
from memory import database as db

ROLES = ("Owner", "Admin", "User", "Guest")
ACTIVE = "active"
SUSPENDED = "suspended"

def _owner_email() -> str:
    configured = db.get_global_setting("rbac_owner_email", "")
    return str(configured or os.getenv("EZLA_OWNER_EMAIL", "")).strip().casefold()

def _init() -> None:
    db.global_run("""CREATE TABLE IF NOT EXISTS ezla_accounts (
        email TEXT PRIMARY KEY,
        role TEXT NOT NULL DEFAULT 'User' CHECK(role IN ('Owner','Admin','User','Guest')),
        status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','suspended')),
        created REAL NOT NULL,
        updated REAL NOT NULL,
        last_seen REAL NOT NULL,
        created_by TEXT NOT NULL DEFAULT '',
        updated_by TEXT NOT NULL DEFAULT ''
    )""")
    db.global_run("""CREATE TABLE IF NOT EXISTS ezla_role_audit (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        actor TEXT NOT NULL,
        target TEXT NOT NULL,
        action TEXT NOT NULL,
        old_value TEXT NOT NULL DEFAULT '',
        new_value TEXT NOT NULL DEFAULT '',
        created REAL NOT NULL
    )""")
    db.global_run("""CREATE TABLE IF NOT EXISTS ezla_support_tickets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT NOT NULL,
        subject TEXT NOT NULL,
        message TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','in_progress','resolved')),
        created REAL NOT NULL,
        updated REAL NOT NULL,
        assigned_to TEXT NOT NULL DEFAULT ''
    )""")
    db.global_run("""CREATE TABLE IF NOT EXISTS ezla_admin_settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL,
        updated REAL NOT NULL,
        updated_by TEXT NOT NULL
    )""")

def _global_tx(callback):
    """Run an account-registry mutation under a process- and SQLite-level write lock."""
    token = db._current_user.set(None)
    try:
        with db._l:
            conn = db._connection()
            conn.execute("BEGIN IMMEDIATE")
            try:
                result = callback(conn)
                conn.commit()
                return result
            except Exception:
                conn.rollback()
                raise
    finally:
        db._current_user.reset(token)


def _owner_from_conn(conn) -> str:
    row = conn.execute("SELECT v FROM settings WHERE k='rbac_owner_email'").fetchone()
    return str((row["v"] if row else "") or os.getenv("EZLA_OWNER_EMAIL", "")).strip().casefold()


def _global_setting(key: str, value: str) -> None:
    db.global_run("INSERT INTO settings(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v",
                  (key, value))

def ensure_account(email: str, actor: str = "system") -> dict:
    clean = str(email or "").strip().casefold()
    if not clean or "@" not in clean:
        raise ValueError("A verified email account is required.")
    _init()
    now = time.time()
    audit = []
    def mutate(conn):
        owner = _owner_from_conn(conn)
        row = conn.execute("SELECT * FROM ezla_accounts WHERE email=?", (clean,)).fetchone()
        if not row:
            # Every new registration defaults to User. Only the explicitly
            # configured owner identity is promoted to Owner at sign-in.
            role = "Owner" if owner and clean == owner else "User"
            conn.execute("""INSERT INTO ezla_accounts(email,role,status,created,updated,last_seen,created_by,updated_by)
                            VALUES(?,?,'active',?,?,?,?,?)""",
                         (clean, role, now, now, now, actor, actor))
            if role == "Owner":
                audit.append(("bootstrap_owner", "", "Owner"))
        else:
            old_role = row["role"]
            if owner and clean == owner and old_role != "Owner":
                conn.execute("UPDATE ezla_accounts SET role='Owner',status='active',updated=?,updated_by='system' WHERE email=?",
                             (now, clean))
                audit.append(("restore_configured_owner", old_role, "Owner"))
            elif now - float(row["last_seen"] or 0) > 60:
                conn.execute("UPDATE ezla_accounts SET last_seen=? WHERE email=?", (now, clean))
        return True
    _global_tx(mutate)
    for action, old, new in audit:
        _audit("system", clean, action, old, new)
    return get_account(clean)


def _audit(actor: str, target: str, action: str, old: str = "", new: str = "") -> None:
    _init()
    db.global_run("INSERT INTO ezla_role_audit(actor,target,action,old_value,new_value,created) VALUES(?,?,?,?,?,?)",
                  (str(actor or "system")[:254], str(target or "")[:254], str(action)[:60],
                   str(old)[:100], str(new)[:100], time.time()))

def get_account(email: str) -> dict:
    _init()
    rows = db.global_q("SELECT email,role,status,created,updated,last_seen,created_by,updated_by FROM ezla_accounts WHERE email=?",
                       (str(email or "").strip().casefold(),))
    return rows[0] if rows else {}

def current_email() -> str:
    return str(db.current_user() or "").strip().casefold()

def current_role() -> str:
    email = current_email()
    if not email:
        return ""
    account = get_account(email)
    return account.get("role", "User")

def current_status() -> str:
    account = get_account(current_email())
    return account.get("status", "suspended")

def is_owner(email: str | None = None) -> bool:
    who = str(email if email is not None else current_email()).strip().casefold()
    return bool(who and _owner_email() and who == _owner_email())

def permissions(role: str) -> list[str]:
    table = {
        "Owner": ["all_workspace", "manage_accounts", "assign_roles", "transfer_ownership",
                  "owner_security", "desktop_control", "sandboxed_code", "manage_services",
                  "support_management", "persistent_memory", "private_files", "mail", "projects"],
        "Admin": ["personal_workspace", "manage_users", "manage_services", "support_management",
                  "persistent_memory", "private_files", "mail", "projects"],
        "User": ["personal_workspace", "persistent_memory", "private_files", "mail", "projects"],
        "Guest": ["temporary_chat", "calculator", "public_knowledge"]
    }
    return list(table.get(role, []))

def me(email: str) -> dict:
    account = ensure_account(email)
    role = account["role"]
    admin_settings = get_admin_settings()
    return {"email": account["email"], "role": role, "status": account["status"],
            "permissions": permissions(role), "owner_email": _owner_email() if role == "Owner" else None,
            "maintenance_notice": admin_settings.get("maintenance_notice", ""),
            "support_enabled": admin_settings.get("support_enabled", "1") == "1",
            "guest_search_enabled": admin_settings.get("guest_search_enabled", "1") == "1",
            "registered_at": account["created"]}

def list_accounts() -> list[dict]:
    _init()
    return db.global_q("""SELECT email,role,status,created,updated,last_seen,created_by,updated_by
                          FROM ezla_accounts ORDER BY
                          CASE role WHEN 'Owner' THEN 0 WHEN 'Admin' THEN 1 WHEN 'User' THEN 2 ELSE 3 END,
                          created ASC""")

def change_role(actor: str, target: str, role: str) -> dict:
    actor = str(actor or "").casefold(); target = str(target or "").casefold()
    role = str(role or "")
    if role not in ("Admin", "User", "Guest"):
        raise ValueError("Role must be Admin, User or Guest. Ownership is transferred separately.")
    if not target:
        raise ValueError("Choose a registered account.")
    now = time.time()
    old_holder = {}
    def mutate(conn):
        if _owner_from_conn(conn) != actor:
            raise PermissionError("Only the Owner can assign roles.")
        row = conn.execute("SELECT email,role,status FROM ezla_accounts WHERE email=?", (target,)).fetchone()
        if not row:
            raise LookupError("Account not found. The person must sign in once before a role can be assigned.")
        if row["email"] == _owner_from_conn(conn):
            raise PermissionError("The active Owner role cannot be changed here.")
        old_holder["role"] = row["role"]
        conn.execute("UPDATE ezla_accounts SET role=?,updated=?,updated_by=? WHERE email=?",
                     (role, now, actor, target))
    _global_tx(mutate)
    _audit(actor, target, "role_change", old_holder["role"], role)
    return get_account(target)


def change_status(actor: str, actor_role: str, target: str, status: str) -> dict:
    actor = str(actor or "").casefold(); target = str(target or "").casefold()
    status = str(status or "").lower()
    if status not in (ACTIVE, SUSPENDED):
        raise ValueError("Status must be active or suspended.")
    now = time.time()
    old_holder = {}
    def mutate(conn):
        actor_row = conn.execute("SELECT role,status FROM ezla_accounts WHERE email=?", (actor,)).fetchone()
        row = conn.execute("SELECT email,role,status FROM ezla_accounts WHERE email=?", (target,)).fetchone()
        if not row:
            raise LookupError("Account not found.")
        owner = _owner_from_conn(conn)
        actual_role = actor_row["role"] if actor_row else ""
        if actual_role != "Owner" and actual_role != "Admin":
            raise PermissionError("Account management permission required.")
        if actual_role == "Admin" and row["role"] not in ("User", "Guest"):
            raise PermissionError("Admins may only manage User and Guest accounts.")
        if target == owner:
            raise PermissionError("The active Owner account cannot be suspended.")
        old_holder["status"] = row["status"]
        conn.execute("UPDATE ezla_accounts SET status=?,updated=?,updated_by=? WHERE email=?",
                     (status, now, actor, target))
        if status == SUSPENDED:
            conn.execute("DELETE FROM email_auth_sessions WHERE email=?", (target,))
    _global_tx(mutate)
    _audit(actor, target, "status_change", old_holder["status"], status)
    return get_account(target)


def transfer_ownership(actor: str, target: str) -> dict:
    actor = str(actor or "").casefold(); target = str(target or "").casefold()
    if not target or target == actor:
        raise ValueError("Choose a different account for ownership transfer.")
    now = time.time()
    def mutate(conn):
        owner = _owner_from_conn(conn)
        if not owner or owner != actor:
            raise PermissionError("Only the current Owner can transfer ownership.")
        row = conn.execute("SELECT email,role,status FROM ezla_accounts WHERE email=?", (target,)).fetchone()
        if not row or row["status"] != ACTIVE:
            raise LookupError("The new Owner must be an active, already registered account.")
        if row["role"] not in ("Admin", "User"):
            raise ValueError("Ownership can be transferred to an Admin or User account, not a Guest.")
        conn.execute("INSERT INTO settings(k,v) VALUES('rbac_owner_email',?) ON CONFLICT(k) DO UPDATE SET v=excluded.v",
                     (target,))
        conn.execute("UPDATE ezla_accounts SET role='Admin',updated=?,updated_by=? WHERE email=?",
                     (now, actor, actor))
        conn.execute("UPDATE ezla_accounts SET role='Owner',updated=?,updated_by=? WHERE email=?",
                     (now, actor, target))
    _global_tx(mutate)
    _audit(actor, target, "ownership_transfer", "Owner", "Owner")
    return get_account(target)


ADMIN_SETTING_DEFAULTS = {
    "guest_access_enabled": "1",
    "guest_search_enabled": "1",
    "support_enabled": "1",
    "maintenance_notice": "",
}


def get_admin_settings() -> dict:
    _init()
    rows = db.global_q("SELECT key,value FROM ezla_admin_settings")
    result = dict(ADMIN_SETTING_DEFAULTS)
    result.update({row["key"]: row["value"] for row in rows})
    return result


def set_admin_settings(actor: str, actor_role: str, values: dict) -> dict:
    actor = str(actor or "").casefold()
    if actor_role not in ("Owner", "Admin"):
        raise PermissionError("Admin or Owner permission required.")
    allowed = set(ADMIN_SETTING_DEFAULTS)
    unknown = set(values) - allowed
    if unknown:
        raise ValueError("One or more settings are not available to Admin.")
    clean = {}
    for key, value in values.items():
        if key in ("guest_access_enabled", "guest_search_enabled", "support_enabled"):
            val = str(value).lower()
            if val not in ("0", "1", "true", "false"):
                raise ValueError(f"{key} must be enabled or disabled.")
            clean[key] = "1" if val in ("1", "true") else "0"
        elif key == "maintenance_notice":
            clean[key] = " ".join(str(value or "").split())[:300]
    now = time.time()
    def mutate(conn):
        row = conn.execute("SELECT role FROM ezla_accounts WHERE email=?", (actor,)).fetchone()
        if not row or row["role"] not in ("Owner", "Admin"):
            raise PermissionError("Admin or Owner permission required.")
        for key, value in clean.items():
            conn.execute("""INSERT INTO ezla_admin_settings(key,value,updated,updated_by)
                            VALUES(?,?,?,?) ON CONFLICT(key) DO UPDATE SET
                            value=excluded.value,updated=excluded.updated,updated_by=excluded.updated_by""",
                         (key, value, now, actor))
    _global_tx(mutate)
    for key, value in clean.items():
        _audit(actor, key, "admin_setting_change", "", value)
    return get_admin_settings()


def create_support_ticket(email: str, subject: str, message: str) -> dict:
    _init()
    subject = " ".join(str(subject or "").split())[:120]
    message = str(message or "").strip()[:4000]
    if not subject or len(message) < 5:
        raise ValueError("Enter a subject and a message of at least five characters.")
    now = time.time()
    ticket_id = db.global_run("""INSERT INTO ezla_support_tickets(email,subject,message,status,created,updated)
                                 VALUES(?,?,?,'open',?,?)""",
                              (str(email).casefold(), subject, message, now, now))
    return {"id": ticket_id, "email": str(email).casefold(), "subject": subject,
            "message": message, "status": "open", "created": now, "updated": now}

def list_support_tickets() -> list[dict]:
    _init()
    return db.global_q("SELECT id,email,subject,message,status,created,updated,assigned_to FROM ezla_support_tickets ORDER BY CASE status WHEN 'open' THEN 0 WHEN 'in_progress' THEN 1 ELSE 2 END, created DESC LIMIT 200")

def update_support_ticket(actor: str, ticket_id: int, status: str) -> dict:
    if status not in ("open", "in_progress", "resolved"):
        raise ValueError("Invalid ticket status.")
    rows = db.global_q("SELECT * FROM ezla_support_tickets WHERE id=?", (int(ticket_id),))
    if not rows:
        raise LookupError("Support ticket not found.")
    db.global_run("UPDATE ezla_support_tickets SET status=?,updated=?,assigned_to=? WHERE id=?",
                  (status, time.time(), str(actor).casefold(), int(ticket_id)))
    _audit(actor, rows[0]["email"], "support_ticket_status", rows[0]["status"], status)
    return db.global_q("SELECT * FROM ezla_support_tickets WHERE id=?", (int(ticket_id),))[0]

def delete_account(actor: str, target: str) -> dict:
    """Remove account access and tenant data. Filesystem overwrite is best-effort only."""
    actor = str(actor or "").casefold()
    target = str(target or "").casefold()
    if not target:
        raise ValueError("Choose an account to delete.")
    digest = hashlib.sha256(target.encode("utf-8")).hexdigest()
    details = {}
    def mutate(conn):
        owner = _owner_from_conn(conn)
        if not owner or owner != actor:
            raise PermissionError("Only the Owner can permanently delete an account.")
        if target == owner:
            raise PermissionError("The active Owner account cannot be deleted. Transfer ownership first.")
        row = conn.execute("SELECT email,role FROM ezla_accounts WHERE email=?", (target,)).fetchone()
        if not row:
            raise LookupError("Account not found.")
        details["role"] = row["role"]
        conn.execute("DELETE FROM email_auth_sessions WHERE email=?", (target,))
        conn.execute("DELETE FROM email_otp WHERE email=?", (target,))
        conn.execute("DELETE FROM ezla_support_tickets WHERE email=?", (target,))
        conn.execute("UPDATE ezla_role_audit SET actor=? WHERE actor=?",
                     ("deleted:" + digest, target))
        conn.execute("UPDATE ezla_role_audit SET target=? WHERE target=?",
                     ("deleted:" + digest, target))
        conn.execute("DELETE FROM ezla_accounts WHERE email=?", (target,))
    _global_tx(mutate)
    # Close the tenant connection so SQLite files can be checkpointed and removed.
    with db._l:
        conn = db._connections.pop(digest, None)
        if conn is not None:
            try:
                conn.execute("PRAGMA secure_delete=ON")
                conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
                conn.execute("VACUUM")
                conn.close()
            except Exception:
                try: conn.close()
                except Exception: pass
    paths = [
        db.DB.parent / "users" / digest,
        Path.home() / "EZLA_Files" / "users" / digest,
    ]
    removed = []
    for folder in paths:
        if folder.exists():
            # Best-effort overwrite of ordinary files before unlink. SSD wear levelling,
            # snapshots and backups mean this is not a forensic-erasure guarantee.
            for file_path in folder.rglob("*"):
                if file_path.is_file() and not file_path.is_symlink():
                    try:
                        size = file_path.stat().st_size
                        with open(file_path, "r+b", buffering=0) as handle:
                            block = b"\x00" * min(1024 * 1024, max(1, size))
                            remaining = size
                            while remaining:
                                chunk = block[:min(len(block), remaining)]
                                handle.write(chunk)
                                remaining -= len(chunk)
                            handle.flush()
                            os.fsync(handle.fileno())
                    except Exception:
                        pass
            shutil.rmtree(folder, ignore_errors=True)
            removed.append(str(folder))
    # Remove the per-account key from Linux Secret Service if that backend is available.
    try:
        import keyring
        keyring.delete_password("EZLA", digest)
    except Exception:
        pass
    _audit(actor, "deleted:" + digest, "account_deleted", details.get("role", ""), "deleted")
    return {"email": target, "deleted": True, "removed_paths": removed,
            "note": "Application data and sessions were removed. Secure overwrite is best-effort and cannot guarantee forensic erasure on SSDs, snapshots or backups."}



def audit_events(limit: int = 100) -> list[dict]:
    _init()
    return db.global_q("SELECT id,actor,target,action,old_value,new_value,created FROM ezla_role_audit ORDER BY id DESC LIMIT ?",
                       (max(1, min(int(limit), 500)),))
