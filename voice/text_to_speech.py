import subprocess, shutil, re, asyncio
# code -> (label shown in UI, browser BCP-47 tag, espeak-ng voice, English name for the LLM)
LANGS = {"en": ("English", "en-US", "en", "English"), "hi": ("हिन्दी Hindi", "hi-IN", "hi", "Hindi"),
         "mr": ("मराठी Marathi", "mr-IN", "mr", "Marathi"), "bn": ("বাংলা Bengali", "bn-IN", "bn", "Bengali"),
         "ta": ("தமிழ் Tamil", "ta-IN", "ta", "Tamil"), "te": ("తెలుగు Telugu", "te-IN", "te", "Telugu"),
         "gu": ("ગુજરાતી Gujarati", "gu-IN", "gu", "Gujarati"), "kn": ("ಕನ್ನಡ Kannada", "kn-IN", "kn", "Kannada"),
         "ml": ("മലയാളം Malayalam", "ml-IN", "ml", "Malayalam"), "pa": ("ਪੰਜਾਬੀ Punjabi", "pa-IN", "pa", "Punjabi"),
         "ur": ("اردو Urdu", "ur-IN", "ur", "Urdu"), "es": ("Español", "es-ES", "es", "Spanish"),
         "fr": ("Français", "fr-FR", "fr", "French"), "de": ("Deutsch", "de-DE", "de", "German"),
         "pt": ("Português", "pt-BR", "pt", "Portuguese"), "ru": ("Русский", "ru-RU", "ru", "Russian"),
         "ar": ("العربية", "ar-SA", "ar", "Arabic"), "zh": ("中文", "zh-CN", "cmn", "Chinese"),
         "ja": ("日本語", "ja-JP", "ja", "Japanese")}
def _l(code): return LANGS.get(code.split("-")[0], LANGS["en"])
def lang_name(code): return _l(code)[3]
def speak(text, lang="en"):  # offline fallback; needs: sudo apt install espeak-ng
    if shutil.which("espeak-ng"): subprocess.Popen(["espeak-ng", "-v", _l(lang)[2], text[:600]])

FEMALE = {"en": ["en-US-AvaNeural", "en-US-EmmaNeural", "en-US-AriaNeural", "en-US-JennyNeural", "en-US-MichelleNeural", "en-US-AnaNeural", "en-US-AvaMultilingualNeural", "en-US-EmmaMultilingualNeural", "en-GB-SoniaNeural", "en-GB-LibbyNeural", "en-GB-MaisieNeural", "en-GB-HollieNeural", "en-GB-AbbiNeural", "en-IN-NeerjaNeural", "en-IN-NeerjaExpressiveNeural", "en-AU-NatashaNeural", "en-CA-ClaraNeural", "en-IE-EmilyNeural", "en-ZA-LeahNeural", "en-NZ-MollyNeural"],
 "hi": ["hi-IN-SwaraNeural"], "mr": ["mr-IN-AarohiNeural"], "bn": ["bn-IN-TanishaaNeural", "bn-BD-NabanitaNeural"], "ta": ["ta-IN-PallaviNeural"],
 "te": ["te-IN-ShrutiNeural"], "gu": ["gu-IN-DhwaniNeural"], "kn": ["kn-IN-SapnaNeural"], "ml": ["ml-IN-SobhanaNeural"], "pa": [],
 "ur": ["ur-IN-GulNeural", "ur-PK-UzmaNeural"], "es": ["es-ES-ElviraNeural", "es-MX-DaliaNeural"], "fr": ["fr-FR-DeniseNeural", "fr-FR-EloiseNeural"],
 "de": ["de-DE-KatjaNeural", "de-DE-AmalaNeural"], "pt": ["pt-BR-FranciscaNeural", "pt-PT-RaquelNeural"], "ru": ["ru-RU-SvetlanaNeural"],
 "ar": ["ar-SA-ZariyahNeural"], "zh": ["zh-CN-XiaoxiaoNeural", "zh-CN-XiaoyiNeural"], "ja": ["ja-JP-NanamiNeural"]}
_cache = None
async def voices(lang):
    """Female-only Microsoft Edge neural voices for a language (live list if online, curated list otherwise)."""
    global _cache
    code = lang.split("-")[0]
    try:
        import edge_tts
        _cache = _cache or await edge_tts.list_voices()
        v = [x["ShortName"] for x in _cache if x["Gender"] == "Female" and x["Locale"].split("-")[0] == code]
        if v: return sorted(v, key=lambda n: (n not in FEMALE.get(code, []), n))
    except Exception: pass
    return FEMALE.get(code, [])
async def synth(text, voice, rate=0, style=""):
    import edge_tts
    if voice not in await voices(voice.split("-")[0]): raise ValueError("Only female voices are allowed")
    if style == "friend": return await synth_friend(text, voice, rate)
    buf = b""
    async for ch in edge_tts.Communicate(text, voice, rate=f"{int(rate):+d}%").stream():
        if ch["type"] == "audio": buf += ch["data"]
    return buf

FILL = r"^(?:hm+|mm+h?m*|mhm|uh-huh|ah+|aw+|oh+|ooh+|ha(?:ha)+|hehe|eh+)\b[\s,.!…-]*"
def segments(text):
    """Split a reply into (text, rate%, pitch Hz, volume%) pieces so fillers sound soft and slow, questions lift, excitement brightens."""
    out = []
    for s in re.split(r"(?<=[.!?…])\s+", text.strip()):
        s = s.strip()
        if not s: continue
        m = re.match(FILL, s, re.I)
        if m:
            out.append((m.group(0).strip(" ,.!-…") + "…", -22, -3, -12)); s = s[m.end():].strip()
        if s: out.append((s, 6 if s.endswith("!") else 0, 6 if s.endswith("?") else 5 if s.endswith("!") else 2, 0))
    return out[:12]
async def synth_friend(text, voice, rate=0):
    import edge_tts
    async def one(t, r, p, v):
        buf = b""
        async for ch in edge_tts.Communicate(t, voice, rate=f"{int(rate) + r:+d}%", pitch=f"{p:+d}Hz", volume=f"{v:+d}%").stream():
            if ch["type"] == "audio": buf += ch["data"]
        return buf
    return b"".join(await asyncio.gather(*[one(*x) for x in segments(text)]))
