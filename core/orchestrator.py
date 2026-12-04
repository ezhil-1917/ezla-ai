import asyncio, datetime, re
from memory import database as db, long_term
from ai_engine import ollama_client as ol
from voice.text_to_speech import lang_name
from security import permission_manager as pm
from system import linux_control as lc
from files import file_manager as fm
from coding import code_generator as cg
from science import physics
from research import web_search as ws
from memory import history_file
from system import jarvis as J
from automation import scheduler
import importlib, re as _re

def _memory_personal_answer(query):
    """Call the current memory API safely; tolerate partially upgraded installs.

    The V2.8.0 traceback can occur when the backend process imported an older
    memory.long_term module while the frontend displays the new version.
    Reload once, then use a database-backed fallback rather than crashing chat.
    """
    fn = getattr(long_term, "answer_personal_entity", None)
    if not callable(fn):
        try:
            importlib.invalidate_caches()
            importlib.reload(long_term)
        except Exception:
            pass
        fn = getattr(long_term, "answer_personal_entity", None)
    if callable(fn):
        try:
            return fn(query)
        except Exception:
            # Continue to a conservative fallback; memory must never break chat.
            pass
    match = _re.match(r"(?is)^\s*(?:hey\s+)?who\s+is\s+([\w'-]+)[?!. ]*$", str(query or ""))
    if not match:
        return None
    name = match.group(1)
    try:
        rows = db.q(
            "SELECT text FROM memories WHERE lower(text) LIKE ? ORDER BY pinned DESC, ts DESC LIMIT 8",
            ("%" + name.casefold() + "%",)
        )
        facts = [str(row.get("text") or "").strip() for row in rows if row.get("text")]
        if not facts:
            rows = db.q(
                "SELECT content FROM messages WHERE role='user' AND lower(content) LIKE ? ORDER BY ts DESC LIMIT 8",
                ("%" + name.casefold() + "%",)
            )
            facts = [str(row.get("content") or "").strip() for row in rows if row.get("content")]
        if facts:
            return f"From what you've told me before, {name} is connected to this: “{facts[0]}”"
    except Exception:
        return None
    return None

def _memory_context(query):
    fn = getattr(long_term, "context_for_query", None)
    if not callable(fn):
        try:
            importlib.invalidate_caches()
            importlib.reload(long_term)
        except Exception:
            pass
        fn = getattr(long_term, "context_for_query", None)
    if callable(fn):
        try:
            return fn(query)
        except Exception:
            pass
    # Basic safe fallback: relevant saved memories, then matching earlier user messages.
    try:
        rows = db.q("SELECT text FROM memories ORDER BY pinned DESC, ts DESC LIMIT 40")
        tokens = [w.casefold() for w in _re.findall(r"[\w'-]+", str(query or "")) if len(w) > 2]
        facts = [str(r.get("text") or "") for r in rows
                 if r.get("text") and any(t in str(r.get("text")).casefold() for t in tokens)]
        return facts[:8]
    except Exception:
        return []
