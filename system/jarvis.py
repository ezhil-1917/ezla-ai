"""Jarvis-style helpers: mail (send only after you confirm), inbox, screen reading, opening apps, daily brief."""
import smtplib, imaplib, email, re, shutil, subprocess, os, uuid, threading, time, datetime as dt
from email.message import EmailMessage
from email.header import decode_header
from memory import database as db
from security.permission_manager import allowed
PENDING, LAST = {}, []
_PENDING_LOCK = threading.RLock()
def cfg():
    values = {k: db.get_setting("mail_" + k, "") for k in ("addr", "smtp", "port", "user", "pw", "imap")}
    from integrations.private_store import decrypt_secret
    values["pw"] = decrypt_secret(values["pw"])
    return values
def mail_ready(): c = cfg(); return bool(c["addr"] and c["smtp"] and c["pw"])
def addr(text, exclude=""):
    for a in re.findall(r"[\w.+-]+@[\w-]+\.[\w.-]+", text or ""):
        if a.lower() != exclude.lower(): return a
    return ""
def send_mail(to, subject, body):
    c = cfg(); m = EmailMessage(); m["From"], m["To"], m["Subject"] = c["addr"], to, subject; m.set_content(body)
    port = int(c["port"] or 587)
    with (smtplib.SMTP_SSL(c["smtp"], port, timeout=20) if port == 465 else smtplib.SMTP(c["smtp"], port, timeout=20)) as s:
        if port != 465: s.starttls()
        s.login(c["user"] or c["addr"], c["pw"]); s.send_message(m)
def notify_async(subject, body):  # reminders also go to your own mailbox, so your phone shows them
    if mail_ready() and db.get_setting("mail_notify", "1") == "1":
        def go():
            try: send_mail(cfg()["addr"], subject, body)
            except Exception as e: print("mail error:", e)
        threading.Thread(target=go, daemon=True).start()
def inbox(n=5):
    c = cfg(); M = imaplib.IMAP4_SSL(c["imap"] or c["smtp"].replace("smtp", "imap"), timeout=20)
    M.login(c["user"] or c["addr"], c["pw"]); M.select("INBOX", readonly=True)
    ids = M.search(None, "UNSEEN")[1][0].split()[-n:][::-1]; out = []
    for i in ids:
        e = email.message_from_bytes(M.fetch(i, "(RFC822)")[1][0][1])
        sub = "".join(p.decode(cs or "utf-8", "ignore") if isinstance(p, bytes) else p for p, cs in decode_header(e.get("Subject", "")))
        part = next((p for p in e.walk() if p.get_content_type() == "text/plain"), None)
        out.append({"from": e.get("From", ""), "subject": sub, "body": (part.get_payload(decode=True) or b"").decode("utf-8", "ignore")[:1500] if part else ""})
    M.logout(); return out
def confirm_text(to, sub, body):
    account = str(db.current_user() or "").strip().casefold()
    if not account: return "Sign in before preparing an email."
    i = uuid.uuid4().hex
    with _PENDING_LOCK:
        now = time.time()
        for key in list(PENDING):
            if PENDING[key].get("expires", 0) < now:
                PENDING.pop(key, None)
        if len(PENDING) >= 128:
            oldest = min(PENDING, key=lambda key: PENDING[key].get("created", 0))
            PENDING.pop(oldest, None)
        PENDING[i] = {"account": account, "to": to, "subject": sub, "body": body,
                      "created": now, "expires": now + 300}
    return f"Here's the email I'm ready to send. Please check it, then confirm.\n\n**To:** {to}\n**Subject:** {sub}\n\n{body}\n\n::confirm:{i}::"
def confirm(i, ok):
    account = str(db.current_user() or "").strip().casefold()
    with _PENDING_LOCK:
        p = PENDING.pop(str(i), None)
    if not p or not account or p.get("account") != account or p.get("expires", 0) < time.time():
        return "That request expired or belongs to another account."
    if not ok: return "Cancelled. Nothing was sent."
    try:
        send_mail(p["to"], p["subject"], p["body"])
        from security.audit_log import record
        record("email_send", "completed", {"recipient": p["to"]})
        return "Sent to " + p["to"] + "."
    except Exception:
        return "Couldn't send the email. Check the mailbox configuration and recipient."
