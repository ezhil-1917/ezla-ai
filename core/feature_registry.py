"""Machine-readable feature map. Statuses reflect actual local implementation, not roadmap promises."""
FEATURES = {
    "brain": {"name": "EZLA Brain 2.0", "status": "available", "detail": "Ollama chat, conversation history, companion prompt and SQLite memory context. Model quality depends on the installed model."},
    "vision": {"name": "EZLA Vision 2.0", "status": "available", "detail": "Image input, local OCR and user-controlled live webcam frame analysis are available."},
    "desktop": {"name": "EZLA Control 2.0", "status": "partial", "detail": "Allow-listed application launching, screen OCR and a separate always-on-top companion are available. Arbitrary mouse/keyboard automation remains disabled."},
    "connect": {"name": "EZLA Connect 2.0", "status": "setup_required", "detail": "SMTP/IMAP mailbox access is supported. Mailbox uses per-user SMTP/IMAP; Google OAuth and cloud Google Calendar/Drive are not part of this build."},
    "voice": {"name": "EZLA Voice 3.0", "status": "partial", "detail": "Speech-to-text and feminine Edge TTS voices are supported. Continuous wake-word listening and full-duplex interruption are not enabled."},
    "agent": {"name": "EZLA Agent 2.0", "status": "partial", "detail": "Task planning and selected local tools are available. Multi-step execution is permission-gated and not an unrestricted autonomous agent."},
    "research": {"name": "EZLA Research", "status": "available", "detail": "Web search and result summaries are available when the configured search provider and internet connection work."},
    "companion": {"name": "EZLA Companion 2.0", "status": "available", "detail": "Companion personalities, grounded direct replies, persistent chat context and a native floating desktop chat window."},
    "notifications": {"name": "EZLA Notifications", "status": "partial", "detail": "Local reminders, desktop notifications and optional email notifications are supported; phone alerts depend on mail setup and Android notification settings."},
    "guardian": {"name": "EZLA Guardian 2.0", "status": "available", "detail": "Permission gates, allow-listed actions and confirmation before outbound email or sensitive operations."},
    "evolution": {"name": "EZLA Self-Evolution", "status": "partial", "detail": "Read-only diagnostics, version identity and upgrade checks. No silent self-modification or autonomous package installation."},
    "interface": {"name": "EZLA Interface 2.0", "status": "available", "detail": "Main web UI plus redesigned native companion with chat composer, message history, quick actions, drag, collapse and always-on-top behavior where supported by the desktop compositor."},
    "expressions": {"name": "EZLA Expressions", "status": "partial", "detail": "Logo-led animated orb and audio-style idle waveform are included. Animated facial expressions require a dedicated avatar asset/animation set."},
    "always_there": {"name": "EZLA Always There", "status": "available", "detail": "Independent native desktop process and backend; companion can remain active after closing the main app. Install-at-login and stop scripts are included."},
    "skills": {"name": "EZLA Skills", "status": "available", "detail": "Installable instruction packs (SKILL.md). Six built in; add your own from a folder or a GitHub link. Skills are text only and cannot run code."},
    "agents3": {"name": "EZLA Agents 3.0", "status": "available", "detail": "Eight built-in agents (orchestrator, deep research, doc Q&A, code, chat, inbox triage, morning digest, topic monitor) with read-only tools and schedules."},
    "docs": {"name": "EZLA Documents", "status": "available", "detail": "Index folders in your home directory and ask questions with cited passages. SQLite FTS5 keyword search; PDFs need poppler-utils."},
    "connectors3": {"name": "EZLA Connectors 3.0", "status": "partial", "detail": "Dropbox (access token) and Telegram (one allowed chat, safe commands only). Each needs your own credentials. Google OAuth connectors are excluded from this build."},
    "digest": {"name": "EZLA Morning Digest", "status": "available", "detail": "Daily briefing from calendar, reminders, Gmail and news; can be scheduled. Spoken playback uses the existing voice feature."},
    "doctor": {"name": "EZLA Doctor", "status": "available", "detail": "Health check plus hardware-based model recommendation (/doctor, ezla doctor)."},
}

def all_features():
    return FEATURES