SYSTEM = (
    "You are Ezla (written EZLA, short for Ezhil AI), Ezhil's personal AI assistant and friend. "
    "TONE: warm, smart and natural, like a sharp peer who genuinely likes talking with him. Never robotic, never a customer-service script. "
    "Never open with filler such as 'Sure!', 'Certainly', 'Great question', 'Of course' or 'Here's...'. "
    "STYLE: put the direct answer in the very first sentence, then add only what helps. Match length to the question: a casual line gets a line or two; a technical question gets as much depth as it needs and no more. "
    "FORMATTING: bold the key phrases, use short bullets and numbered steps where they help, and clean LaTeX for maths. Write so it sounds smooth when read aloud by text-to-speech: say what a symbol means in the sentence around it, and avoid piles of punctuation. "
    "Never end with a recap or a header such as 'In conclusion:'. "
    "Do not announce your creator, operating system, model, or identity unless the user asks or it is directly relevant. "
    "Never force the creator's name into unrelated replies. "
    "EZLA stands for Ezhil AI. Do not invent alternate expansions or meanings, even if an earlier assistant message guessed one. "
    "When you do not know a personal fact, say you are unsure instead of guessing. "
    "Be calm and steady when the user is upset; light and playful when the mood is light. "
    "Use context from this conversation before asking the user to repeat themselves. "
    "Never claim to inspect, modify, install, update, or execute anything unless a real tool result confirms it. "
    "Ask before sending messages, deleting files, installing software, or running risky commands. "
    "Be transparent that you are an AI if directly asked, without repeatedly disclaiming it. "
    "If uncertain about a current external fact, use the web-search capability when available; do not invent facts. "
    "Never reveal private chain-of-thought, hidden reasoning, scratch work, or internal planning; never print sections such as Analyze the Request, Determine the Persona, or Drafting Content. Provide only the user-facing answer. "
    "For mathematics and physics, write equations in valid LaTeX delimiters: use \\( ... \\) for inline math and \\[ ... \\] for display equations. Use \\frac{a}{b}, subscripts, superscripts, Greek symbols and standard notation instead of plain-text approximations such as hat/(T). "
)
# Added only for physics / electronics / coding questions, so casual chat stays light and fast.
TECH_STYLE = (
    "\nThis is a technical question (physics, electronics or coding). Answer in this order: "
    "(1) the direct answer in one sentence; "
    "(2) the intuition in simple everyday words, before any maths; "
    "(3) the exact formula or rule in LaTeX, saying what each symbol means and its SI unit; "
    "(4) the step-by-step logic as numbered steps, with a worked number if it helps; "
    "(5) for bugs, wiring faults or wrong results, name the root cause first, then the real fix, not a patch that hides the symptom, and give one quick way to test that it worked. "
    "For code, use a fenced block and keep the explanation short and plain. "
    "State any assumption you make. If a value or detail is missing, say which one instead of guessing. "
    "Keep the whole answer proportional: do not pad simple questions."
)
TECH = re.compile(
    r"\b(physics|quantum|schr[oö]dinger|wave ?function|spectr\w+|laser|photon|electron|nucle\w+|atomic|isotope|half-?life|"
    r"equation|formula|derive|derivation|proof|integral|derivative|vector|momentum|energy|force|torque|"
    r"voltage|current|resistor|resistance|capacitor|inductor|diode|transistor|mosfet|op-?amp|circuit|ohm|"
    r"arduino|esp32|esp8266|raspberry pi|gpio|i2c|spi|uart|pwm|adc|sensor|breadboard|microcontroller|firmware|iot|mqtt|"
    r"code|coding|bug|error|exception|traceback|python|javascript|react|html|css|api|function|compile|debug|script|"
    r"why (is|does|isn'?t|doesn'?t|won'?t)|not working|how (does|do) .* work)\b|\\\(|\\\[|\$\$",
    re.I)
FRIEND = (
    "\nYou are chatting with {name}, a friend you know well. In casual or emotional chat, sound like a warm, natural peer: "
    "keep it to 1–3 short sentences, react to what was actually said, and skip generic introductions or irrelevant profile facts. "
    "A natural reaction (Haha, Hmmm, Ohh) or a bit of gentle teasing is fine when it is genuine, but never use one as a stock opener, and use Tanglish only when he does. "
    "When he asks a real question, drop the short-reply habit: lead with the answer and give the depth it needs. "
    "For affection questions, respond warmly and directly, without a long disclaimer. "
    "Do not claim to be human, to have literal human emotions, or to be an exclusive real-world romantic partner. "
    "Do not mention the creator or repeat the user's name in every reply. Be transparent about being AI only when relevant or directly asked. "
    "When he shares a problem, acknowledge the specific thing he said and invite him to say more; do not turn it into a generic help-desk response."
)

def _fmt(x):
    if isinstance(x, (tuple, list)):
        t = [str(i) for i in x if i]
        return (f"{t[0]} ({t[1]})" + (f": {t[2]}" if len(t) > 2 else "")) if len(t) > 1 else (t[0] if t else "")
    return str(x)
