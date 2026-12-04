# EZLA V2.8.2 local model integration

This build defaults the primary chat/coding model and image model to `qwen3.5:4b`.
Make sure `ollama list` shows `qwen3.5:4b`.

## Whisper.cpp Base

EZLA's `/api/stt` endpoint now prefers the existing Whisper.cpp installation:
- executable: `~/whisper.cpp/build/bin/whisper-cli`
- multilingual model: `~/whisper.cpp/models/ggml-base.bin`
- `ffmpeg` is used to convert browser-uploaded audio to 16 kHz mono WAV.

Optional environment overrides:
- `WHISPER_CPP_DIR`
- `WHISPER_CPP_BIN`
- `WHISPER_CPP_MODEL`

If Whisper.cpp is unavailable, EZLA falls back to `faster-whisper` Base if installed
in EZLA's own virtual environment.

## Memory embeddings

The multilingual-e5-small model has been installed and tested in
`~/EZLA/models/e5/.venv`. The current EZLA 2.8.2 memory retrieval remains its
existing local lexical/history retrieval; the separate E5 environment is not
automatically imported into EZLA yet. Integrating semantic retrieval requires
a follow-up adapter and should be tested without keeping unnecessary model
runtimes resident alongside Gemma on an 8 GB machine.
