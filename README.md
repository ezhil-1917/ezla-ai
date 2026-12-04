# EZLA V5.2.0

Local-first personal AI assistant for BOSS Linux / Linux Mint. This release includes the V5
assistant architecture, multi-account email-OTP authentication, local Ollama integration,
voice and vision capabilities, automation, memory, and the Physics Practical Notebook Analyzer.

## Quick start

1. Review `EMAIL_OTP_SETUP.md` and configure the required SMTP settings in a local `.env` file.
2. Install dependencies with `./install.sh` (or let `./start.sh` create the virtual environment and install them).
3. Ensure Ollama is installed and running, then pull a compatible model.
4. Start EZLA with `./start.sh`.

```bash
./install.sh              # install the virtual environment and dependencies
./install.sh --minimal    # skip the optional model pull
./install.sh --no-ollama  # do not check/pull an Ollama model
./start.sh                # launch EZLA
ezla doctor               # CLI health check, after install.sh creates the CLI command
```

The active application version is stored in `VERSION`. Older V3/V4 feature notes below are retained
as historical documentation; current authentication uses email OTP, not Google sign-in.

## V3.1 highlights
- **Desktop alarms & reminders**: `/alarm 6:30am wake up`, `/alarm weekdays 7am gym`, `/timer 10 minutes`, `/remind every day 9pm drink water`, `/alarms`, `/stopalarm`, `/snooze`. Or just say "wake me at 6:30". Rings via notify-send + sound while EZLA runs (`./install_autostart.sh` starts it at login). Needs `libnotify-bin` and `pulseaudio-utils`.
- **Faster live camera**: small frames, streamed answers, scene-change skipping, model warm-up, Fast/Balanced/Detailed modes.
- **Mail workspace** (sidebar → Mail): folders, search, reader, compose/reply, AI summarize/draft/improve, star/archive/trash (opt-in permission).
- Professional UI refresh, logo in About, suggestion chips removed.

## V3.2 — talk to your mail
"Do I have any mail?" lists your latest Gmail. "Read the first one", "Reply to Ravi saying 3pm works" opens a draft in the compose window. Say "send it" or press Send to confirm, "cancel" to discard. Live-camera replies are saved to their own history (not your chats).

## EZLA V4.0.5 voice upgrade

See `KOKORO_VOICE_SETUP.md` for the Kokoro-82M ONNX English TTS setup, multiple voices, Tamil hybrid routing, and Linux Mint install commands. Run `./install_kokoro.sh` after `./start.sh` has created the virtual environment.

## Multi-user account security

This build uses a separate SQLite database and private credential/file workspace for each verified email account. See [MULTI_USER_SECURITY.md](MULTI_USER_SECURITY.md) for storage layout, migration behavior, validation, and important local-host security limitations. Do not expose this local-only build directly to the public internet.


## Authentication and privacy

EZLA sign-in uses email OTP sent through the dedicated Gmail SMTP account configured in `.env`. Google OAuth is not used for EZLA login. Mailbox access uses per-user SMTP/IMAP credentials; Google OAuth has been removed from this build. See `V4.0.5_STABILITY_RELEASE_NOTES.md`. Each verified email address receives a separate private database and file workspace. See `EMAIL_OTP_SETUP.md` before first launch.


## EZLA V5.0.0 — Hybrid Intelligence Foundation

The V5 Command Center is available from the sidebar. It adds overview, intelligence preferences, a task/calendar daily briefing, memory export, account session controls, update channel selection/checking, and theme selection. See `EZLA_V5_RELEASE_NOTES.md` for configuration and safety limitations.

Upgrade safely: stop EZLA, back up the existing `data/` directory and local configuration, then replace the application files while retaining the existing user data. V5 does not automatically install updates or transmit private data to a cloud provider.


### V5.0.2 — Import memory from another AI
Open V5 Command Center → Memory → Import memory to EZLA. Copy the prompt, paste the other assistant's response, choose its provider, and select Add memory. Imported context is stored in the signed-in account's local memory database.