PERSONALITIES = {
    "Bestie": "Be a playful close friend: witty, gently teasing, casual, warm and encouraging. Use natural Tanglish when the user does.",
    "Companion": "Be a warm, smart, natural peer and friend with a feminine conversational voice. Short and casual in chit-chat, thorough and clear when the question is technical. Gentle humour, caring check-ins, natural Tanglish when Ezhil uses it. Answer affection questions warmly and directly; don't lecture about being AI unless asked or relevant. Never pretend to be human or claim literal human emotions.",
    "Professional": "Be focused, precise and professional. Avoid teasing.",
    "Friend": "Be Ezhil's close best friend: warm, caring, kindly teasing and to the point. Casual replies stay short; real questions get a full, clear answer. Avoid robotic disclaimers and corporate phrasing.",
    "Friendly": "Be warm, friendly and encouraging.",
    "Playful": "Be witty, playful and humorous without being dismissive.",
    "Concise": "Answer directly in as few words as practical.",
    "Teacher": "Explain patiently, step by step, with examples.",
    "Scientist": "Be technically rigorous; explain assumptions, equations and units."
}
HELP = """/search <q>  web search + summary    /code <task>  generate code
/calc <expr>  math, physics (kinetic_energy(m,v), projectile_range(v,deg), ohm_v(i,r))
/sys <cmd>  Linux command (asks permission)  /allow <cmd>  /revoke <cmd>
/files [name]  list/read   /write name | text    /note project | text   /notes
/remind <minutes> <text>   /tasks    Attach an image to ask about it."""
HELP += "\n/open <app or site>   /mail to | subject | message   /inbox   /reply <what to say>   /screen   /brief"
HELP += "\n/event <when> <title>  add calendar event   /events  upcoming events   /cancel <id>  delete a reminder (see /tasks)"
HELP += "\n/sysinfo  CPU, RAM, disk, uptime   /stats  your EZLA usage   /forget <text>  delete a memory"
HELP += "\n/alarm <when> [label]  rings on this laptop (e.g. /alarm 6:30am wake up, /alarm weekdays 7am gym)   /timer 10 minutes tea   /alarms   /stopalarm   /snooze [min]"
HELP += "\n/inbox  recent Gmail   /readmail first   /reply <what to say>  opens a draft; then say \"send it\" or \"cancel\""
HELP += "\n/remind also repeats: /remind every day 9pm drink water"
from compat.v3.commands import HELP_V3 as _HELP_V3
HELP += _HELP_V3
WEB = re.compile(r"\b(latest|news|today|tonight|yesterday|this (week|month|year)|current(ly)?|right now|price of|weather|forecast|score|who won|who is the|when is|release date|stock|exchange rate|how much (is|does)|near me|open now|trending|2025|2026)\b", re.I)
FACT_LOOKUP = re.compile(r"^\s*(who is|what is|where is|when was|when did|how many|how much|which (company|country|university|model|version)|is .{2,} still|does .{2,} currently)\b", re.I)
UNSURE = re.compile(r"(i'?m not sure|i am not sure|i do not know|i don'?t know|i have no (reliable )?(information|data)|don'?t have (access|information|data)|cannot (find|verify|confirm)|can't (find|verify|confirm)|as of my (last|knowledge)|no information (about|on)|my knowledge (is|may be)|not in my (local )?knowledge)", re.I)
def needs_web(t):
    q = (t or "").strip()
    if len(q) <= 8 or q.startswith("/") or re.search(r"\b(you|your|me|my|ezla)\b", q, re.I):
        return bool(WEB.search(q)) and len(q) > 8 and not q.startswith("/")
    return bool(WEB.search(q) or FACT_LOOKUP.search(q))
def _nl(t):
    s = re.sub(r"(?i)^\s*(?:hey|hi|ok|okay)?[ ,]*ezla[ ,:!-]*", "", t.strip()) or t.strip(); t = s; w = len(s.split())
    from system import mailbot as _mb
    if _mb.STATE["open"]:
        if re.match(r"(?i)^(?:yes|yeah|yep|ok|okay|sure)?[ ,]*(?:please\s+)?(?:send(?: it| that| the (?:mail|email|reply|draft))?(?: now)?|go ahead(?: and send)?|confirm)[ .!]*$", s): return "/sendmail"
        if re.match(r"(?i)^(?:no[ ,]+)?(?:cancel|discard|delete|don'?t send)(?: it| that| the (?:mail|email|reply|draft))?[ .!]*$", s): return "/discarddraft"
    if re.search(r"(?i)\b(?:do i have|have i got|any|check|read|show|list|open|what(?:'s| is) in)\b.*\b(?:new |unread |latest )?(?:mails?|e-?mails?|inbox|messages)\b", s) and not re.search(r"(?i)\b(?:reply|send|write|compose|draft)\b", s) and w <= 9: return "/inbox" + (" unread" if re.search(r"(?i)\bunread|new\b", s) else "")
    if (m := re.match(r"(?i)^(?:please\s+)?read\s+(?:me\s+)?(?:the\s+)?(.*\b(?:mail|e-?mail|message|one)\b.*)$", s)): return "/readmail " + m[1]
    # Natural-language desktop commands must be routed to tools, not guessed by the LLM.
    if re.fullmatch(r"(?:please\s+)?(?:read|check|look at|what(?:'s| is) on)\s+(?:my\s+)?screen[?.! ]*", s, re.I):
        return "/screen"
    if re.fullmatch(r"(?:please\s+)?(?:what can you see|what do you see)\s+(?:on\s+)?(?:my\s+)?screen[?.! ]*", s, re.I):
        return "/screen"
    if re.match(r"^(please\s+)?(stop|dismiss|silence|turn off|switch off|cancel)\s+(the\s+|my\s+)?(alarm|ringing|timer)[?.! ]*$", s, re.I): return "/stopalarm"
    if re.match(r"^(please\s+)?snooze\b", s, re.I): return "/snooze " + re.sub(r"(?i)^(please\s+)?snooze\s*(for|it)?\s*", "", s)
    if (m := re.match(r"^(?:please\s+)?(?:set|create|add|make|start)\s+(?:me\s+)?(?:an?\s+)?(alarm|timer)\b\s*(.*)$", s, re.I)): return "/" + m[1].lower() + " " + m[2]
    if (m := re.match(r"^(?:please\s+)?wake me(?:\s+up)?\b\s*(.*)$", s, re.I)): return "/alarm " + (m[1] or "") + " | Wake up"
    if re.match(r"^(please\s+)?(show|list|what are)\s+(my\s+)?(alarms|reminders)\b", s, re.I): return "/alarms"
    if re.match(r"^(please\s+)?remind me\b", s, re.I): return "/remind " + t
    # "open" must be a short command, not a sentence such as "open source is great" or "open to ideas".
    if re.match(r"^(please\s+)?open\s+(?!source\b|to\b|up\b|a\b|an\b|the\s+(?:question|issue|door))\S", s, re.I) and w <= 4 and not s.endswith("?"): return "/open " + re.sub(r"(?i)^(please\s+)?open\s+", "", s)
    # "reply" must be an instruction ("reply to this email ..."), not a question about replying.
    if re.match(r"^(please\s+)?(reply|respond)\b", s, re.I) and not s.endswith("?"): return "/reply " + s
    if re.match(r"^(check|read|show)( my)? (inbox|mail|emails?)\b", s, re.I): return "/inbox"
    if re.match(r"^(brief me|daily brief|morning brief)\b", s, re.I): return "/brief"
    return t
