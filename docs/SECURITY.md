# EZLA V5.2.0 Security Architecture

## Security boundaries

- FastAPI remains bound to loopback by the launcher.
- Private API routes require a verified email OTP session.
- Browser state-changing requests require an exact same-origin match (scheme, host and port); a different localhost port, cross-site origin, missing Origin or opaque origin is rejected.
- Each account uses a separate SQLite database and private file workspace. Database and account-directory permissions are restricted where supported.
- Desktop screen reading and application launching require `EZLA_OWNER_EMAIL` to match the signed-in account.
- Python execution is disabled by default and runs only through bubblewrap (`bwrap`) with namespaces, no network namespace access, a read-only system image, isolated temporary workspace, resource limits and timeout. If bubblewrap is unavailable, execution fails closed.
- System command confirmations are one-use, short-lived, account-bound and command-bound. Per-account revocations are honored.
- Mailbox passwords are encrypted before storage. Linux Secret Service via optional `keyring` is preferred; otherwise a Fernet key is stored in the account-private directory with restrictive permissions. The fallback does not protect against compromise of the same OS account.
- Update metadata is rejected unless its Ed25519 signature verifies against `EZLA_UPDATE_PUBLIC_KEY`. A package URL also requires a SHA-256 digest. Automatic installation remains disabled.
- ZIP memory imports and audio uploads have bounded sizes and resource checks.
- Security-relevant actions are recorded in per-account `security_audit.jsonl` files without logging message bodies or credentials.
- Responses include basic browser security headers and avoid exposing selected internal exception details.

## Deployment configuration

1. Copy `.env.example` to `.env`.
2. Set `EZLA_OWNER_EMAIL` to the trusted local owner account.
4. Registration is open by design; any valid email may request an OTP.
5. Exact same-origin checks are mandatory for browser state-changing requests; there is no missing-Origin bypass.
5. Install bubblewrap with the OS package manager (`sudo apt install bubblewrap` on Linux Mint/Ubuntu). Do not run EZLA itself as root.
6. Enable the Code capability only after confirming `bwrap` works for the EZLA OS user.
7. Configure an Ed25519 update public key before pointing EZLA at a production update manifest.

## Important limitations

- Account-specific SQLite files are application-level tenant isolation, not separate Linux users. A compromise of the shared EZLA process or OS account can expose all accounts accessible to that process.
- The fallback connector key file is protected by filesystem permissions but is stored alongside encrypted account data. Linux Secret Service is preferred.
- `bwrap` availability and namespace policy vary by distribution. Validate the sandbox on the target laptop.
- EZLA is intended for localhost use. Do not expose the service to a LAN or public network without a separate security review.
- This audit is not a penetration test or formal certification.


## V5.3 role-based access control

See `RBAC_V5_3.md` for the full role matrix and operations. Owner/Admin/User/Guest permissions are checked in the authenticated request middleware, not merely hidden in the browser. New accounts default to User. Owner-only system and desktop capabilities remain restricted to the active Owner role. Guest chat is process-memory-only and the backend denies persistent data endpoints and uploads.
