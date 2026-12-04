"""EZLA update client (V5.4).

Flow:  signed manifest check -> HTTPS download -> SHA-256 check -> package inspection
       -> staged extract + syntax check -> backup -> apply -> restart (manual).
Nothing is installed without an Owner clicking Install, a valid Ed25519 signature over
the manifest, and a matching SHA-256 of the package. User data (data/, .env, .venv, keys,
databases) is never read from or written by an update package.
"""
from __future__ import annotations
import asyncio, base64, hashlib, hmac, json, os, re, shutil, stat, tempfile, threading, time, zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import urljoin
import httpx
from memory import database as db

ROOT = Path(__file__).resolve().parent.parent      # tests may monkeypatch ROOT / DATA
DATA = ROOT / "data"
MB = 1024 * 1024
MAX_FILES = 5000
MAX_UNPACKED = 600 * MB
_LOCK = threading.Lock()
_VER = re.compile(r"\d+\.\d+\.\d+")


class UpdateError(ValueError):
    """A user-presentable update failure."""


# ---------------------------------------------------------------- config / versions
def _updates() -> Path:
    p = DATA / "updates"; p.mkdir(parents=True, exist_ok=True); return p

def current_version() -> str:
    try:
        v = (ROOT / "VERSION").read_text().strip()
        if _VER.fullmatch(v): return v
    except OSError:
        pass
    from core.self_awareness import VERSION
    return VERSION

def parts(v: str) -> tuple:
    return tuple(int(x) for x in v.split("."))

def _shipped_config() -> dict:
    try:
        d = json.loads((ROOT / "update_config.json").read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}

def config() -> dict:
    """Environment wins; update_config.json (shipped inside the package, public data only) is the default."""
    shipped = _shipped_config()
    return {"manifest_url": (os.getenv("EZLA_UPDATE_MANIFEST_URL", "").strip() or str(shipped.get("manifest_url", "")).strip()),
            "public_key": (os.getenv("EZLA_UPDATE_PUBLIC_KEY", "").strip() or str(shipped.get("public_key", "")).strip())}

def canonical_bytes(payload: dict) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

def _channel() -> str:
    return str(db.get_setting("v5_update_channel", os.getenv("EZLA_UPDATE_CHANNEL", "stable"))).strip().lower()

def status() -> dict:
    cfg = config(); ch = _channel()
    return {"current_version": current_version(), "channel": ch, "configured": bool(cfg["manifest_url"]),
            "signing_key_configured": bool(cfg["public_key"]), "automatic_install_enabled": False,
            "message": "Update source is not configured." if not cfg["manifest_url"] else
            "Update source configured. Updates install only after signature + SHA-256 verification, a backup, and your approval."}


# ---------------------------------------------------------------- manifest
def verify_manifest(data: dict, public_key_b64: str) -> dict:
    """Validate a manifest dict and its Ed25519 signature; return the normalised release. Raises ValueError."""
    version = str(data.get("version", ""))
    if not _VER.fullmatch(version): raise ValueError("Invalid release version.")
    rel = {"version": version, "channel": str(data.get("channel", "stable")), "notes": str(data.get("notes", ""))[:12000],
           "package_url": str(data.get("package_url", "")), "sha256": str(data.get("sha256", "")).lower(),
           "signature": str(data.get("signature", "")), "size": data.get("size"), "published": data.get("published")}
    if rel["channel"] not in ("stable", "beta"): raise ValueError("Unsupported release channel.")
    if rel["package_url"] and not rel["package_url"].startswith("https://"): raise ValueError("Update package URL must use HTTPS.")
    if rel["sha256"] and not re.fullmatch(r"[0-9a-f]{64}", rel["sha256"]): raise ValueError("Invalid SHA-256 digest in update manifest.")
    if rel["package_url"] and not rel["sha256"]: raise ValueError("A package URL requires a SHA-256 integrity digest.")
    if rel["size"] is not None and not (isinstance(rel["size"], int) and 0 < rel["size"] < 10 * 1024 * MB): raise ValueError("Invalid package size.")
    if not public_key_b64 or not rel["signature"]:
        raise ValueError("Update manifest is unsigned or EZLA_UPDATE_PUBLIC_KEY is not configured.")
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        key = base64.b64decode(public_key_b64, validate=True)
        if len(key) != 32: raise ValueError("Invalid Ed25519 public key length.")
        sig = base64.b64decode(rel["signature"], validate=True)
        Ed25519PublicKey.from_public_bytes(key).verify(sig, canonical_bytes({k: v for k, v in data.items() if k != "signature"}))
    except Exception as exc:
        raise ValueError("Update manifest signature verification failed.") from exc
    rel["signature_valid"] = True
    return rel

