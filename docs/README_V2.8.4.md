# EZLA V2.8.4

- Qwen3.5 4B is the default chat and vision model when installed. Existing explicit model selections are preserved.
- Model-internal `<think>...</think>` content is suppressed from user-visible replies.
- Mathematical notation supports the existing LaTeX-style renderer; use `\(...\)` inline and `\[...\]` or `$$...$$` for display equations.
- Added user-controlled live webcam analysis. The browser requests camera permission, sends a JPEG frame every five seconds while live analysis is active, and stops camera tracks when closed. This is periodic frame analysis, not continuous video understanding.
- Existing memory, voice, and other modules are retained.

Run with the existing `./start.sh` launcher. Ensure `qwen3.5:4b` is installed in Ollama.


### V2.8.4.2 UI improvements
Assistant replies include an optional **How it was solved** control. Click it to request a short explanation of the approach; this is generated on demand and does not display private internal reasoning. The live camera dialog now fits the viewport on desktop and mobile.
