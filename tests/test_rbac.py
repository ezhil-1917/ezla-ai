import os
import hashlib
from pathlib import Path
import pytest

@pytest.fixture(autouse=True)
def clean_rbac_registry():
    from memory import database as db
    from security import rbac
    rbac._init()
    db.global_run("DELETE FROM ezla_support_tickets")
    db.global_run("DELETE FROM ezla_role_audit")
    db.global_run("DELETE FROM ezla_accounts")
    db.global_run("DELETE FROM ezla_admin_settings")
    db.global_run("DELETE FROM settings WHERE k='rbac_owner_email'")
    yield
    db.global_run("DELETE FROM ezla_support_tickets")
    db.global_run("DELETE FROM ezla_role_audit")
    db.global_run("DELETE FROM ezla_accounts")
    db.global_run("DELETE FROM ezla_admin_settings")
    db.global_run("DELETE FROM settings WHERE k='rbac_owner_email'")


def test_new_registration_defaults_to_user_without_configured_owner(monkeypatch):
    from security import rbac
    monkeypatch.delenv("EZLA_OWNER_EMAIL", raising=False)
    account = rbac.ensure_account("first@example.test")
    assert account["role"] == "User"
    assert not rbac.is_owner("first@example.test")

def test_new_accounts_default_to_user(monkeypatch):
    from security import rbac
    monkeypatch.setenv("EZLA_OWNER_EMAIL", "owner@example.test")
    owner = rbac.ensure_account("owner@example.test")
    user = rbac.ensure_account("new-user@example.test")
    assert owner["role"] == "Owner"
    assert user["role"] == "User"

def test_owner_can_assign_roles_admin_cannot(monkeypatch):
    from security import rbac
    monkeypatch.setenv("EZLA_OWNER_EMAIL", "owner-role@example.test")
    owner = rbac.ensure_account("owner-role@example.test")
    user = rbac.ensure_account("user-role@example.test")
    rbac.change_role(owner["email"], user["email"], "Admin")
    assert rbac.get_account(user["email"])["role"] == "Admin"
    guest = rbac.ensure_account("guest-role@example.test")
    with pytest.raises(PermissionError):
        rbac.change_role(user["email"], guest["email"], "User")

def test_admin_can_only_suspend_user_and_guest(monkeypatch):
    from security import rbac
    monkeypatch.setenv("EZLA_OWNER_EMAIL", "owner-status@example.test")
    owner = rbac.ensure_account("owner-status@example.test")
    admin = rbac.ensure_account("admin-status@example.test")
    user = rbac.ensure_account("user-status@example.test")
    rbac.change_role(owner["email"], admin["email"], "Admin")
    suspended = rbac.change_status(admin["email"], "Admin", user["email"], "suspended")
    assert suspended["status"] == "suspended"
    with pytest.raises(PermissionError):
        rbac.change_status(admin["email"], "Admin", owner["email"], "suspended")
    with pytest.raises(PermissionError):
        rbac.change_status(admin["email"], "Admin", admin["email"], "suspended")

def test_ownership_transfer_demotes_previous_owner(monkeypatch):
    from security import rbac
    monkeypatch.setenv("EZLA_OWNER_EMAIL", "owner-transfer@example.test")
    owner = rbac.ensure_account("owner-transfer@example.test")
    admin = rbac.ensure_account("admin-transfer@example.test")
    rbac.change_role(owner["email"], admin["email"], "Admin")
    new_owner = rbac.transfer_ownership(owner["email"], admin["email"])
    assert new_owner["role"] == "Owner"
    assert rbac.get_account(owner["email"])["role"] == "Admin"
    assert not rbac.is_owner(owner["email"])
    assert rbac.is_owner(admin["email"])

def test_guest_permissions_are_limited():
    from security.rbac import permissions
    assert set(permissions("Guest")) == {"temporary_chat", "calculator", "public_knowledge"}
    assert "persistent_memory" not in permissions("Guest")
    assert "manage_accounts" not in permissions("Guest")

