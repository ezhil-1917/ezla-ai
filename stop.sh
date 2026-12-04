#!/bin/sh
set -eu
STATE="$HOME/.local/share/ezla"
stop_pid() {
  f="$1"; needle="$2"
  [ -f "$f" ] || return 0
  pid="$(cat "$f" 2>/dev/null || true)"
  case "$pid" in ''|*[!0-9]*) rm -f "$f"; return 0;; esac
  if [ -r "/proc/$pid/cmdline" ]; then
    cmd="$(tr '\000' ' ' < "/proc/$pid/cmdline" 2>/dev/null || true)"
    case "$cmd" in *"$needle"*) kill "$pid" 2>/dev/null || true;; esac
  fi
  rm -f "$f"
}
stop_pid "$STATE/companion.pid" "companion_window.py"
stop_pid "$STATE/server.pid" "uvicorn main:app"
echo "EZLA companion and local backend stopped (if they were running)."