def _manifest_url(base: str, channel: str) -> str:
    if channel == "beta" and base.endswith("/manifest.json"):
        return base[:-len("manifest.json")] + "manifest-beta.json"
    return base

async def check() -> dict:
    s = status(); cfg = config(); api = cfg["manifest_url"]
    if not api: return {**s, "available_update": False, "release": None}
    if not api.startswith("https://"): return {**s, "available_update": False, "error": "Update manifest must use HTTPS."}
    try:
        async with httpx.AsyncClient(timeout=12, follow_redirects=False) as client:
            r = await client.get(_manifest_url(api, s["channel"]), headers={"Accept": "application/json"})
            r.raise_for_status(); data = r.json()
        if not isinstance(data, dict): raise ValueError("Invalid manifest.")
        rel = verify_manifest(data, cfg["public_key"])
        available = parts(rel["version"]) > parts(current_version()) and (rel["channel"] == "stable" or s["channel"] == "beta")
        ready = bool(available and rel["package_url"] and rel["sha256"])
        msg = ("Version %s is available. Review the notes, then install." % rel["version"]) if ready else (
            "You are up to date." if not available else "Release found but it has no downloadable package.")
        return {**s, "available_update": available, "release": rel, "install_ready": ready, "message": msg}
    except Exception as e:
        return {**s, "available_update": False, "error": str(e)[:300]}


# ---------------------------------------------------------------- package inspection
_SECRET_SUFFIX = {".pem", ".key", ".p12", ".pfx", ".crt", ".db", ".sqlite", ".sqlite3", ".enc"}
_SKIP_COMPONENTS = {".git", ".venv", "venv", "__pycache__", "node_modules"}

def forbidden(rel: str) -> str | None:
    """Why this path may never be shipped in / written by an update (user data and secrets)."""
    p = PurePosixPath(rel); ps = p.parts; name = p.name.lower()
    if not ps: return "empty path"
    if ps[0] == "data" and rel != "data/.gitkeep": return "user data directory"
    if any(x in _SKIP_COMPONENTS for x in ps): return "environment/cache directory"
    if name.startswith(".env") and name != ".env.example": return "environment secrets file"
    if p.suffix.lower() in _SECRET_SUFFIX or ".db-" in name or name.startswith(("id_rsa", "id_ed25519")): return "key or database file"
    return None

def _max_zip() -> int:
    try: return max(1, int(os.getenv("EZLA_UPDATE_MAX_MB", "200"))) * MB
    except ValueError: return 200 * MB