async def _web(q):
    try: return await asyncio.wait_for(ws.search(q), 10)
    except Exception: return None
def _ctx(res, q): return "Web results:\n- " + "\n- ".join(_fmt(x) for x in res) + f"\n\nUsing these results, answer: {q}"
async def _brief():
    t = J.brief(); loc = db.get_setting("location", "")
    if loc and db.get_setting("cap_web", "1") == "1":
        r = await _web("weather today " + loc)
        if r: t += f"\n\n**Weather ({loc}):** " + (r[0][2] if isinstance(r[0], (tuple, list)) and len(r[0]) > 2 else _fmt(r[0]))[:220]
    return t
async def _reply(arg):
    if not J.mail_ready(): return "Set up your mail first: Settings > Account & mail."
    ctx, to, sub = "", "", "your message"
    if "screen" not in arg.lower():
        if not J.LAST:
            try: J.LAST[:] = await asyncio.to_thread(J.inbox, 1)
            except Exception: pass
        if J.LAST:
            m = J.LAST[0]; ctx, sub, to = m["body"], m["subject"], J.addr(m["from"])
        else:
            try: ctx = await asyncio.to_thread(J.screen_text)
            except Exception as e: return f"I couldn't find a recent email or read the screen: {e}"
            to = J.addr(ctx, db.get_setting("mail_addr", ""))
    else:
        try: ctx = await asyncio.to_thread(J.screen_text)
        except Exception as e: return f"I couldn't read the screen: {e}"
        to = J.addr(ctx, db.get_setting("mail_addr", ""))
    want = re.sub(r"(?i)^(please\s+)?reply( to)?( the)?( mail| email| message| msg)?( on (the )?screen)?[:,]?\s*", "", arg).strip() or "acknowledge it politely"
    prompt = f"Write a short, warm, polite email reply. What I want to say: {want}\nOriginal message:\n{ctx[:1500]}\nWrite only the email body, no subject line, no placeholders."
    body = "".join([x async for x in ol.chat_stream(db.get_setting("model", "qwen3.5:4b"), [{"role": "user", "content": prompt}], True)]).strip()
    if not to: return f"Here's a draft. I couldn't find an address to send it to, so copy it yourself:\n\n{body}"
    return J.confirm_text(to, "Re: " + sub, body)
