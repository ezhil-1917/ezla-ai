import sqlite3, threading, time
from pathlib import Path
import os
DB = Path(os.environ.get("EZLA_DB") or Path(__file__).resolve().parent.parent / "data" / "ezla.db")
DB.parent.mkdir(parents=True, exist_ok=True)
try: DB.parent.chmod(0o700)
except OSError: pass
from contextvars import ContextVar
import hashlib
_current_user = ContextVar("ezla_current_user", default=None)
_connections = {}
_l = threading.RLock()

def set_user(email):
    """Bind this request to an isolated per-email-account database."""
    clean = str(email or "").strip().casefold()
    if not clean or "@" not in clean:
        raise ValueError("A verified email account is required for tenant access")
    _current_user.set(clean)
    _connection()

def clear_user():
    _current_user.set(None)

def current_user():
    return _current_user.get()

def _schema_from_master(conn):
    # Copy DDL only, never legacy rows: old single-user data must not leak to new accounts.
    if not DB.exists():
        return
    try:
        src = sqlite3.connect(DB)
        rows = src.execute("SELECT sql FROM sqlite_master WHERE type IN ('table','index') AND sql IS NOT NULL AND name NOT LIKE 'sqlite_%' ORDER BY CASE type WHEN 'table' THEN 0 ELSE 1 END").fetchall()
        src.close()
        for (ddl,) in rows:
            try: conn.execute(ddl)
            except sqlite3.OperationalError: pass
        conn.commit()
    except sqlite3.Error:
        pass

