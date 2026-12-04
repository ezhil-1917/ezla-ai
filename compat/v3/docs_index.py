"""Local document search (RAG retrieval) on SQLite FTS5 — no Rust extension or cloud needed.

Index a folder once, then ask questions; agents and /docs retrieve the best passages.
Only files under your home folder can be indexed.
"""
import re, shutil, subprocess
from pathlib import Path
from memory import database as db
from . import store

TEXT_EXT = {".txt", ".md", ".rst", ".csv", ".json", ".py", ".js", ".ts", ".html", ".css", ".log", ".tex", ".yaml", ".yml", ".toml", ".ini", ".sh", ".c", ".cpp", ".java", ".go", ".rs"}
MAX_BYTES = 2_000_000
CHUNK = 900
_SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".cache"}


def _safe_root(path):
    p = Path(path).expanduser().resolve()
    if db.current_user():
        from files.file_manager import user_root
        home = user_root()
        if p != home and home not in p.parents:
            raise PermissionError("Only files inside your private EZLA_Files workspace can be indexed.")
    else:
        # Local CLI maintenance remains available to the OS owner; authenticated web requests
        # always have a tenant context and are restricted to that tenant's private workspace.
        home = Path.home().resolve()
        if p != home and home not in p.parents:
            raise PermissionError("Only folders and files inside your home folder can be indexed.")
    if not p.exists():
        raise FileNotFoundError(f"Not found: {p}")
    return p


def _read(p):
    if p.suffix.lower() == ".pdf":
        if not shutil.which("pdftotext"):
            return ""
        try:
            return subprocess.run(["pdftotext", "-q", str(p), "-"], capture_output=True, text=True, timeout=60).stdout
        except Exception:
            return ""
    return p.read_text(errors="ignore")


def chunk_text(text, size=CHUNK):
    paras = [x.strip() for x in re.split(r"\n\s*\n", text) if x.strip()]
    out, cur = [], ""
    for para in paras:
        while len(para) > size:  # very long paragraph: hard-split
            if cur: out.append(cur); cur = ""
            out.append(para[:size]); para = para[size:]
        if len(cur) + len(para) + 2 > size and cur:
            out.append(cur); cur = para
        else:
            cur = (cur + "\n\n" + para) if cur else para
    if cur: out.append(cur)
    return out


def _files(root):
    if root.is_file():
        yield root; return
    for p in root.rglob("*"):
        if any(part in _SKIP_DIRS or part.startswith(".") and part not in (".",) for part in p.relative_to(root).parts):
            continue
        if p.is_file() and (p.suffix.lower() in TEXT_EXT or p.suffix.lower() == ".pdf"):
            yield p


def index_path(path):
    root = _safe_root(path)
    done = skipped = chunks = 0
    for f in _files(root):
        try:
            st = f.stat()
            if st.st_size > MAX_BYTES: skipped += 1; continue
            row = db.q("SELECT mtime FROM doc_files WHERE path=?", (str(f),))
            if row and row[0]["mtime"] == st.st_mtime: skipped += 1; continue
            parts = chunk_text(_read(f))
            db.run("DELETE FROM doc_chunks WHERE path=?", (str(f),))
            for c in parts:
                db.run("INSERT INTO doc_chunks(path,chunk) VALUES(?,?)", (str(f), c))
            db.run("INSERT INTO doc_files(path,mtime,chunks) VALUES(?,?,?) ON CONFLICT(path) DO UPDATE SET mtime=excluded.mtime,chunks=excluded.chunks", (str(f), st.st_mtime, len(parts)))
            done += 1; chunks += len(parts)
        except OSError:
            skipped += 1
    return {"indexed_files": done, "skipped": skipped, "chunks": chunks}


def _terms(q):
    return list(dict.fromkeys(t for t in re.findall(r"\w+", (q or "").lower()) if len(t) > 2))[:12]


def search(query, k=5):
    terms = _terms(query)
    if not terms: return []
    k = max(1, min(int(k), 20))
    if store.FTS:
        match = " OR ".join('"' + t + '"' for t in terms)
        try:
            rows = db.q("SELECT path, snippet(doc_chunks,1,'[',']',' … ',28) AS snip, chunk FROM doc_chunks WHERE doc_chunks MATCH ? ORDER BY bm25(doc_chunks) LIMIT ?", (match, k))
        except Exception:
            rows = []
    else:
        like = " OR ".join(["lower(chunk) LIKE ?"] * len(terms))
        rows = [dict(r, snip=r["chunk"][:200]) for r in db.q(f"SELECT path, chunk FROM doc_chunks WHERE {like} LIMIT ?", tuple(f"%{t}%" for t in terms) + (k,))]
    return [{"path": r["path"], "snippet": r["snip"], "text": r["chunk"]} for r in rows]


def stats():
    f = db.q("SELECT COUNT(*) c, COALESCE(SUM(chunks),0) s FROM doc_files")[0]
    return {"files": f["c"], "chunks": f["s"], "fts5": store.FTS}


def clear():
    db.run("DELETE FROM doc_chunks"); db.run("DELETE FROM doc_files")