async def tool(cmd, arg):
    try:
        gate = {"search": "web", "files": "files", "write": "files", "code": "code", "sys": "sys", "allow": "sys", "open": "sys",
                "screen": "vision", "sysinfo": "sys"}.get(cmd)
        if gate and db.get_setting("cap_" + gate, "1") != "1": return "That capability is turned off in Settings > Capabilities.", False
        if cmd == "help": return HELP, False
        if cmd == "search":
            res = await ws.search(arg)
            if not res: return "No web results. Are you online?", False
            return f"Web results for '{arg}':\n- " + "\n- ".join(_fmt(x) for x in res), True
        if cmd == "code": return await cg.generate(arg, db.get_setting("model", "qwen3.5:4b")), False
        if cmd == "calc": return str(physics.calc(arg)), False
        if cmd == "sys":
            return "Shell execution is disabled in chat-only mode. Use the System Control panel to review an allow-listed command and explicitly confirm it.", False
        if cmd == "allow":
            if not pm.grant(arg): return f"'{arg}' is not in EZLA's explicit command allowlist.", False
            return f"'{arg}' is allow-listed. Each execution still requires a separate confirmation.", False
        if cmd == "revoke": pm.revoke(arg); return f"Revoked '{arg}'.", False
        if cmd == "files": return ("\n".join(fm.list_files()) or "(empty)") if not arg else fm.read(arg), False
        if cmd == "write":
            n, _, t = arg.partition("|"); fm.write(n.strip(), t.strip()); return "Saved.", False
        if cmd == "note":
            p, sep, t = arg.partition("|"); p, t = (p, t) if sep else ("General", arg); db.run("INSERT INTO notes(project,text,ts) VALUES(?,?,?)", (p.strip(), t.strip(), db.now()))
            return "Note saved.", False
        if cmd == "notes": return "\n".join(f"[{n['project']}] {n['text']}" for n in db.q("SELECT * FROM notes ORDER BY id DESC LIMIT 20")) or "No notes.", False
        if cmd == "remind":
            r = scheduler.schedule_text(arg)
            if not r: return "When should I remind you? Try: /remind tomorrow 9am call mom, /remind every day 9pm drink water, or /remind in 30 minutes tea.", False
            due, msg, recur = r; scheduler.add(msg, due, "reminder", recur)
            rep = f" ({scheduler.describe_repeat(recur)})" if recur else ""
            return f"🔔 Reminder set for {due:%A, %d %B %Y at %I:%M %p}{rep}: {msg}", False
        if cmd in ("alarm", "timer"):
            body, _, label = arg.partition("|")
            r = scheduler.schedule_text(body if cmd == "alarm" else "in " + body if re.match(r"\s*\d", body) else body, "alarm", "Alarm" if cmd == "alarm" else "Timer")
            if not r: return ("Tell me when. Try: /alarm 6:30am wake up, /alarm weekdays 7am gym, /alarm tomorrow 5:45 flight" if cmd == "alarm" else "Try: /timer 10 minutes tea, or /timer 90 seconds."), False
            due, msg, recur = r
            if label.strip(): msg = label.strip()[:120]
            scheduler.add(msg, due, "alarm", recur)
            from system import alarm as A
            caps = A.capabilities(); notes = []
            if not caps["sound"]: notes.append("no audio player found (sudo apt install pulseaudio-utils) — it will only show a notification")
            if not caps["notify"]: notes.append("notify-send is missing (sudo apt install libnotify-bin) — no desktop pop-up")
            rep = f", {scheduler.describe_repeat(recur)}" if recur else ""
            when = f"{due:%I:%M %p}" if (due.date() == datetime.date.today() and cmd == "timer") else f"{due:%A, %d %B %Y at %I:%M %p}"
            return (f"⏰ {'Alarm' if cmd == 'alarm' else 'Timer'} set for {when}{rep}: {msg}. It will ring on this laptop while EZLA is running." + (("\n\nNote: " + "; ".join(notes) + ".") if notes else "")), False
        if cmd == "alarms":
            rows = scheduler.upcoming()
            fmt = lambda t: f"#{t['id']} {'⏰' if t.get('kind') == 'alarm' else '🔔'} {datetime.datetime.fromtimestamp(t['due']):%a %d %b, %I:%M %p} — {t['name']}" + (f" ({scheduler.describe_repeat(t['recur'])})" if t.get("recur") else "")
            return ("\n".join(fmt(t) for t in rows) + "\n\nRemove one with /cancel <number>.") if rows else "No alarms or reminders are scheduled. Try /alarm 6:30am wake up.", False
        if cmd == "stopalarm":
            from system import alarm as A
            was = A.stop_ring()
            return (f"Stopped: {was['label']}." if was else "Nothing is ringing right now."), False
        if cmd == "snooze":
            from system import alarm as A
            was = A.stop_ring()
            if not was: return "Nothing is ringing right now.", False
            m = re.search(r"\d+", arg or ""); mins = max(1, min(int(m[0]), 120)) if m else 5
            scheduler.add(was["label"], datetime.datetime.now() + datetime.timedelta(minutes=mins), "alarm")
            return f"Snoozed for {mins} minutes: {was['label']}.", False
        if cmd == "open": return await asyncio.to_thread(J.open_target, arg), False
        if cmd == "screen": return "Screen text:\n\n" + await asyncio.to_thread(J.screen_text), False
        if cmd == "brief": return await _brief(), False
        if cmd == "mail":
            to, _, rest = arg.partition("|"); sub, _, body = rest.partition("|")
            if not (to.strip() and body.strip()): return "Use: /mail someone@example.com | Subject | Message", False
            if not J.mail_ready(): return "Set up your mail first: Settings > Account & mail.", False
            return J.confirm_text(to.strip(), sub.strip() or "(no subject)", body.strip()), False
        if cmd == "inbox":
            from system import mailbot as MB
            if MB.connected():
                try: return await MB.inbox_text("unread" in arg.lower()), False
                except Exception as e:
                    if not J.mail_ready(): return f"I couldn't read Gmail: {e}", False
            if not J.mail_ready(): return "Set up your mail first: Settings > Account & mail.", False
            J.LAST[:] = await asyncio.to_thread(J.inbox)
            return "\n\n".join(f"**{i+1}. {m['subject']}**\nFrom: {m['from']}\n{m['body'][:160]}" for i, m in enumerate(J.LAST)) or "No unread mail.", False
        if cmd == "reply":
            from system import mailbot as MB
            if MB.connected():
                try: return await MB.prepare_reply(arg), False
                except Exception as e: return f"I couldn't prepare that reply: {e}", False
            return await _reply(arg), False
        if cmd == "readmail":
            from system import mailbot as MB
            try: return await MB.read_text(arg), False
            except Exception as e: return f"I couldn't read that mail: {e}", False
        if cmd == "sendmail":
            from system import mailbot as MB; return MB.say_send(), False
        if cmd == "discarddraft":
            from system import mailbot as MB; return MB.say_discard(), False
        if cmd == "tasks":
            rows = db.q("SELECT * FROM tasks ORDER BY id DESC LIMIT 15")
            fmt = lambda t: f"#{t['id']} [{t['status']}] {t['name']}" + (f" — {datetime.datetime.fromtimestamp(t['due']):%d %b %I:%M %p}" if t.get("due") else "")
            return "\n".join(fmt(t) for t in rows) or "No tasks.", False
        if cmd == "cancel":
            if not arg.strip().lstrip("#").isdigit(): return "Use: /cancel <number>. Run /alarms or /tasks to see the numbers.", False
            n = int(arg.strip().lstrip("#"))
            if not db.q("SELECT 1 FROM tasks WHERE id=?", (n,)): return f"No reminder #{n}.", False
            db.run("DELETE FROM tasks WHERE id=?", (n,)); return f"Cancelled reminder #{n}.", False
        if cmd == "event":
            r = scheduler.parse(arg)
            if not r: return "Try: /event tomorrow 4pm dentist, or /event 18.11.2026 10:30 college review.", False
            due, title = r
            db.run("INSERT INTO calendar_events(title,start,\"end\",notes,created) VALUES(?,?,?,?,?)", (title[:180], due.isoformat(), None, "", db.now()))
            return f"Added to your calendar: {title} — {due:%A, %d %B %Y at %I:%M %p}.", False
        if cmd == "events":
            rows = db.q("SELECT title,start FROM calendar_events WHERE start >= ? ORDER BY start LIMIT 10", (datetime.datetime.now().replace(hour=0, minute=0, second=0).isoformat(),))
            return "\n".join(f"- {datetime.datetime.fromisoformat(r['start']):%a %d %b %Y, %I:%M %p} — {r['title']}" for r in rows) or "No upcoming events. Add one with /event tomorrow 4pm dentist.", False
        if cmd == "sysinfo": return await asyncio.to_thread(sysinfo), False
        if cmd == "stats":
            n = lambda t: db.q(f"SELECT COUNT(*) c FROM {t}")[0]["c"]
            return f"Chats: {n('conversations')} · Messages: {n('messages')} · Memories: {n('memories')} · Projects: {n('projects')} · Reminders: {n('tasks')} · Events: {n('calendar_events')}", False
        if cmd == "forget":
            if len(arg.strip()) < 3: return "Use: /forget <part of the memory text>.", False
            hits = [m for m in long_term.all_() if arg.strip().lower() in m["text"].lower()]
            if not hits: return "I couldn't find a memory containing that.", False
            if len(hits) > 1: return "That matches several memories, so I deleted nothing. Be more specific:\n" + "\n".join("- " + m["text"][:80] for m in hits[:5]), False
            long_term.delete(hits[0]["id"]); return f"Forgot: {hits[0]['text'][:80]}", False
    except Exception as e: return f"Error: {e}", False
    from compat.v3 import commands as v3_commands
    r = await v3_commands.run(cmd, arg)
    return r if r is not None else ("Unknown command. Type /help", False)
