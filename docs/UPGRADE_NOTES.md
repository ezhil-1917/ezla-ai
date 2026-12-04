# EZLA V2.2 Upgrade Notes

## What's new
- Companion personality now applies to normal chat as well as hands-free voice. Bestie/Companion replies are concise, warm and playful.
- Common affection prompts receive natural companion-style replies. EZLA remains transparent that it is software and does not claim literal human feelings.
- Automatic lookup is broader for factual questions; uncertainty fallback remains enabled when Auto web search is enabled.
- `/reply` tries the newest unread email first; use `/reply on screen ...` to explicitly draft from visible screen text. The confirmation card is still required before any email is sent.
- Gmail can use `smtp.gmail.com`, port `587`, and `imap.gmail.com`; use a Google App Password, not your regular Google password. The mail account settings are stored locally by this application.
- Reminder notifications appear as an in-app popup and desktop notification; if email reminders are enabled and SMTP is configured, EZLA also emails the account address so phone mail notifications can surface them.
- Hands-free animation now uses a glowing, Siri-inspired animated orb with listening/thinking/speaking states.
- Calendar has month navigation, a Today shortcut, date selection and reminder markers.
- Modal sheets close when clicking the backdrop.

## Safety notes
- Email sending always requires the user to confirm the recipient, subject and body.
- System commands remain subject to EZLA's permission manager. App launching uses the existing allowlisted app map.
- Screen reading uses a screenshot plus Tesseract OCR; install `scrot` and `tesseract-ocr` if needed on BOSS Linux.
- OAuth sign-in is not included in this release. Gmail uses an App Password configured in Account & mail. Do not share your app password or commit it to a project ZIP.
- This package does not perform autonomous self-replacement or update the OS.

## Upgrade
1. Keep the current EZLA folder as a backup.
2. Extract this ZIP into a new folder.
3. Reuse your existing `data/ezla.db` after backing it up.
4. Install dependencies in your existing Python virtual environment.
5. Launch with `./start.sh` or `./run.sh`.


## V2.3 upgrade notes
1. Back up your current EZLA folder and `data/ezla.db` before replacing anything.
2. Extract this release to a new folder first and copy your existing `data/ezla.db` into its `data/` folder (do not overwrite the only copy).
3. Run the existing `./start.sh` or `./run.sh` launch script.
4. The new local calendar uses a new SQLite table created automatically on startup.
5. Always There is an in-app floating companion panel; it stays available over EZLA's screens and can be toggled with Ctrl+Shift+Space. It is not an OS-level always-on-top overlay when EZLA is minimized.
6. Calendar events are local to this computer. Google Calendar synchronization and Google OAuth are not included in this release. Existing configured SMTP/IMAP mail settings remain supported.
7. Application launching is restricted to the existing safe allow-list. Dangerous shell commands, unattended sending, and autonomous software installation are intentionally not enabled.