## EZLA V5.2.0
Historical release notes are archived under `docs/`. Maintained V3 compatibility modules are under `compat/v3/` because current application modules still depend on them. The V5 frontend entry point is `frontend/assets/app.js`.


## EZLA V5.2.0 — Physics Practical Notebook Analyzer

Open the **⚗ Physics Practical Analyzer** control in the main chat composer. Upload a notebook image or PDF (the first PDF page is analyzed), optionally enter a question, and select **Analyze practical**. EZLA uses an installed local Ollama vision model to extract the experiment details and observation readings. NumPy/SciPy calculate the linear regression, slope, intercept, R² and means; Matplotlib creates both the EZLA dark graph and a white lab-record graph. The graph can be downloaded as PNG.

### Analyzer dependencies

The analyzer uses free Python packages listed in `requirements.txt`: NumPy, SciPy, Matplotlib, Pillow and the existing PyMuPDF dependency. Install them in EZLA's existing virtual environment using the normal project install/update process (`pip install -r requirements.txt`). Matplotlib uses the headless Agg backend; no desktop plotting window is required.

### Local vision model

Install one of the supported Ollama vision models before analyzing pages:

```bash
ollama pull minicpm-v
# Alternative (larger model):
ollama pull llama3.2-vision
```

The analyzer prefers `minicpm-v`, then `llama3.2-vision`. A compatible configured vision model is used as a fallback only if neither preferred model is installed. Vision models can be large and may need substantial RAM/VRAM; availability depends on the machine. All notebook analysis, numeric calculations and graph generation run locally. KaTeX is loaded from its free CDN, so formula rendering in chat needs an internet connection unless the CDN assets are later bundled locally.

### Accuracy notes

The vision model transcribes the table; it cannot guarantee perfect handwriting recognition. Review the extracted readings against the original record before submitting a lab result. The regression and means are computed directly from the extracted numeric arrays, not generated by the LLM. The optional formula evaluator only accepts basic arithmetic operators and numeric variable substitutions; unsupported symbolic formula syntax is left unevaluated.


## Security hardening
See [`docs/SECURITY.md`](docs/SECURITY.md) for the V5.2.0 security architecture, deployment configuration, sandbox requirements and known limitations. Copy `.env.example` to `.env` and configure `EZLA_OWNER_EMAIL` before using desktop-control features.


## Open registration and security configuration

V5.2.0 uses open email-OTP registration: any valid email address can create an account after inbox verification. Configure the outgoing OTP sender and the trusted local owner in `.env` using `.env.example`. Public registration does not grant owner or system privileges. See `docs/EMAIL_OTP_SETUP.md` and `docs/SECURITY.md`.


## EZLA V5.3.0 — Role-Based Workspace Architecture

V5.3.0 adds four server-enforced roles: **Owner, Admin, User and Guest**. All new registrations default to User. The verified account matching `EZLA_OWNER_EMAIL` is assigned Owner. Configure this value before first sign-in; without it, no account receives Owner privileges.

- **Owner:** all existing workspace capabilities, role assignment, account lifecycle, security audit, service health and ownership transfer.
- **Admin:** manages User/Guest account status, permitted workspace policy, support queue and service health; cannot assign roles, transfer ownership, read owner secrets or use owner-only desktop/system controls.
- **User:** personal workspace, persistent chats, memory, private files, projects, mail and permitted tools.
- **Guest:** temporary non-persistent AI chat, safe calculator and public knowledge search; no uploads, persistent chat history, memory, files, mail or administration.

All role checks are enforced by the backend. Hiding a button in the frontend is not treated as authorization. Each account retains its existing tenant-scoped database and private file workspace. See `docs/RBAC_V5_3.md`.

## Updates
Owners can publish new versions and everyone can check/install them from Advanced Tools → Update center. See `docs/AUTO_UPDATE.md`.
