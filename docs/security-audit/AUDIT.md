# V5.1 Security source audit

These are full source snapshots from this V5.1 build:
- `permission_manager.py`: explicit command allowlist and one-use, 90-second confirmation tokens.
- `email_auth.py`: email OTP, rate limiting, signed sessions, revocation, and atomic restrictive key creation.
- `main.py`: full FastAPI entry point, including auth middleware, account binding, mail routes, and V5.1 system-command approval endpoints.

## Findings from V5.0.2 before patching
1. `permission_manager.allowed()` accepted any command after a stored `perm:<action>` grant; `grant()` had no allowlist.
2. `system/linux_control.py` accepted arbitrary executable names after a grant, and had no per-execution UI confirmation token.
3. `/api/mail/send` sent immediately without an explicit confirmation flag; the mailbox compose UI did not ask for a final send confirmation.
4. `email_auth.py` used a file-existence then write sequence for its signing key, creating a possible concurrent first-run race.
5. `main.py` sets the tenant database from the verified email in middleware and clears it in `finally`; the database module hashes the normalized email into a separate SQLite path and creates a per-tenant database without copying old user rows.
6. The session cookie was always `secure=False`; it is now marked Secure when the request uses HTTPS. Local HTTP development remains compatible.

## Remaining work / limitations
- The new command approval endpoints and Security panel provide a preview → explicit browser confirmation → one-use token → execute flow. Chat-only `/sys` execution is disabled.
- Mail compose now requires a browser confirmation and sends `confirmed:true`; the server rejects missing confirmation.
- The full application still has several destructive record/document endpoints (for example conversation, project, calendar, knowledge-document, task and memory deletion). They are not all yet routed through a common confirmation middleware. The UI's own confirmations should be audited endpoint by endpoint before claiming every deletion is protected.
- The app is localhost-only. For network exposure, add HTTPS, secure cookies, CSRF tokens, and deployment hardening.
- `compat/v3` is retained because active main/orchestrator/CLI/mailbot code imports it. The old top-level `v3/` directory is retired, and imports now use `compat.v3`; deleting this code outright would remove active features.

- V5.1 now applies a global server-side guard to all HTTP DELETE requests and the unified frontend adds an explicit browser confirmation before sending DELETE requests. This covers conversation, project, task, calendar, memory, and knowledge-document delete endpoints that use HTTP DELETE.
