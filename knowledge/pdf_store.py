"""Local PDF knowledge ingestion for EZLA V4.

Extracted text is stored locally in SQLite. This module never executes PDF content.
"""
from pathlib import Path
import hashlib, time
from memory import database as db

MAX_PDF_BYTES = 25 * 1024 * 1024
MAX_PAGES = 500
MAX_TEXT_CHARS = 2_000_000

def _extract_pdf(data: bytes):
    text = ""
    try:
        import fitz
        doc = fitz.open(stream=data, filetype="pdf")
        if doc.page_count > MAX_PAGES:
            raise ValueError(f"PDF exceeds {MAX_PAGES} pages.")
        pages = [(i + 1, p.get_text("text")) for i, p in enumerate(doc)]
        doc.close()
    except ImportError:
        try:
            from pypdf import PdfReader
            import io
            reader = PdfReader(io.BytesIO(data))
            if len(reader.pages) > MAX_PAGES:
                raise ValueError(f"PDF exceeds {MAX_PAGES} pages.")
            pages = [(i + 1, p.extract_text() or "") for i, p in enumerate(reader.pages)]
        except ImportError:
            raise RuntimeError("Install PyMuPDF (pip install pymupdf) or pypdf to enable PDF reading.")
    cleaned = []
    total = 0
    for page_no, body in pages:
        body = (body or "").strip()
        if not body:
            continue
        total += len(body)
        if total > MAX_TEXT_CHARS:
            raise ValueError("Extracted PDF text is too large.")
        cleaned.append((page_no, body))
    return cleaned

def ingest(filename: str, data: bytes):
    if len(data) > MAX_PDF_BYTES:
        raise ValueError("PDF is larger than 25 MB.")
    if not data.startswith(b"%PDF-"):
        raise ValueError("The uploaded file is not a valid PDF.")
    pages = _extract_pdf(data)
    if not pages:
        raise ValueError("No selectable text was found. This may be a scanned PDF; OCR support is not enabled yet.")
    digest = hashlib.sha256(data).hexdigest()
    existing = db.q("SELECT id FROM knowledge_documents WHERE sha256=?", (digest,))
    if existing:
        return {"id": existing[0]["id"], "duplicate": True, "pages": len(pages)}
    doc_id = db.run(
        "INSERT INTO knowledge_documents(filename,sha256,pages,created) VALUES(?,?,?,?)",
        (Path(filename).name[:240], digest, len(pages), time.time())
    )
    for page_no, body in pages:
        # Small chunks retain page references and stay friendly to local models.
        for start in range(0, len(body), 1800):
            chunk = body[start:start + 1800].strip()
            if chunk:
                db.run("INSERT INTO knowledge_chunks(document_id,page,content) VALUES(?,?,?)",
                       (doc_id, page_no, chunk))
    return {"id": doc_id, "duplicate": False, "pages": len(pages)}

def search(query: str, limit: int = 5):
    terms = [x.strip(".,:;!?()[]{}\"'").lower() for x in query.split() if len(x) > 2]
    if not terms:
        return []
    # Simple local lexical retrieval; no external service or embedding model required.
    clauses = " OR ".join(["lower(content) LIKE ?" for _ in terms[:8]])
    args = tuple("%" + t + "%" for t in terms[:8])
    rows = db.q(
        f"""SELECT d.filename,c.page,c.content FROM knowledge_chunks c
            JOIN knowledge_documents d ON d.id=c.document_id
            WHERE {clauses} ORDER BY d.created DESC LIMIT ?""",
        args + (max(1, min(int(limit), 10)),)
    )
    return rows

def list_documents():
    return db.q("SELECT id,filename,pages,created FROM knowledge_documents ORDER BY id DESC")

def delete_document(doc_id: int):
    db.run("DELETE FROM knowledge_chunks WHERE document_id=?", (doc_id,))
    db.run("DELETE FROM knowledge_documents WHERE id=?", (doc_id,))
