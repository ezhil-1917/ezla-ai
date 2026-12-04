import asyncio, re, time, datetime as dt
from memory import database as db
WD = {n: i for i, names in enumerate(("mon monday", "tue tues tuesday", "wed wednesday", "thu thur thurs thursday", "fri friday", "sat saturday", "sun sunday")) for n in names.split()}
WD_RE = r"\b(?:next\s+|on\s+)?(" + "|".join(sorted(WD, key=len, reverse=True)) + r")\b"
MON = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}
def parse(text):
    """Understands: 18.11.2026 | 2026-11-18 | 18 Nov | tomorrow | today | tonight | 5pm | 17:30 | in 30 minutes | 10 (minutes)."""
    s = " " + text.strip() + " "; now = dt.datetime.now(); day = hm = delta = wd = None
    def cut(m):
        nonlocal s; s = s[:m.start()] + " " + s[m.end():]
    m = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        try: day = dt.date(int(m[1]), int(m[2]), int(m[3]))
        except ValueError: return None
        cut(m)
    elif (m := re.search(r"(\d{1,2})\s*[./-]\s*(\d{1,2})\s*[./-]\s*(\d{4}|\d{2})\b", s)):
        y = int(m[3]); y += 2000 if y < 100 else 0
        try: day = dt.date(y, int(m[2]), int(m[1]))
        except ValueError: return None
        cut(m)
    else:
        mo = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
        m = re.search(r"(\d{1,2})(?:st|nd|rd|th)?\s+" + mo + r",?\s*(\d{4})?", s, re.I)
        d_, mn, y = (m[1], m[2], m[3]) if m else (None, None, None)
        if not m and (m := re.search(mo + r"\s+(\d{1,2})(?:st|nd|rd|th)?,?\s*(\d{4})?", s, re.I)): mn, d_, y = m[1], m[2], m[3]
        if m:
            try:
                day = dt.date(int(y or now.year), MON[mn.lower()[:3]], int(d_))
                if not y and day < now.date(): day = day.replace(year=now.year + 1)
            except ValueError: return None
            cut(m)
        elif (m := re.search(r"\b(tomorrow|today|tonight)\b", s, re.I)):
            w = m[1].lower(); day = now.date() + dt.timedelta(days=1 if w == "tomorrow" else 0)
            if w == "tonight": hm = (20, 0)
            cut(m)
        elif (m := re.search(WD_RE, s, re.I)):
            wd = WD[m[1].lower()]; cut(m)
    m = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", s, re.I)
    if m:
        h = int(m[1]) % 12 + (12 if m[3].lower() == "pm" else 0); hm = (h, int(m[2] or 0)); cut(m)
    elif (m := re.search(r"\b(?:at\s+)?(\d{1,2}):(\d{2})\b", s)): hm = (int(m[1]), int(m[2])); cut(m)
    if day is None and (m := re.search(r"\bin\s+(\d+(?:\.\d+)?)\s*(sec|min|hour|hr|day|week)\w*", s, re.I)):
        n = float(m[1]); u = m[2].lower()
        delta = dt.timedelta(seconds=n) if u == "sec" else dt.timedelta(minutes=n) if u == "min" else dt.timedelta(hours=n) if u in ("hour", "hr") else dt.timedelta(days=n * (7 if u == "week" else 1))
        cut(m)
    if day is None and hm is None and delta is None and (m := re.match(r"\s*(\d+(?:\.\d+)?)\s+(?!am\b|pm\b)(\S.*)$", s)):
        delta = dt.timedelta(minutes=float(m[1])); s = " " + m[2]
    if wd is not None and day is None and delta is None:
        ahead = (wd - now.weekday()) % 7
        if ahead == 0 and not (hm and dt.time(*hm) > now.time()): ahead = 7
        day = now.date() + dt.timedelta(days=ahead)
    if delta: due = now + delta
    else:
        if day is None and hm is None: return None
        due = dt.datetime.combine(day or now.date(), dt.time(*(hm or (8, 0))))
        if day is None and due <= now: due += dt.timedelta(days=1)
    msg = re.sub(r"\s+", " ", s).strip(" ,.-:")
    while (n2 := re.sub(r"^\W*(?:remind me|remind|please|to|that|about|on|at|me)\b\W*", "", msg, flags=re.I)) != msg: msg = n2
    msg = msg.strip(" ,.-:") or "Reminder"
    return due, msg[0].upper() + msg[1:]
def add(msg, due, kind="reminder", recur=""):
    return db.run("INSERT INTO tasks(name,status,result,ts,due,kind,recur) VALUES(?,?,?,?,?,?,?)",
                  (msg, "scheduled", msg, time.time(), due.timestamp(), kind, recur))

# ---- V3.1: recurrence ("every day", "weekdays", "every monday and friday") ----
DAYS_RE = r"(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*"
def parse_repeat(text):
    """Split a repeat phrase from the text. Returns (recur, remaining_text); recur is '', 'daily', 'weekly',
    'weekdays' or 'days:0,2,4' (Monday=0)."""
    t = " " + text + " "
    def cut(m): return (t[:m.start()] + " " + t[m.end():]).strip()
    if (m := re.search(r"\b(?:every\s*day|everyday|daily|each day)\b", t, re.I)): return "daily", cut(m)
    if (m := re.search(r"\b(?:every\s+weekday|weekdays|monday\s+(?:to|through|-)\s+friday|mon\s*-\s*fri)\b", t, re.I)): return "weekdays", cut(m)
    if (m := re.search(r"\b(?:every\s+weekend|weekends)\b", t, re.I)): return "days:5,6", cut(m)
    if (m := re.search(r"\bevery\s+(" + DAYS_RE + r"(?:\s*(?:,|and|&)\s*" + DAYS_RE + r")*)", t, re.I)):
        days = sorted({WD[d.lower()] for d in re.findall(DAYS_RE, m[1], re.I) if d.lower() in WD})
        if days: return "days:" + ",".join(map(str, days)), cut(m)
    if (m := re.search(r"\b(?:every\s+week|weekly)\b", t, re.I)): return "weekly", cut(m)
    return "", text