def inspect_package(path) -> dict:
    """Validate a release zip without extracting. Returns {version, prefix, files:[(ZipInfo, rel)], unpacked}."""
    p = Path(path)
    if not p.is_file(): raise UpdateError("Package file not found.")
    if p.stat().st_size > _max_zip(): raise UpdateError("Package is larger than the allowed size.")
    try: zf = zipfile.ZipFile(p)
    except zipfile.BadZipFile: raise UpdateError("The package is not a valid ZIP file.")
    with zf:
        infos = [i for i in zf.infolist() if not i.filename.startswith("__MACOSX/") and PurePosixPath(i.filename).name != ".DS_Store"]
        if len(infos) > MAX_FILES: raise UpdateError("Package contains too many files.")
        total = 0
        for i in infos:
            n = i.filename
            if "\x00" in n or "\\" in n or n.startswith("/") or re.match(r"^[A-Za-z]:", n) or ".." in PurePosixPath(n).parts:
                raise UpdateError("Package contains an unsafe path: %r" % n[:80])
            if stat.S_ISLNK((i.external_attr >> 16) & 0xFFFF): raise UpdateError("Package contains a symbolic link, which is not allowed.")
            if i.flag_bits & 0x1: raise UpdateError("Encrypted ZIP entries are not allowed.")
            if i.compress_size and i.file_size > MB and i.file_size / i.compress_size > 1000: raise UpdateError("Package looks like a decompression bomb.")
            total += i.file_size
        if total > MAX_UNPACKED: raise UpdateError("Package is too large when unpacked.")
        files = [i for i in infos if not i.is_dir()]
        names = {i.filename for i in files}
        prefix = ""
        if "VERSION" not in names:
            tops = {PurePosixPath(i.filename).parts[0] for i in files}
            if len(tops) == 1 and (next(iter(tops)) + "/VERSION") in names: prefix = next(iter(tops)) + "/"
            else: raise UpdateError("Package must contain a VERSION file at its top level.")
        out = []
        for i in files:
            if not i.filename.startswith(prefix): raise UpdateError("Package has files outside its top folder.")
            rel = i.filename[len(prefix):]
            why = forbidden(rel)
            if why: raise UpdateError("Package contains %s (%s). Remove it and rebuild the ZIP." % (rel, why))
            out.append((i, rel))
        rels = {r for _, r in out}
        for need in ("main.py", "VERSION", "core/self_awareness.py", "frontend/index.html"):
            if need not in rels: raise UpdateError("Package is missing required file: %s" % need)
        ver = zf.read(prefix + "VERSION")[:32].decode("utf-8", "replace").strip()
        if not _VER.fullmatch(ver): raise UpdateError("Package VERSION file is not in x.y.z form.")
    return {"version": ver, "prefix": prefix, "files": out, "unpacked": total}

def _stage(pkg, dest: Path) -> dict:
    meta = inspect_package(pkg)
    shutil.rmtree(dest, ignore_errors=True); dest.mkdir(parents=True)
    base = dest.resolve()
    with zipfile.ZipFile(pkg) as zf:
        for info, rel in meta["files"]:
            target = (base / rel).resolve()
            if base not in target.parents: raise UpdateError("Unsafe path in package.")
            target.parent.mkdir(parents=True, exist_ok=True)
            written = 0
            with zf.open(info) as src, open(target, "wb") as out:
                while True:
                    chunk = src.read(65536)
                    if not chunk: break
                    written += len(chunk)
                    if written > info.file_size + 1024: raise UpdateError("Package entry is larger than declared.")
                    out.write(chunk)
            os.chmod(target, 0o755 if rel.endswith(".sh") or ((info.external_attr >> 16) & 0o111) else 0o644)
    return meta

def _compile_check(stage: Path) -> None:
    for f in sorted(stage.rglob("*.py")):
        try: compile(f.read_bytes(), str(f), "exec")
        except SyntaxError as e:
            raise UpdateError("Package has a Python syntax error in %s (line %s): %s" % (f.relative_to(stage).as_posix(), e.lineno, e.msg))

def validate_package(path) -> dict:
    """Full pre-flight used by the publisher: inspect + stage + compile every .py file."""
    tmp = Path(tempfile.mkdtemp(prefix="ezla_validate_"))
    try:
        meta = _stage(path, tmp / "s"); _compile_check(tmp / "s"); return meta
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- state / backup / apply / restore
def _state_path() -> Path: return _updates() / "last_install.json"

def read_state() -> dict:
    try: return json.loads(_state_path().read_text(encoding="utf-8"))
    except (OSError, ValueError): return {}

def _write_state(st: dict) -> None:
    tmp = _state_path().with_suffix(".tmp"); tmp.write_text(json.dumps(st, indent=1), encoding="utf-8"); os.replace(tmp, _state_path())

def _walk_files(root: Path, skip_top: set[str]):
    for dp, dn, fn in os.walk(root):
        rel_dir = Path(dp).relative_to(root)
        dn[:] = [d for d in dn if not (rel_dir == Path(".") and d in skip_top) and d not in _SKIP_COMPONENTS]
        for f in fn: yield Path(dp) / f

