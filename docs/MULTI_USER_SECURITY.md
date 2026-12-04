# EZLA V4.0.4 — Multi-Google-User Security

## Implemented in this build

- Every authenticated Google email is normalized and mapped to a SHA-256 tenant directory under `data/users/<digest>/`.
- Each tenant gets a separate SQLite database. New tenant databases receive schema only; legacy rows from `data/ezla.db` are deliberately not copied into any account.
- The request authentication middleware verifies the signed session and binds the request to that account's database context. Context is cleared after the request.
- SMTP/IMAP mailbox credentials are stored in each account's private database. Dropbox and Telegram credentials are encrypted in that account's private directory.
- Chat-history backups, temporary chat state, and memory-import previews are tenant-scoped.
- EZLA file-manager storage is separated under `~/EZLA_Files/users/<digest>/`; document indexing is restricted to that account's private EZLA_Files workspace.
- Per-account reminder and agent-schedule workers iterate tenant databases.
- Tenant directories are created with mode `0700`; database and credential files use `0600` where supported.

## Important migration behavior

The previous single-user database `data/ezla.db` is retained untouched as a legacy database. Its records are **not** automatically assigned to the first Google account, because doing so could expose the previous owner's private data to the wrong account. Export/restore the legacy data only after deciding which verified Google account owns it.

The old shared `~/EZLA_Files` directory is also not automatically copied into any user's private directory.

## Security boundaries and limitations

This is an account-isolation upgrade for one local EZLA process, not a hardened multi-tenant server deployment. All Google accounts still share the same operating-system process and OS user. Machine-control features, local desktop access, and the host's OS-level file permissions are not separate Linux sandboxes per Google account. Do not expose EZLA directly to the public internet or treat Google sign-in as a substitute for OS-level isolation. For a genuinely hostile multi-user environment, run separate OS users/containers or separate EZLA instances and use HTTPS with secure cookies.

The application currently uses a localhost HTTP callback, so the session cookie is not marked `Secure`. This is appropriate only for the existing local-only deployment. A remotely hosted deployment must use HTTPS, set `Secure`, and configure trusted proxy/host handling.

## Validation

- Python compile check: passed.
- Automated test suite: 61 passed; the optional Kokoro model test is skipped when its model weights are absent.
- Tenant database isolation smoke test: passed.

These tests verify application-level tenant storage separation; they are not a formal penetration test.
