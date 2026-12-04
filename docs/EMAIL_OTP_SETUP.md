# EZLA V5.2.0 — Open email OTP registration

EZLA uses a six-digit email one-time password (OTP) for both registration and sign-in. **Registration is open by design:** anyone with access to a valid email inbox may create an account. There is no invite-only allowlist, registration approval queue, or account restriction switch.

Open registration does not grant administrative or operating-system privileges. Owner-only local desktop capabilities remain disabled unless `EZLA_OWNER_EMAIL` is configured to the trusted owner's verified email. Public registration and privileged authorization are separate concerns.

## Configure the EZLA verification-email sender

1. Use a dedicated Gmail account for EZLA's outgoing verification messages.
2. Enable 2-Step Verification on that Gmail account.
3. Create a Google App Password for EZLA (Google Account → Security → 2-Step Verification → App passwords).
4. Copy `.env.example` to `.env` in the extracted `ezla_v5` directory.
5. Set `EZLA_SMTP_EMAIL` and `EZLA_SMTP_APP_PASSWORD`. Do not use the normal Gmail password.
6. Set `EZLA_OWNER_EMAIL` to the trusted owner's own email address.
7. Keep `.env` private. It is excluded from Git; never upload or share it.
8. Launch EZLA with `./start.sh`.

Example:

```env
EZLA_OWNER_EMAIL=owner@example.com
EZLA_SMTP_EMAIL=ezla.sender@gmail.com
EZLA_SMTP_APP_PASSWORD=abcdefghijklmnop
EZLA_SMTP_HOST=smtp.gmail.com
EZLA_SMTP_PORT=587
```

## Sign-in security

- Any valid email address may request an OTP.
- OTPs are generated using a cryptographically secure random generator.
- Codes expire after five minutes and are single-use.
- A maximum of five incorrect attempts is allowed per code.
- Request throttling is applied per email and per client IP.
- Rate-limit slot consumption and incorrect-OTP attempt increments use atomic SQLite transactions to resist concurrent-request races.
- OTPs are stored as keyed hashes, not plaintext.
- Sessions are signed, stored by token hash for revocation, HttpOnly, SameSite=Lax, and expire after seven days.
- Each verified email is assigned its own tenant database and private file directory.
- Existing legacy data is not automatically copied into a new account.
- Browser state-changing requests must carry an exact same-origin Origin header, including matching scheme, host and port. Another service on a different localhost port is not trusted.
- Owner-only desktop controls require a matching `EZLA_OWNER_EMAIL`.

## Important local-only deployment boundary

This build is designed for a local desktop session. Keep EZLA bound to loopback (`127.0.0.1` / `localhost`). Do not expose it to a LAN or public internet. A hosted deployment needs HTTPS, Secure cookies, a trusted reverse-proxy design, production CSRF/session controls, per-tenant operating-system isolation and a separate security review.

## Existing installations

If `.env` contains legacy `EZLA_RESTRICT_ACCOUNTS` or `EZLA_ALLOWED_EMAILS` variables, they are ignored by this open-registration build. Remove those obsolete lines to avoid confusion. Preserve your existing SMTP sender settings and owner email when merging the new template.
