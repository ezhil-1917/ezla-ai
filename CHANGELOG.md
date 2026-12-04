# Changelog

## V5.4.0 — Owner-published updates (check, install, roll back)
- **Publish from the Owner account:** Advanced Tools → Update center → *Publish a release*. Choose the new version ZIP; EZLA validates it (structure, no secrets/`data/`/`.env`, Python syntax), signs a manifest with your Ed25519 private key and uploads it to your update host.
- **Check for updates / Install:** every install shows *Check for updates*; the Owner sees release notes and an *Install* button. Install = fresh signed-manifest check → HTTPS download → SHA-256 + signature verification → package inspection → staged extract + syntax check → automatic backup (code + data snapshot) → atomic apply → restart. Failure while applying restores the previous version automatically. *Roll back* restores the pre-update code with one click.
- **Safe by construction:** the private key never leaves the publisher (`data/release_signing.key`, 0600, never overwritten); the update host stores files but cannot forge a release; packages cannot contain or overwrite `data/`, `.env`, keys or databases; zip-slip, symlinks, encrypted entries, bombs and downgrades are rejected; every action needs Owner role (RBAC gate + `require_owner`) and explicit confirmation, and is audit-logged.
- **New:** `update_server/` (standalone host), `integrations/release_tools.py`, `update_config.json` (public update source shipped inside packages), beta channel manifests, `docs/AUTO_UPDATE.md`, tests/test_updater_install.py.
- Requires a restart after install (`./stop.sh && ./start.sh`). If `requirements.txt` changed, the result says so; run `.venv/bin/pip install -r requirements.txt` first.

## V5.3.6 — Security checklist pass
- **Debug off:** `debug=False` is explicit; interactive API docs (`/docs`, `/openapi.json`) are disabled by default because they list every owner route to any signed-in user. Opt in with `EZLA_ENABLE_API_DOCS=1` on a dev machine. No `--reload` anywhere.
- **Passwords:** EZLA has no user passwords (passwordless email OTP), so there is nothing to hash. Verified: OTPs are stored as salted HMAC-SHA256, session tokens only as SHA-256 hashes, mailbox passwords are encrypted at rest (reversible by necessity, never plaintext).
- **Secure login:** session cookie is HttpOnly + SameSite=Lax and now `Secure` whenever HTTPS is in use (direct, trusted proxy, or `EZLA_FORCE_HTTPS=1`); logout clears it with matching flags. Added a narrow CSP (`frame-ancestors/base-uri/form-action/object-src`) that does not affect the UI.
- **HTTPS:** `Strict-Transport-Security` is sent over HTTPS; `run.sh` can serve TLS directly (`EZLA_SSL_CERTFILE/KEYFILE`); new `docs/HTTPS_SETUP.md` covers Caddy, nginx and a checklist.
- **Secrets off GitHub:** `.gitignore` rebuilt (it also ignored `.env.example` before), now covers keys/certs, all of `data/` except `.gitkeep`, `.venv`, logs. `.env.example` is placeholders only. New `scripts/check_secrets.sh` blocks secret files/patterns (use as a pre-commit hook). New tests: tests/test_security_checklist.py.

