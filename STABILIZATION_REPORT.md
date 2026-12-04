# EZLA V5.3.0 — Role-Based Workspace Architecture

**Base:** EZLA V5.2.0 stabilized open-registration build  
**Release:** EZLA V5.3.0  
**Scope:** Implement all four agreed roles together: Owner, Admin, User and Guest. Preserve the existing V5.2.0 application and add backend-enforced authorization, role-specific workspace controls and account administration.

## Role behavior

- **Owner:** full existing workspace; assign Admin/User/Guest; suspend/reactivate accounts; transfer ownership; permanently delete non-owner accounts; view role audit and service health.
- **Admin:** manages User/Guest account status, permitted workspace policy, service health and support tickets; cannot assign roles, transfer ownership, delete accounts, access owner secrets, run system/desktop controls or use owner-only sandbox execution.
- **User:** personal account-scoped EZLA workspace with persistent chats, memory, files, projects, mail and permitted tools; may submit support tickets.
- **Guest:** temporary process-memory-only AI chat, restricted calculator and public knowledge search; no persistent chat history, memory, uploads, files, projects, mail or administration.

New registrations remain public and require email OTP. New accounts default to User. The verified account matching `EZLA_OWNER_EMAIL` is Owner. Without `EZLA_OWNER_EMAIL`, no account receives Owner privileges; configure it before first sign-in. Ownership transfer is stored in the global account registry; the former Owner becomes Admin.

## Implemented

1. Central RBAC registry in `security/rbac.py`, with account roles, active/suspended status, account timestamps, support tickets and role audit events.
2. Backend authorization middleware after OTP session validation. Direct API requests are checked even when frontend controls are hidden.
3. Owner role assignment, ownership transfer with typed confirmation, account suspension/reactivation and permanent deletion.
4. Admin account status management, service health and support queue.
5. User support request flow.
6. Admin/Owner permitted global workspace settings for Guest access, Guest public search, support intake and maintenance notice; sensitive owner and service secrets are not exposed.
7. Guest temporary chat dispatch through the existing chat composer, no persistent history, no uploads, safe calculator AST evaluator and public web knowledge search.
8. Guest-safe settings response and write whitelist.
9. Role-specific dashboard console and navigation restrictions.
10. Owner-only desktop/system execution gates now use the transferable active Owner role rather than a static environment comparison.
11. Documentation, changelog, release version and regression tests.

## Security design notes

- Existing per-account SQLite tenant separation remains intact.
- Role registry and audit events are stored in the global EZLA database; personal content remains in per-account databases.
- Admin service status reports only booleans/counts and do not return credentials or signing keys.
- Admin can only suspend/reactivate User and Guest; role assignment is Owner-only.
- Owner cannot be suspended/deleted by the ordinary account controls. Ownership must be transferred first.
- Guest calculator uses an AST allowlist and never calls `eval` or `exec`.
- Guest chat remains in process memory and is not persisted to SQLite.
- Permanent account deletion revokes sessions and removes local tenant and file directories, but overwrite is best-effort and cannot guarantee forensic erasure on SSDs, snapshots or backups.
- This is a source-level implementation with automated tests, not a penetration test or security certification.

## Manual configuration

1. Back up existing `data/` and `.env`.
2. Set `EZLA_OWNER_EMAIL` to the intended Owner's verified email in `.env` before launch.
3. Preserve the configured SMTP sender and Google App Password for OTP delivery.
4. Extract the complete V5.3.0 archive into a separate folder for validation; do not overlay a running copy.
5. Install/validate Bubblewrap on Linux Mint before enabling code execution.
6. Launch as the normal desktop user with `./start.sh`, never `sudo`.
7. Keep the application bound to localhost.

## Known validation boundary

The release can be source-compiled and regression-tested in the build environment. SMTP delivery, local desktop APIs, Bubblewrap namespaces and the user's actual Ollama installation require validation on the target Linux Mint machine.


## Validation results

- Automated tests: **92 passed, 1 skipped, 0 failed**.
- Python compilation: **88 files, 0 syntax errors**.
- JavaScript: **5 files passed**.
- Inline page scripts: **3 scripts passed**.
- Shell syntax: **7 scripts passed**.
- FastAPI import: **passed**, with 161 registered routes including 15 RBAC routes.
- API-level tests verify Guest chat does not create conversation/message rows, Guest cannot access persistent memories, and User/Admin cannot access Owner routes.
- Concurrent registration tests verify every new account remains User unless its email matches the configured owner identity.
- The skipped test requires optional Kokoro model weights. Existing FastAPI startup-event deprecation warnings remain in the base project.

## Distribution hygiene

The release archive contains source code, documentation and an empty `data/.gitkeep` only. It does **not** bundle the source archive's runtime database, email authentication signing key, account connector keys or account-specific audit files. This prevents personal account data and secrets from being copied into the release ZIP. Preserve the existing installation's `data/` directory and `.env` when upgrading. If extracting into a new folder, copy the backed-up `data/` and `.env` into that folder before launching. Existing signed sessions may require a fresh email OTP if the authentication key is not preserved.

## Required owner setup

Set `EZLA_OWNER_EMAIL` to the exact email address intended to be Owner before that account signs in. All new registrations default to User. If no owner email is configured, no account receives Owner privileges and owner-only controls remain unavailable. Ownership can subsequently be transferred from the active Owner console.


## Remaining environment-dependent checks

- Bubblewrap is not installed in the build environment. The existing Python sandbox still fails closed without it; install and validate Bubblewrap on the target Linux Mint laptop before enabling code execution.
- SMTP OTP delivery requires the user's own configured sender and App Password.
- Ollama model availability, desktop screen capture, local application launching and audio devices need a final runtime check on the target laptop.
- Six FastAPI lifecycle deprecation warnings originate from existing `@app.on_event` handlers in the inherited application; they are warnings, not test failures.