def test_owner_cannot_be_suspended_or_deleted(monkeypatch):
    from security import rbac
    monkeypatch.setenv("EZLA_OWNER_EMAIL", "owner-protected@example.test")
    owner = rbac.ensure_account("owner-protected@example.test")
    with pytest.raises(PermissionError):
        rbac.change_status(owner["email"], "Owner", owner["email"], "suspended")
    with pytest.raises(PermissionError):
        rbac.delete_account(owner["email"], owner["email"])

def test_account_delete_removes_tenant_workspace(monkeypatch, tmp_path):
    from memory import database as db
    from security import rbac
    monkeypatch.setenv("EZLA_OWNER_EMAIL", "owner-delete@example.test")
    owner = rbac.ensure_account("owner-delete@example.test")
    target = rbac.ensure_account("target-delete@example.test")
    db.set_user(target["email"])
    db.set_setting("test_value", "private")
    digest = hashlib.sha256(target["email"].encode()).hexdigest()
    db_path = db.DB.parent / "users" / digest
    assert db_path.exists()
    db.clear_user()
    result = rbac.delete_account(owner["email"], target["email"])
    assert result["deleted"] is True
    assert not db_path.exists()
    assert not rbac.get_account(target["email"])


def test_guest_api_is_temporary_and_denies_persistent_memory(monkeypatch):
    from fastapi.testclient import TestClient
    from memory import database as db
    from integrations import email_auth
    from security import rbac
    import main

    monkeypatch.setenv("EZLA_OWNER_EMAIL", "owner-api@example.test")
    owner = rbac.ensure_account("owner-api@example.test")
    guest_email = "guest-api@example.test"
    rbac.ensure_account(guest_email)
    rbac.change_role(owner["email"], guest_email, "Guest")
    token = email_auth.create_session(guest_email)
    client = TestClient(main.app, base_url="http://localhost:8765")
    client.cookies.set("ezla_session", token)

    me = client.get("/api/rbac/me")
    assert me.status_code == 200 and me.json()["role"] == "Guest"
    denied = client.get("/api/memories")
    assert denied.status_code == 403
    upload_denied = client.post("/api/knowledge/pdf",
        headers={"Origin": "http://localhost:8765"}, json={})
    assert upload_denied.status_code == 403
    history = client.get("/api/conversations")
    assert history.status_code == 200 and history.json() == []

    calc = client.post("/api/rbac/guest/calculate",
                       headers={"Origin": "http://localhost:8765"},
                       json={"expression": "sqrt(81) + 2*pi"})
    assert calc.status_code == 200
    assert abs(calc.json()["result"] - (9 + 2 * 3.141592653589793)) < 1e-10
    blocked_calc = client.post("/api/rbac/guest/calculate",
        headers={"Origin": "http://localhost:8765"},
        json={"expression": "__import__('os').system('id')"})
    assert blocked_calc.status_code == 400

    async def fake_chat_stream(model, messages, stream=True):
        yield "ephemeral answer"
    monkeypatch.setattr(main.ol, "chat_stream", fake_chat_stream)
    response = client.post("/api/chat",
        headers={"Origin": "http://localhost:8765"},
        json={"session_id": "guest-test-session", "message": "hello"})
    assert response.status_code == 200
    assert response.text == "ephemeral answer"

    db.set_user(guest_email)
    try:
        assert db.q("SELECT COUNT(*) AS n FROM conversations")[0]["n"] == 0
        assert db.q("SELECT COUNT(*) AS n FROM messages")[0]["n"] == 0
    finally:
        db.clear_user()


