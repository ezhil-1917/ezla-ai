"""EZLA email OTP authentication. Gmail SMTP is used only as the sender."""
import os, re, time, hmac, hashlib, secrets, smtplib, ssl, json, base64
from email.message import EmailMessage
from pathlib import Path
from memory import database as db

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
DATA = Path(__file__).resolve().parent.parent / "data"
KEY_FILE = DATA / "email_auth.key"
OTP_TTL = 300
MAX_ATTEMPTS = 5
SESSION_TTL = 7 * 24 * 3600
_LAST_CLEANUP = 0.0

class EmailAuthError(Exception):
    pass

def normalize_email(email):
    email = str(email or "").strip().casefold()
    if len(email) > 254 or not EMAIL_RE.fullmatch(email):
        raise EmailAuthError("Enter a valid email address.")
    return email

def _key():
    DATA.mkdir(parents=True, exist_ok=True)
    try: DATA.chmod(0o700)
    except OSError: pass
    if not KEY_FILE.exists():
        try:
            fd = os.open(str(KEY_FILE), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "wb") as handle:
                handle.write(secrets.token_bytes(32))
                handle.flush()
                os.fsync(handle.fileno())
        except FileExistsError:
            # Another worker won the first-run race; read its completed key.
            pass
    try: KEY_FILE.chmod(0o600)
    except OSError: pass
    key = KEY_FILE.read_bytes()
    if len(key) != 32:
        raise EmailAuthError("The EZLA authentication key is invalid; restore it from a secure backup.")
    return key

def _global_init():
    global _LAST_CLEANUP
    db.global_run("""CREATE TABLE IF NOT EXISTS email_otp (
        email TEXT PRIMARY KEY, otp_hash TEXT NOT NULL, salt TEXT NOT NULL,
        created REAL NOT NULL, expires REAL NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
        last_sent REAL NOT NULL, request_ip TEXT NOT NULL DEFAULT '')""")
    db.global_run("""CREATE TABLE IF NOT EXISTS email_auth_rate (
        rate_key TEXT PRIMARY KEY, window_start REAL NOT NULL, count INTEGER NOT NULL)""")
    db.global_run("""CREATE TABLE IF NOT EXISTS email_auth_sessions (
        token_hash TEXT PRIMARY KEY, email TEXT NOT NULL, expires REAL NOT NULL, created REAL NOT NULL)""")
    # Periodic bounded cleanup of expired OTPs, sessions and rate-limit windows.
    now = time.time()
    if now - _LAST_CLEANUP > 3600:
        db.global_run("DELETE FROM email_otp WHERE expires < ?", (now,))
        db.global_run("DELETE FROM email_auth_sessions WHERE expires < ?", (now,))
        db.global_run("DELETE FROM email_auth_rate WHERE window_start < ?", (now - 86400,))
        _LAST_CLEANUP = now

def _otp_hash(email, otp, salt):
    return hmac.new(_key(), (email + ":" + otp + ":" + salt).encode(), hashlib.sha256).hexdigest()

def _smtp_config():
    email = (os.getenv("EZLA_SMTP_EMAIL") or db.get_global_setting("ezla_smtp_email", "")).strip()
    password = os.getenv("EZLA_SMTP_APP_PASSWORD") or db.get_global_setting("ezla_smtp_app_password", "")
    host = os.getenv("EZLA_SMTP_HOST", "smtp.gmail.com")
    port = int(os.getenv("EZLA_SMTP_PORT", "587"))
    if not email or not password:
        raise EmailAuthError("EZLA email sender is not configured. Set EZLA_SMTP_EMAIL and EZLA_SMTP_APP_PASSWORD in the server environment.")
    if not EMAIL_RE.fullmatch(email): raise EmailAuthError("EZLA_SMTP_EMAIL is invalid.")
    if host != "smtp.gmail.com" or port != 587:
        # Keep the default Gmail SMTP path explicit; custom SMTP can be enabled by deployment configuration.
        if not host or not 1 <= port <= 65535: raise EmailAuthError("Invalid SMTP configuration.")
    return email, password, host, port

def _send_code(recipient, otp):
    sender, password, host, port = _smtp_config()
    msg = EmailMessage()
    msg["Subject"] = "Your EZLA sign-in code"
    msg["From"] = f"EZLA <{sender}>"
    msg["To"] = recipient
    msg.set_content(f"Your EZLA verification code is {otp}.\n\nIt expires in 5 minutes. If you did not request this code, you can ignore this email.\n\nNever share this code with anyone.")
    with smtplib.SMTP(host, port, timeout=20) as server:
        server.ehlo(); server.starttls(context=ssl.create_default_context()); server.ehlo()
        server.login(sender, password); server.send_message(msg)

