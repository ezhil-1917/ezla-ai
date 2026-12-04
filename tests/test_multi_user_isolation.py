from memory import database as db


def test_google_accounts_have_separate_database_workspaces():
    db.set_user("tenant-a@example.com")
    try:
        db.run("DELETE FROM memories")
        db.run("INSERT INTO memories(text,ts) VALUES(?,?)", ("private-a", 1))
        assert db.q("SELECT text FROM memories") == [{"text": "private-a"}]
        db.set_user("tenant-b@example.com")
        assert db.q("SELECT text FROM memories") == []
        db.run("INSERT INTO memories(text,ts) VALUES(?,?)", ("private-b", 1))
        assert db.q("SELECT text FROM memories") == [{"text": "private-b"}]
        db.set_user("tenant-a@example.com")
        assert db.q("SELECT text FROM memories") == [{"text": "private-a"}]
    finally:
        db.clear_user()


def test_tenant_listing_is_based_on_verified_tenant_metadata():
    db.set_user("tenant-list@example.com")
    try:
        assert "tenant-list@example.com" in db.list_users()
    finally:
        db.clear_user()
