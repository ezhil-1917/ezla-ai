# Upgrading to EZLA V2.6.0

1. Run `./stop.sh` in your old EZLA folder.
2. Extract this ZIP into a new folder. Copy your old `data/ezla.db` into the new `data/` folder to keep chats, memories and settings (the schema is unchanged).
3. `chmod +x start.sh stop.sh && ./start.sh`
4. The header chip should show `V2.6.0`; `http://127.0.0.1:8765/api/health` should report `2.6.0`.

Run the tests: `.venv/bin/pip install pytest && .venv/bin/python -m pytest tests`

Note: the API now only answers requests addressed to localhost/127.0.0.1. If you put EZLA behind a reverse proxy or open it by LAN IP, it will return 403 by design.
