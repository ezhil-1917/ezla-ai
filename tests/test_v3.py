"""V3 tests: pure-Python, no Ollama, no network. LLM and web calls are faked."""
import asyncio, json, os
from pathlib import Path
from compat.v3 import agents, commands, connectors, docs_index, hardware, llm, presets, skills, tools
from memory import database as db


def run(coro): return asyncio.run(coro)


def test_parse_action_handles_prose_and_fences():
    assert agents.parse_action('Sure!\n```json\n{"tool": "calculator", "args": "2+2"}\n```') == {"tool": "calculator", "args": "2+2"}
    assert agents.parse_action('{"final": "done"}') == {"final": "done"}
    assert agents.parse_action("no json here") is None


def test_model_recommendation_tiers():
    assert hardware.recommend_model({"ram_gb": 4, "vram_gb": 0}) == "qwen3.5:2b"
    assert hardware.recommend_model({"ram_gb": 8, "vram_gb": 0}) == "qwen3.5:4b"
    assert hardware.recommend_model({"ram_gb": 16, "vram_gb": 0}) == "qwen3.5:9b"
    assert hardware.recommend_model({"ram_gb": 32, "vram_gb": 24}) == "qwen3.5:27b"


def test_chunking_keeps_text_and_respects_size():
    text = "\n\n".join(["para %d " % i + "x" * 300 for i in range(10)])
    parts = docs_index.chunk_text(text, 900)
    assert all(len(p) <= 900 for p in parts) and len(parts) > 1


def test_index_and_search_documents():
    folder = Path.home() / "notes_v3"; folder.mkdir(exist_ok=True)
    (folder / "plan.md").write_text("The quarterly launch of Project Aurora is scheduled for March.\n\nBudget is approved.")
    (folder / "other.txt").write_text("Grocery list: apples, rice.")
    r = docs_index.index_path(folder)
    assert r["indexed_files"] == 2
    hits = docs_index.search("when is project aurora launch")
    assert hits and hits[0]["path"].endswith("plan.md")
    assert docs_index.index_path(folder)["indexed_files"] == 0  # unchanged files are skipped


def test_index_refuses_paths_outside_home():
    try: docs_index.index_path("/etc")
    except PermissionError: return
    raise AssertionError("indexing /etc must be refused")


def test_builtin_skills_and_install(tmp_path, monkeypatch):
    names = [s["name"] for s in skills.list_skills()]
    assert {"summarizer", "code-explainer", "research-brief"} <= set(names)
    monkeypatch.setattr(skills, "USER", tmp_path / "user_skills")
    src = tmp_path / "mine"; src.mkdir()
    (src / "SKILL.md").write_text("---\nname: my-skill\ndescription: test skill\n---\nDo the thing.")
    assert skills.install(src)["name"] == "my-skill"
    assert skills.get("my-skill")["instructions"] == "Do the thing."
    bad = tmp_path / "bad"; bad.mkdir(); (bad / "SKILL.md").write_text("---\nname: ../../evil\n---\nx")
    try: skills.install(bad)
    except ValueError: pass
    else: raise AssertionError("path-traversal skill name must be rejected")
    try: skills.remove("summarizer")
    except KeyError: pass
    else: raise AssertionError("built-in skills cannot be removed")
    skills.remove("my-skill"); assert skills.get("my-skill") is None


def test_skill_run_uses_instructions(monkeypatch):
    seen = {}
    async def fake(messages, model=None, low=None): seen["sys"] = messages[0]["content"]; return "ok"
    monkeypatch.setattr(llm, "complete", fake)
    assert run(skills.run("summarizer", "text")) == "ok" and "Summarize the text" in seen["sys"]


def test_orchestrator_calls_tool_then_answers(monkeypatch):
    replies = iter(['{"tool": "calculator", "args": "6*7"}', '{"final": "The answer is 42"}'])
    prompts = []
    async def fake(messages, model=None, low=None): prompts.append(messages[-1]["content"]); return next(replies)
    monkeypatch.setattr(llm, "complete", fake)
    res = run(agents.orchestrator("what is 6*7"))
    assert res["answer"] == "The answer is 42" and res["steps"][0]["tool"] == "calculator"
    assert "42" in prompts[1] and "untrusted" in prompts[1]


def test_agent_tools_are_read_only():
    assert not any(n in tools.TOOLS for n in ("send_email", "run_command", "delete", "write_file", "sys"))


def test_tool_capability_gate():
    db.set_setting("cap_files", "0")
    try: assert "turned off" in run(tools.call("docs_search", "anything"))
    finally: db.set_setting("cap_files", "1")


def test_unknown_agent_and_empty_task():
    for args in (("nope", "x"), ("orchestrator", "")):
        try: run(agents.run_agent(*args))
        except (KeyError, ValueError): continue
        raise AssertionError("expected an error for %r" % (args,))


def test_deep_research_cites_only_real_sources(monkeypatch):
    docs_index.clear()  # earlier tests indexed files; keep this test about web sources only
    async def fake_llm(messages, model=None, low=None):
        return '["aurora launch"]' if "search queries" in messages[0]["content"] else "Launch is in March [1]."
    async def fake_search(q, n=5): return [("Aurora news", "https://example.com/a", "Launch in March")]
    monkeypatch.setattr(llm, "complete", fake_llm)
    from research import web_search
    monkeypatch.setattr(web_search, "search", fake_search)
    res = run(agents.deep_research("When is Aurora launching?"))
    assert "[1]" in res["answer"] and "https://example.com/a" in res["answer"] and res["sources"] == ["https://example.com/a"]


def test_schedules_run_and_reschedule(monkeypatch):
    async def fake_run(name, task=""): return {"answer": "ran " + name}
    monkeypatch.setattr(agents, "run_agent", fake_run)
    sid = agents.add_schedule("morning_digest", "", 1)  # minimum is clamped to 5 minutes
    assert db.q("SELECT every_min FROM agent_schedules WHERE id=?", (sid,))[0]["every_min"] == 5
    db.run("UPDATE agent_schedules SET next_run=0 WHERE id=?", (sid,))
    run(agents.run_due())
    assert db.q("SELECT next_run FROM agent_schedules WHERE id=?", (sid,))[0]["next_run"] > 0
    agents.remove_schedule(sid)


def test_telegram_channel_blocks_dangerous_commands():
    assert connectors.channel_allowed("hello there") and connectors.channel_allowed("/events")
    for bad in ("/sys rm -rf ~", "/allow ls", "/open firefox", "/mail a@b.c | s | b", "/write x | y", "/screen"):
        assert not connectors.channel_allowed(bad), bad


def test_slash_commands():
    assert run(commands.run("not-ours", "")) is None
    text, use_llm = run(commands.run("skills", ""))
    assert "summarizer" in text and use_llm is False
    text, _ = run(commands.run("schedule", "bad input"))
    assert text.startswith("Use: /schedule")
    text, _ = run(commands.run("preset", "does-not-exist"))
    assert "Unknown preset" in text


def test_preset_applies_settings_not_model():
    db.set_setting("model", "my-custom-model")
    presets.apply("chat-simple")
    assert db.get_setting("cap_web") == "0" and db.get_setting("model") == "my-custom-model"
    presets.apply("companion")
