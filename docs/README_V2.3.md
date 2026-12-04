# EZLA V2.3 — Jarvis Evolution

A BOSS Linux-friendly upgrade of the existing EZLA V2.2 project. This release preserves the existing Ollama, memory, voice, mail, reminders, file, research and system modules, and adds the EZLA Expressions / Always There companion experience plus a local month-grid calendar.

## Quick start

```bash
chmod +x start.sh run.sh
./start.sh
```

The launcher creates `.venv` and installs Python dependencies to avoid Linux Mint/BOSS Linux system-Python (PEP 668) conflicts. If `python3 -m venv` is unavailable, install the distribution's `python3-venv` package and retry.

## Keep your existing data

Before upgrading, close EZLA and back up the old project and `data/ezla.db`. Extract V2.3 to a new folder, then copy the old database to `ezla_v2/data/ezla.db`. Do not overwrite your only backup. The app adds the calendar table automatically and does not drop existing tables.

## New V2.3 controls

- Floating crescent companion: click the moon icon or press `Ctrl+Shift+Space`.
- Drag the moon icon to reposition it inside the EZLA window.
- Quick actions: Calendar, hands-free Talk, Terminal, OCR Screen Reader and desktop Alerts.
- Calendar: open Settings → Calendar, navigate months, select a date, add or delete local events.
- Expressions: the moon icon animates during listening, thinking, speaking and happy/caring replies.

## Optional Linux OCR packages

For the screen-reading action, install `scrot` and `tesseract-ocr` using your distribution's package manager. Screen reading extracts text locally; screenshots are not uploaded by this feature.

## Scope and limitations

- Always There is an in-app floating widget. It is not a separate OS-level always-on-top overlay when EZLA is minimized.
- Calendar events are stored locally. Google Calendar cloud synchronization is not included yet.
- Existing SMTP/IMAP email setup is retained. Google OAuth login is not included yet.
- Screen reading is OCR text extraction, not full visual understanding of every UI element.
- Desktop notification permission must be granted; phone notifications require configured email reminders and notification settings in the phone's mail app.
- Opening known applications is supported. Destructive commands, unattended message sending, silent installs and self-modifying updates are not enabled.
