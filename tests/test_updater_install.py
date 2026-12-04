"""V5.4 update system: package safety, signing, install/rollback, publisher, update host."""
import base64, hashlib, importlib, io, json, os, stat, sys, zipfile
from pathlib import Path
import pytest
from integrations import updater, release_tools
from integrations.updater import UpdateError

GOOD = {"main.py": "print('v')\n", "VERSION": "5.4.0\n", "core/self_awareness.py": "X=1\n",
        "frontend/index.html": "<html></html>", "requirements.txt": "fastapi\n"}

def make_zip(path, files, prefix="ezla_v5/", extra=None):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for k, v in {**files, **(extra or {})}.items(): z.writestr(prefix + k, v)
    return path

@pytest.fixture
def fake_root(tmp_path, monkeypatch):
    root = tmp_path / "install"; (root / "data").mkdir(parents=True); (root / "core").mkdir(); (root / "frontend").mkdir()
    (root / "VERSION").write_text("5.3.6\n"); (root / "main.py").write_text("print('old')\n")
    (root / "core/self_awareness.py").write_text("X=0\n"); (root / "frontend/index.html").write_text("old")
    (root / "requirements.txt").write_text("fastapi\n"); (root / ".env").write_text("SECRET=1\n")
    (root / "data/user.db").write_bytes(b"userdata")
    monkeypatch.setattr(updater, "ROOT", root); monkeypatch.setattr(updater, "DATA", root / "data")
    monkeypatch.delenv("EZLA_UPDATE_MANIFEST_URL", raising=False); monkeypatch.delenv("EZLA_UPDATE_PUBLIC_KEY", raising=False)
    return root

# ---------------- package inspection
def test_good_package_with_and_without_top_folder(tmp_path):
    assert updater.inspect_package(make_zip(tmp_path / "a.zip", GOOD))["version"] == "5.4.0"
    assert updater.inspect_package(make_zip(tmp_path / "b.zip", GOOD, prefix=""))["version"] == "5.4.0"

@pytest.mark.parametrize("bad", ["../evil.py", "/abs.py", "data/ezla.db", ".env", ".env.local", "x/secret.pem", "k.key", "data/users/a/f.txt", ".venv/bin/python"])
def test_rejects_unsafe_or_secret_paths(tmp_path, bad):
    z = tmp_path / "p.zip"
    with zipfile.ZipFile(z, "w") as zf:
        for k, v in GOOD.items(): zf.writestr("ezla_v5/" + k, v)
        zf.writestr(bad if bad.startswith(("/", "..")) else "ezla_v5/" + bad, "x")
    with pytest.raises(UpdateError): updater.inspect_package(z)

def test_allows_env_example_and_data_gitkeep(tmp_path):
    z = make_zip(tmp_path / "p.zip", GOOD, extra={".env.example": "A=1", "data/.gitkeep": ""})
    assert updater.inspect_package(z)["version"] == "5.4.0"

def test_rejects_symlink_missing_files_and_bad_version(tmp_path):
    z = tmp_path / "s.zip"
    with zipfile.ZipFile(z, "w") as zf:
        for k, v in GOOD.items(): zf.writestr("ezla_v5/" + k, v)
        i = zipfile.ZipInfo("ezla_v5/link"); i.external_attr = (stat.S_IFLNK | 0o777) << 16; zf.writestr(i, "/etc/passwd")
    with pytest.raises(UpdateError, match="symbolic"): updater.inspect_package(z)
    with pytest.raises(UpdateError, match="missing required"):
        updater.inspect_package(make_zip(tmp_path / "m.zip", {k: v for k, v in GOOD.items() if k != "main.py"}))
    with pytest.raises(UpdateError, match="x.y.z"):
        updater.inspect_package(make_zip(tmp_path / "v.zip", {**GOOD, "VERSION": "latest"}))
    (tmp_path / "n.zip").write_bytes(b"not a zip")
    with pytest.raises(UpdateError): updater.inspect_package(tmp_path / "n.zip")

# ---------------- signing
@pytest.fixture
def keyed(fake_root, monkeypatch):
    monkeypatch.setenv("EZLA_UPDATE_PUBLISH_BASE", "https://updates.example.com")
    monkeypatch.delenv("EZLA_UPDATE_PUBLISH_TOKEN", raising=False)
    return release_tools.generate_key()

