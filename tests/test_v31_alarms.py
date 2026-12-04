import datetime as dt, time
from automation import scheduler as S
from memory import database as db
from system import alarm

def test_parse_alarm_and_repeat():
    due, label, recur = S.schedule_text("weekdays 7am gym", "alarm", "Alarm")
    assert (due.hour, due.minute, label, recur) == (7, 0, "Gym", "weekdays") and due.weekday() < 5
    assert S.schedule_text("timer for 10 minutes", "alarm", "Timer")[1] == "Timer"
    assert S.schedule_text("blah", "alarm") is None

def test_repeat_reschedules_and_old_is_missed():
    seen = []
    alarm.fire = lambda n, k="reminder", late=0: seen.append((n, k, late > 600))
    S.add("Gym", dt.datetime.now() - dt.timedelta(seconds=2), "alarm", "daily")
    S.add("Old", dt.datetime.now() - dt.timedelta(hours=2), "alarm", "")
    S.fire_due()
    assert ("Gym", "alarm", False) in seen and ("Old", "alarm", True) in seen
    assert any(t["name"] == "Gym" for t in S.upcoming("alarm"))

def test_tone_is_generated(tmp_path, monkeypatch):
    monkeypatch.setattr(alarm, "STATE", tmp_path)
    assert alarm.sound_file("alarm").stat().st_size > 1000
