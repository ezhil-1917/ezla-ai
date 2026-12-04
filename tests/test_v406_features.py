import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from integrations.profile import fallback_name
from integrations import telephony
from memory import database as db


def test_email_username_fallback_formats_readable_name():
    assert fallback_name('arun2005@gmail.com') == 'Arun'
    assert fallback_name('ezhil.nilavan@example.com') == 'Ezhil Nilavan'


def test_profile_display_name_is_tenant_scoped(monkeypatch, tmp_path):
    monkeypatch.setattr(db, 'DB', tmp_path / 'root.db')
    monkeypatch.setattr(db, '_connections', {})
    from integrations import profile
    db.set_user('arun2005@example.com')
    try:
        assert profile.get_profile('arun2005@example.com')['display_name'] == 'Arun'
        profile.update_display_name('Arun Kumar')
    finally:
        db.clear_user()
    db.set_user('meena@example.com')
    try:
        assert profile.get_profile('meena@example.com')['display_name'] == 'Meena'
    finally:
        db.clear_user()


def test_call_request_never_places_call_and_requires_consent(monkeypatch, tmp_path):
    monkeypatch.setattr(db, 'DB', tmp_path / 'root.db')
    monkeypatch.setattr(db, '_connections', {})
    db.set_user('owner@example.com')
    try:
        request = telephony.create_request('Ezhil', '+919478373967', 'A test message', False)
        assert request['status'] == 'awaiting_recipient_consent'
        import pytest
        with pytest.raises(PermissionError):
            telephony.approve_request(request['id'])
        consented = telephony.create_request('Ezhil', '+919478373967', 'A test message', True)
        approved = telephony.approve_request(consented['id'])
        assert approved['call_placed'] is False
        assert approved['status'] == 'approved_pending_provider'
    finally:
        db.clear_user()
