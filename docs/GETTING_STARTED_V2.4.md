# Getting started with EZLA V2.4

1. Close EZLA V2.3.
2. Keep a backup of the complete old folder and database.
3. Extract this archive to a new folder.
4. Copy the old `data/ezla.db` into this folder's `data/` directory.
5. Ensure Tkinter is installed (`python3-tk` on Debian-derived systems).
6. Run `chmod +x start.sh && ./start.sh`.
7. The main EZLA window and separate Always There companion should open. Test by opening Firefox or Terminal; the small EZLA window should remain above it.

If you only want the main app, launch with `EZLA_DISABLE_FLOAT=1 ./start.sh`.

If the companion does not appear, run `python3 -c "import tkinter; print('Tkinter OK')"` and check that your desktop session permits always-on-top windows. On Wayland, compositor policy may override the request.

Test the personality with: `do you know the expansion of your name EZLA` and `no i am confused about my life ... Laksheetha`.
