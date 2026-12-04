"""Per-user SMTP/IMAP mailbox. Credentials come only from the active EZLA user's settings."""
import imaplib, smtplib, ssl, email, re
from email.message import EmailMessage
from email.header import decode_header, make_header
from memory import database as db

class MailboxError(RuntimeError): pass

def _cfg():
    c={k:db.get_setting('mail_'+k,'') for k in ('addr','smtp','port','user','pw','imap')}
    from integrations.private_store import decrypt_secret
    c['pw'] = decrypt_secret(c['pw'])
    if not c['addr'] or not c['pw'] or not c['smtp']:
        raise MailboxError('Configure and save your mailbox SMTP/IMAP settings first.')
    c['port']=int(c['port'] or 587); c['user']=c['user'] or c['addr']
    c['imap']=c['imap'] or ('imap.gmail.com' if c['addr'].lower().endswith('@gmail.com') else '')
    if not c['imap']: raise MailboxError('Enter your provider IMAP server.')
    return c

def _decode(value):
    try: return str(make_header(decode_header(value or '')))
    except Exception: return value or ''

def configured():
    c={k:db.get_setting('mail_'+k,'') for k in ('addr','smtp','pw','imap')}
    return bool(c['addr'] and c['smtp'] and c['pw'] and c['imap'])

def _folder(box):
    return {'inbox':'INBOX','unread':'INBOX','sent':'[Gmail]/Sent Mail','drafts':'[Gmail]/Drafts','starred':'INBOX','all':'[Gmail]/All Mail','spam':'[Gmail]/Spam','trash':'[Gmail]/Trash'}.get((box or 'inbox').lower(),'INBOX')

def _connect(box='inbox', readonly=True):
    c=_cfg(); m=imaplib.IMAP4_SSL(c['imap'], timeout=20); m.login(c['user'],c['pw'])
    typ,data=m.select(_folder(box),readonly=readonly)
    if typ!='OK':
        m.logout(); raise MailboxError('The requested IMAP folder is unavailable: '+_folder(box))
    return c,m

def _headers(uid, m):
    typ,parts=m.uid('fetch',uid,b'(BODY.PEEK[HEADER.FIELDS (FROM TO CC SUBJECT DATE MESSAGE-ID REPLY-TO)])')
    if typ!='OK' or not parts or not parts[0]: return None
    msg=email.message_from_bytes(parts[0][1])
    from_value=_decode(msg.get('From')); addr_match=re.search(r'<([^>]+)>',from_value)
    from_email=addr_match.group(1) if addr_match else from_value
    from_name=from_value.split('<')[0].strip().strip('"') or from_email
    try: ts=email.utils.parsedate_to_datetime(msg.get('Date')).timestamp()
    except Exception: ts=0
    return {'id':uid.decode(),'from':from_value,'from_name':from_name,'from_email':from_email,'to':_decode(msg.get('To')),'cc':_decode(msg.get('Cc')),'reply_to':_decode(msg.get('Reply-To')) or from_email,'subject':_decode(msg.get('Subject')),'date':_decode(msg.get('Date')),'ts':ts,'message_id':_decode(msg.get('Message-ID')),'references':_decode(msg.get('References')),'snippet':'Open to read message','unread':False,'starred':False}

def list_messages(limit=10, box='inbox', query=''):
    c,m=_connect(box,readonly=True)
    try:
        criterion='UNSEEN' if box=='unread' else 'ALL'
        if query and query.strip():
            q=query.strip().replace('"','')[:100]
            criterion=f'(OR SUBJECT "{q}" FROM "{q}")'
        typ,data=m.uid('search',None,criterion)
        if typ!='OK': raise MailboxError('IMAP inbox search failed.')
        ids=(data[0] or b'').split()[-max(1,min(int(limit),30)):][::-1]; out=[]
        for uid in ids:
            row=_headers(uid,m)
            if row:
                # Query flags separately so the UI can show unread/star state.
                typ,flags=m.uid('fetch',uid,b'(FLAGS)'); flag_text=str(flags)
                row['unread']='\\Seen' not in flag_text; row['starred']='\\Flagged' in flag_text
                out.append(row)
        return out
    finally:
        try:m.logout()
        except Exception:pass

def unread_count():
    c,m=_connect('inbox',readonly=True)
    try:
        typ,data=m.uid('search',None,'UNSEEN')
        return len((data[0] or b'').split()) if typ=='OK' else 0
    finally:
        try:m.logout()
        except Exception:pass