def test_user_and_admin_cannot_access_owner_routes(monkeypatch):
    from fastapi.testclient import TestClient
    from integrations import email_auth
    from security import rbac
    import main
    monkeypatch.setenv("EZLA_OWNER_EMAIL", "route-owner@example.test")
    owner = rbac.ensure_account("route-owner@example.test")
    user = rbac.ensure_account("route-user@example.test")
    admin = rbac.ensure_account("route-admin@example.test")
    rbac.change_role(owner["email"], admin["email"], "Admin")
    client = TestClient(main.app, base_url="http://localhost:8765")
    for email, expected in ((user["email"], 403), (admin["email"], 403)):
        token = email_auth.create_session(email)
        client.cookies.set("ezla_session", token)
        response = client.get("/api/rbac/owner/audit")
        assert response.status_code == expected
        terminal = client.post("/api/run",
            headers={"Origin":"http://localhost:8765"},
            json={"lang":"python","code":"print('blocked')"})
        assert terminal.status_code == 403
        desktop = client.post("/api/system/open",
            headers={"Origin":"http://localhost:8765"},
            json={"target":"terminal"})
        assert desktop.status_code == 403


def test_concurrent_registrations_default_to_user(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from security import rbac
    monkeypatch.delenv("EZLA_OWNER_EMAIL", raising=False)
    emails = [f"new-{i}@example.test" for i in range(10)]
    with ThreadPoolExecutor(max_workers=10) as pool:
        list(pool.map(rbac.ensure_account, emails))
    accounts = rbac.list_accounts()
    assert len(accounts) == 10
    assert all(account["role"] == "User" for account in accounts)


def test_owner_role_api_and_admin_account_console(monkeypatch):
    from fastapi.testclient import TestClient
    from integrations import email_auth
    from security import rbac
    import main
    monkeypatch.setenv("EZLA_OWNER_EMAIL", "owner-console@example.test")
    owner = rbac.ensure_account("owner-console@example.test")
    admin = rbac.ensure_account("admin-console@example.test")
    user = rbac.ensure_account("user-console@example.test")
    rbac.change_role(owner["email"], admin["email"], "Admin")
    client = TestClient(main.app, base_url="http://localhost:8765")
    client.cookies.set("ezla_session", email_auth.create_session(owner["email"]))
    changed = client.post(
        "/api/rbac/owner/accounts/"+user["email"]+"/role",
        headers={"Origin":"http://localhost:8765"}, json={"role":"Guest"})
    assert changed.status_code == 200
    assert changed.json()["account"]["role"] == "Guest"

    client.cookies.set("ezla_session", email_auth.create_session(admin["email"]))
    listing = client.get("/api/rbac/admin/accounts")
    assert listing.status_code == 200
    assert any(x["email"] == user["email"] for x in listing.json()["accounts"])
    forbidden = client.post(
        "/api/rbac/owner/accounts/"+user["email"]+"/role",
        headers={"Origin":"http://localhost:8765"}, json={"role":"User"})
    assert forbidden.status_code == 403


def test_admin_can_change_only_permitted_workspace_settings(monkeypatch):
    from fastapi.testclient import TestClient
    from integrations import email_auth
    from security import rbac
    import main
    monkeypatch.setenv("EZLA_OWNER_EMAIL", "owner-policy@example.test")
    owner = rbac.ensure_account("owner-policy@example.test")
    admin = rbac.ensure_account("admin-policy@example.test")
    guest = rbac.ensure_account("guest-policy@example.test")
    rbac.change_role(owner["email"], admin["email"], "Admin")
    rbac.change_role(owner["email"], guest["email"], "Guest")
    client = TestClient(main.app, base_url="http://localhost:8765")
    client.cookies.set("ezla_session", email_auth.create_session(admin["email"]))
    saved = client.post("/api/rbac/admin/settings",
        headers={"Origin":"http://localhost:8765"},
        json={"settings":{"guest_access_enabled":"0","guest_search_enabled":"0",
                          "support_enabled":"1","maintenance_notice":"Maintenance tonight"}})
    assert saved.status_code == 200
    assert saved.json()["settings"]["guest_access_enabled"] == "0"
    forbidden = client.post("/api/rbac/admin/settings",
        headers={"Origin":"http://localhost:8765"},
        json={"settings":{"EZLA_OWNER_EMAIL":"attacker@example.test"}})
    assert forbidden.status_code == 400

    client.cookies.set("ezla_session", email_auth.create_session(guest["email"]))
    blocked = client.get("/api/rbac/me")
    assert blocked.status_code == 403
