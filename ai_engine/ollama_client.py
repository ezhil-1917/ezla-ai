import httpx, json, os
URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
_loaded = None
async def models():
    async with httpx.AsyncClient(timeout=5) as c:
        return [m["name"] for m in (await c.get(f"{URL}/api/tags")).json().get("models", [])]
async def warm(model, keep="10m"):
    """Load a model into memory now (empty prompt), so the first real request has no cold-start delay."""
    global _loaded
    if _loaded and _loaded != model:
        try: await unload(_loaded)
        except Exception: pass
    _loaded = model
    async with httpx.AsyncClient(timeout=120) as c:
        await c.post(f"{URL}/api/generate", json={"model": model, "keep_alive": keep})
async def unload(model):
    async with httpx.AsyncClient(timeout=30) as c:
        await c.post(f"{URL}/api/generate", json={"model": model, "keep_alive": 0})
async def _visible_chunks(source):
    """Suppress model-internal <think>...</think> blocks without buffering the answer."""
    buf, hidden = "", False
    markers = ("<think>", "</think>")
    async for chunk in source:
        buf += chunk
        while buf:
            if hidden:
                end = buf.find("</think>")
                if end >= 0:
                    buf = buf[end + len("</think>"):]
                    hidden = False
                    continue
                keep = max(len("</think>") - 1, 0)
                if len(buf) > keep: buf = buf[-keep:] if keep else ""
                break
            start = buf.find("<think>")
            if start >= 0:
                if start: yield buf[:start]
                buf = buf[start + len("<think>"):]
                hidden = True
                continue
            # Retain a suffix that might be the start of a split marker.
            keep = max(len("<think>") - 1, 0)
            safe = len(buf) - keep
            if safe > 0:
                yield buf[:safe]
                buf = buf[safe:]
            break
    if not hidden and buf: yield buf

async def chat_stream(model, messages, low=True, *, num_predict=None, num_ctx=None, keep_alive=None, temperature=None):
    """One generation model in RAM at a time: unload the previous one on switch."""
    global _loaded
    if _loaded and _loaded != model:
        try: await unload(_loaded)
        except Exception: pass
    _loaded = model
    opts = {"num_ctx": num_ctx or (1024 if low else 4096), "num_thread": os.cpu_count() or 4}
    if num_predict: opts["num_predict"] = int(num_predict)   # hard cap on answer length (big speed-up for live vision)
    if temperature is not None: opts["temperature"] = temperature
    body = {"model": model, "messages": messages, "stream": True, "think": False, "options": opts,
            # Keep the single active model warm briefly to avoid reloading it for every message.
            # Two minutes balances responsiveness with an 8 GB RAM laptop.
            "keep_alive": keep_alive or ("2m" if low else "5m")}
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(None, connect=5)) as c:
            async with c.stream("POST", f"{URL}/api/chat", json=body) as r:
                if r.status_code != 200:
                    yield f"[Ollama error {r.status_code}. Is '{model}' pulled? Try: ollama pull {model}]"; return
                async def raw_chunks():
                    async for line in r.aiter_lines():
                        if not line: continue
                        try: j = json.loads(line)
                        except ValueError: continue
                        if j.get("error"):
                            yield f"[Ollama: {j['error']}]"; return
                        t = j.get("message", {}).get("content", "")
                        if t: yield t
                        if j.get("done"): return
                async for visible in _visible_chunks(raw_chunks()):
                    if visible: yield visible
    except (httpx.ConnectError, httpx.ConnectTimeout):
        yield "[Cannot reach Ollama. Start it with: ollama serve]"
    except httpx.HTTPError as e:
        yield f"[Connection to Ollama was interrupted: {e.__class__.__name__}]"
