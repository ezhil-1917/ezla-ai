"""Desktop alarms and notifications for Linux (V3.1).

Uses only tools that ship with Linux Mint / BOSS / Ubuntu: notify-send for pop-ups and
paplay / pw-play / aplay / ffplay for sound. The alarm tone is generated locally as a WAV
file, so no sound theme and no extra Python package is needed.
"""
import math, os, shutil, struct, subprocess, threading, time, wave
from pathlib import Path
from memory import database as db

ROOT = Path(__file__).resolve().parent.parent
STATE = Path.home() / ".local" / "share" / "ezla"
LOGO = ROOT / "frontend" / "assets" / "ezla-logo.png"
PLAYERS = (["paplay"], ["pw-play"], ["aplay", "-q"], ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet"],
           ["mpv", "--no-video", "--really-quiet"], ["play", "-q"])

_lock = threading.Lock()
_ring = {"active": False, "label": "", "task_id": None, "since": 0.0, "stop": None, "proc": None}


def _env():
    env = dict(os.environ)
    # Started from autostart/systemd? Make sure notify-send can find the desktop session bus.
    bus = f"/run/user/{os.getuid()}/bus"
    if "DBUS_SESSION_BUS_ADDRESS" not in env and os.path.exists(bus):
        env["DBUS_SESSION_BUS_ADDRESS"] = "unix:path=" + bus
    env.setdefault("DISPLAY", ":0")
    return env


def _tone(path, beeps=3, freq=(880, 1175), gap=0.12):
    """Write a short, clear three-beep alarm tone (16-bit mono WAV)."""
    rate = 22050
    frames = bytearray()
    for b in range(beeps):
        f, n = freq[b % len(freq)], int(rate * 0.18)
        for i in range(n):
            env = min(1, i / 300, (n - i) / 300)  # fade in/out: no clicks
            frames += struct.pack("<h", int(14000 * env * math.sin(2 * math.pi * f * i / rate)))
        frames += b"\x00\x00" * int(rate * gap)
    frames += b"\x00\x00" * int(rate * 0.35)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(bytes(frames))


def sound_file(kind="alarm"):
    STATE.mkdir(parents=True, exist_ok=True)
    f = STATE / ("alarm.wav" if kind == "alarm" else "chime.wav")
    if not f.exists():
        _tone(f, beeps=4 if kind == "alarm" else 2, freq=(880, 1175) if kind == "alarm" else (660, 880))
    return f


def player():
    for cmd in PLAYERS:
        if shutil.which(cmd[0]): return cmd
    return None


def capabilities():
    """What this laptop can do right now (shown in the UI and by /doctor)."""
    return {"notify": bool(shutil.which("notify-send")), "sound": bool(player()), "player": (player() or [None])[0],
            "voice": bool(shutil.which("spd-say") or shutil.which("espeak-ng") or shutil.which("espeak"))}


def notify(title, body="", urgent=False):
    exe = shutil.which("notify-send")
    if not exe: return False
    cmd = [exe, "-a", "EZLA", "-u", "critical" if urgent else "normal", "-t", "0" if urgent else "10000"]
    if LOGO.exists(): cmd += ["-i", str(LOGO)]
    try:
        subprocess.run(cmd + [title[:120], body[:300]], env=_env(), timeout=8, capture_output=True)
        return True
    except Exception as e:
        print("notify error:", e); return False


def speak(text):
    if db.get_setting("alarm_voice", "1") != "1": return
    for cmd in (["spd-say", "-w"], ["espeak-ng"], ["espeak"]):
        if shutil.which(cmd[0]):
            try: subprocess.run(cmd + [text[:200]], timeout=20, capture_output=True, env=_env())
            except Exception: pass
            return


def _play_once(path, stop):
    cmd = player()
    if not cmd: return False
    try:
        p = subprocess.Popen(cmd + [str(path)], env=_env(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        _ring["proc"] = p
        while p.poll() is None:
            if stop.is_set(): p.terminate(); break
            time.sleep(0.1)
        return True
    except Exception as e:
        print("sound error:", e); return False


def chime(kind="chime"):
    threading.Thread(target=_play_once, args=(sound_file(kind), threading.Event()), daemon=True).start()


def ring(label, task_id=None, seconds=None):
    """Ring until stop()/snooze() or the time limit (default 60 s, setting alarm_ring_seconds)."""
    stop_ring()
    seconds = int(seconds or db.get_setting("alarm_ring_seconds", "60") or 60)
    stop = threading.Event()
    with _lock:
        _ring.update(active=True, label=label, task_id=task_id, since=time.time(), stop=stop)
    def go():
        end, snd = time.time() + max(5, min(seconds, 600)), sound_file("alarm")
        try:
            if not player():  # no audio tool: keep the notification up, stay quiet
                stop.wait(end - time.time()); return
            while not stop.is_set() and time.time() < end:
                if not _play_once(snd, stop): break
                stop.wait(0.8)
        finally:
            with _lock:
                if _ring["stop"] is stop: _ring.update(active=False, proc=None)
    threading.Thread(target=go, daemon=True).start()


def stop_ring():
    with _lock:
        ev, was = _ring.get("stop"), dict(_ring)
        if ev: ev.set()
        _ring.update(active=False)
    p = was.get("proc")
    try:
        if p and p.poll() is None: p.terminate()
    except Exception: pass
    return was if was.get("label") else None


def ringing():
    with _lock:
        if not _ring["active"]: return None
        return {"label": _ring["label"], "task_id": _ring["task_id"], "since": _ring["since"]}


def fire(name, kind="reminder", late=0):
    """Called by the scheduler when something is due. Never raises."""
    try:
        alarm = kind == "alarm"
        if late > 600:  # laptop was asleep / EZLA was closed: tell, don't blast the speakers
            notify(("Missed alarm: " if alarm else "Missed reminder: ") + name, f"This was due {int(late // 60)} minutes ago."); return
        notify(("⏰ Alarm" if alarm else "🔔 Reminder"), name, urgent=alarm)
        if alarm: ring(name)
        else:
            chime(); threading.Thread(target=speak, args=("Reminder. " + name,), daemon=True).start()
    except Exception as e:
        print("alarm fire error:", e)