## V5.3.5 — Advanced preferences + Advanced Tools upgrade
- **Fixed:** "Workspace & Customization" in Advanced Tools did nothing, because the line that registers the Studio opener (`window.openEZLAV4`) had been swallowed into a comment in app.js. It is now registered.
- **Advanced preferences** is now a proper Settings page instead of the old pop-up that duplicated the Theme picker. Sections: Performance (low-memory switch with a plain-language explanation), Display (animations switch, text size chips), Assistant persona (5-row editor, character counter, Save only enabled after a change, "Reset to <personality>"), and Maintenance (two-tap "Reset display preferences" that leaves chats, memories and persona alone). Changes save instantly with a small "Saved" confirmation.
- **Advanced Tools** is reorganised into Studio (PDF knowledge, Visual intelligence, Memory migration, Alarm & themes, Mail reply lab), Command Center (Overview, Intelligence, Daily assistant, Memory tools, Security, plus Update center for the Owner) and Diagnostics (Self-awareness, Copy diagnostics). Each row deep-links straight to its tab; `openEZLAV4(tab)` and `openEZLAV5(tab)` now accept a tab name. A friendly message shows if a workspace fails to load.
- Settings sub-pages now open scrolled to the top (they used to inherit the previous page's scroll position, hiding the first section).
- "Check upgrade" in self-awareness shows its result in the sheet instead of a browser alert().
- No backend or permission changes. Files: index.html, assets/app.js, assets/settings-organized.css, assets/rbac.js (version label).

## V5.3.4 — Owner console upgrade + UI fixes
- Owner/Admin console rebuilt as a tabbed workspace: Overview, Accounts, Support, Policy, Services, plus Audit log and Ownership for the Owner. Tabs scroll on phones and support arrow keys.
- Overview: clickable stat tiles (accounts, admins, open tickets, service health) and a "Needs attention" list (down services, missing SMTP/update key, open tickets, suspended accounts), plus recent audit activity.
- Accounts: search, role and status filters, avatars, "last active X ago", role dropdown, suspend/reactivate and delete in a layout that stacks cleanly on mobile (no more horizontal-scrolling table).
- Replaced browser alert/confirm/prompt with in-panel confirmation sheets and toasts. Deleting an account and transferring ownership require typing the exact confirmation; the confirm button stays disabled until it matches. Esc cancels the sheet first.
- Policy: switches instead of checkboxes, notice character counter, Save/Discard enabled only when something changed.
- Services: colour-coded health cards (ok / review / down) with plain-language explanations.
- Audit log: searchable table with readable actions. Support: status filters with counts and a badge on the tab.
- Sections load independently, so one failing endpoint no longer blanks the console; a Refresh button reloads everything with a spinner.
- UI fixes: panel styles moved from inline JS into assets/owner-console.css; guarded against the global dialog/section/h3 rules that distorted card spacing and headings; full-screen sheet on phones; reduced-motion respected; works in light and dark themes.
- No backend or permission changes; server-side RBAC is untouched. Files: assets/rbac.js, new assets/owner-console.css, index.html (cache-bust ?v=5.3.4).

## V5.3.3 — Settings organised into sections
- Settings is now split into 10 labelled sections: Account, Assistant, Memory & data, Appearance & accessibility, Voice & language, Apps & tools, Safety & privacy, Advanced, Help & about, Coming soon.
- Removed duplicate rows that opened the same thing: Memory file / Storage / History and data are now one "Chat backup & history" row; Appearance is merged into Theme; Font size into Accessibility; the extra Language entries are gone; the separate "General" page (which only repeated other rows) is no longer listed.
- "Advanced" is renamed "Advanced preferences" and sits next to Advanced Tools and EZLA self-awareness.
- Short state values (Set up, Auto, 7 enabled) stay on the right; longer descriptions are now subtitles under the label, so nothing is squeezed or cut off on phones.
- Row entrance animation is capped so the whole page is visible in under a second.
- Every option still opens exactly what it did before. Files: index.html (pageSettings, rowsHtml), new assets/settings-organized.css.

## V5.3.2 — Chat interface alignment + Claude-style buttons
- Fixed the header: the three-line menu button was a floating `position:fixed` button that sat on top of the logo and the "EZLA" title. It is now a normal 36px header button, vertically centred with the logo, title, status and action icons.
- Header action buttons (themes, save chat, speak) are quiet ghost icon buttons with a soft hover, like Claude.
- Composer rebuilt in the Claude style: one soft rounded box, outlined "+" attach button, ghost tool icons, model picker as plain text with an inline chevron, softly filled hands-free voice button, and a flat accent send button that dims while the box is empty.
- Fixed the model picker stacking its chevron under the label (display:grid -> inline-flex); every composer button now shares one centre line.
- Replaced the lab "⚗" text glyph with a matching SVG flask icon.
- Reply actions (copy, retry, read aloud, view explanation) are ghost icon buttons aligned with the reply text.
- Sidebar: the "EZLA" wordmark is left-aligned next to the logo instead of centred.
- Files: assets/chat-upgrade.css, assets/sidebar-claude.css, index.html (cache-bust ?v=5.3.2).

## V5.2.0 security hardening
- Disabled Python execution by default; enabled execution now requires bubblewrap isolation, network namespace separation, resource limits and timeout, failing closed when unavailable.
- Restricted desktop application launching and screen OCR to the configured `EZLA_OWNER_EMAIL`.
- Enforced same-origin Origin checks for browser state-changing requests and added security response headers.
- Bound one-time system-command confirmation tokens to the authenticated account and exact command; made command revocations effective.
- Encrypted mailbox passwords at rest, preferring Linux Secret Service when available and retaining a restrictive per-account key-file fallback.
- Required valid Ed25519 signatures for update metadata and SHA-256 digests for package URLs.
- Bounded ZIP memory imports and audio uploads; hardened session lifetime and cleanup.
- Added per-account security audit logs, deployment configuration examples and security documentation.

# Changelog

## Unreleased — Chat skill upgrade + Claude-style sidebar
- Sidebar redesigned like Claude: flat docked panel, serif wordmark, accent New chat row, quiet nav rows, sentence-case Recents with hover delete, no card borders or glass.
- Account row at the bottom now opens a pop-up menu: email, Settings, Themes, Light/Dark mode, role & access (Owner/Admin/User/Guest) and Log out. Settings and the separate Log out button were removed from the main list.
- Guests keep the account menu (theme, log out) with Settings hidden. Menu supports Esc and arrow keys and closes on outside click.
- Added assets/sidebar-claude.css and assets/sidebar-claude.js; rbac.js places the role entry in the account menu.
- New Ezla persona: warm, smart peer tone; no filler openers; direct answer in the first sentence; length matched to the question.
- Technical questions (physics, electronics, coding) now get intuition first, then exact LaTeX formulas, numbered logic and root-cause fixes.
- Formatting rules tuned for text-to-speech; hands-free voice mode still overrides them.
- Temporary Chat and simple-chat agent share the same persona.

## 5.2.0 — Physics Lab Analyzer
- Added local Physics Practical Notebook Analyzer for notebook images and first-page PDF analysis.
- Added Ollama vision extraction with structured experiment, formula, derivation, explanation and observation data.
- Added NumPy/SciPy linear regression, means, R-squared and safe arithmetic formula evaluation.
- Added Matplotlib dark and lab-record print graph themes with PNG download.
- Added clean local voice-summary playback and KaTeX rendering in chat.
- Existing EZLA V5.1.3 features retained.

\n## 5.1.1 — Responsive navigation\n- Added a dedicated Settings item to the main navigation.\n- Moved Workspace & Customization and System Control into Settings → Advanced Tools.\n- Removed V4/V5 branding and automatic sidebar entries.\n- Made the mobile drawer narrower, vertically scrollable, and more compact.\n\n## 5.1.2 — Memory import hotfix\n- Fixed the memory-summary import route using an undefined regex module name, which caused HTTP 500 responses.\n- Corrected heading and paragraph splitting patterns.\n\n## 5.1.3 — Sidebar visibility fix\n- Recent conversations render as compact clickable chat rows with loading, empty, and retry states.\n- Account/profile avatar is moved above Log out and kept visible in the sidebar footer.\n- Sidebar uses a dedicated scrollable recent-chat area and persistent footer.\n
## V5.2.0 stabilization follow-up

- Kept public email-OTP registration open for any valid email address; removed invite-only allowlist enforcement.
- Enforced exact same-origin validation for state-changing browser requests, including scheme, host and port.
- Made OTP request throttling and failed-attempt accounting atomic in SQLite to resist concurrent request races.
- Added SQLite busy timeout and clarified SMTP/owner setup in `.env.example` and security documentation.
- Added regression tests for open registration, atomic OTP controls and same-origin request validation.
- RBAC and role-specific dashboards remain deferred to the later phase.

## V5.3.0 — Role-Based Workspace Architecture

- Added Owner, Admin, User and Guest account roles with backend-enforced route authorization.
- New registrations default to User; configured Owner identity and owner recovery are supported.
- Added Owner role assignment, ownership transfer, account suspension/reactivation and permanent account deletion.
- Added Admin account-status management, service health and support queue.
- Added User personal workspace and support request access.
- Added Guest temporary-only AI chat, non-persistent session storage, safe arithmetic calculator and public knowledge search.
- Guest persistent chats, memory, uploads, files, mail, projects and administrative/system capabilities are blocked server-side.
- Added role-specific workspace console, navigation visibility and regression tests.
- Existing tenant database separation and existing V5.2.0 features are retained.

- Added Admin/Owner permitted workspace policy controls for Guest access, Guest public search, support intake and maintenance notices; sensitive owner secrets remain outside this settings surface.
- Added Guest temporary-session expiry and bounded process-memory session storage.
- Hardened Guest calculator expression limits and added per-account public-knowledge search throttling.
