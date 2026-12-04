import httpx, re, html, urllib.parse as u
async def search(q, n=5):  # only runs when the user types /search; returns (title, url, snippet)
    async with httpx.AsyncClient(timeout=12, headers={"User-Agent": "Mozilla/5.0 EZLA"}, follow_redirects=True) as c:
        h = (await c.post("https://html.duckduckgo.com/html/", data={"q": q})).text
    clean = lambda t: html.unescape(re.sub("<.*?>", "", t)).strip()
    sn = [clean(x) for x in re.findall(r'result__snippet[^>]*>(.*?)</a>', h, re.S)]
    out = []
    for i, (href, t) in enumerate(re.findall(r'result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', h, re.S)[:n]):
        out.append((clean(t), u.parse_qs(u.urlparse(href).query).get("uddg", [href])[0], sn[i] if i < len(sn) else ""))
    return out