def read_message(uid, mark_read=True):
    if not re.fullmatch(r'\d{1,20}',str(uid)): raise MailboxError('Invalid message identifier.')
    c,m=_connect('inbox',readonly=not mark_read)
    try:
        typ,parts=m.uid('fetch',str(uid).encode(),b'(RFC822)')
        if typ!='OK' or not parts or not parts[0]: raise MailboxError('Message not found.')
        msg=email.message_from_bytes(parts[0][1]); body=''
        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type()=='text/plain' and 'attachment' not in str(part.get('Content-Disposition','')).lower():
                    raw=part.get_payload(decode=True) or b''; body=raw.decode(part.get_content_charset() or 'utf-8','replace'); break
        else:
            raw=msg.get_payload(decode=True) or b''; body=raw.decode(msg.get_content_charset() or 'utf-8','replace')
        from_value=_decode(msg.get('From')); match=re.search(r'<([^>]+)>',from_value); from_email=match.group(1) if match else from_value
        try: ts=email.utils.parsedate_to_datetime(msg.get('Date')).timestamp()
        except Exception: ts=0
        if mark_read:
            try: m.uid('store',str(uid).encode(),'+FLAGS',r'(\\Seen)')
            except Exception: pass
        return {'id':str(uid),'from':from_value,'from_name':from_value.split('<')[0].strip().strip('\"') or from_email,'from_email':from_email,'reply_to':_decode(msg.get('Reply-To')) or from_email,'to':_decode(msg.get('To')),'cc':_decode(msg.get('Cc')),'subject':_decode(msg.get('Subject')),'date':_decode(msg.get('Date')),'ts':ts,'message_id':_decode(msg.get('Message-ID')),'references':_decode(msg.get('References')),'body':body[:20000],'attachments':[],'unread':False,'starred':False}
    finally:
        try:m.logout()
        except Exception:pass

def send(to,subject,body,cc="",bcc="",in_reply_to="",references=""):
    c=_cfg()
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',str(to or '').strip()): raise MailboxError('Enter a valid recipient email.')
    msg=EmailMessage(); msg['From']=c['addr']; msg['To']=to.strip(); msg['Subject']=str(subject or '')[:200]
    if cc.strip(): msg['Cc']=cc.strip()
    if in_reply_to: msg['In-Reply-To']=str(in_reply_to)[:500]
    if references: msg['References']=str(references)[:1000]
    msg.set_content(str(body or '')[:20000])
    if c['port']==465:
        with smtplib.SMTP_SSL(c['smtp'],465,timeout=20,context=ssl.create_default_context()) as s: s.login(c['user'],c['pw']); s.send_message(msg, to_addrs=[x.strip() for x in re.split(r'[,;]',to+','+cc+','+bcc) if x.strip()])
    else:
        with smtplib.SMTP(c['smtp'],c['port'],timeout=20) as s: s.ehlo(); s.starttls(context=ssl.create_default_context()); s.ehlo(); s.login(c['user'],c['pw']); s.send_message(msg, to_addrs=[x.strip() for x in re.split(r'[,;]',to+','+cc+','+bcc) if x.strip()])


def action(uid, action):
    if not re.fullmatch(r'\d{1,20}',str(uid)): raise MailboxError('Invalid message identifier.')
    allowed={'read':('+FLAGS',r'(\Seen)'),'unread':('-FLAGS',r'(\Seen)'),'star':('+FLAGS',r'(\Flagged)'),'unstar':('-FLAGS',r'(\Flagged)')}
    c,m=_connect('inbox',readonly=False)
    try:
        if action in allowed:
            op,flag=allowed[action]; typ,_=m.uid('store',str(uid).encode(),op,flag)
            if typ!='OK': raise MailboxError('IMAP could not update this message flag.')
        elif action in ('archive','trash'):
            dest='[Gmail]/All Mail' if action=='archive' else '[Gmail]/Trash'
            typ,_=m.uid('copy',str(uid).encode(),dest)
            if typ!='OK': raise MailboxError('IMAP could not move this message.')
            m.uid('store',str(uid).encode(),'+FLAGS',r'(\Deleted)'); m.expunge()
        else: raise MailboxError('Unsupported mailbox action.')
        return {'ok':True}
    finally:
        try:m.logout()
        except Exception:pass
