"""EZLA Update Host — a small standalone file host for signed releases (deploy on a VPS behind HTTPS).

It stores release packages and serves manifests. It NEVER holds the signing key: every publish must
already carry a valid Ed25519 signature from your key, so a stolen publish token alone cannot push a
malicious update to installed copies.

Run:   EZLA_UPDATE_PUBLISH_TOKEN=... EZLA_UPDATE_PUBLIC_KEY=... EZLA_UPDATE_BASE=https://updates.example.com \
       uvicorn server:app --host 127.0.0.1 --port 8780      (put Caddy/nginx with TLS in front)
"""
import base64, hashlib, hmac, json, os, re, shutil, tempfile
from pathlib import Path
from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse

STORE = Path(os.getenv("EZLA_UPDATE_STORE", "./store")).resolve()
TOKEN = os.getenv("EZLA_UPDATE_PUBLISH_TOKEN", "").strip()
PUBKEY = os.getenv("EZLA_UPDATE_PUBLIC_KEY", "").strip()
BASE = os.getenv("EZLA_UPDATE_BASE", "").strip().rstrip("/")
MAX_BYTES = int(os.getenv("EZLA_UPDATE_MAX_MB", "200")) * 1024 * 1024
VER = re.compile(r"\d+\.\d+\.\d+")
app = FastAPI(title="EZLA Update Host", docs_url=None, redoc_url=None, openapi_url=None)

def _canonical(p): return json.dumps(p, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
def _err(msg, code): return JSONResponse({"error": msg}, status_code=code)
def _parts(v): return tuple(int(x) for x in v.split("."))

def _verify(m: dict) -> None:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    key = base64.b64decode(PUBKEY, validate=True)
    sig = base64.b64decode(str(m.get("signature", "")), validate=True)
    Ed25519PublicKey.from_public_bytes(key).verify(sig, _canonical({k: v for k, v in m.items() if k != "signature"}))

def _rebuild_manifests() -> None:
    rels = []
    for d in (STORE / "releases").glob("*/manifest.json"):
        try: m = json.loads(d.read_text()); rels.append(m)
        except ValueError: pass
    rels.sort(key=lambda m: _parts(m["version"]))
    stable = [m for m in rels if m["channel"] == "stable"]
    for name, pick in (("manifest.json", stable), ("manifest-beta.json", rels)):
        if pick:
            tmp = STORE / (name + ".tmp"); tmp.write_text(json.dumps(pick[-1], indent=1)); os.replace(tmp, STORE / name)

@app.get("/health")
def health(): return {"ok": True, "configured": bool(TOKEN and PUBKEY and BASE)}

@app.get("/manifest.json")
def manifest(): return _serve(STORE / "manifest.json")

@app.get("/manifest-beta.json")
def manifest_beta(): return _serve(STORE / "manifest-beta.json" if (STORE / "manifest-beta.json").exists() else STORE / "manifest.json")

def _serve(p: Path):
    if not p.is_file(): return _err("No release has been published yet.", 404)
    return FileResponse(p, media_type="application/json", headers={"Cache-Control": "no-cache"})

@app.get("/packages/{name}")
def package(name: str):
    if not re.fullmatch(r"ezla-\d+\.\d+\.\d+\.zip", name): return _err("Not found.", 404)
    p = STORE / "packages" / name
    return FileResponse(p, media_type="application/zip") if p.is_file() else _err("Not found.", 404)

@app.post("/publish")
async def publish(request: Request, manifest: str = Form(...), package: UploadFile = File(...)):
    if not (TOKEN and PUBKEY and BASE): return _err("Server is not configured (token, public key and base URL are required).", 503)
    got = request.headers.get("authorization", "")
    if not hmac.compare_digest(got.encode(), ("Bearer " + TOKEN).encode()): return _err("Unauthorized.", 401)
    try: m = json.loads(manifest); assert isinstance(m, dict)
    except Exception: return _err("Manifest is not valid JSON.", 400)
    ver = str(m.get("version", ""))
    if not VER.fullmatch(ver) or m.get("channel") not in ("stable", "beta"): return _err("Invalid version or channel.", 400)
    if m.get("package_url") != "%s/packages/ezla-%s.zip" % (BASE, ver): return _err("package_url does not match this host.", 400)
    try: _verify(m)
    except Exception: return _err("Manifest signature is not valid for the configured public key.", 403)
    if (STORE / "releases" / ver / "manifest.json").exists(): return _err("Version %s was already published." % ver, 409)
    (STORE / "packages").mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=STORE, suffix=".part"); h = hashlib.sha256(); size = 0
    try:
        with os.fdopen(fd, "wb") as out:
            while chunk := await package.read(1 << 20):
                size += len(chunk)
                if size > MAX_BYTES: return _err("Package is too large.", 413)
                h.update(chunk); out.write(chunk)
        if h.hexdigest() != m.get("sha256") or size != m.get("size"): return _err("Package does not match the signed SHA-256/size.", 400)
        os.replace(tmp, STORE / "packages" / ("ezla-%s.zip" % ver)); tmp = None
    finally:
        if tmp: Path(tmp).unlink(missing_ok=True)
    rdir = STORE / "releases" / ver; rdir.mkdir(parents=True, exist_ok=True)
    (rdir / "manifest.json").write_text(json.dumps(m, indent=1))
    _rebuild_manifests()
    return {"ok": True, "version": ver}
