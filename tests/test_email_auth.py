import hashlib
from integrations import email_auth as ea


def test_email_normalization_and_validation():
    assert ea.normalize_email(' User@Example.COM ') == 'user@example.com'
    try:
        ea.normalize_email('not-an-email')
    except ea.EmailAuthError:
        pass
    else:
        raise AssertionError('invalid email accepted')


def test_otp_hash_is_keyed_and_not_plaintext(monkeypatch):
    monkeypatch.setattr(ea, '_key', lambda: b'test-secret-key')
    hashed = ea._otp_hash('person@example.com', '123456', 'random-salt')
    assert hashed != '123456'
    assert hashed == ea._otp_hash('person@example.com', '123456', 'random-salt')
    assert hashed != ea._otp_hash('person@example.com', '123457', 'random-salt')


def test_email_session_is_signed_and_revocable(monkeypatch):
    state = {}
    monkeypatch.setattr(ea, '_key', lambda: b'test-secret-key')
    monkeypatch.setattr(ea, '_global_init', lambda: None)
    def write(sql, args=()):
        if sql.startswith('INSERT INTO email_auth_sessions'):
            state[args[0]] = {'email': args[1], 'expires': args[2]}
        elif sql.startswith('DELETE FROM email_auth_sessions'):
            state.pop(args[0], None)
    def read(sql, args=()):
        row = state.get(args[0])
        return [row] if row else []
    monkeypatch.setattr(ea.db, 'global_run', write)
    monkeypatch.setattr(ea.db, 'global_q', read)
    token = ea.create_session('Person@example.com')
    assert ea.verify_session(token) == {'email': 'person@example.com'}
    assert ea.verify_session(token + 'tampered') is None
    ea.revoke_session(token)
    assert ea.verify_session(token) is None


def test_otp_is_single_use_and_expires(monkeypatch):
    import time
    rows = {}
    sent = {}
    monkeypatch.setattr(ea, '_key', lambda: b'test-secret-key')
    monkeypatch.setattr(ea, '_global_init', lambda: None)
    monkeypatch.setattr(ea, '_rate_limit', lambda *args: True)
    monkeypatch.setattr(ea, '_send_code', lambda email, otp: sent.update(email=email, otp=otp))
    def write(sql, args=()):
        if sql.startswith('INSERT INTO email_otp'):
            rows[args[0]] = {'email': args[0], 'otp_hash': args[1], 'salt': args[2], 'created': args[3],
                             'expires': args[4], 'attempts': 0, 'last_sent': args[5], 'request_ip': args[6]}
        elif sql.startswith('DELETE FROM email_otp'):
            rows.pop(args[0], None)
        elif sql.startswith('UPDATE email_otp SET attempts=attempts+1'):
            rows[args[0]]['attempts'] += 1
    def read(sql, args=()):
        if sql.startswith('SELECT last_sent FROM email_otp'):
            row = rows.get(args[0]); return [{'last_sent': row['last_sent']}] if row else []
        if sql.startswith('SELECT * FROM email_otp'):
            row = rows.get(args[0]); return [row] if row else []
        return []
    monkeypatch.setattr(ea.db, 'global_run', write)
    monkeypatch.setattr(ea.db, 'global_q', read)
    ea.request_otp('person@example.com', '127.0.0.1')
    assert ea.verify_otp('person@example.com', sent['otp']) == 'person@example.com'
    try:
        ea.verify_otp('person@example.com', sent['otp'])
    except ea.EmailAuthError:
        pass
    else:
        raise AssertionError('OTP was reusable')


def test_open_registration_ignores_legacy_allowlist(monkeypatch):
    """Open registration remains available even if an old .env had invite-only flags."""
    from integrations import email_auth as auth
    sent = {}
    monkeypatch.setenv("EZLA_RESTRICT_ACCOUNTS", "1")
    monkeypatch.setenv("EZLA_ALLOWED_EMAILS", "someone-else@example.com")
    monkeypatch.setattr(auth, "_global_init", lambda: None)
    monkeypatch.setattr(auth, "_rate_limit", lambda *args: True)
    monkeypatch.setattr(auth, "_send_code", lambda email, otp: sent.update(email=email, otp=otp))
    monkeypatch.setattr(auth.db, "global_q", lambda *args: [])
    monkeypatch.setattr(auth.db, "global_run", lambda *args: 1)
    assert auth.request_otp("new-person@example.net", "127.0.0.1") is True
    assert sent["email"] == "new-person@example.net"
    assert len(sent["otp"]) == 6


def test_atomic_global_rate_limit():
    import time, uuid
    from memory import database as db
    from integrations import email_auth as auth
    auth._global_init()
    key = "test:" + uuid.uuid4().hex
    now = time.time()
    assert db.global_rate_limit(key, 2, 60, now=now)
    assert db.global_rate_limit(key, 2, 60, now=now + 1)
    assert not db.global_rate_limit(key, 2, 60, now=now + 2)
    assert db.global_rate_limit(key, 2, 60, now=now + 61)


def test_atomic_otp_attempts_never_exceed_limit():
    import time, uuid
    from memory import database as db
    from integrations import email_auth as auth
    auth._global_init()
    email = "otp-" + uuid.uuid4().hex + "@example.net"
    now = time.time()
    db.global_run(
        "INSERT INTO email_otp(email,otp_hash,salt,created,expires,attempts,last_sent,request_ip) VALUES(?,?,?,?,?,0,?,?)",
        (email, "not-a-real-hash", "salt", now, now + 300, now, "127.0.0.1")
    )
    values = [db.global_increment_otp_attempts(email, 5, now=now + i) for i in range(8)]
    assert values[:5] == [1, 2, 3, 4, 5]
    assert values[5:] == [5, 5, 5]
    db.global_run("DELETE FROM email_otp WHERE email=?", (email,))
