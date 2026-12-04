# EZLA V5.0.0 — Hybrid Intelligence Foundation

This release layers the V5 Command Center and account-scoped assistant controls onto the V4.0.6.2 codebase. Existing V4 routes, voice, temporary chat, projects, alarms, mail, vision, PDF knowledge, memory import, and sidebar behavior are retained.

## Selected V5 packages
1. Intelligence: saved local/hybrid/cloud preference, task-routing preference and personality profile. Cloud routing is a preference only until a provider is explicitly configured; private data is not silently transmitted.
2. Personal assistant: daily briefing derived from existing reminders/tasks and calendar events.
3. Memory management: memory dashboard and JSON export; existing memory import preview, commit, batch history and rollback APIs remain available.
4. Security/privacy: authenticated account-scoped security view, active-session listing without token disclosure, and explicit sign-out of other sessions. Existing email OTP and tenant-isolated databases remain in place.
5. Update Center: stable/beta channel selection, HTTPS manifest checks, optional Ed25519 manifest signature verification using `EZLA_UPDATE_PUBLIC_KEY` (base64 raw public key), and digest-format validation. No package is installed automatically; installer, verified backup and rollback are intentionally not enabled.
6. UI/UX: responsive V5 Command Center with overview, intelligence, daily assistant, memory, security, update center and appearance sections.

## Important configuration and limitations
- `EZLA_UPDATE_MANIFEST_URL` must point to an HTTPS JSON manifest.
- Optional `EZLA_UPDATE_PUBLIC_KEY` is a base64-encoded 32-byte Ed25519 public key. The signature is verified over canonical JSON (`sort_keys=True`, separators `(',', ':')`) of the manifest with the `signature` field omitted.
- The update system is check/verification metadata only. It does not download or execute packages.
- Cloud AI mode and routing settings are stored preferences. Configure an approved provider before expecting cloud inference.
- Daily briefing uses saved EZLA tasks and calendar events. News/weather/email digests require configured data providers.
- Memory export contains only the signed-in account's memory records and excludes connector credentials and session tokens.
- Session controls can revoke other active sessions for the signed-in account; this device's current session is retained.

## Upgrade safety
Back up the existing `data/` directory and configuration before replacing files. Keep the same project data directory so tenant databases, settings, memories and local credentials remain available. Do not delete the old project until the new build has been tested.


## V5.0.2 — Import memory from another AI
- Added a dedicated Import memory to EZLA flow in Memory Center.
- Includes the requested copyable context-export prompt, provider selector, paste area and explicit Add memory confirmation.
- Pasted text is split into section-based memory entries (up to 150 entries); duplicate text is updated rather than duplicated.
- Import is account-scoped and limited to 100,000 characters. No data is sent to the source AI provider by EZLA.