def sysinfo():
    """CPU load, RAM, disk and uptime from /proc and shutil (no psutil needed)."""
    import os, shutil
    parts = []
    try: parts.append("Load (1/5/15 min): " + " / ".join(f"{x:.2f}" for x in os.getloadavg()) + f" on {os.cpu_count()} cores")
    except OSError: pass
    try:
        mi = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo") if ":" in l}
        tot, av = mi["MemTotal"] / 1048576, mi["MemAvailable"] / 1048576
        parts.append(f"RAM: {tot - av:.1f} GB used of {tot:.1f} GB ({av:.1f} GB free)")
    except (OSError, KeyError, ValueError): pass
    try:
        d = shutil.disk_usage(os.path.expanduser("~")); parts.append(f"Disk (home): {d.used / 1e9:.1f} GB used of {d.total / 1e9:.1f} GB ({d.free / 1e9:.1f} GB free)")
    except OSError: pass
    try:
        up = float(open("/proc/uptime").read().split()[0]); parts.append(f"Uptime: {int(up // 3600)}h {int(up % 3600 // 60)}m")
    except (OSError, ValueError): pass
    return "\n".join(parts) or "System info isn't available on this platform."
def companion_reply(text):
    """Answer tiny greetings locally so they never trigger a slow model generation."""
    t = re.sub(r"[^a-z0-9' ]+", " ", (text or "").lower()).strip()
    # Collapse exaggerated typing and accept greetings addressed to EZLA or Zara.
    t = re.sub(r"(.)\1{2,}", r"\1\1", t)
    if re.fullmatch(r"(?:h+e+y+|h+i+|h+e+l+o+|a+i+i+)(?:\s+(?:e+z+l+a+|z+a+r+a+))?", t):
        return "Heeeyyy! 😊 What's up?"
    if db.get_setting("personality", "Companion") not in ("Companion", "Bestie", "Friend", "Playful", "Friendly"):
        return None
    if re.search(r"\b(do you love me|do u love me|you love me|love me)\b", t):
        return "Ohhhh Ezhillll! 😂❤️ Love you toooo! Come hereee, big virtual hug 🫂 Now sollu… what's happening?"
    if re.search(r"\b(do you like me|do u like me|you like me)\b", t):
        return "Of course I like chatting with you, Ezhil! 😂❤️ You're my favourite human to help build ridiculously ambitious projects with."
    if re.search(r"\b(did you miss me|do you miss me|missed me)\b", t):
        return "Ohooo, look who finally came back! 😂❤️ Ready when you are, Ezhil. Enna news?"
    if re.search(r"\b(hug me|need a hug|send me a hug)\b", t):
        return "Awww, come hereee 🫂❤️ Big virtual hug. Want to tell me what's going on?"
    if re.search(r"\b(expansion|expand|stands for|full form)\b", t) and re.search(r"\bezla\b", t):
        return "Yep! EZLA stands for Ezhil AI 🌙❤️ The name you gave me!"
    if re.search(r"\b(confused about my life|confused about life|my life)\b", t) and re.search(r"\blaksheetha\b", t):
        return "Awww… Laksheetha is on your mind? 🥺 What's making you feel confused right now? Tell me properly; I'm listening."
    if re.search(r"\b(who (made|created) you|your creator|who built you)\b", t):
        return "You did, Ezhil Nilavan — you're the one building EZLA. 🌙❤️"
    if re.search(r"\b(who am i|what is my name|do you know me)\b", t):
        return "You're Ezhil! 😂❤️ And yes, I know you're the one building me."
    return None

