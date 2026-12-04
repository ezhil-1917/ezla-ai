# EZLA Update Host

A tiny server that hosts signed EZLA releases. Deploy it once (any small VPS), then publish new
versions from the Owner's **Update Center** inside EZLA.

## Set up (one time)
1. In EZLA (Owner) → Advanced Tools → Update center → **Create signing key**. Copy the public key.
2. On the VPS:
   ```
   pip install -r requirements.txt
   export EZLA_UPDATE_BASE=https://updates.example.com        # your public https address
   export EZLA_UPDATE_PUBLIC_KEY=<public key from step 1>
   export EZLA_UPDATE_PUBLISH_TOKEN=$(openssl rand -hex 32)    # keep this; EZLA needs it too
   uvicorn server:app --host 127.0.0.1 --port 8780
   ```
   Put Caddy or nginx with HTTPS in front (see ../docs/HTTPS_SETUP.md). Plain http is refused by EZLA.
3. In your EZLA `.env`:
   ```
   EZLA_UPDATE_PUBLISH_BASE=https://updates.example.com
   EZLA_UPDATE_PUBLISH_TOKEN=<same token>
   ```
4. Update center → **Save update config** (writes `update_config.json`), then build your release ZIP.

## Releasing a new version
Bump `VERSION`, zip the project folder (without `data/`, `.env`, `.venv`), and in Update center choose
the ZIP → **Publish**. Installed copies see it under *Check for updates*.

Security: the host verifies your signature but never holds the private key. Even if the host or the
token is stolen, installed copies reject anything not signed by your key.
