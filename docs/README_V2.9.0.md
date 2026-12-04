# EZLA V2.9.0 — Google Sign-In fix

This release fixes the first-run Google login configuration flow.

- Client ID and Client Secret inputs remain visible on the EZLA login page, even if incorrect credentials were saved previously.
- Credentials can be replaced from the login page without signing in.
- Client ID format validation catches common mistakes such as entering a Gmail address or Google Cloud Project ID.
- OAuth callback URI is aligned with the actual local launcher: `http://127.0.0.1:8765/api/auth/google/callback`.
- The setup guide and Account & mail settings show the same callback URI.

See `V2.9.0_GOOGLE_LOGIN_FIX.md` and `GOOGLE_GMAIL_SETUP.md` for setup instructions.