def screen_text():
    from security.access_control import require_owner
    from security.audit_log import record
    require_owner()
    record("screen_read", "approved")
    import tempfile
    if not shutil.which("tesseract"): raise RuntimeError("install OCR: sudo apt install tesseract-ocr")
    d = tempfile.mkdtemp(prefix="ezla_"); f = os.path.join(d, "screen.png")  # private dir: no fixed /tmp path, no stale image
    try:
        for c in (["scrot", "-o", f], ["gnome-screenshot", "-f", f], ["import", "-window", "root", f], ["grim", f]):
            if shutil.which(c[0]):
                subprocess.run(c, timeout=10, capture_output=True)
                if os.path.exists(f): break
        else: raise RuntimeError("couldn't take a screenshot. Install one: sudo apt install scrot (X11) or grim (Wayland)")
        out = subprocess.run(["tesseract", f, "-"], capture_output=True, text=True, timeout=40).stdout.strip()[:3000]
        return out or "(I took a screenshot but found no readable text.)"
    finally: shutil.rmtree(d, ignore_errors=True)
H = os.path.expanduser("~")
APPS = {"browser": ["xdg-open", "https://www.google.com"], "firefox": ["firefox"], "chrome": ["google-chrome"], "chromium": ["chromium"], "terminal": ["x-terminal-emulator"],
        "files": ["xdg-open", H], "file manager": ["xdg-open", H], "calculator": ["gnome-calculator"], "text editor": ["gedit"], "settings": ["gnome-control-center"],
        "libreoffice": ["libreoffice"], "writer": ["libreoffice", "--writer"], "spreadsheet": ["libreoffice", "--calc"], "downloads": ["xdg-open", H + "/Downloads"]}
def open_target(t):
    from security.access_control import require_owner
    from security.audit_log import record
    require_owner()
    record("desktop_open", "approved", {"target": str(t)[:100]})
    t = re.sub(r"(?i)^(the|my)\s+|\s+(app|application)$", "", t.strip()); l = t.lower()
    if re.match(r"(https?://|www\.)", l) or re.fullmatch(r"[\w-]+(\.[\w-]+)+(/\S*)?", l):
        url = t if l.startswith("http") else "https://" + t; subprocess.Popen(["xdg-open", url]); return f"Opened {url}."
    c = APPS.get(l)
    if c and shutil.which(c[0]): subprocess.Popen(c); return f"Opened {t}."
    if re.fullmatch(r"[\w.-]+", l) and shutil.which(l):
        if not allowed("open"): return f"'{l}' isn't on my safe list. Type /allow open to let me open any installed program."
        subprocess.Popen([l]); return f"Opened {l}."
    return f"I couldn't find an app called '{t}'."
def brief():
    n = dt.datetime.now(); h = n.hour; nm = db.get_setting("name", "")
    g = "Good morning" if h < 12 else "Good afternoon" if h < 17 else "Good evening"
    today = sorted([t for t in db.q("SELECT name,due FROM tasks WHERE due IS NOT NULL") if dt.datetime.fromtimestamp(t["due"]).date() == n.date()], key=lambda t: t["due"])
    ev = db.q("SELECT title,start FROM calendar_events WHERE start >= ? AND start < ? ORDER BY start", (n.date().isoformat(), (n.date() + dt.timedelta(days=1)).isoformat()))
    evs = "; ".join(f"{dt.datetime.fromisoformat(e['start']):%I:%M %p} {e['title']}" for e in ev)
    return (f"**{g}{', ' + nm if nm else ''}!** It's {n:%A, %d %B %Y}, {n:%I:%M %p}.\n\n**Reminders today:** " + ("; ".join(f"{dt.datetime.fromtimestamp(t['due']):%I:%M %p} {t['name']}" for t in today) if today else "nothing scheduled")
            + "\n\n**Calendar today:** " + (evs or "nothing scheduled"))
