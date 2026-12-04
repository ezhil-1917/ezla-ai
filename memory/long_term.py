"""Reliable local memory store: deduplication, ranking, pinning and safe updates."""
import re
from collections import Counter
from . import database as db

_STOP = set("""a an the and or but if then so to of in on at for from with by about as is are was were be been being it its this that these those i me my mine we our you your yours he she they them their what when where why how do does did can could would should will just very really please tell know think feel like""".split())

def _tokens(value):
    return [w for w in re.findall(r"[\w']+", (value or "").casefold()) if len(w) > 2 and w not in _STOP]

def add(text, category="General"):
    text = str(text or "").strip()[:1000]
    if not text:
        raise ValueError("Memory cannot be empty")
    category = str(category or "General").strip()[:40] or "General"
    # Avoid accumulating the same fact with different casing/spacing.
    rows = db.q("SELECT id,text FROM memories")
    norm = " ".join(text.casefold().split())
    for row in rows:
        if " ".join(row["text"].casefold().split()) == norm:
            db.run("UPDATE memories SET ts=?, category=? WHERE id=?", (db.now(), category, row["id"]))
            return row["id"]
    return db.run("INSERT INTO memories(text,ts,category,pinned) VALUES(?,?,?,0)", (text, db.now(), category))

def all_():
    return db.q("SELECT * FROM memories ORDER BY pinned DESC, ts DESC, id DESC")

def delete(i):
    db.run("DELETE FROM memories WHERE id=?", (int(i),))

def clear():
    db.run("DELETE FROM memories")

def update(i, text=None, pinned=None, category=None):
    i = int(i)
    if not db.q("SELECT id FROM memories WHERE id=?", (i,)):
        raise KeyError("Memory not found")
    if text is not None:
        text = str(text).strip()[:1000]
        if not text: raise ValueError("Memory cannot be empty")
        db.run("UPDATE memories SET text=?,ts=? WHERE id=?", (text, db.now(), i))
    if pinned is not None:
        db.run("UPDATE memories SET pinned=? WHERE id=?", (int(bool(pinned)), i))
    if category is not None:
        db.run("UPDATE memories SET category=? WHERE id=?", (str(category).strip()[:40] or "General", i))

def relevant(query, n=8):
    """Return pinned facts plus query-ranked memories, without noisy one-word matches."""
    rows = all_()
    pinned = [m for m in rows if m.get("pinned")]
    q = set(_tokens(query))
    if not q:
        return [m["text"] for m in pinned[:12]]
    scored = []
    for m in rows:
        if m.get("pinned"): continue
        words = _tokens(m["text"])
        if not words: continue
        counts = Counter(words)
        overlap = q.intersection(counts)
        if not overlap: continue
        # Reward rare/meaningful overlap and exact phrase matches; lightly favour newer facts.
        score = sum(1 + min(counts[w], 2) * .15 for w in overlap) / (len(q) ** .5)
        if " ".join(sorted(q)) and query.casefold().strip() in m["text"].casefold():
            score += 1.5
        scored.append((score, float(m.get("ts") or 0), m["text"]))
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    result = [m["text"] for m in pinned[:12]]
    for _, _, text in scored:
        if text not in result and len(result) < len(pinned[:12]) + max(0, int(n)):
            result.append(text)
    return result


# Conservative, local-only extraction. Store only clear first-person statements or
# explicit remember requests; never infer a relationship from a bare name mention.
def capture_from_message(message):
    raw = str(message or '').strip()
    if not raw or raw.startswith('/') or len(raw) > 1500:
        return None
    text = re.sub(r'\s+', ' ', raw).strip()
    explicit = re.match(r"(?i)^(?:please\s+)?(?:remember|don't forget|dont forget|save this)\s+(?:that\s+)?(.+)$", text)
    if explicit:
        fact = explicit.group(1).strip().rstrip('.!?')
        if len(fact) >= 8:
            return add(fact[:1000], 'Personal')
    # Clear self-referential statements about a named person.
    patterns = [
        (r"(?i)^i\s+love\s+([A-Z][\w'-]+)(?:\s+.*)?$", lambda m: f"User says they love {m.group(1)}."),
        (r"(?i)^i\s+(?:like|miss|admire)\s+([A-Z][\w'-]+)(?:\s+.*)?$", lambda m: f"User says they {text.split()[1].lower()} {m.group(1)}."),
        (r"(?i)^([A-Z][\w'-]+)\s+is\s+my\s+(.+)$", lambda m: f"{m.group(1)} is the user's {m.group(2).rstrip('.!?')} .".replace(' .','.')),
        (r"(?i)^my\s+(.+?)\s+is\s+([A-Z][\w'-]+)[.!?]?$", lambda m: f"User's {m.group(1)} is {m.group(2)}."),
    ]
    for pattern, make in patterns:
        m = re.match(pattern, text)
        if m:
            fact = make(m).strip()
            return add(fact[:1000], 'Personal')
    return None

def context_for_query(query, n=8):
    """Combine ranked saved facts with matching prior user statements.
    Historical chat retrieval is a fallback for older facts that predate auto-save.
    """
    saved = relevant(query, n=n)
    qtokens = _tokens(query)
    # Proper-name candidate: one or more capitalized tokens from the original query.
    names = re.findall(r"\b[A-Z][a-zA-Z'-]{2,}\b", str(query or ''))
    # For lowercase names typed casually, use the remaining meaningful query token.
    if not names and len(qtokens) == 1:
        names = [qtokens[0]]
    history = []
    for name in names[:3]:
        rows = db.q("""SELECT content,ts FROM messages WHERE role='user' AND lower(content) LIKE ?
                     ORDER BY ts DESC LIMIT 8""", ('%' + name.casefold() + '%',))
        for row in rows:
            content = re.sub(r'\s+', ' ', str(row.get('content') or '')).strip()
            if content and content.casefold() != str(query or '').strip().casefold() and len(content) >= 8:
                history.append(content[:500])
    # Preserve newest first and deduplicate without changing the saved-memory order.
    seen = {x.casefold() for x in saved}
    for item in history:
        if item.casefold() not in seen:
            saved.append('Earlier conversation: ' + item)
            seen.add(item.casefold())
        if len(saved) >= max(1, n) + 4:
            break
    return saved

def answer_personal_entity(query):
    """Ground simple 'who is X?' questions directly in the user's own stored context."""
    m = re.match(r"(?is)^\s*(?:hey\s+)?who\s+is\s+([\w'-]+)[?!. ]*$", str(query or ''))
    if not m:
        return None
    name = m.group(1)
    facts = context_for_query(query, n=6)
    matches = [x for x in facts if name.casefold() in x.casefold()]
    if not matches:
        return None
    fact = matches[0].replace('Earlier conversation: ', '').strip()
    return f"From what you've told me before, {name} is connected to this: “{fact}”"
