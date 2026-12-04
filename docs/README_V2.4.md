# EZLA V2.4 — Intelligence & Autonomy

BOSS Linux-friendly release based on V2.3. Keeps Ollama, SQLite memory, voice, local calendar, mail, reminders and existing tools.

```bash
chmod +x start.sh run.sh
./start.sh
```

The app now launches a separate native Tkinter companion window. It is configured always-on-top and can be dragged over Firefox, LibreOffice, Terminal and other desktop apps while EZLA's backend remains running. Some Wayland compositors may not honor always-on-top. Install a desktop Tkinter package if missing (often `python3-tk`).

The old browser-embedded bubble is hidden because it was only visible inside the EZLA page.

Copy your previous `data/ezla.db` after making a backup. No database tables are dropped.

See `V2.4_FEATURES.md` and `GETTING_STARTED_V2.4.md` for feature scope and setup.
