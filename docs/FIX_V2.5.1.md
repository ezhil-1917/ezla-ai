# EZLA V2.5.1 — Conversation and Launcher Hotfix

This is a hotfix on top of the V2.5 project, not a full rebuild.

## Fixes
- Casual greeting variants such as `heyy ezlaaaa` and `aii ezla` are handled directly, rather than being sent to a small local model that may misread them.
- Natural requests such as `read screen`, `please read my screen`, and `what do you see on my screen?` route to the screen OCR capability.
- The launcher checks the running backend version. It no longer silently reuses an older EZLA backend on port 8765.
- If the old backend is managed by the previous EZLA launcher, the new launcher stops it and starts V2.5.1.
- If an older server is not managed by the PID file, the launcher stops with a clear message instead of killing an unknown process.
- HTTP responses disable stale browser caching; the main UI displays a V2.5.1 version chip.

## Safe installation
1. Close the EZLA browser/app window.
2. In the old EZLA folder, run `./stop.sh` if available. This stops the old companion and backend owned by that installation.
3. Extract this ZIP into a new folder; do not overwrite your old project.
4. Back up your old `data/ezla.db` and copy it into the new project's `data/` folder if you want to retain conversations and settings.
5. Run `chmod +x start.sh stop.sh && ./start.sh`.
6. Verify the UI header shows `V2.5.1`, or open `http://127.0.0.1:8765/api/health` and check that `version` is `2.5.1`.

If the new launcher reports that an older server is still using port 8765, run `./stop.sh` from the old EZLA folder, then run the new `./start.sh` again.

## Scope
This hotfix does not claim to complete Google OAuth, wake-word detection, advanced live vision, or unrestricted desktop automation. Existing feature availability and setup requirements remain as documented in V2.5.
