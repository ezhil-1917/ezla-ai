# EZLA V4.0.3 — additive upgrade

This release builds on the supplied EZLA V3.2.4 source package. It keeps existing modules, the original SQLite database schema/data, Gmail/OAuth integration, scheduler, chat history, memory and existing themes. The V4 additions are isolated behind new routes and a separate frontend layer (`frontend/assets/v4.js`).

## Install safely

1. Stop EZLA.
2. Make a complete copy of your current project folder and `data/` database.
3. Extract this ZIP into a **new** folder; do not extract over the live folder yet.
4. Copy your existing `.env` (if present), `data/`, OAuth credentials and local configuration into the new folder. Do not replace your database with a blank one.
5. Activate your existing/new virtual environment and run:

   ```bash
   pip install -r requirements.txt
   ```

6. Start the new copy with `./start.sh`. Sign in with the same Google account.
7. Verify chats, memories, Gmail, alarms, and PDF knowledge before switching your desktop shortcut. Keep the backup until you are satisfied.

## V4 features

### Temporary Chat
- New sidebar toggle.
- Uses a separate `/api/chat/temporary` route and an in-process, transient session buffer.
- Does not create conversation/message rows or call personal-memory capture.
- Ending Temporary Chat clears its server-side session. A process restart also clears all temporary sessions.
- Temporary chats are not included in normal recent-chat history.

### Alarm dial and time format
- V4 Studio → Alarm & Themes has an interactive circular hour/minute dial.
- Supports 12-hour (AM/PM) and 24-hour selection.
- Can schedule an alarm through the existing SQLite scheduler using `/api/v4/alarm`.
- Existing alarm/reminder routes and scheduler are unchanged.

### Settings loading
- Adds a shimmer loading treatment and respects `prefers-reduced-motion`.

### Mail reply lab
- V4 Studio → Mail Reply Lab supports thread text, intent, tone, and an editable draft preview.
- Backend factuality guardrails prohibit invented application status, resume reviews, deadlines, promises, attachments, approvals or completed actions.
- This lab only drafts; it does not send. Existing Gmail compose/send confirmation workflow remains in place.

### PDF Knowledge Library
- V4 Studio → PDF Knowledge uploads text-based PDFs, searches extracted passages, shows source filename/page and deletes indexed documents.
- Document knowledge remains in separate SQLite tables, not the personal-memory table.
- Scanned/image-only PDF OCR is not included. Current PDF ingestion limits are 25 MB and 500 pages.

### Visual Intelligence
- Internet image search uses DuckDuckGo Images and returns thumbnail, title and source page link.
- Local Ollama can create an educational illustration prompt.
- Optional image rendering supports an OpenAI-compatible image endpoint. Configure these environment variables only if you have a provider:

  ```bash
  export EZLA_IMAGE_API_URL="https://your-provider.example/v1/images/generations"
  export EZLA_IMAGE_API_KEY="your-provider-key"
  export EZLA_IMAGE_MODEL="gpt-image-1"
  ```

  Do not commit your key to source control. Without a configured provider, image rendering reports that it is unavailable; search and prompt generation still work.
- Existing code preview and science modules are retained. A dedicated scientific chart builder is not yet included.

### ChatGPT Memory Migration
- V4 Studio → Memory Migration accepts a ChatGPT export ZIP or JSON.
- It previews candidate user messages before import; import is a separate explicit action.
- It deduplicates, marks new memories as `Imported`, records source/timestamp provenance, and provides batch rollback.
- Review selected items carefully: exported user messages can include questions or one-off text, not just durable facts. Only import what you want EZLA to remember.

### Themes
- Existing themes remain available.
- Adds Glassmorphism and Gradient options; Spatial and Skeuomorphic remain in the theme selector.

## New API routes

- `POST /api/chat/temporary`, `DELETE /api/chat/temporary/{session_id}`
- `GET/POST /api/v4/preferences`, `POST /api/v4/alarm`
- `GET /api/visual/images`, `POST /api/visual/generate-prompt`, `POST /api/visual/generate`
- `POST /api/memory/import/preview`, `POST /api/memory/import/{preview_id}`
- `GET /api/memory/import/batches`, `DELETE /api/memory/import/batches/{batch_id}`
- `POST /api/mail/reply/preview`

## Verification

- Python compilation: passed.
- JavaScript syntax check: passed.
- Existing automated suite: 57 tests passed.
- Full desktop/browser integration and external image-provider calls still need to be tested on the target BOSS Linux laptop. Internet image search requires a working internet connection. Optional image rendering requires provider credentials.
