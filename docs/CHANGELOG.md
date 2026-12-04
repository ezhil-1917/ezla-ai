## V5.2.0 — Maintenance fixes

- Fixed the installer hardware-recommendation import to use the maintained `compat.v3` package path.
- Updated the release-version test to compare against the canonical `VERSION` file instead of a stale V5.1.0 literal.
- Removed a duplicate `POST /api/mail/prefs` route registration while retaining the existing mailbox preferences handler.
- Updated the README quick-start, current release description, authentication wording, and installer guidance for V5.2.0.
- Corrected stale installer branding and normalized the legacy voice-upgrade section's line breaks.

## V4.0.3 — UI fixes
- Mobile header no longer clips the speaker button on narrow screens (version chip hidden, status shown as a dot).
- Mobile message box now gets its own full-width row, so the placeholder and typed text are no longer squeezed to one character.
- Version strings (UI badge, asset cache-bust, upgrade README, version test) synced to the `VERSION` file.

## V3.0.0 — Skills, Agents, Documents, Connectors
- New `v3/` package: skills (6 built-in + installable), 8 agents with read-only tools and schedules, FTS5 document search, morning digest, doctor + hardware-based model recommendation, presets.
- Connectors: Google Calendar/Drive (opt-in), Dropbox, Telegram (single allowed chat, safe commands only).
- New CLI `ezla` and local-only `install.sh`; REST API under `/api/v3`.
- Google sign-in unchanged unless you opt in to extended scopes.
- 16 new tests (`tests/test_v3.py`).

## V2.8.4
- Qwen3.5 4B defaults for chat and vision when installed; old Gemma defaults migrate automatically while custom selections are preserved.
- Suppress private `<think>` blocks from streamed model output.
- STEM answers are instructed to use LaTeX delimiters; improved symbols in the built-in equation renderer.
- Added opt-in live webcam frame analysis with explicit browser permission and stop/close controls.



## 2.6.0 — Security & Productivity upgrade
### Security fixes
- **Local-only API guard.** Any website open in your browser could previously POST to `http://127.0.0.1:8765/api/run`, `/api/system/open`, `/api/settings` etc. and run code. The server now rejects cross-site `Origin`s and non-local `Host` headers (also stops DNS-rebinding).
- **Calculator no longer uses `eval()`.** `/calc` is now an AST-restricted arithmetic evaluator (no sandbox escapes; `9**9**9**9` can no longer hang the server).
- `/sys` block list can't be bypassed with paths (`/bin/rm`); more dangerous binaries blocked (`env`, `bash`, `sh`, `curl`, `kill`, ...). Commands with a path are refused.
- Screen OCR uses a private temp directory (no fixed `/tmp/ezla_screen.png`) and no longer reads a stale image if the screenshot tool fails. `/screen` now respects the Vision capability switch.

### Bug fixes
- Chat generation errors no longer kill the stream or lose the conversation; the error is shown and the chat is still saved.
- Ollama in-band errors (out of memory, model not found mid-stream) are now shown instead of an empty reply; connect timeout added; `keep_alive` sent as a number.
- Natural-language routing no longer hijacks normal sentences: "open source is great" and "should I reply to this message?" are chat, not `/open` / `/reply`.
- `/api/save` rejects `..`/empty names with a 400 (was a 500); chat search escapes `%` and `_`; empty chat messages/memories are rejected; STT errors return a clean 503.
- Calendar insert used a quoted column name `'end'`; fixed. Diagnostics no longer probes Ollama twice. Version is read from one `VERSION` file (launcher, backend, UI), so it can't drift again.
- Folders are created with parents; tests run against a private HOME/database (`EZLA_DB` env var overrides the DB path).

### New features
- Slash-command palette in the UI: type `/` for suggestions (arrows / Tab / Enter).
- New commands: `/event <when> <title>`, `/events`, `/cancel <id>`, `/sysinfo`, `/stats`, `/forget <text>`. `/tasks` now shows ids and due times. `/brief` includes today's calendar events.
- New API: `PATCH /api/memories/{id}` (edit/pin/category), `PATCH /api/conversations/{id}` (rename), `GET /api/conversations/{id}/export` (Markdown), `PUT /api/calendar/events/{id}`.
- 26 automated tests (was 12).

## 2.5.0 — Companion Interface & Always There
- Rebuilt the native companion window with logo-led branding, status indicator, animated waveform, visible composer, message formatting, quick actions and scrollback.
- Added independent local backend and companion processes so the desktop companion remains connected after the main app window closes.
- Added companion singleton guard, login autostart installer and safe stop script.
- Added `/api/health`; feature registry now distinguishes available, partial and setup-required capabilities.
- Kept companion identity grounded as EZLA = Ezhil AI and preserved the rule against irrelevant creator introductions.

## 2.4.0 — Intelligence & Autonomy
- Added feature registry, planner endpoint, system OCR and desktop companion foundation.

## 2.3.0 — Jarvis Evolution
- Added native companion foundation, calendar and companion expressions.

## 2.2.0 — Companion & Jarvis
- Added companion personality, mail and reminder integration improvements.


## 2.5.1 — Conversation and launcher hotfix
- Detect exaggerated/casual greeting variants before calling the local LLM.
- Route natural-language screen-reading requests to the screen OCR tool.
- Validate the running backend version; restart an older managed EZLA backend instead of silently reusing it.
- Restart the managed desktop companion when replacing an older backend.
- Disable stale browser caching and display the running UI version.
\n## 2.8.3 — Local model integration\n- Set Gemma 3 4B as the default chat and vision model.\n- Prefer the separately installed Whisper.cpp multilingual Base model for speech-to-text, with faster-whisper Base fallback.\n- Documented the current E5 status and integration boundary.\n

## V2.8.4.2 — Expandable explanations and camera layout
- Added an on-demand “How it was solved” explanation under assistant replies. It provides a concise user-facing summary, not private internal chain-of-thought, and does not add latency unless clicked.
- Fixed the live camera dialog sizing for desktop and mobile: responsive width, bounded height, 16:9 preview, contained video, and non-overflowing prompt/answer areas.

## V2.8.5 — Google Sign-In + Gmail
- Added Google OAuth 2.0 sign-in with state validation and a local callback.
- Added encrypted local token storage and automatic access-token refresh.
- Added Gmail inbox listing, message reading, and email sending via Gmail API.
- Added Google account connection controls to Settings → Account & mail.
- Preserved legacy SMTP/IMAP reminder-mail settings and all existing features.
- Added Google Cloud setup and security documentation.

## V2.9.0 — Google Sign-In configuration fix
- Kept Google Client ID and Client Secret inputs visible on the login page so incorrect saved credentials can be replaced without signing in.
- Added Client ID format validation and clearer feedback for Gmail-address / Project-ID mistakes.
- Corrected OAuth redirect URI to the actual local app address: `http://127.0.0.1:8765/api/auth/google/callback`.