def _connection():
    user = _current_user.get()
    if not user:
        key, path = "__global__", DB
    else:
        digest = hashlib.sha256(user.encode("utf-8")).hexdigest()
        key, path = digest, DB.parent / "users" / digest / "ezla.db"
        path.parent.mkdir(parents=True, exist_ok=True)
        try: path.parent.chmod(0o700)
        except OSError: pass
    with _l:
        if key not in _connections:
            conn = sqlite3.connect(path, check_same_thread=False, timeout=10.0)
            conn.execute("PRAGMA busy_timeout=10000")
            try: path.chmod(0o600)
            except OSError: pass
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys=ON")
            if user:
                _schema_from_master(conn)
                # Initialize the core schema for a new account without copying any data.
                conn.executescript("""
                CREATE TABLE IF NOT EXISTS conversations(id INTEGER PRIMARY KEY,title TEXT,created REAL);
                CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY,conv INTEGER,role TEXT,content TEXT,ts REAL);
                CREATE TABLE IF NOT EXISTS memories(id INTEGER PRIMARY KEY,text TEXT,ts REAL);
                CREATE TABLE IF NOT EXISTS preferences(k TEXT PRIMARY KEY,v TEXT);
                CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY,project TEXT,text TEXT,ts REAL);
                CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY,name TEXT,status TEXT,result TEXT,ts REAL);
                CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY,v TEXT);
                CREATE TABLE IF NOT EXISTS projects(id INTEGER PRIMARY KEY,name TEXT,instructions TEXT,ts REAL);
                CREATE TABLE IF NOT EXISTS calendar_events(id INTEGER PRIMARY KEY,title TEXT NOT NULL,start TEXT NOT NULL,end TEXT,notes TEXT DEFAULT '',created REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS camera_log(id INTEGER PRIMARY KEY,ts REAL,prompt TEXT,answer TEXT,mode TEXT);
                CREATE TABLE IF NOT EXISTS knowledge_documents(id INTEGER PRIMARY KEY,filename TEXT NOT NULL,sha256 TEXT UNIQUE NOT NULL,pages INTEGER NOT NULL,created REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS knowledge_chunks(id INTEGER PRIMARY KEY,document_id INTEGER NOT NULL,page INTEGER NOT NULL,content TEXT NOT NULL,FOREIGN KEY(document_id) REFERENCES knowledge_documents(id) ON DELETE CASCADE);
                CREATE TABLE IF NOT EXISTS agent_schedules(id INTEGER PRIMARY KEY,agent TEXT NOT NULL,task TEXT NOT NULL,every_min INTEGER NOT NULL,next_run REAL NOT NULL,enabled INTEGER DEFAULT 1);
                CREATE TABLE IF NOT EXISTS agent_runs(id INTEGER PRIMARY KEY,agent TEXT,task TEXT,status TEXT,output TEXT,ts REAL);
                CREATE TABLE IF NOT EXISTS monitor_state(topic TEXT PRIMARY KEY,last_digest TEXT,ts REAL);
                CREATE TABLE IF NOT EXISTS doc_files(path TEXT PRIMARY KEY,mtime REAL,chunks INTEGER);
                CREATE TABLE IF NOT EXISTS doc_chunks(path TEXT,chunk TEXT);
                CREATE TABLE IF NOT EXISTS memory_import_batches(id INTEGER PRIMARY KEY,source TEXT,created REAL,imported_count INTEGER);
                CREATE TABLE IF NOT EXISTS imported_memory_items(id INTEGER PRIMARY KEY,batch_id INTEGER,memory_id INTEGER,source TEXT,original_ts TEXT);
                """)
                for sql in ("ALTER TABLE conversations ADD COLUMN project INTEGER", "ALTER TABLE tasks ADD COLUMN due REAL", "ALTER TABLE memories ADD COLUMN pinned INTEGER DEFAULT 0", "ALTER TABLE memories ADD COLUMN category TEXT DEFAULT 'General'", "ALTER TABLE tasks ADD COLUMN kind TEXT DEFAULT 'reminder'", "ALTER TABLE tasks ADD COLUMN recur TEXT DEFAULT ''"):
                    try: conn.execute(sql)
                    except sqlite3.OperationalError: pass
                conn.execute("CREATE INDEX IF NOT EXISTS idx_calendar_start ON calendar_events(start)")
                conn.execute("CREATE INDEX IF NOT EXISTS idx_knowledge_document ON knowledge_chunks(document_id,page)")
                conn.execute("CREATE TABLE IF NOT EXISTS tenant_meta(email TEXT PRIMARY KEY)")
                conn.execute("INSERT OR IGNORE INTO tenant_meta(email) VALUES(?)", (user,))
                conn.commit()
                try: path.chmod(0o600)
                except OSError: pass
            else:
                conn.executescript("""
                CREATE TABLE IF NOT EXISTS conversations(id INTEGER PRIMARY KEY,title TEXT,created REAL);
                CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY,conv INTEGER,role TEXT,content TEXT,ts REAL);
                CREATE TABLE IF NOT EXISTS memories(id INTEGER PRIMARY KEY,text TEXT,ts REAL);
                CREATE TABLE IF NOT EXISTS preferences(k TEXT PRIMARY KEY,v TEXT);
                CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY,project TEXT,text TEXT,ts REAL);
                CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY,name TEXT,status TEXT,result TEXT,ts REAL);
                CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY,v TEXT);
                CREATE TABLE IF NOT EXISTS projects(id INTEGER PRIMARY KEY,name TEXT,instructions TEXT,ts REAL);
                CREATE TABLE IF NOT EXISTS calendar_events(id INTEGER PRIMARY KEY,title TEXT NOT NULL,start TEXT NOT NULL,end TEXT,notes TEXT DEFAULT '',created REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS camera_log(id INTEGER PRIMARY KEY,ts REAL,prompt TEXT,answer TEXT,mode TEXT);
                CREATE TABLE IF NOT EXISTS knowledge_documents(id INTEGER PRIMARY KEY,filename TEXT NOT NULL,sha256 TEXT UNIQUE NOT NULL,pages INTEGER NOT NULL,created REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS knowledge_chunks(id INTEGER PRIMARY KEY,document_id INTEGER NOT NULL,page INTEGER NOT NULL,content TEXT NOT NULL,FOREIGN KEY(document_id) REFERENCES knowledge_documents(id) ON DELETE CASCADE);
                """)
                for sql in ("ALTER TABLE conversations ADD COLUMN project INTEGER", "ALTER TABLE tasks ADD COLUMN due REAL", "ALTER TABLE memories ADD COLUMN pinned INTEGER DEFAULT 0", "ALTER TABLE memories ADD COLUMN category TEXT DEFAULT 'General'", "ALTER TABLE tasks ADD COLUMN kind TEXT DEFAULT 'reminder'", "ALTER TABLE tasks ADD COLUMN recur TEXT DEFAULT ''"):
                    try: conn.execute(sql)
                    except sqlite3.OperationalError: pass
                conn.commit()
            _connections[key] = conn
        return _connections[key]

