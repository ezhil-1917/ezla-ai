#!/usr/bin/env python3
"""Launch EZLA's local backend, independent desktop companion and main app window."""
import os, sys, socket, shutil, subprocess, time, urllib.request, json, signal
from pathlib import Path
ROOT = Path(__file__).resolve().parent
os.chdir(ROOT); sys.path.insert(0, str(ROOT))
STATE = Path.home() / ".local" / "share" / "ezla"
STATE.mkdir(parents=True, exist_ok=True)
try: VERSION = (ROOT / "VERSION").read_text().strip()
except OSError: VERSION = "2.8.0"
PORT = int(os.environ.get("EZLA_PORT", "8765"))
URL = f"http://127.0.0.1:{PORT}"
SERVER_PID = STATE / "server.pid"
COMPANION_PID = STATE / "companion.pid"

def health():
    try:
        with urllib.request.urlopen(URL + "/api/health", timeout=1) as r:
            return json.loads(r.read().decode("utf-8")) if r.status == 200 else None
    except Exception:
        return None

def reachable():
    return health() is not None

def stop_managed(path, expected):
    try:
        pid = int(path.read_text().strip())
        cmdline = Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode(errors="ignore")
        if expected not in cmdline:
            path.unlink(missing_ok=True)
            return False
        os.kill(pid, signal.SIGTERM)
        for _ in range(30):
            try: os.kill(pid, 0)
            except ProcessLookupError: break
            time.sleep(.1)
        path.unlink(missing_ok=True)
        return True
    except (OSError, ValueError):
        path.unlink(missing_ok=True)
        return False

def start_server():
    existing = health()
    if existing and existing.get("version") == VERSION: return
    if existing:
        stopped = stop_managed(SERVER_PID, "uvicorn main:app")
        if not stopped:
            raise RuntimeError("An older EZLA server is still using port 8765, but it is not managed by this launcher. Run ./stop.sh from your previous EZLA folder, then launch this version again.")
        stop_managed(COMPANION_PID, "companion_window.py")
        for _ in range(40):
            if not reachable(): break
            time.sleep(.1)
        if reachable():
            raise RuntimeError("The old EZLA server did not stop. Close the old EZLA process and run ./start.sh again.")
    # A detached backend keeps the floating companion functional after the main UI is closed.
    log_path = STATE / "server.log"
    log = open(log_path, "a", encoding="utf-8")
    p = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", str(PORT)],
                         cwd=str(ROOT), stdin=subprocess.DEVNULL, stdout=log,
                         stderr=subprocess.STDOUT, start_new_session=True)
    log.close()
    SERVER_PID.write_text(str(p.pid))
    for _ in range(120):
        if reachable(): return
        if p.poll() is not None: raise RuntimeError("EZLA backend exited during startup. Run ./start.sh from a terminal to see dependency errors.")
        time.sleep(.2)
    raise RuntimeError("EZLA backend did not become ready on " + URL)

def pid_alive(path):
    try:
        pid = int(path.read_text().strip()); os.kill(pid, 0); return True
    except (OSError, ValueError): return False

def start_companion():
    if os.environ.get("EZLA_DISABLE_FLOAT", "0") == "1": return
    if pid_alive(COMPANION_PID): return
    env = os.environ.copy(); env["EZLA_URL"] = URL
    p = subprocess.Popen([sys.executable, str(ROOT / "companion_window.py"), URL], cwd=str(ROOT),
                         env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    # Companion writes its own PID after initializing Tk.
    for _ in range(20):
        if pid_alive(COMPANION_PID): return
        if p.poll() is not None: return
        time.sleep(.1)

def open_main():
    for browser in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "brave-browser", "microsoft-edge"):
        if shutil.which(browser):
            subprocess.Popen([browser, f"--app={URL}/?build={VERSION}", "--user-data-dir=" + os.path.expanduser("~/.ezla_profile"),
                              "--window-size=1180,800", "--no-first-run", "--class=EZLA"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            return
    try:
        import webview
        webview.create_window("EZLA", URL, width=1180, height=800, min_size=(380, 500)); webview.start()
    except Exception:
        webbrowser = shutil.which("xdg-open")
        if webbrowser: subprocess.Popen([webbrowser, URL])
        else: print("Backend and companion started at", URL, "but no desktop browser was found.")

if __name__ == "__main__":
    try:
        start_server(); start_companion()
        if "--companion-only" not in sys.argv: open_main()
        else: print("EZLA desktop companion is running. Open the orb to chat.")
    except Exception as exc:
        print("EZLA could not start:", exc, file=sys.stderr); raise
