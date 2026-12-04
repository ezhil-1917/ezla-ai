import sys, os, tempfile, importlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

def test_memory_deduplicates_and_updates():
    from memory import long_term
    from memory import database as db
    db.run("DELETE FROM memories")
    first = long_term.add("User prefers concise replies", "Preferences")
    second = long_term.add("  user PREFERS concise replies  ", "Preferences")
    assert first == second
    assert len(long_term.all_()) == 1
    long_term.update(first, pinned=True)
    assert long_term.all_()[0]["pinned"] == 1
    long_term.update(first, category="Style")
    assert long_term.all_()[0]["category"] == "Style"
    long_term.delete(first)

def test_memory_relevance_and_pinned_first():
    from memory import long_term
    from memory import database as db
    db.run("DELETE FROM memories")
    a = long_term.add("Favourite subject is quantum physics")
    b = long_term.add("Lives in a shared student room")
    long_term.update(b, pinned=True)
    got = long_term.relevant("Explain quantum mechanics")
    assert got[0] == "Lives in a shared student room"
    assert "Favourite subject is quantum physics" in got
    db.run("DELETE FROM memories")

def test_backup_restore_deduplicates_per_conversation(tmp_path, monkeypatch):
    from memory import database as db
    from memory import history_file as hf
    db.run("DELETE FROM messages"); db.run("DELETE FROM conversations")
    c1 = db.run("INSERT INTO conversations(title,created) VALUES(?,?)", ("A", 100))
    c2 = db.run("INSERT INTO conversations(title,created) VALUES(?,?)", ("B", 100))
    rows = [
        {"conv":c1,"title":"A","role":"user","content":"same text","ts":101},
        {"conv":c2,"title":"B","role":"user","content":"same text","ts":101},
        {"conv":c1,"title":"A","role":"user","content":"same text","ts":101},
    ]
    hf.JL.write_text("\n".join(__import__("json").dumps(x) for x in rows)+"\n", encoding="utf-8")
    assert hf.restore() == 2
    assert db.q("SELECT COUNT(*) c FROM messages")[0]["c"] == 2
    assert hf.restore() == 0
    db.run("DELETE FROM messages"); db.run("DELETE FROM conversations")

def test_backup_ignores_truncated_jsonl_line():
    from memory import history_file as hf
    original = hf.JL.read_text(encoding="utf-8") if hf.JL.exists() else None
    try:
        hf.JL.write_text('{"role":"user","content":"ok","conv":1,"ts":1}\n{"broken":', encoding="utf-8")
        assert len(hf._read_rows()) == 1
    finally:
        if original is None: hf.JL.unlink(missing_ok=True)
        else: hf.JL.write_text(original, encoding="utf-8")

def test_auto_capture_and_entity_history_fallback():
    from memory import long_term
    from memory import database as db
    db.run("DELETE FROM memories"); db.run("DELETE FROM messages")
    long_term.capture_from_message("I love Laksheetha")
    assert any("Laksheetha" in m["text"] for m in long_term.all_())
    db.run("DELETE FROM memories")
    db.run("INSERT INTO messages(conv,role,content,ts) VALUES(?,?,?,?)", (1, "user", "Laksheetha is my one-sided love since July 2023.", 10))
    ctx = long_term.context_for_query("Who is Laksheetha?")
    assert any("Laksheetha is my one-sided love" in x for x in ctx)
    db.run("DELETE FROM messages"); db.run("DELETE FROM memories")

def test_explicit_remember_capture():
    from memory import long_term
    from memory import database as db
    db.run("DELETE FROM memories")
    long_term.capture_from_message("Please remember that my favourite subject is quantum mechanics.")
    assert any("favourite subject is quantum mechanics" in m["text"].lower() for m in long_term.all_())
    db.run("DELETE FROM memories")

def test_ehrenfest_science_guard_is_correct():
    from science.physics import known_science_answer
    answer = known_science_answer("Explain the Ehrenfest theorem")
    assert answer and "quantum mechanics" in answer
    assert "time-reversal invariance" in answer
    assert "\\frac{d\\langle x\\rangle}{dt}" in answer
    assert known_science_answer("Explain Newton's laws") is None

def test_personal_who_is_answer_uses_user_history_not_dictionary():
    from memory import long_term
    from memory import database as db
    db.run("DELETE FROM memories"); db.run("DELETE FROM messages")
    db.run("INSERT INTO messages(conv,role,content,ts) VALUES(?,?,?,?)", (1, "user", "Laksheetha is my one-sided love since July 2023.", 10))
    answer = long_term.answer_personal_entity("Who is Laksheetha?")
    assert answer and "one-sided love" in answer
    db.run("DELETE FROM messages")
