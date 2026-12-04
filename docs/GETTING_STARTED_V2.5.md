# Getting started — EZLA V2.5

1. Close the older EZLA release.
2. Back up the old project folder and `data/ezla.db`.
3. Extract this ZIP into a new folder.
4. Copy the old `data/ezla.db` into the new `data/` folder.
5. Install Tkinter if needed: `sudo apt install python3-tk python3-venv`.
6. Run `chmod +x start.sh stop.sh install_autostart.sh && ./start.sh`.
7. A small EZLA crescent orb should appear independently of the main app. Click it to open the chat panel.
8. Open Firefox, LibreOffice or Terminal. The companion should remain above those windows if your desktop compositor permits always-on-top windows.
9. Close the main EZLA window; the detached backend and companion should continue to work.

Keyboard: `Ctrl+Shift+Space` toggles the companion; `Esc` collapses it. Drag the companion's top bar to move it.

Optional login start: `./install_autostart.sh`.

Stop the independent companion and backend: `./stop.sh`.

If the orb does not appear, run `python3 -c "import tkinter; print('Tkinter OK')"`. If always-on-top does not work, check whether your session is X11 or Wayland and whether the compositor permits always-on-top windows.

Keep `.venv` and downloaded model files out of project backups. Keep your SQLite database backup safe.