def list_users():
    root = DB.parent / "users"
    users = []
    if not root.exists(): return users
    for folder in root.iterdir():
        path = folder / "ezla.db"
        if not path.is_file(): continue
        try:
            c = sqlite3.connect(path)
            row = c.execute("SELECT email FROM tenant_meta LIMIT 1").fetchone()
            c.close()
            if row and row[0]: users.append(row[0])
        except sqlite3.Error: pass
    return users

def q(sql, a=()):
    with _l:
        c = _connection(); r = [dict(x) for x in c.execute(sql, a).fetchall()]; c.commit(); return r
def run(sql, a=()):
    with _l:
        c = _connection(); cur = c.execute(sql, a); c.commit(); return cur.lastrowid
def get_setting(k, d=None):
    r = q("SELECT v FROM settings WHERE k=?", (k,)); return r[0]["v"] if r else d

def get_global_setting(k, d=None):
    token = _current_user.set(None)
    try:
        r = q("SELECT v FROM settings WHERE k=?", (k,))
        return r[0]["v"] if r else d
    finally:
        _current_user.reset(token)
def set_setting(k, v):
    run("INSERT INTO settings(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (k, str(v)))
now = time.time


def global_q(sql, a=()):
    token = _current_user.set(None)
    try: return q(sql, a)
    finally: _current_user.reset(token)

def global_run(sql, a=()):
    token = _current_user.set(None)
    try: return run(sql, a)
    finally: _current_user.reset(token)


def global_rate_limit(key, limit, seconds, now=None):
    """Atomically consume a global rate-limit slot across threads and processes."""
    stamp = float(time.time() if now is None else now)
    token = _current_user.set(None)
    try:
        with _l:
            conn = _connection()
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT window_start, count FROM email_auth_rate WHERE rate_key=?",
                (str(key),)
            ).fetchone()
            if row and stamp - float(row["window_start"]) < float(seconds):
                if int(row["count"]) >= int(limit):
                    conn.commit()
                    return False
                conn.execute(
                    "UPDATE email_auth_rate SET count=count+1 WHERE rate_key=?",
                    (str(key),)
                )
            else:
                conn.execute(
                    """INSERT INTO email_auth_rate(rate_key,window_start,count)
                       VALUES(?,?,1)
                       ON CONFLICT(rate_key) DO UPDATE SET
                       window_start=excluded.window_start,count=1""",
                    (str(key), stamp)
                )
            conn.commit()
            return True
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        raise
    finally:
        _current_user.reset(token)


def global_increment_otp_attempts(email, max_attempts, now=None):
    """Atomically increment a wrong-OTP attempt without exceeding the configured cap."""
    stamp = float(time.time() if now is None else now)
    token = _current_user.set(None)
    try:
        with _l:
            conn = _connection()
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT attempts, expires FROM email_otp WHERE email=?",
                (str(email),)
            ).fetchone()
            if not row or float(row["expires"]) <= stamp:
                conn.commit()
                return None
            attempts = int(row["attempts"])
            if attempts < int(max_attempts):
                conn.execute(
                    "UPDATE email_otp SET attempts=attempts+1 "
                    "WHERE email=? AND attempts < ? AND expires > ?",
                    (str(email), int(max_attempts), stamp)
                )
                row = conn.execute(
                    "SELECT attempts FROM email_otp WHERE email=?",
                    (str(email),)
                ).fetchone()
                attempts = int(row["attempts"]) if row else int(max_attempts)
            conn.commit()
            return attempts
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        raise
    finally:
        _current_user.reset(token)