def _backup(old: str) -> tuple[Path, bool]:
    bdir = _updates() / "backups"; bdir.mkdir(exist_ok=True)
    final = bdir / ("ezla-%s-%s.zip" % (old, time.strftime("%Y%m%d-%H%M%S"))); part = final.with_suffix(".part")
    data_ok = True
    with zipfile.ZipFile(part, "w", zipfile.ZIP_DEFLATED) as z:
        for f in _walk_files(ROOT, {"data"}):
            rel = f.relative_to(ROOT).as_posix()
            if forbidden(rel) is None and not f.is_symlink(): z.write(f, "code/" + rel)
        # safety snapshot of user data (never restored automatically); skipped if very large
        files = [f for f in _walk_files(DATA, {"updates"}) if not f.is_symlink()] if DATA.is_dir() else []
        if sum(f.stat().st_size for f in files) <= 500 * MB:
            for f in files: z.write(f, "data/" + f.relative_to(DATA).as_posix())
        else: data_ok = False
    os.chmod(part, 0o600); os.replace(part, final)
    for old_b in sorted(bdir.glob("ezla-*.zip"))[:-5]: old_b.unlink(missing_ok=True)
    return final, data_ok

def _apply(stage: Path) -> list[str]:
    added = []
    rels = sorted((f.relative_to(stage).as_posix() for f in stage.rglob("*") if f.is_file()), key=lambda r: (r == "VERSION", r))
    for rel in rels:
        if forbidden(rel): continue
        target = ROOT / rel; existed = target.exists()
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_name(target.name + ".ezla-new")
        shutil.copy2(stage / rel, tmp); os.replace(tmp, target)
        if not existed: added.append(rel)
    return added

def _restore(backup: Path, added: list[str]) -> None:
    with zipfile.ZipFile(backup) as z:
        items = [(i, i.filename[5:]) for i in z.infolist() if i.filename.startswith("code/") and not i.is_dir()]
        for i, rel in sorted(items, key=lambda t: (t[1] == "VERSION", t[1])):
            if forbidden(rel) or ".." in PurePosixPath(rel).parts: continue
            target = ROOT / rel; target.parent.mkdir(parents=True, exist_ok=True)
            tmp = target.with_name(target.name + ".ezla-new")
            with z.open(i) as src, open(tmp, "wb") as out: shutil.copyfileobj(src, out)
            os.chmod(tmp, 0o755 if rel.endswith(".sh") else 0o644); os.replace(tmp, target)
    for rel in added:
        if forbidden(rel) or ".." in PurePosixPath(rel).parts: continue
        (ROOT / rel).unlink(missing_ok=True)

def _sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()


# ---------------------------------------------------------------- install / rollback
def install_package(zip_path, *, expected_version: str | None = None, expected_sha256: str | None = None) -> dict:
    """Install an already-trusted package file. The caller must have verified the signed manifest."""
    if not _LOCK.acquire(blocking=False): raise UpdateError("Another update is already running.")
    work = Path(tempfile.mkdtemp(prefix="ezla_stage_", dir=_updates()))
    try:
        zip_path = Path(zip_path)
        if expected_sha256 and not hmac.compare_digest(_sha256_file(zip_path), expected_sha256.lower()):
            raise UpdateError("Package SHA-256 does not match the signed manifest. Nothing was installed.")
        meta = _stage(zip_path, work / "stage")
        new, old = meta["version"], current_version()
        if expected_version and new != expected_version: raise UpdateError("Package version does not match the signed manifest.")
        if parts(new) <= parts(old): raise UpdateError("Package version %s is not newer than the installed %s." % (new, old))
        _compile_check(work / "stage")
        if shutil.disk_usage(ROOT).free < meta["unpacked"] * 3 + 100 * MB: raise UpdateError("Not enough free disk space to install safely.")
        req_before = _sha256_file(ROOT / "requirements.txt") if (ROOT / "requirements.txt").exists() else ""
        backup, data_ok = _backup(old)
        try: added = _apply(work / "stage")
        except Exception as e:
            _restore(backup, [])
            raise UpdateError("Install failed (%s). Your previous version was restored." % str(e)[:160])
        req_after = _sha256_file(ROOT / "requirements.txt") if (ROOT / "requirements.txt").exists() else ""
        st = {"from_version": old, "to_version": new, "backup": backup.name, "added": added, "ts": int(time.time()),
              "status": "applied", "data_backed_up": data_ok, "requirements_changed": req_before != req_after}
        _write_state(st)
        return {"ok": True, **st, "restart_required": True}
    finally:
        shutil.rmtree(work, ignore_errors=True); _LOCK.release()

