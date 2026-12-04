"""Owner-side release publishing (V5.4).

The Ed25519 PRIVATE signing key lives only in data/release_signing.key on the publisher's own
machine (mode 0600, git-ignored, never inside a release package). The update host never sees it,
so a compromised host cannot forge an update that installed copies would accept.
"""
from __future__ import annotations
import base64, hashlib, json, os, shutil, time, zipfile
from pathlib import Path
import httpx
from integrations import updater
from integrations.updater import UpdateError


def _key_path() -> Path: return updater.DATA / "release_signing.key"
def _releases() -> Path:
    p = updater.DATA / "releases"; p.mkdir(parents=True, exist_ok=True); return p
def base_url() -> str: return os.getenv("EZLA_UPDATE_PUBLISH_BASE", "").strip().rstrip("/")
def _token() -> str: return os.getenv("EZLA_UPDATE_PUBLISH_TOKEN", "").strip()

def _load_private():
    from cryptography.hazmat.primitives.serialization import load_pem_private_key
    return load_pem_private_key(_key_path().read_bytes(), password=None)

def _public_b64(priv) -> str:
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    return base64.b64encode(priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)).decode()

def key_status() -> dict:
    if not _key_path().is_file(): return {"configured": False, "public_key": ""}
    try: return {"configured": True, "public_key": _public_b64(_load_private())}
    except Exception: return {"configured": False, "public_key": "", "error": "Signing key file is unreadable."}

def generate_key() -> dict:
    if _key_path().exists():
        raise UpdateError("A signing key already exists. It is never overwritten: replacing it would stop every installed copy from accepting updates.")
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat
    updater.DATA.mkdir(parents=True, exist_ok=True)
    pem = Ed25519PrivateKey.generate().private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption())
    fd = os.open(str(_key_path()), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as f: f.write(pem)
    return key_status()

def sign(payload: dict) -> str:
    return base64.b64encode(_load_private().sign(updater.canonical_bytes(payload))).decode()

def write_shipped_config() -> dict:
    """Write update_config.json (public data only) so the NEXT package you build carries the update source."""
    ks, base = key_status(), base_url()
    if not ks["configured"]: raise UpdateError("Create the signing key first.")
    if not base.startswith("https://"): raise UpdateError("Set EZLA_UPDATE_PUBLISH_BASE to your https update host first.")
    cfg = {"manifest_url": base + "/manifest.json", "public_key": ks["public_key"]}
    (updater.ROOT / "update_config.json").write_text(json.dumps(cfg, indent=1) + "\n", encoding="utf-8")
    return cfg

def list_releases() -> list[dict]:
    out = []
    for d in sorted(_releases().iterdir(), key=lambda p: p.name):
        try:
            m = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
            meta = json.loads((d / "meta.json").read_text(encoding="utf-8")) if (d / "meta.json").exists() else {}
            out.append({"version": m["version"], "channel": m["channel"], "published": m.get("published"), "pushed": bool(meta.get("pushed"))})
        except (OSError, ValueError, KeyError): continue
    return sorted(out, key=lambda r: updater.parts(r["version"]), reverse=True)

def publisher_status() -> dict:
    return {**key_status(), "base_url": base_url(), "push_configured": bool(base_url() and _token()),
            "shipped_config": bool(updater._shipped_config().get("public_key")), "releases": list_releases()[:10]}

def publish(zip_path, notes: str = "", channel: str = "stable") -> dict:
    channel = str(channel).lower()
    if channel not in ("stable", "beta"): raise UpdateError("Choose stable or beta.")
    base = base_url()
    if not base.startswith("https://"): raise UpdateError("Set EZLA_UPDATE_PUBLISH_BASE to your https update host (in .env) before publishing.")
    ks = key_status()
    if not ks["configured"]: raise UpdateError("Create the signing key first.")
    meta = updater.validate_package(zip_path)          # structure, forbidden files, syntax
    version = meta["version"]
    known = list_releases()
    retry = bool(known) and known[0]["version"] == version and not known[0]["pushed"] and bool(_token())   # a failed auto-upload may be retried
    if known and not retry and updater.parts(version) <= updater.parts(known[0]["version"]):
        raise UpdateError("Version %s is not newer than your latest published release %s. Bump the VERSION file." % (version, known[0]["version"]))
    warnings = []
    try:
        with zipfile.ZipFile(zip_path) as zf:
            cfg = json.loads(zf.read(meta["prefix"] + "update_config.json"))
        if cfg.get("public_key") != ks["public_key"] or cfg.get("manifest_url") != base + "/manifest.json":
            warnings.append("update_config.json inside this package does not match your current key/host.")
    except (KeyError, ValueError):
        warnings.append("This package has no update_config.json, so installs that do not already have one cannot check for later updates.")
    pkg = Path(zip_path); sha = updater._sha256_file(pkg)
    payload = {"version": version, "channel": channel, "notes": str(notes)[:12000], "sha256": sha, "size": pkg.stat().st_size,
               "package_url": "%s/packages/ezla-%s.zip" % (base, version), "published": int(time.time())}
    payload["signature"] = sign(payload)
    rdir = _releases() / version; rdir.mkdir(exist_ok=True)
    shutil.copyfile(pkg, rdir / ("ezla-%s.zip" % version))
    (rdir / "manifest.json").write_text(json.dumps(payload, indent=1), encoding="utf-8")
    pushed, message = False, "Saved locally in data/releases/%s/. Upload manifest.json and the ZIP to your update host to release it." % version
    (rdir / "meta.json").write_text(json.dumps({"pushed": False}), encoding="utf-8")
    token = _token()
    if token:
        try:
            with open(rdir / ("ezla-%s.zip" % version), "rb") as fh:
                r = httpx.post(base + "/publish", headers={"Authorization": "Bearer " + token},
                               data={"manifest": json.dumps(payload)}, files={"package": ("ezla-%s.zip" % version, fh, "application/zip")},
                               timeout=httpx.Timeout(30, write=600, read=120), follow_redirects=False)
            if r.status_code >= 300:
                try: detail = r.json().get("error") or r.text
                except ValueError: detail = r.text
                raise UpdateError("Update host refused the release (%s): %s" % (r.status_code, str(detail)[:200]))
            pushed, message = True, "Published. Installed copies will see version %s when they check for updates." % version
        except httpx.HTTPError as e:
            raise UpdateError("Could not reach the update host: %s" % str(e)[:160])
    (rdir / "meta.json").write_text(json.dumps({"pushed": pushed}), encoding="utf-8")
    return {"ok": True, "version": version, "channel": channel, "sha256": sha, "pushed": pushed, "message": message, "warnings": warnings}
