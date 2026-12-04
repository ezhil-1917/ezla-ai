# EZLA V2.8.0 — Memory & Science Reliability

## Main fixes
- Automatically captures clear first-person personal facts and explicit “remember…” statements.
- Retrieves saved memories plus matching earlier user messages for named-entity questions. This helps recover facts saved in existing conversation history.
- Memory dashboard explicitly lists saved facts and supports search, pin, edit, delete and manual add.
- Memory failures are isolated so a database hiccup does not crash chat.
- Adds a verified Ehrenfest-theorem answer guard to prevent the known statistical-mechanics/time-reversal hallucination.

## Upgrade safely
1. Stop EZLA. Back up `data/ezla.db` and `~/EZLA_Memory/`.
2. Extract this release to a new folder.
3. Copy the old `data/ezla.db` into the new release's `data/` folder. Do not replace it with a blank database.
4. Start with `./start.sh`; verify `/api/health` reports 2.8.0.
5. Open Settings → Memory and confirm saved facts are listed. Ensure “Use my memories” is enabled in Capabilities.

The auto-capture rules are intentionally conservative. It stores explicit remember requests and clear first-person statements, not every mention of a person. For older facts, entity lookup searches previous user messages as a fallback.