def _matches(d, recur):
    if recur == "weekdays": return d.weekday() < 5
    if recur.startswith("days:"): return d.weekday() in {int(x) for x in recur[5:].split(",") if x}
    return True

def roll(due, recur, now=None):
    """First occurrence of a recurring item after now that falls on an allowed day (keeps the time of day)."""
    now = now or dt.datetime.now(); d = due
    for _ in range(400):
        if d > now and _matches(d, recur): return d
        d += dt.timedelta(days=1)
    return d

def next_due(prev, recur, now=None):
    now = now or dt.datetime.now(); d = prev + dt.timedelta(days=7 if recur == "weekly" else 1)
    return roll(d, recur, now)

def describe_repeat(recur):
    if not recur: return ""
    if recur == "daily": return "every day"
    if recur == "weekdays": return "every weekday (Mon–Fri)"
    if recur == "weekly": return "every week"
    names = "Mon Tue Wed Thu Fri Sat Sun".split()
    return "every " + ", ".join(names[int(x)] for x in recur[5:].split(",") if x)

def schedule_text(text, kind="reminder", default_label=None):
    """Natural language -> scheduled item. Returns (due, label, recur) or None when no time was understood."""
    t = re.sub(r"(?i)\b(?:timer\s+)?for\s+(\d+(?:\.\d+)?\s*(?:sec|min|hour|hr|day)\w*)", r"in \1", text)
    recur, rest = parse_repeat(t)
    # "wake me at 5": no am/pm given -> take the next time 5:00 will actually happen (the reply shows it, so it can be corrected)
    if (m := re.search(r"\bat\s+(\d{1,2})\b(?!\s*(?::|\.|am\b|pm\b|min|hour|hr|sec|day|week|o))", rest, re.I)) and 1 <= int(m[1]) <= 12 and kind == "alarm":
        now = dt.datetime.now(); h = int(m[1]) % 12
        opts = sorted(dt.datetime.combine(now.date() + dt.timedelta(days=k), dt.time(hh)) for k in (0, 1) for hh in (h, h + 12))
        pick = next(o for o in opts if o > now)
        rest = rest[:m.start()] + f" {pick:%H:%M} " + rest[m.end():]
        if pick.date() > now.date(): rest += " tomorrow"
    r = parse(rest)
    if not r: return None
    due, msg = r
    if recur: due = roll(due, recur)
    msg = re.sub(r"(?i)^(?:an?\s+)?(?:alarm|timer)\b[\s,:-]*", "", msg).strip(" ,.-:")
    while (m2 := re.sub(r"(?i)^(?:for|at|on|to|up)\b[\s,:-]*", "", msg)) != msg: msg = m2
    msg = re.sub(r"(?i)[\s,:-]+(?:at|on|by|for|in)$", "", msg).strip()
    if not msg or msg.lower() == "reminder": msg = default_label or "Reminder"
    return due, msg[0].upper() + msg[1:], recur

def upcoming(kind=None):
    q = "SELECT id,name,due,kind,recur FROM tasks WHERE status='scheduled' AND due IS NOT NULL" + (" AND kind=?" if kind else "") + " ORDER BY due"
    return db.q(q, (kind,) if kind else ())

def fire_due():
    now = time.time()
    for t in db.q("SELECT id,name,due,kind,recur FROM tasks WHERE status='scheduled' AND due IS NOT NULL AND due<=?", (now,)):
        db.run("UPDATE tasks SET status='done' WHERE id=?", (t["id"],))
        kind = t.get("kind") or "reminder"
        try:
            from system import alarm; alarm.fire(t["name"], kind, late=now - t["due"])
        except Exception as e: print("alarm error:", e)
        if t.get("recur"):
            try: add(t["name"], next_due(dt.datetime.fromtimestamp(t["due"]), t["recur"]), kind, t["recur"])
            except Exception as e: print("repeat error:", e)
        if kind != "alarm":  # reminders also reach your mailbox (existing behaviour); alarms stay on this laptop
            try:
                from system import jarvis; jarvis.notify_async("EZLA reminder: " + t["name"], t["name"])
            except Exception as e: print("notify error:", e)

def sleep_for():
    r = db.q("SELECT MIN(due) d FROM tasks WHERE status='scheduled' AND due IS NOT NULL")
    d = r[0]["d"] if r else None
    return 10 if d is None else max(0.5, min(10, d - time.time()))

async def loop():  # survives restarts; process every authenticated user's isolated DB
    while True:
        delay = 10
        for email in db.list_users():
            db.set_user(email)
            try:
                fire_due()
                delay = min(delay, sleep_for())
            except Exception as e: print("scheduler error:", e)
            finally: db.clear_user()
        await asyncio.sleep(delay)
