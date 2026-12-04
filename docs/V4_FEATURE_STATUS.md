# EZLA V4.0.1 feature status

| Feature | Status | Notes |
|---|---|---|
| Temporary Chat | Implemented | Ephemeral server-side session; no DB chat or personal-memory writes |
| Alarm circular dial | Implemented | Hour/minute dial, AM/PM, 12/24h, schedules via existing scheduler |
| Settings shimmer | Implemented | Reduced-motion-aware loading treatment |
| Context-aware mail replies | Implemented | Thread text + tone + preview; send remains explicit via existing mail flow |
| PDF knowledge | Implemented | Local extraction/search, page provenance, document management; scanned OCR not included |
| Internet image search | Implemented | DuckDuckGo Images; source-page links returned |
| AI illustration prompt | Implemented | Local Ollama prompt generation |
| AI image rendering | Provider-ready | Requires user-configured OpenAI-compatible image endpoint and key |
| Scientific chart builder | Not included yet | Existing science and code-preview features retained |
| ChatGPT memory migration | Implemented | Preview, explicit import, dedupe, provenance, rollback |
| Spatial/Skeuomorphic themes | Retained | Existing options preserved |
| Glassmorphism/Gradient themes | Added | New theme options |

No existing modules or user data are intentionally removed. Keep a restorable backup before changing your live installation.
