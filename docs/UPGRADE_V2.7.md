# Upgrading to EZLA V2.7.0

1. Stop the previous EZLA instance.
2. Extract this release into a new folder.
3. Copy your existing `data/ezla.db` into the new `data/` folder. Keep a backup of the database and `~/EZLA_Memory/` before upgrading.
4. Run `chmod +x start.sh stop.sh && ./start.sh`.
5. Verify `http://127.0.0.1:8765/api/health` reports `2.7.0`.

Memory fixes:
- Duplicate facts are merged instead of repeatedly inserted.
- Retrieval uses normalized meaningful tokens and keeps pinned memories first.
- Backup restore preserves identical messages in different conversations and avoids duplicate inserts within the same conversation.
- A malformed/truncated JSONL line no longer aborts the full restore.
- Rebuild writes an atomic JSONL replacement.

Usage note: EZLA reports local chat/memory/project counters and local disk usage. It does not invent a remote agent quota or credit balance; those values are not available to a local Ollama installation.

Run tests with `.venv/bin/python -m pytest tests`.
