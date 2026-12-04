# EZLA update system (V5.4)

## Who does what
| Role | Where | Does |
|---|---|---|
| **Publisher** (you, the Owner) | your EZLA → Advanced Tools → Update center | uploads `ezla_v6.zip`; EZLA signs and sends it to the update host |
| **Update host** | small VPS running `update_server/` (HTTPS) | stores packages, serves `manifest.json` |
| **Everyone else** | their EZLA → Update center (Owner of their own copy) | *Check for updates* → *Install* |

EZLA binds to localhost, so each person runs their own copy. The update host is the one shared place they all reach.

## One-time setup
1. Update center → **Create signing key** (stays on your computer; never overwritten).
2. Deploy `update_server/` (see its README) with your public key, a publish token and your https address.
3. Put `EZLA_UPDATE_PUBLISH_BASE` and `EZLA_UPDATE_PUBLISH_TOKEN` in your `.env`; restart.
4. Update center → **Save update config**. This writes `update_config.json` (public key + manifest URL). Every ZIP you build from now on carries it, so installed copies know where to look.
5. Give people that build once (v5.4.0). From then on they update themselves.

## Releasing v6
1. Make the changes, set `VERSION` to `6.0.0`.
2. Zip the project folder. Exclude `data/`, `.env`, `.venv` (publishing refuses packages that contain them).
3. Update center → choose the ZIP, add release notes, pick Stable/Beta → **Publish release**.

## What users see
*Check for updates* → "Version 6.0.0 is available" + notes → **Install**. EZLA downloads, verifies, backs up, applies. Then restart EZLA. **Roll back** is available afterwards.

## Verification chain
manifest signature (Ed25519, covers version, notes, URL, SHA-256, size) → HTTPS → SHA-256 of the file → zip inspection (no `..`, symlinks, secrets, `data/`) → Python syntax check → backup → apply. Any failure installs nothing.

## Limits to know
- Files deleted in a new version are not removed from old installs (only added/changed files are written).
- Restart is manual. Dependency changes are reported but not auto-installed.
- Losing `data/release_signing.key` means you can no longer publish updates that existing copies accept. Back it up offline.
- Anyone signed in as Owner on the publisher's machine can publish; protect that account.
