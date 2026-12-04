# EZLA V2.8.5 — Google Sign-In + Gmail

V2.8.5 adds optional Google OAuth 2.0 authentication and Gmail API integration while preserving the V2.8.4.3 interface and existing local features.

- Sign in to the EZLA workspace with a Google account using OAuth 2.0 (signed local session, up to 30 days).
- Display the connected Google profile/email.
- List recent inbox messages, open plain-text message bodies, and send email through Gmail API.
- Refresh access tokens automatically when a refresh token is available.
- Encrypt OAuth tokens at rest under `data/` with owner-only file permissions.
- Disconnect Google and remove the saved OAuth token.
- Existing SMTP/IMAP settings remain available for legacy reminder mail workflows.

See [GOOGLE_GMAIL_SETUP.md](GOOGLE_GMAIL_SETUP.md) for Google Cloud configuration and setup instructions.

Run with `./start.sh`. The first launch installs the new `cryptography` dependency into the project's virtual environment.


The first launch now opens a Google sign-in screen. Configure a Google OAuth Web application Client ID and Client Secret there before connecting. The exact redirect URI and Gmail API setup are documented in `GOOGLE_GMAIL_SETUP.md`.
