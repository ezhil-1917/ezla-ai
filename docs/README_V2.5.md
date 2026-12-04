# EZLA V2.5 — Companion Interface & Always There

EZLA V2.5 is an upgrade of the V2.4 project. It keeps the existing FastAPI/Ollama backend, SQLite memory, voice modules, local calendar, mail helpers, reminder scheduler, research tools and permission manager.

## What changed

- Rebuilt **EZLA Always There** as a polished native Tkinter companion: branded header, EZLA logo, online state, animated idle waveform, chat transcript, visible message composer, quick actions, scrollback, drag-to-move, collapse-to-orb and always-on-top behavior where supported by the desktop compositor.
- The companion is now a separate process and uses a detached local backend on `127.0.0.1:8765`. It can remain available after the main EZLA browser window is closed.
- Added a single-instance guard to avoid launching duplicate companion windows.
- Added `--companion-only` mode and an optional login autostart installer.
- Added `stop.sh` to stop the companion and backend safely when their process IDs match EZLA's expected commands.
- Added `/api/health` and updated the feature registry to distinguish working features from partial or setup-required integrations.
- Preserved grounded companion responses: EZLA stands for **Ezhil AI**; it must not invent an alternate expansion or inject creator details into unrelated conversation.

## Run

```bash
chmod +x start.sh stop.sh install_autostart.sh
./start.sh
```

The first run creates `.venv` and installs dependencies. `start.sh` starts the backend and companion, then opens the main app. The companion remains running independently after the main window closes.

To start only the companion at login:

```bash
./install_autostart.sh
```

To stop both companion and backend:

```bash
./stop.sh
```

To disable the floating companion for one launch:

```bash
EZLA_DISABLE_FLOAT=1 ./start.sh
```

Note: `EZLA_DISABLE_FLOAT` is retained for compatibility; the companion is normally started by the desktop launcher. For a companion-only session use `./start.sh --companion-only`.

## Keep your existing data

1. Close the older EZLA version.
2. Back up the old project folder and `data/ezla.db`.
3. Extract V2.5 into a new folder.
4. Copy your existing `data/ezla.db` into V2.5's `data/` directory.
5. Run `./start.sh`.

No existing database tables are intentionally dropped. Do not copy `.venv` or downloaded model caches.

## Desktop notes

- The floating companion is a separate native window, not an HTML element inside the main page.
- It stays above other windows when the Linux window manager honors the X11 `-topmost` hint. Some Wayland compositors may restrict always-on-top behavior.
- `Ctrl+Shift+Space` toggles the companion; `Esc` collapses it.
- Click the crescent orb to expand; drag the top bar to reposition it.

## Feature status

See `V2.5_FEATURES.md` and `GETTING_STARTED_V2.5.md`. Features marked `partial` or `setup_required` are not advertised as fully implemented. In particular, Google OAuth, Google Calendar cloud sync, continuous wake-word listening, full live screen understanding, arbitrary desktop mouse/keyboard automation and autonomous self-updates still require further work/configuration.


### V2.5.1 hotfix
The launcher now checks the backend version and replaces an older EZLA server when it owns that process. If an older server is not managed by this installation, stop it from the previous EZLA folder before starting this one. Natural-language greetings and screen-reading commands are routed explicitly instead of being sent to the small chat model.
