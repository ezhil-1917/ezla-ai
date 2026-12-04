import sys, os, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pytest
from science.physics import calc
from system import linux_control as lc
from core.orchestrator import _nl, tool, sysinfo
from automation import scheduler
import asyncio

def run(c): return asyncio.run(c)

def test_calc_arithmetic_and_functions():
    assert calc("2+3*4") == 14
    assert calc("2^10") == 1024
    assert abs(calc("sqrt(16)+pi") - (4 + 3.141592653589793)) < 1e-9
    assert calc("kinetic_energy(2,3)") == 9.0

@pytest.mark.parametrize("evil", ["__import__('os').system('echo hi')", "().__class__.__bases__", "open('/etc/passwd')", "[x for x in (1,2)]"])
def test_calc_refuses_code_execution(evil):
    with pytest.raises(Exception): calc(evil)

def test_calc_refuses_giant_power():
    with pytest.raises(ValueError): calc("9**9**9**9")

def test_sys_allowlist_and_confirmation_are_fail_closed():
    from memory import database as db
    from security import permission_manager as pm
    db.set_user("security-test@example.com")
    try:
        assert "not on EZLA" in lc.run("rm -rf x")
        assert "not on EZLA" in lc.run("/bin/rm -rf x")
        assert "not on EZLA" in lc.run("bash -c id")
        assert "explicit UI confirmation" in lc.run("uname -a")
        token = pm.issue_confirmation("uname", "uname -a")
        output = lc.run("uname -a", token)
        assert output and "blocked" not in output.lower()
        pm.revoke("uname")
        assert not pm.allowed("uname")
        with pytest.raises(PermissionError):
            pm.issue_confirmation("uname", "uname -a")
        assert pm.grant("uname") is True
        assert pm.allowed("uname")
    finally:
        db.clear_user()

def test_natural_language_routing_is_not_overeager():
    assert _nl("open firefox") == "/open firefox"
    assert _nl("open source software is great") == "open source software is great"
    assert _nl("should I reply to this message?") == "should I reply to this message?"
    assert _nl("reply to the email saying thanks").startswith("/reply")
    assert _nl("read my screen") == "/screen"

def test_reminder_and_event_parsing():
    due, msg = scheduler.parse("tomorrow 9am call mom")
    assert due.hour == 9 and msg == "Call mom"
    assert scheduler.parse("18.11.2030 10:30 college")[0].year == 2030

def test_event_commands_roundtrip():
    out, _ = run(tool("event", "18.11.2030 10:30 college review"))
    assert "Added to your calendar" in out
    out, _ = run(tool("events", ""))
    assert "college review" in out.lower()

def test_reminder_cancel_and_listing():
    out, _ = run(tool("remind", "in 30 minutes tea"))
    assert "Reminder set" in out
    listing, _ = run(tool("tasks", ""))
    tid = listing.split()[0].lstrip("#")
    out, _ = run(tool("cancel", tid))
    assert "Cancelled" in out

def test_forget_requires_unique_match():
    from memory import long_term
    long_term.add("favourite colour is teal"); long_term.add("favourite food is dosa")
    out, _ = run(tool("forget", "favourite"))
    assert "deleted nothing" in out
    out, _ = run(tool("forget", "teal"))
    assert out.startswith("Forgot")

def test_sysinfo_returns_text():
    assert isinstance(sysinfo(), str) and sysinfo()

def test_unknown_command_message():
    out, _ = run(tool("nonsense", ""))
    assert "Unknown command" in out
