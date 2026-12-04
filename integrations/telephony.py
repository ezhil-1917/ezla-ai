"""Consent-first telephony request queue. No provider call is made by this module."""
import re, time, uuid
from memory import database as db

PHONE = re.compile(r'^\+[1-9]\d{7,14}$')

def init():
    db.run('''CREATE TABLE IF NOT EXISTS call_requests (
      id TEXT PRIMARY KEY, recipient_name TEXT NOT NULL, phone TEXT NOT NULL,
      message TEXT NOT NULL, consent INTEGER NOT NULL DEFAULT 0,
      approved INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL,
      created REAL NOT NULL, updated REAL NOT NULL, provider_id TEXT DEFAULT '')''')

def create_request(name, phone, message, recipient_consent=False):
    init()
    name=' '.join(str(name or '').split())[:80]
    phone=str(phone or '').strip()
    message=' '.join(str(message or '').split())[:1000]
    if not name or not PHONE.fullmatch(phone) or not message:
        raise ValueError('Provide recipient name, an international phone number (+country code), and a message.')
    rid=uuid.uuid4().hex
    now=time.time()
    db.run('INSERT INTO call_requests(id,recipient_name,phone,message,consent,approved,status,created,updated) VALUES(?,?,?,?,?,0,?,?,?)',
           (rid,name,phone,message,1 if recipient_consent else 0,('awaiting_user_approval' if recipient_consent else 'awaiting_recipient_consent'),now,now))
    return {'id':rid,'status':('awaiting_user_approval' if recipient_consent else 'awaiting_recipient_consent'),'provider_configured':False,
            'notice':'No call has been placed. User approval, recipient consent and a compliant provider are required.'}

def list_requests():
    init()
    return db.q('SELECT id,recipient_name,phone,message,consent,approved,status,created,updated,provider_id FROM call_requests ORDER BY created DESC LIMIT 50')

def approve_request(rid):
    init()
    rows=db.q('SELECT * FROM call_requests WHERE id=?',(rid,))
    if not rows: raise LookupError('Call request not found.')
    if not int(rows[0]['consent']):
        raise PermissionError('Recipient consent must be recorded before user approval.')
    # Approval records intent only; it never places a call until a provider and compliance workflow are configured.
    db.run("UPDATE call_requests SET approved=1,status='approved_pending_provider',updated=? WHERE id=?",(time.time(),rid))
    return {'id':rid,'status':'approved_pending_provider','call_placed':False,
            'notice':'Approved locally. Provider integration and regulatory checks are not configured; no call was placed.'}