def _rate_limit(key, limit, seconds):
    # SQLite BEGIN IMMEDIATE makes this atomic across threads and worker processes.
    return db.global_rate_limit(key, limit, seconds, now=time.time())

def request_otp(email, ip=""):
    email = normalize_email(email)
    # Open registration is intentional: any syntactically valid email may request
    # verification. Authorization to privileged local capabilities is enforced
    # separately by security/access_control.py, never by an email allowlist.
    _global_init(); now = time.time()
    if not _rate_limit("email:" + hashlib.sha256(email.encode()).hexdigest(), 3, 900):
        raise EmailAuthError("Too many codes requested. Please wait 15 minutes.")
    if ip and not _rate_limit("ip:" + ip[:80], 10, 900):
        raise EmailAuthError("Too many sign-in requests from this device. Please wait 15 minutes.")
    old = db.global_q("SELECT last_sent FROM email_otp WHERE email=?", (email,))
    if old and now - float(old[0]["last_sent"]) < 45:
        raise EmailAuthError("Please wait before requesting another code.")
    otp = f"{secrets.randbelow(1_000_000):06d}"; salt = secrets.token_hex(16)
    db.global_run("INSERT INTO email_otp(email,otp_hash,salt,created,expires,attempts,last_sent,request_ip) VALUES(?,?,?,?,?,0,?,?) ON CONFLICT(email) DO UPDATE SET otp_hash=excluded.otp_hash,salt=excluded.salt,created=excluded.created,expires=excluded.expires,attempts=0,last_sent=excluded.last_sent,request_ip=excluded.request_ip",
                  (email, _otp_hash(email, otp, salt), salt, now, now + OTP_TTL, now, ip[:80]))
    try: _send_code(email, otp)
    except Exception:
        db.global_run("DELETE FROM email_otp WHERE email=?", (email,))
        raise
    return True

def verify_otp(email, otp):
    email = normalize_email(email); otp = str(otp or "").strip(); _global_init()
    if not re.fullmatch(r"\d{6}", otp): raise EmailAuthError("Enter the six-digit verification code.")
    rows = db.global_q("SELECT * FROM email_otp WHERE email=?", (email,))
    if not rows: raise EmailAuthError("The code is invalid or expired. Request a new one.")
    row = rows[0]
    if time.time() > float(row["expires"]):
        db.global_run("DELETE FROM email_otp WHERE email=?", (email,)); raise EmailAuthError("The code has expired. Request a new one.")
    if int(row["attempts"]) >= MAX_ATTEMPTS:
        db.global_run("DELETE FROM email_otp WHERE email=?", (email,)); raise EmailAuthError("Too many incorrect attempts. Request a new code.")
    expected = _otp_hash(email, otp, row["salt"])
    if not hmac.compare_digest(expected, row["otp_hash"]):
        attempts = db.global_increment_otp_attempts(email, MAX_ATTEMPTS, now=time.time())
        if attempts is None:
            raise EmailAuthError("The code is invalid or expired. Request a new one.")
        if attempts >= MAX_ATTEMPTS:
            db.global_run("DELETE FROM email_otp WHERE email=?", (email,))
            raise EmailAuthError("Too many incorrect attempts. Request a new code.")
        raise EmailAuthError("Incorrect verification code.")
    db.global_run("DELETE FROM email_otp WHERE email=?", (email,))
    return email

def create_session(email):
    email = normalize_email(email)
    payload = base64.urlsafe_b64encode(json.dumps({"email": email, "exp": int(time.time()) + SESSION_TTL, "nonce": secrets.token_urlsafe(24)}).encode()).decode().rstrip("=")
    sig = hmac.new(_key(), payload.encode(), hashlib.sha256).hexdigest()
    token = payload + "." + sig
    _global_init()
    db.global_run("INSERT INTO email_auth_sessions(token_hash,email,expires,created) VALUES(?,?,?,?)",
                  (hashlib.sha256(token.encode()).hexdigest(), email, int(time.time()) + SESSION_TTL, time.time()))
    return token

def verify_session(value):
    try:
        payload, sig = str(value).rsplit(".", 1)
        expected = hmac.new(_key(), payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected): return None
        data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        if int(data.get("exp", 0)) <= time.time(): return None
        email = normalize_email(data.get("email")); _global_init()
        rows = db.global_q("SELECT email,expires FROM email_auth_sessions WHERE token_hash=?",
                           (hashlib.sha256(str(value).encode()).hexdigest(),))
        if not rows or rows[0]["email"] != email or float(rows[0]["expires"]) <= time.time(): return None
        return {"email": email}
    except Exception: return None

def revoke_session(value):
    if not value: return
    _global_init()
    db.global_run("DELETE FROM email_auth_sessions WHERE token_hash=?", (hashlib.sha256(str(value).encode()).hexdigest(),))
