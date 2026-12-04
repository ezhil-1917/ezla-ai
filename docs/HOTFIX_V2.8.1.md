# EZLA V2.8.1 — Memory Runtime Hotfix

## Fix
V2.8.0 could crash chat with:
`AttributeError: module 'memory.long_term' has no attribute 'answer_personal_entity'`

The function exists in the shipped `memory/long_term.py`, so this traceback points to a runtime/package mismatch (for example, an older Python server still running or only some files being overwritten). V2.8.1:
- Checks the memory API before calling it.
- Attempts one module reload when an expected function is missing.
- Falls back to a conservative SQLite lookup for `Who is X?` questions.
- Falls back safely for memory-context retrieval.
- Ensures a memory subsystem failure cannot terminate ordinary chat.

## Install safely
1. Stop EZLA using `./stop.sh` from the currently running installation.
2. Confirm the old backend is stopped before starting the new version.
3. Extract V2.8.1 into a NEW folder; do not merge it over V2.8.0.
4. Copy your existing `data/ezla.db` into the new installation's `data/` folder (back it up first).
5. Start the new installation with `./start.sh`.
6. Verify `http://127.0.0.1:8765/api/health` reports `2.8.1`.

If the same error appears, inspect `~/.local/share/ezla/server.log`; it will help identify whether the old process is still serving requests.
