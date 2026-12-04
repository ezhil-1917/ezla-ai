# EZLA V5.2.0 Security Hardening Report

**Source:** `EZLA_V5_2_0_REPAIRED.zip`  
**Output:** `EZLA_V5_2_0_SECURITY_HARDENED.zip`  
**Scope:** Source-level security fixes and architecture hardening. Existing UI and feature modules were preserved except where a safer default or HTTP method was required.

## Changes implemented

| Area | Change |
|---|---|
| Python execution | Replaced direct host execution with a bubblewrap sandbox runner; no network namespace, read-only system mounts, isolated temp workspace, source-size limit, CPU/address-space/file-size/process/file-descriptor limits and timeout. Fails closed if `bwrap` or a suitable system Python is unavailable. Code capability defaults off. |
| Desktop privileges | Screen OCR and application launching require the verified account to match `EZLA_OWNER_EMAIL`. |
| Account registration | Open registration is intentional; any valid email can request OTP verification. No invite-only allowlist is used. |
| HTTP request security | Mutating browser requests require a localhost Origin; cross-site and opaque origins are rejected. Added security headers. |
| Session security | Reduced session lifetime from 30 days to 7 days; browser cookie max-age follows server session expiry. Expired OTP, session and rate-limit records are periodically cleaned. |
| System commands | Confirmation tokens are one-use, 90-second, account-bound and exact-command-bound. Per-account revoke/grant settings now affect authorization. |
| Mail credentials | SMTP/IMAP mailbox passwords are encrypted before SQLite persistence. Linux Secret Service is preferred when a real Secret Service backend is available; restrictive per-account Fernet key file remains as fallback. Legacy plaintext values migrate when read. |
| Update security | Update metadata now fails closed unless Ed25519 signature verification succeeds. Package URLs require SHA-256 digests. Automatic installation remains disabled. |
| Upload protection | ZIP import limits entry count, uncompressed size, individual JSON size, compression ratio, encrypted entries and unsafe paths. Audio upload is capped at 25 MB. |
| Database/files | Enforced restrictive permissions on data directory, SQLite files and per-account folders where supported. |
| Auditability | Added privacy-conscious per-account JSONL audit records with file permissions and rotation. |
| Error handling | Sanitized selected speech, screen and mailbox error responses. |
| HTTP semantics | Changed reminder state update from GET to POST and updated the frontend call. |
| Documentation | Added `docs/SECURITY.md` and `.env.example`; installer warns when bubblewrap is missing. |

## Validation results

- Python compilation: **83 files, zero syntax errors**.
- Automated tests: **71 passed, 1 skipped** (optional Kokoro voice test skipped because model weights are not installed in the build environment).
- JavaScript syntax: **4 files passed**.
- Shell syntax: **4 scripts passed**.
- Main FastAPI import: **passed**.
- Registered routes: **146**.
- Bubblewrap availability in the build environment: **not installed**. Therefore the sandbox's real OS-level execution path could not be exercised here; it was tested for fail-closed behaviour. Install and validate `bubblewrap` on the target Linux Mint machine before enabling the Code capability.

## Deployment actions required

1. Back up the existing `data/` directory and `.env` before replacing the application.
2. Copy `.env.example` to `.env` and set `EZLA_OWNER_EMAIL` to the trusted owner's verified email.
3. Registration is open by design; configure the SMTP sender and owner email in `.env`.
4. Install bubblewrap: `sudo apt install bubblewrap` on Linux Mint/Ubuntu. Do not run EZLA itself as root.
5. Keep the Code capability disabled until bubblewrap is available and tested on the laptop.
6. If enabling update checks, configure a trusted Ed25519 public key and sign the manifest. Package downloads/install remain disabled.
7. On first mailbox access after upgrade, legacy plaintext mailbox passwords are migrated to encrypted storage. Back up account connector key material; losing it can make encrypted credentials unrecoverable.

## Limitations and residual risks

- This is source-code hardening and automated regression testing, not a penetration test or formal security certification.
- The build environment did not have bubblewrap, so sandbox isolation could not be runtime-tested. The feature intentionally refuses to execute Python without it.
- SQLite per-account separation is application-level isolation. All accounts still share one Linux process and OS identity; compromise of that process can cross tenant boundaries.
- The local key-file fallback for encrypted mailbox secrets does not protect against an attacker who already controls the same Linux account. Secret Service is preferred.
- Owner-only desktop features are disabled until `EZLA_OWNER_EMAIL` is configured.
- EZLA should remain bound to localhost. Do not expose it to a LAN or public internet without a separate security review.


## V5.2.0 stabilization follow-up

- Removed the invite-only account gate entirely. Legacy `EZLA_RESTRICT_ACCOUNTS` and `EZLA_ALLOWED_EMAILS` environment variables are ignored.
- Added an exact same-origin check (scheme, host and port) for browser requests. A different local web server port is not trusted.
- Removed the environment bypass for missing Origin headers on state-changing browser requests.
- Made OTP request rate-limit consumption atomic with SQLite `BEGIN IMMEDIATE`, including cross-process concurrency.
- Made incorrect OTP attempt increments atomic and capped at the configured maximum.
- Added SQLite busy timeout for concurrent authentication traffic.
- Expanded `.env.example` with the required email sender configuration and owner identity.
- Updated OTP setup documentation to clearly explain open registration and the localhost-only deployment boundary.

This follow-up does not implement role-based dashboards or RBAC; those remain a separate later phase as agreed.
