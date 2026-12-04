# EZLA V5.3.0 — Role-Based Workspace Architecture

## Roles

| Capability | Owner | Admin | User | Guest |
|---|---:|---:|---:|---:|
| Full existing EZLA workspace | Yes | Personal workspace | Personal workspace | No |
| Persistent chats and conversation history | Yes | Own account | Own account | No |
| Persistent personal memory | Yes | Own account | Own account | No |
| Private files, projects and mail | Yes | Own account | Own account | No |
| Safe sandboxed code and local desktop controls | Yes, subject to existing safety gates | No | No | No |
| View account directory | Yes | Yes | No | No |\n| Manage permitted workspace policy (Guest access/search, support intake, notice) | Yes | Yes | No | No |
| Assign Admin/User/Guest roles | Yes | No | No | No |
| Suspend/reactivate User and Guest | Yes | Yes | No | No |
| Suspend/reactivate Admin | Yes | No | No | No |
| Transfer ownership | Yes | No | No | No |
| Permanently delete non-owner accounts | Yes | No | No | No |
| Service health and support queue | Yes | Yes | Create own tickets when enabled | No |
| Temporary AI chat | Yes | Yes | Yes | Yes |
| Safe calculator and public knowledge search | Yes | Yes | Yes | Yes |
| Uploads and persistent account data | Yes | Yes | Yes | No |

## Registration and first-run ownership

- Email OTP remains mandatory.
- Public registration remains enabled.
- Every newly registered account defaults to **User**. The verified account matching `EZLA_OWNER_EMAIL` is assigned Owner. Configure this value before first sign-in; without it, no account receives Owner privileges.
- To make the owner deterministic, configure `EZLA_OWNER_EMAIL` in `.env` before first launch.
- Ownership transfer is stored in the global account registry and overrides the initial environment bootstrap address. The previous Owner becomes Admin; the recipient becomes Owner.

## Backend enforcement

The role middleware runs after email OTP session verification and before the endpoint handler. It resolves the account role and status from the global account registry on each request. Suspended accounts are denied private workspace access and their active sessions are revoked.

The role policy is enforced server-side:
- Guest requests are limited to the temporary chat, calculator, public knowledge and small set of bootstrap/display endpoints.
- User requests cannot access administration or owner-only endpoints.
- Admin requests cannot access owner-only routes or system/desktop execution.
- Owner-only routes include role assignment, ownership transfer, permanent account deletion, system command approvals, desktop application launching, screen reading, sandboxed code execution and update-channel administration.

Frontend visibility is convenience only. Direct API calls receive the same backend authorization checks.

## Account management

### Owner
- Assigns Admin, User or Guest roles. Owner assignment is not available through the ordinary role dropdown.
- Transfers ownership to an active registered Admin or User account.
- Suspends/reactivates non-owner accounts.
- Permanently deletes non-owner accounts, revoking sessions and removing their per-account SQLite database, private file workspace, connector key files and support tickets.
- Reviews the role/security audit log.

### Admin
- Views the account directory.
- Suspends/reactivates User and Guest accounts only.
- Reviews and updates support tickets.
- Views service health without receiving credentials, SMTP passwords, signing keys or owner-only secrets.
- Cannot promote roles, transfer ownership, delete accounts, run terminal commands, launch local apps or read the desktop screen.

### User
- Uses the regular EZLA workspace with account-scoped data.
- Can submit a support request.
- Cannot view or modify other accounts.

### Guest
- Uses a process-memory-only temporary chat session.
- Can calculate using a restricted AST evaluator (no `eval`, `exec`, shell or arbitrary Python).
- Can search public knowledge sources.
- Cannot persist chat history, memory, files, projects, mail, uploads or personal workspace content.

## Account deletion limitation

The Owner deletion flow revokes sessions, removes the global account record and support tickets, closes the tenant SQLite connection, enables SQLite secure-delete/checkpoint/VACUUM where possible, attempts a best-effort overwrite of regular files and removes the account's local data directories. It also attempts to remove the account's Linux Secret Service connector key.

**This is not a forensic-erasure guarantee.** SSD wear levelling, snapshots, backups, filesystem journaling and external copies may retain data. Backups must be handled separately.

## Deployment notes

- Keep EZLA bound to loopback. Do not expose the desktop build to a LAN or public internet.
- Set `EZLA_OWNER_EMAIL` to the intended verified owner address in `.env`.
- Preserve `.env` and existing `data/` during upgrades.
- Existing per-account databases are not merged or copied between roles. Role changes do not transfer personal data.
- The account registry and role audit live in the global EZLA database; personal content remains in each account's tenant database.
- Role changes apply on the next request. Existing sessions remain valid unless the account is suspended or deleted.