def test_key_never_overwritten_and_private(keyed, fake_root):
    with pytest.raises(UpdateError, match="already exists"): release_tools.generate_key()
    assert stat.S_IMODE(os.stat(fake_root / "data/release_signing.key").st_mode) == 0o600

def test_manifest_signature_roundtrip_and_tamper(keyed):
    m = {"version": "5.4.0", "channel": "stable", "notes": "n", "sha256": "a" * 64, "size": 5, "package_url": "https://h/p.zip"}
    m["signature"] = release_tools.sign(m)
    assert updater.verify_manifest(m, keyed["public_key"])["signature_valid"]
    for k, v in (("sha256", "b" * 64), ("package_url", "https://evil/p.zip"), ("version", "9.9.9")):
        with pytest.raises(ValueError, match="signature"): updater.verify_manifest({**m, k: v}, keyed["public_key"])
    other = base64.b64encode(os.urandom(32)).decode()
    with pytest.raises(ValueError): updater.verify_manifest(m, other)
    with pytest.raises(ValueError, match="unsigned"): updater.verify_manifest({k: v for k, v in m.items() if k != "signature"}, keyed["public_key"])

# ---------------- install / rollback
def build(tmp_path, **over):
    files = {**GOOD, "main.py": "print('new')\n", "new_module.py": "Y=2\n", **over}
    return make_zip(tmp_path / "pkg.zip", files)

def test_install_preserves_user_data_then_rollback(fake_root, tmp_path):
    pkg = build(tmp_path); sha = hashlib.sha256(pkg.read_bytes()).hexdigest()
    r = updater.install_package(pkg, expected_version="5.4.0", expected_sha256=sha)
    assert r["ok"] and r["restart_required"] and r["from_version"] == "5.3.6"
    assert (fake_root / "main.py").read_text() == "print('new')\n" and (fake_root / "VERSION").read_text().strip() == "5.4.0"
    assert (fake_root / "new_module.py").exists()
    assert (fake_root / ".env").read_text() == "SECRET=1\n" and (fake_root / "data/user.db").read_bytes() == b"userdata"
    bk = fake_root / "data/updates/backups" / r["backup"]
    names = zipfile.ZipFile(bk).namelist()
    assert "code/main.py" in names and "data/user.db" in names and not any(n.endswith(".env") for n in names)
    assert not list(fake_root.rglob("*.ezla-new"))
    out = updater.rollback()
    assert out["restored_version"] == "5.3.6"
    assert (fake_root / "main.py").read_text() == "print('old')\n" and not (fake_root / "new_module.py").exists()
    assert (fake_root / "VERSION").read_text().strip() == "5.3.6" and (fake_root / "data/user.db").read_bytes() == b"userdata"
    with pytest.raises(UpdateError): updater.rollback()

def test_sha_mismatch_syntax_error_and_downgrade_change_nothing(fake_root, tmp_path):
    pkg = build(tmp_path)
    with pytest.raises(UpdateError, match="SHA-256"): updater.install_package(pkg, expected_sha256="0" * 64)
    with pytest.raises(UpdateError, match="does not match"): updater.install_package(pkg, expected_version="9.9.9")
    bad = make_zip(tmp_path / "bad.zip", {**GOOD, "main.py": "def (:\n"})
    with pytest.raises(UpdateError, match="syntax error"): updater.install_package(bad)
    old = make_zip(tmp_path / "old.zip", {**GOOD, "VERSION": "5.3.0"})
    with pytest.raises(UpdateError, match="not newer"): updater.install_package(old)
    assert (fake_root / "main.py").read_text() == "print('old')\n" and (fake_root / "VERSION").read_text().strip() == "5.3.6"
    assert not (fake_root / "data/updates/last_install.json").exists()

def test_apply_failure_restores_previous_version(fake_root, tmp_path, monkeypatch):
    real = updater._apply
    def boom(stage):
        (fake_root / "main.py").write_text("half-written"); raise OSError("disk full")
    monkeypatch.setattr(updater, "_apply", boom)
    with pytest.raises(UpdateError, match="restored"): updater.install_package(build(tmp_path))
    assert (fake_root / "main.py").read_text() == "print('old')\n"
    assert (fake_root / ".env").exists()