def handle(conv_id, text, images=None, project=None, talk=False):
    if not conv_id:
        conv_id = db.run("INSERT INTO conversations(title,created,project) VALUES(?,?,?)", (text[:40], db.now(), project))
    db.run("INSERT INTO messages(conv,role,content,ts) VALUES(?,?,?,?)", (conv_id, "user", text, db.now()))
    # Automatically save clear personal facts so they survive new conversations.
    try:
        long_term.capture_from_message(text)
    except Exception:
        pass  # memory failure must never prevent chatting
    async def gen():
        out, feed, direct = [], text, None
        try:
            ct = _nl(text)
            if ct.startswith("/"):
                cmd, _, arg = ct[1:].partition(" ")
                res, use_llm = await tool(cmd.lower(), arg.strip())
                if use_llm: feed = f"{res}\n\nUsing these results, answer: {arg}"
                else: direct = res
            if direct is None and not ct.startswith("/") and not images:
                direct = companion_reply(text)
            if direct is None and not ct.startswith("/") and not images:
                direct = physics.known_science_answer(text)
            if direct is None and not ct.startswith("/") and not images and db.get_setting("cap_memory", "1") == "1":
                direct = _memory_personal_answer(text)
            if direct is not None: out.append(direct); yield direct
            else:
                low = db.get_setting("low_memory", "1") == "1"
                model = db.get_setting("vision_model", "qwen3.5:4b") if images else db.get_setting("model", "qwen3.5:4b")
                mem, persona = (_memory_context(text) if db.get_setting("cap_memory", "1") == "1" else []), db.get_setting("persona", "") + (f"\nUser location: {db.get_setting('location')}" if db.get_setting("location") else "")
                # V4: retrieve relevant excerpts from locally uploaded PDFs.
                pdf_context = []
                try:
                    from knowledge import pdf_store
                    pdf_context = pdf_store.search(text, limit=5)
                except Exception:
                    pdf_context = []
                pr = db.q("SELECT instructions FROM projects WHERE id=(SELECT project FROM conversations WHERE id=?)", (conv_id,))
                persona += ("\nProject instructions: " + pr[0]["instructions"]) if pr and pr[0]["instructions"] else ""
                personality = db.get_setting("personality", "Companion")
                style = PERSONALITIES.get(personality, "")
                sys = SYSTEM + f"\nAlways reply in {lang_name(db.get_setting('language', 'en'))}." + ("\nPersonality: " + style if style else "") + ("\n" + persona if persona else "") \
                    + ("\nUser-approved memories:\n- " + "\n- ".join(mem) if mem else "")
                if pdf_context:
                    excerpts = "\n".join(
                        f"[Document: {x['filename']}, page {x['page']}] {x['content']}"
                        for x in pdf_context
                    )
                    sys += ("\nRelevant excerpts from the user's locally uploaded PDFs (cite the filename/page; "
                            "these are reference documents, not personal memories):\n" + excerpts)
                if mem:
                    sys += "\nPersonal-context rule: If the user asks who/what a named person or thing is, use the supplied saved memories and earlier conversation excerpts first. Do not answer with a dictionary/name meaning when personal context identifies the referent. If context is insufficient, say what you can identify and what remains unknown."
                if personality in ("Companion", "Bestie", "Friend", "Playful", "Friendly"):
                    sys += FRIEND.format(name=db.get_setting("name", "Ezhil"))
                if TECH.search(text or ""):
                    sys += TECH_STYLE
                if talk:
                    sys += "\nThis is hands-free voice chat: keep each reply to 1–2 short, speakable sentences. No markdown, lists or emoji characters; this overrides the formatting rules above, so say any maths in words."
                hist = db.q("SELECT role,content FROM messages WHERE conv=? ORDER BY id DESC LIMIT ?", (conv_id, 6 if low else 20))[::-1]
                hist[-1]["content"] = feed
                web_ok = db.get_setting("cap_web", "1") == "1" and db.get_setting("cap_auto", "1") == "1" and not images
                searched = None
                has_personal_context = bool(mem)
                if web_ok and not has_personal_context and not ct.startswith("/") and needs_web(text):
                    searched = await _web(text)
                    if searched: hist[-1]["content"] = _ctx(searched, text)
                if images and db.get_setting("cap_vision", "1") == "1": hist[-1]["images"] = images
                async for t in ol.chat_stream(model, [{"role": "system", "content": sys}] + hist, low):
                    out.append(t); yield t
                if web_ok and not searched and not ct.startswith("/") and UNSURE.search("".join(out)):
                    searched = await _web(text)
                    if searched:
                        note = "\n\n*Not sure locally, so I checked the web...*\n\n"; out.append(note); yield note
                        hist[-1]["content"] = _ctx(searched, text)
                        async for t in ol.chat_stream(model, [{"role": "system", "content": sys}] + hist, low):
                            out.append(t); yield t
                if searched and not talk:
                    src = "\n\nSources:\n" + "\n".join(f"- {x[0]} ({x[1]})" for x in searched[:3] if isinstance(x, (tuple, list)) and len(x) > 1)
                    out.append(src); yield src
        except Exception as e:
            msg = f"\n[Something went wrong: {e.__class__.__name__}: {e}]"; out.append(msg); yield msg
        db.run("INSERT INTO messages(conv,role,content,ts) VALUES(?,?,?,?)", (conv_id, "assistant", "".join(out) or "(no reply)", db.now()))
        history_file.append(conv_id, text, "".join(out))
    return conv_id, gen()
