"""Skills: reusable, shareable instruction packs (agentskills.io-style SKILL.md folders).

A skill is plain text guidance, never code — installing one cannot execute anything.
Built-ins live in skills_store/; your own live in ~/.local/share/ezla/skills/.
"""
import re, shutil
from pathlib import Path
from . import llm

ROOT = Path(__file__).resolve().parents[2]
BUILTIN = ROOT / "skills_store"
USER = Path.home() / ".local" / "share" / "ezla" / "skills"
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,49}$")
MAX_SKILL_BYTES = 40_000


def parse(text):
    meta, body = {}, text
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, _, v = line.partition(":"); meta[k.strip().lower()] = v.strip().strip("\"'")
        body = m.group(2)
    return meta, body.strip()


def _load(folder, source):
    f = folder / "SKILL.md"
    if not f.is_file() or f.stat().st_size > MAX_SKILL_BYTES: return None
    meta, body = parse(f.read_text(errors="ignore"))
    name = meta.get("name") or folder.name
    if not NAME_RE.match(name): return None
    return {"name": name, "description": meta.get("description", "")[:300], "instructions": body, "source": source}


def list_skills():
    found = {}
    for base, src in ((BUILTIN, "builtin"), (USER, "user")):
        if base.is_dir():
            for d in sorted(base.iterdir()):
                if d.is_dir():
                    s = _load(d, src)
                    if s: found[s["name"]] = s  # user skills override built-ins of the same name
    return sorted(found.values(), key=lambda s: s["name"])


def get(name):
    return next((s for s in list_skills() if s["name"] == name), None)


def install(source):
    """Install from a local folder containing SKILL.md, or a raw GitHub URL to a SKILL.md file."""
    source = str(source or "").strip()
    if source.startswith("https://"):
        return None  # network installs are async: use install_url()
    p = Path(source).expanduser().resolve()
    s = _load(p, "user") if p.is_dir() else None
    if not s: raise ValueError("Give a folder that contains a valid SKILL.md.")
    dest = USER / s["name"]; USER.mkdir(parents=True, exist_ok=True)
    if dest.exists(): shutil.rmtree(dest)
    dest.mkdir(); (dest / "SKILL.md").write_text((p / "SKILL.md").read_text(errors="ignore"))
    return s


async def install_url(url):
    import httpx
    ok = re.match(r"^https://(raw\.githubusercontent\.com|github\.com)/", url or "")
    if not ok: raise ValueError("Only GitHub URLs are supported. Use the link to a SKILL.md file.")
    url = url.replace("github.com/", "raw.githubusercontent.com/").replace("/blob/", "/")
    async with httpx.AsyncClient(timeout=20, follow_redirects=True) as c:
        r = await c.get(url)
    if r.status_code != 200 or len(r.content) > MAX_SKILL_BYTES: raise ValueError("Could not download a valid SKILL.md (missing or too large).")
    meta, _ = parse(r.text); name = meta.get("name", "")
    if not NAME_RE.match(name): raise ValueError("SKILL.md needs a front-matter name using lowercase letters, digits and dashes.")
    dest = USER / name; dest.mkdir(parents=True, exist_ok=True); (dest / "SKILL.md").write_text(r.text)
    return _load(dest, "user")


def remove(name):
    if not NAME_RE.match(name or ""): raise ValueError("Invalid skill name.")
    d = USER / name
    if not d.is_dir(): raise KeyError("Only user-installed skills can be removed.")
    shutil.rmtree(d)


async def run(name, task, model=None):
    s = get(name)
    if not s: raise KeyError(f"No skill named '{name}'. Run /skills to see them.")
    system = (f"You are EZLA using the skill '{s['name']}'. Follow these skill instructions closely.\n\n{s['instructions']}")
    return await llm.ask(system, task, model)
