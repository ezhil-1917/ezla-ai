# EZLA V4.0 — Upgrade specification

## Non-negotiable preservation policy
EZLA V4 is an additive upgrade over V3.2.4. Existing modules, integrations, settings,
database records, user files, and workflows must be preserved. No removal or destructive
migration without explicit user approval. Keep a restorable backup before upgrading.

## V4 feature requirements
1. Temporary Chat in sidebar: session-only conversation, no conversation/message rows
   written to persistent history; clear transient content on session end; do not capture personal facts into long-term memory.
2. Alarm time UI: 12-hour and 24-hour modes, circular dial, AM/PM selector in 12-hour mode;
   persist preference and preserve existing alarm scheduling backend.
3. Settings skeleton shimmer while settings are loading, with reduced-motion support.
4. Enhanced mail reply: reply from mailbox owner's perspective, thread-aware, factuality
   guardrails, no fabricated actions/deadlines/status, preview before sending.
5. PDF upload and knowledge memory: upload PDFs, extract text, retain document/page provenance,
   local searchable knowledge store, manage/delete documents, distinguish document knowledge
   from personal memories. Scanned-PDF OCR can be added as a later optional capability.
6. Visual Intelligence: use relevant internet image search, AI-generated explanatory images,
   local image library, diagrams and scientific plots. Label generated vs sourced images and
   retain source attribution/links. Internet search provider must be configured explicitly.
7. Memory migration: import user-exported ChatGPT memory/conversation data, preview before import,
   deduplicate, preserve provenance and timestamps where available, merge without overwriting
   existing memories, and provide rollback.

## Other UI themes
Retain existing themes and add Spatial, Skeuomorphic, Glassmorphism, and Gradient themes.
Theme selection should persist and include accessible contrast and reduced-motion support.

## Implemented in this V4 foundation package
- Local PDF upload endpoint: POST /api/knowledge/pdf
- Document listing: GET /api/knowledge/documents
- Local lexical search: GET /api/knowledge/search?q=...
- Document deletion: DELETE /api/knowledge/documents/{id}
- SQLite document/chunk tables separate from personal memory table.
- PDF validation, 25 MB cap, 500-page cap, duplicate detection, page provenance.
- PDF text extraction via PyMuPDF; scanned-image OCR is not yet included.

## Integration status / honest limitations
The V4 foundation adds a working PDF knowledge library API. Full sidebar UI for temporary chat,
alarm dial, skeleton loaders, visual image search/generation, and one-click ChatGPT export
migration still require their corresponding UI/provider workflows to be integrated and tested.
This package does not claim those unfinished UI integrations are complete. Existing modules
are retained in the source tree.