def _download(url: str, dest: Path, max_bytes: int) -> tuple[str, int]:
    h = hashlib.sha256(); size = 0
    try:
        with httpx.Client(timeout=httpx.Timeout(30, read=120), follow_redirects=False) as c:
            for _ in range(4):
                with c.stream("GET", url, headers={"Accept": "application/zip,application/octet-stream"}) as r:
                    if r.status_code in (301, 302, 303, 307, 308):
                        url = urljoin(url, r.headers.get("location", ""))
                        if not url.startswith("https://"): raise UpdateError("Redirect to a non-HTTPS address was refused.")
                        continue
                    r.raise_for_status()
                    if int(r.headers.get("content-length") or 0) > max_bytes: raise UpdateError("Package is larger than the allowed size.")
                    with open(dest, "wb") as f:
                        for chunk in r.iter_bytes(65536):
                            size += len(chunk)
                            if size > max_bytes: raise UpdateError("Package is larger than the allowed size.")
                            h.update(chunk); f.write(chunk)
                    break
            else: raise UpdateError("Too many redirects while downloading the package.")
    except httpx.HTTPError as e:
        raise UpdateError("Download failed: %s" % str(e)[:160])
    except Exception:
        dest.unlink(missing_ok=True); raise
    return h.hexdigest(), size

def _install_release_blocking(rel: dict) -> dict:
    dl = _updates() / "download"; dl.mkdir(exist_ok=True)
    pkg = dl / ("ezla-%s.zip" % rel["version"])
    try:
        digest, size = _download(rel["package_url"], pkg, _max_zip())
        if not hmac.compare_digest(digest, rel["sha256"]): raise UpdateError("Downloaded package failed its SHA-256 check. Nothing was installed.")
        if rel.get("size") and rel["size"] != size: raise UpdateError("Downloaded package size does not match the signed manifest.")
        return install_package(pkg, expected_version=rel["version"], expected_sha256=rel["sha256"])
    finally:
        pkg.unlink(missing_ok=True)

async def install() -> dict:
    """Re-check the signed manifest right now (never trust a client-supplied URL), then install it."""
    c = await check()
    if c.get("error"): raise UpdateError(c["error"])
    rel = c.get("release")
    if not c.get("available_update") or not rel: raise UpdateError("No newer release is available.")
    if not c.get("install_ready"): raise UpdateError("This release has no downloadable package.")
    return await asyncio.to_thread(_install_release_blocking, rel)

def rollback() -> dict:
    if not _LOCK.acquire(blocking=False): raise UpdateError("Another update is already running.")
    try:
        st = read_state()
        name = str(st.get("backup", ""))
        if not st or st.get("status") == "rolled_back" or not re.fullmatch(r"ezla-\d+\.\d+\.\d+-\d{8}-\d{6}\.zip", name):
            raise UpdateError("There is no update to roll back.")
        bk = _updates() / "backups" / name
        if not bk.is_file(): raise UpdateError("The backup file for the last update is missing.")
        _restore(bk, [a for a in st.get("added", []) if isinstance(a, str)])
        st["status"] = "rolled_back"; st["rolled_back_ts"] = int(time.time()); _write_state(st)
        return {"ok": True, "restored_version": st["from_version"], "restart_required": True}
    finally:
        _LOCK.release()

def confirm_startup() -> None:
    """Called on app start: an applied update that is now running is marked healthy."""
    st = read_state()
    if st.get("status") == "applied" and st.get("to_version") == current_version():
        try:
            from core.self_awareness import VERSION as running
        except Exception:
            running = current_version()
        if running == st["to_version"]:
            st["status"] = "ok"; _write_state(st)
