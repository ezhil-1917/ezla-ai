# EZLA V5.1.0 — Architecture & Security Hardening

- Retired the root `v3/` package and moved still-used compatibility modules to `compat/v3/`; active imports were updated.
- Archived historical Markdown release notes and guides into `docs/` (main README remains at the application root).
- Added unified `frontend/assets/app.js` for the V4/V5 feature layers and switched the page entry point to it. Other independently loaded feature modules remain separate.
- Added strict command allowlist and per-command, one-use, 90-second approval tokens.
- Added System Control preview/confirm/execute API and Security panel control.
- Disabled shell execution from chat-only `/sys`.
- Added explicit send confirmation to mailbox compose and a server-side confirmation check.
- Improved first-run authentication signing-key creation against concurrent initialization and tightened expiry boundary checks.
- Marked the session cookie Secure when running over HTTPS.
- Added full source snapshots and an audit report under `docs/security-audit/`.

Important: active V3 compatibility modules are retained under `compat/v3/`; removing them entirely would break currently imported agent, CLI, and mailbot functionality. Some destructive record/document deletion endpoints still need a complete confirmation middleware/UI pass; see `docs/security-audit/AUDIT.md`.

- Added a global explicit-confirmation guard for all HTTP DELETE endpoints; the frontend asks for confirmation and adds the required header, while direct API deletion without the header is rejected.
