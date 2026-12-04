# HTTPS for EZLA

EZLA listens on `127.0.0.1` over plain HTTP. For use **on the same computer** that is fine: browsers treat
`http://127.0.0.1` as a secure context and traffic never leaves the machine.

If you reach EZLA from another device, or over any network, **put TLS in front of it**. Never open the raw port.

## Option A — Caddy reverse proxy (recommended, automatic certificates)
```
ezla.example.com {
    reverse_proxy 127.0.0.1:8765
}
```
Caddy keeps the original `Host` header and sets `X-Forwarded-Proto`, which uvicorn trusts from 127.0.0.1, so EZLA sees
`https`. Then add to `.env`:
```
EZLA_FORCE_HTTPS=1
```
This makes the session cookie `Secure` and sends `Strict-Transport-Security`.

## Option B — nginx
```
location / {
    proxy_pass http://127.0.0.1:8765;
    proxy_set_header Host $host;                 # required: EZLA checks Origin against Host
    proxy_set_header X-Forwarded-Proto https;
    proxy_buffering off;                         # streaming chat replies
}
```

## Option C — uvicorn with your own certificate (run.sh)
```
EZLA_SSL_CERTFILE=/path/fullchain.pem
EZLA_SSL_KEYFILE=/path/privkey.pem
```
`run.sh` then serves HTTPS on the same port and enables `EZLA_FORCE_HTTPS` automatically. (`start.sh`/`ezla_app.py` use the
local HTTP launcher; use `run.sh` for this option.)

## Checklist
- [ ] Certificate is valid (browser shows a padlock, no warnings)
- [ ] `EZLA_FORCE_HTTPS=1` set when behind a proxy
- [ ] `curl -sI https://your-host/login | grep -i strict-transport` shows the HSTS header
- [ ] Port 8765 is **not** reachable from the network (firewall or loopback bind)
- [ ] Interactive API docs stay off (`EZLA_ENABLE_API_DOCS` unset)