def test_confirm_startup_marks_healthy(fake_root, tmp_path, monkeypatch):
    updater.install_package(build(tmp_path))
    monkeypatch.setattr("core.self_awareness.VERSION", "5.4.0"); updater.confirm_startup()
    assert updater.read_state()["status"] == "ok"

# ---------------- publisher + update host
def test_publish_requires_https_base_key_and_newer_version(fake_root, tmp_path, monkeypatch):
    pkg = build(tmp_path)
    monkeypatch.delenv("EZLA_UPDATE_PUBLISH_BASE", raising=False)
    with pytest.raises(UpdateError, match="https"): release_tools.publish(pkg)
    monkeypatch.setenv("EZLA_UPDATE_PUBLISH_BASE", "https://updates.example.com")
    with pytest.raises(UpdateError, match="signing key"): release_tools.publish(pkg)
    ks = release_tools.generate_key()
    r = release_tools.publish(pkg, "notes", "stable")
    assert r["version"] == "5.4.0" and not r["pushed"] and r["warnings"]
    m = json.loads((fake_root / "data/releases/5.4.0/manifest.json").read_text())
    assert updater.verify_manifest(m, ks["public_key"])["package_url"] == "https://updates.example.com/packages/ezla-5.4.0.zip"
    assert m["sha256"] == hashlib.sha256(pkg.read_bytes()).hexdigest()
    with pytest.raises(UpdateError, match="not newer"): release_tools.publish(pkg)
    with pytest.raises(UpdateError, match="data/ezla.db"):
        release_tools.publish(make_zip(tmp_path / "leak.zip", {**GOOD, "VERSION": "5.5.0"}, extra={"data/ezla.db": "x"}))
    cfg = release_tools.write_shipped_config()
    assert json.loads((fake_root / "update_config.json").read_text())["public_key"] == ks["public_key"] == cfg["public_key"]
    assert updater.config()["manifest_url"] == "https://updates.example.com/manifest.json"

@pytest.fixture
def host(tmp_path, monkeypatch, keyed):
    monkeypatch.setenv("EZLA_UPDATE_STORE", str(tmp_path / "store")); monkeypatch.setenv("EZLA_UPDATE_PUBLISH_TOKEN", "tok")
    monkeypatch.setenv("EZLA_UPDATE_PUBLIC_KEY", keyed["public_key"]); monkeypatch.setenv("EZLA_UPDATE_BASE", "https://updates.example.com")
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "update_server"))
    import server; importlib.reload(server)
    from fastapi.testclient import TestClient
    yield TestClient(server.app), keyed
    sys.path.pop(0)

def test_update_host_accepts_only_signed_matching_releases(host, tmp_path):
    client, ks = host
    pkg = build(tmp_path); data = pkg.read_bytes()
    base = {"version": "5.4.0", "channel": "stable", "notes": "n", "sha256": hashlib.sha256(data).hexdigest(), "size": len(data),
            "package_url": "https://updates.example.com/packages/ezla-5.4.0.zip", "published": 1}
    good = {**base, "signature": release_tools.sign(base)}
    post = lambda m, tok="tok", body=data: client.post("/publish", headers={"Authorization": "Bearer " + tok}, data={"manifest": json.dumps(m)}, files={"package": ("p.zip", body)})
    assert client.get("/manifest.json").status_code == 404
    assert post(good, tok="wrong").status_code == 401
    assert post({**good, "notes": "tampered"}).status_code == 403                  # signature covers every field
    assert post(good, body=data + b"x").status_code == 400                         # package != signed hash
    assert post({**good, "package_url": "https://evil.example/p.zip"}).status_code == 400
    assert post(good).status_code == 200 and post(good).status_code == 409
    assert updater.verify_manifest(client.get("/manifest.json").json(), ks["public_key"])["version"] == "5.4.0"
    assert client.get("/packages/ezla-5.4.0.zip").content == data
    assert client.get("/packages/..%2fserver.py").status_code in (404, 422)
    beta = {**base, "version": "5.5.0", "channel": "beta", "package_url": "https://updates.example.com/packages/ezla-5.5.0.zip"}
    beta["signature"] = release_tools.sign(beta); assert post(beta).status_code == 200
    assert client.get("/manifest.json").json()["version"] == "5.4.0"               # stable users never see the beta
    assert client.get("/manifest-beta.json").json()["version"] == "5.5.0"
