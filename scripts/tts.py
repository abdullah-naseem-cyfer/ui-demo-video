"""Narration: one audio clip per scene, with per-character timings used for cues and captions.

A scene is a list of lines; each line can use a different named voice (provider, accent, gender, language).
Providers (voice key "provider"):
  openrouter (default, OPENROUTER_API_KEY)  elevenlabs (ELEVENLABS_API_KEY)
  deepgram   (DEEPGRAM_API_KEY, Aura-2)     openai     (OPENAI_API_KEY)
Providers that return audio without character timings are aligned afterwards (top-level "align":
auto | deepgram | whisper | estimate). Top-level "pronounce" rewrites words for the voice only, and
"[pause 0.5]" in a line inserts silence; timings always map back onto the written text.
Keys are read from the environment (and the Windows user environment as a fallback). They are never printed.
"""
import base64, difflib, hashlib, json, os, re, subprocess, sys, time, urllib.error, urllib.request

import spend

UA = "ui-demo-video/1.0"
PAUSE = re.compile(r"\s*\[pause(?:\s+(\d+(?:\.\d+)?))?\]\s*", re.I)
TAG = re.compile(r"\s*\[(?!pause\b)[^\[\]\n]{1,80}\]", re.I)  # v3/v4 audio tags: "[warm]", "[laughs]"; never shown or captioned
WORD = re.compile(r"\w+(?:['’]\w+)*")
KEY_HELP = {"OPENROUTER_API_KEY": "https://openrouter.ai/keys", "ELEVENLABS_API_KEY": "https://elevenlabs.io/app/settings/api-keys",
            "DEEPGRAM_API_KEY": "https://console.deepgram.com", "OPENAI_API_KEY": "https://platform.openai.com/api-keys"}


# ---------- keys and HTTP ----------
def find_key(name):
    k = os.environ.get(name)
    if not k and sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as h:
                k = winreg.QueryValueEx(h, name)[0]
        except OSError:
            k = None
    return k or None


def api_key(name):
    k = find_key(name)
    if not k:
        raise SystemExit(f"{name} is not set. Create one at {KEY_HELP.get(name, 'the provider console')} and add it to your environment "
                         f"(Windows: setx {name} <key>, then restart the terminal; macOS/Linux: export {name}=<key>).")
    return k


def _http(url, headers, data=None, ctype="application/json", timeout=180, what="TTS", bill=None):
    """POST (or GET when data is None) with up to 3 retries on 429/5xx. Returns (body, content_type).

    bill=(provider, model, characters[, kind]) logs a paid request for the cost report."""
    if isinstance(data, (dict, list)):
        data = json.dumps(data).encode()
    hdrs = {**headers, "User-Agent": UA}
    if data is not None:
        hdrs["Content-Type"] = ctype
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=hdrs), timeout=timeout) as r:
                if bill:
                    spend.charge(*bill[:3], r.headers, *bill[3:])
                return r.read(), r.headers.get("Content-Type", "")
        except urllib.error.HTTPError as e:
            body = e.read()[:400].decode("utf-8", "replace")
            if (e.code == 429 or e.code >= 500) and attempt < 3:
                time.sleep(2 ** (attempt + 1)); continue
            hint = {401: "the API key is wrong or revoked", 402: "the account is out of credits or needs billing set up",
                    403: "the key lacks permission for this model or voice", 429: "rate limited; wait a minute and retry",
                    404: "unknown model or voice ID"}.get(e.code, "")
            raise SystemExit(f"{what} HTTP {e.code}{' (' + hint + ')' if hint else ''}: {body}")
        except urllib.error.URLError as e:
            if attempt < 3:
                time.sleep(2 ** (attempt + 1)); continue
            raise SystemExit(f"{what} network error: {e.reason}")


# ---------- provider adapters: each returns (audio_bytes, media_type, chars|None, words|None) ----------
# chars / words are lists of (text, start, end) in seconds, relative to the spoken text.
def expressive(v):
    """eleven_v3 / eleven_v4 (and turbo): audio tags, no <break> tags, stability only 0 / 0.5 / 1."""
    return bool(re.search(r"v[34]", str(v.get("model", ""))))


def _voice_settings(v):
    # Narration defaults (R3, measured 2026-12): stability 0.5 keeps sentence pauses short (0.4 drifted to 0.6-0.85 s),
    # a little style adds warmth. eleven_v3 only accepts 0.0 / 0.5 / 1.0 ("creative" / "natural" / "robust"); v4 gets
    # the same, since its own accepted values are unverified.
    vs = {"stability": v.get("stability", 0.5), "similarity_boost": v.get("similarity", 0.75),
          "style": v.get("style", 0.1), "use_speaker_boost": v.get("speaker_boost", True)}
    if v.get("speed") is not None:
        vs["speed"] = v["speed"]
    return vs


def _spoken_chars(text):
    """Characters for the cost log, without <break> tags. ElevenLabs charges part of a tag (one scene, 2027-01: 2 tags cost
    as much as 22 characters), so its own credit count is the exact figure and this one a little low."""
    return len(re.sub(r"\s*<break[^>]*>\s*", " ", text))


def _eleven_opts(v, prev_text, next_text):
    o = {"voice_settings": _voice_settings(v), "seed": v.get("seed", 4242)}
    if v.get("language"):
        o["language_code"] = v["language"]
    if not re.search(r"v3", str(v.get("model", ""))):  # v3 rejects previous/next_text (HTTP 400); v4 accepts them (2026-12)
        if prev_text:
            o["previous_text"] = prev_text
        if next_text:
            o["next_text"] = next_text
    return o


def _openrouter(text, v, prev_text, next_text):
    # Verified against openrouter.ai/docs/guides/overview/multimodal/tts (2026-12): timed requests return buffered
    # JSON {audio (base64), media_type, characters?/words? [{text,start,end}]}; without timestamps the body is raw audio.
    model = v.get("model", "elevenlabs/eleven-multilingual-v2")
    body = {"model": model, "input": text, "voice": v["voice"], "response_format": "mp3"}
    if model.startswith("elevenlabs/"):
        body["provider"] = {"options": {"elevenlabs": _eleven_opts(v, prev_text, next_text)}}
        body["timestamp_granularities"] = ["character"]
    else:
        if v.get("timestamps", True):  # set "timestamps": false if a model rejects timestamp requests
            body["timestamp_granularities"] = ["word"]
        if v.get("speed") is not None:
            body["speed"] = v["speed"]  # unverified: assumed passed through to OpenAI-style models
        if v.get("instructions"):
            body["instructions"] = v["instructions"]  # unverified: assumed OpenRouter field for gpt-4o-mini-tts tone
    hdr = {"Authorization": "Bearer " + api_key("OPENROUTER_API_KEY"), "X-Title": UA}
    raw, ct = _http("https://openrouter.ai/api/v1/audio/speech", hdr, body, what="OpenRouter TTS", bill=("openrouter", model, _spoken_chars(text)))
    if "json" not in ct:
        return raw, ct or "audio/mpeg", None, None
    r = json.loads(raw)
    audio = r.get("audio") or r.get("audio_base64")
    if not audio:
        raise SystemExit(f"OpenRouter returned no audio (keys: {sorted(r)}).")
    tri = lambda xs: [(x["text"], x["start"], x["end"]) for x in xs] if xs else None
    return base64.b64decode(audio), r.get("media_type", "audio/mpeg"), tri(r.get("characters")), tri(r.get("words"))


def _elevenlabs(text, v, prev_text, next_text):
    model = v.get("model", "eleven_multilingual_v2").replace("elevenlabs/", "").replace("-", "_").replace("v2.5", "v2_5")
    body = {"text": text, "model_id": model, **_eleven_opts(v, prev_text, next_text)}
    raw, _ = _http(f"https://api.elevenlabs.io/v1/text-to-speech/{v['voice']}/with-timestamps?output_format=mp3_44100_128",
                   {"xi-api-key": api_key("ELEVENLABS_API_KEY")}, body, what="ElevenLabs TTS", bill=("elevenlabs", model, _spoken_chars(text)))
    r = json.loads(raw); a = r.get("alignment") or {}
    chars = list(zip(a.get("characters", []), a.get("character_start_times_seconds", []), a.get("character_end_times_seconds", [])))
    return base64.b64decode(r["audio_base64"]), "audio/mpeg", chars or None, None


def _deepgram(text, v, prev_text, next_text):
    # Verified: developers.deepgram.com/docs/tts-models and tts-media-output-settings. Audio only (no timings).
    q = f"model={v.get('voice') or v.get('model', 'aura-2-thalia-en')}&encoding=mp3&bit_rate=48000"
    raw, _ = _http("https://api.deepgram.com/v1/speak?" + q, {"Authorization": "Token " + api_key("DEEPGRAM_API_KEY")},
                   {"text": text}, what="Deepgram TTS", bill=("deepgram", v.get("voice") or v.get("model", "aura-2-thalia-en"), len(text)))
    return raw, "audio/mpeg", None, None


def _openai(text, v, prev_text, next_text):
    # Verified: developers.openai.com audio/speech reference. Audio only. Plain gpt-4o-mini-tts, tts-1 and tts-1-hd
    # are scheduled to shut down 2027-01-06, so the dated snapshot is the default.
    body = {"model": v.get("model", "gpt-4o-mini-tts-2025-12-15"), "input": text, "voice": v.get("voice", "marin"), "response_format": "mp3"}
    if v.get("instructions"):
        body["instructions"] = v["instructions"]
    if v.get("speed") is not None:
        body["speed"] = v["speed"]
    raw, _ = _http("https://api.openai.com/v1/audio/speech", {"Authorization": "Bearer " + api_key("OPENAI_API_KEY")}, body, what="OpenAI TTS", bill=("openai", body["model"], len(text)))
    return raw, "audio/mpeg", None, None


PROVIDERS = {"openrouter": _openrouter, "elevenlabs": _elevenlabs, "deepgram": _deepgram, "openai": _openai}


# ---------- timings ----------
def _map_chars(text, chars):
    """Map provider character timings [(ch, start, end)] onto every index of `text`."""
    st, en, j, last = [], [], 0, (0.0, 0.0)
    for ch in text:
        if j < len(chars) and chars[j][0] == ch:
            last = (chars[j][1], chars[j][2]); j += 1
        elif j + 1 < len(chars) and chars[j + 1][0] == ch:  # provider dropped or merged one character
            j += 1; last = (chars[j][1], chars[j][2]); j += 1
        st.append(last[0]); en.append(last[1])
    return st, en


def _norm(w):
    return re.sub(r"[^\w]", "", w.lower())


def _words_to_chars(text, words, total):
    """Spread word timings [(word, start, end)] onto characters of `text`, fuzzy-matching tokens.

    Words the recogniser heard differently ("20" vs "twenty") are interpolated between their matched neighbours."""
    toks = [(m.start(), m.end(), _norm(m.group())) for m in WORD.finditer(text)]
    heard = []
    for w, s, e in words:  # split multi-token words evenly
        parts = [_norm(p) for p in WORD.findall(w)] or [_norm(w)]
        step = (e - s) / len(parts)
        heard += [(p, s + k * step, s + (k + 1) * step) for k, p in enumerate(parts)]
    times = [None] * len(toks)
    sm = difflib.SequenceMatcher(None, [t[2] for t in toks], [h[0] for h in heard], autojunk=False)
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            times[a + k] = heard[b + k][1:]
    i = 0
    while i < len(toks):  # interpolate runs of unmatched tokens by character length
        if times[i] is not None:
            i += 1; continue
        j = i
        while j < len(toks) and times[j] is None:
            j += 1
        lo = times[i - 1][1] if i else (heard[0][1] if heard else 0.0)
        hi = times[j][0] if j < len(toks) else (heard[-1][2] if heard else total)
        hi = max(hi, lo)
        span = sum(toks[k][1] - toks[k][0] for k in range(i, j)) or 1
        t = lo
        for k in range(i, j):
            d = (hi - lo) * (toks[k][1] - toks[k][0]) / span
            times[k] = (t, t + d); t += d
        i = j
    st, en = [0.0] * len(text), [0.0] * len(text)
    prev_end, ti = (times[0][0] if times else 0.0), 0
    for c in range(len(text)):
        while ti < len(toks) and toks[ti][1] <= c:
            prev_end = times[ti][1]; ti += 1
        if ti < len(toks) and toks[ti][0] <= c:
            (a, b), (s, e) = toks[ti][:2], times[ti]
            st[c] = s + (e - s) * (c - a) / (b - a); en[c] = s + (e - s) * (c - a + 1) / (b - a)
        else:
            st[c] = en[c] = prev_end
    return st, en


def _syllables(w):
    return max(1, len(re.findall(r"[aeiouy]+", w.lower()))) if w.isalpha() else max(1, len(w) // 2)


def _estimate(text, total):
    """Proportional guess: syllables per word, extra weight after punctuation."""
    toks = [(m.group(), m.end()) for m in WORD.finditer(text)]
    weights = []
    for w, end in toks:
        nxt = text[end:end + 1]
        weights.append((_syllables(w), 1.5 if nxt in ".!?:" and nxt else 0.7 if nxt in ",;" and nxt else 0.0))
    unit = max(total - 0.1, 0.1) / (sum(a + b for a, b in weights) or 1)
    t, words = 0.05, []
    for (w, _), (syl, pause) in zip(toks, weights):
        words.append((w, t, t + syl * unit)); t += (syl + pause) * unit
    return _words_to_chars(text, words, total)


def _deepgram_stt(path, v):
    # Deepgram pre-recorded STT: POST /v1/listen with raw audio; words at results.channels[0].alternatives[0].words
    # [{word,start,end,...}]. Shape from Deepgram's long-stable docs, not re-fetched this session.
    q = "model=nova-3&language=" + (v.get("language") or "en")
    raw, _ = _http("https://api.deepgram.com/v1/listen?" + q, {"Authorization": "Token " + api_key("DEEPGRAM_API_KEY")},
                   open(path, "rb").read(), ctype="audio/mpeg", what="Deepgram STT", bill=("deepgram", "nova-3", 0, "word timing"))
    alt = json.loads(raw)["results"]["channels"][0]["alternatives"][0]
    return [(w["word"], w["start"], w["end"]) for w in alt.get("words", [])]


_WHISPER = []


def _whisper(path, v):
    from faster_whisper import WhisperModel  # optional: pip install faster-whisper
    if not _WHISPER:
        _WHISPER.append(WhisperModel(os.environ.get("WHISPER_MODEL", "base"), compute_type="int8"))
    segs, _ = _WHISPER[0].transcribe(path, word_timestamps=True, language=v.get("language"))
    return [(w.word, w.start, w.end) for s in segs for w in (s.words or [])]


def _has_whisper():
    import importlib.util
    return importlib.util.find_spec("faster_whisper") is not None


def _align(text, path, total, v, mode):
    if mode == "auto":
        mode = "deepgram" if find_key("DEEPGRAM_API_KEY") else "whisper" if _has_whisper() else "estimate"
    if mode == "deepgram":
        return _words_to_chars(text, _deepgram_stt(path, v), total)
    if mode == "whisper":
        return _words_to_chars(text, _whisper(path, v), total)
    print(f"  warning: no word timings for {os.path.basename(path)}; estimating (cues may drift). "
          "Set DEEPGRAM_API_KEY or pip install faster-whisper for exact timings.", flush=True)
    return _estimate(text, total)


# ---------- text: pauses and pronunciation ----------
PARA = re.compile(r"\s*\n\s*\n\s*")


def _chunks(raw):
    """Split a written line on [pause] markers (and blank lines = 0.5 s) -> [(clean_text, pause_after_seconds)]."""
    raw = PARA.sub(" [pause 0.5] ", raw.strip())
    out, pos = [], 0
    for m in PAUSE.finditer(raw):
        seg = raw[pos:m.start()].strip(); pos = m.end()
        secs = float(m.group(1)) if m.group(1) else 0.6
        if seg:
            out.append([seg, secs])
        elif out:
            out[-1][1] += secs
        # ponytail: a pause before the very first words of a line is dropped; add lead-in silence if ever needed
    tail = raw[pos:].strip()
    if tail:
        out.append([tail, 0.0])
    return [tuple(c) for c in out]


def _pronounce(text, table):
    """Apply the pronunciation table. Returns (spoken_text, spans) where spans = [(orig_a, orig_b, spoken_a, spoken_b)]."""
    if not table:
        return text, []
    pat = re.compile(r"(?<!\w)(" + "|".join(re.escape(k) for k in sorted(table, key=len, reverse=True)) + r")(?!\w)")
    out, spans, pos, shift = [], [], 0, 0
    for m in pat.finditer(text):
        rep = table[m.group(1)]
        out += [text[pos:m.start()], rep]
        a = m.start() + shift
        spans.append((m.start(), m.end(), a, a + len(rep)))
        shift += len(rep) - (m.end() - m.start()); pos = m.end()
    out.append(text[pos:])
    return "".join(out), spans


def _spoken(text, pronounce, keep_tags, direction=None):
    """Written text with [tags] -> (written, spoken, spans). Tags are dropped from the written text (captions, cues)
    and kept in the spoken text only for v3/v4; `direction` ("[Warm, unhurried]") is prepended for v3/v4 too.
    Spans map spoken ranges back onto written ones (a tag maps onto nothing), as _pronounce's do."""
    written, spoken, spans, pos = "", "", [], 0
    if keep_tags and direction:
        d = (direction if direction.startswith("[") else f"[{direction}]") + " "
        spans.append((0, 0, 0, len(d))); spoken = d

    def plain(t):
        nonlocal written, spoken
        sp, sps = _pronounce(t, pronounce)
        spans.extend((a + len(written), b + len(written), c + len(spoken), d + len(spoken)) for a, b, c, d in sps)
        written += t; spoken += sp
    for m in TAG.finditer(text):
        plain(text[pos:m.start()]); pos = m.end()
        tag = m.group()
        if not written:  # a leading tag also swallows the space after it
            nxt = re.match(r"\s*", text[pos:]).group(); tag += nxt; pos += len(nxt)
        if keep_tags:
            spans.append((len(written), len(written), len(spoken), len(spoken) + len(tag))); spoken += tag
    plain(text[pos:])
    return written, spoken, sorted(spans)


def untag(text):
    return _spoken(text, None, False)[0]


def _unmap(orig, spans, st, en):
    """Map timings of the spoken text back onto the original text."""
    if not spans:
        return st, en
    o_st, o_en, oi, si = [], [], 0, 0
    for a, b, sa, sb in spans + [(len(orig), len(orig), None, None)]:
        while oi < a:  # unchanged characters map one to one
            o_st.append(st[si]); o_en.append(en[si]); oi += 1; si += 1
        if sa is None:
            break
        if sb > sa:
            s, e = st[sa], en[sb - 1]
        else:  # replaced by nothing
            s = e = st[sa] if sa < len(st) else (en[-1] if en else 0.0)
        for k in range(b - a):
            o_st.append(s + (e - s) * k / (b - a)); o_en.append(s + (e - s) * (k + 1) / (b - a))
        oi, si = b, sb
    return o_st, o_en


# ---------- scenes ----------
def _raw_lines(scene, cfg):
    default = scene.get("voice") or cfg.get("default_voice") or next(iter(cfg["voices"]))
    if "lines" in scene:
        return [(l.get("voice", default), l["say"]) for l in scene["lines"]]
    return [(default, scene["say"])]


def scene_lines(scene, cfg):
    """Normalise a scene to [(voice_name, text)] with [pause] markers removed. A scene has "say" (+ "voice") or "lines"."""
    return [(v, untag(" ".join(c for c, _ in _chunks(t)))) for v, t in _raw_lines(scene, cfg)]


def scene_text(scene, cfg):
    """The full written text of a scene; cues and captions are matched against this."""
    return " ".join(t for _, t in scene_lines(scene, cfg))


def _hash(lines, cfg, scene_direction=None):
    key = [[cfg["voices"][v], t] for v, t in lines]
    if cfg.get("pronounce"):  # only when used, so existing caches stay valid
        key.append(cfg["pronounce"])
    if cfg.get("align", "auto") != "auto":
        key.append(cfg["align"])
    if scene_direction:
        key.append(scene_direction)
    key.append(cfg.get("pace", "calm"))  # pause targets differ per pace
    return hashlib.sha1(json.dumps(key, sort_keys=True).encode()).hexdigest()[:12]


def _to_mp3(ff, audio, media_type, path):
    if "mpeg" in media_type or "mp3" in media_type:
        open(path, "wb").write(audio); return
    if "pcm" in media_type or "L16" in media_type:
        raise SystemExit(f"Provider returned raw PCM ({media_type}); pick a model that supports mp3 output.")
    tmp = path + ".src"
    open(tmp, "wb").write(audio)
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", tmp, "-b:a", "192k", path], check=True); os.remove(tmp)


def _breaks(v):
    """ElevenLabs v2/turbo/flash take <break time="x.xs"/> inside one request, so a pause need not split the sentence."""
    model = str(v.get("model", ""))
    prov = v.get("provider", "openrouter")
    eleven = prov == "elevenlabs" or (prov == "openrouter" and (not model or model.startswith("elevenlabs/")))
    return eleven and not expressive(v)


def _join_parts(parts, pronounce):
    """[(text, pause)] -> (written text, spoken text with break tags, spans) so timings map back onto the written text.
    Only v2-family voices get here (_breaks), so [tags] are dropped from the spoken text."""
    written, spoken, spans = "", "", []
    for n, (t, pause) in enumerate(parts):
        t, sp, sps = _spoken(t, pronounce, False)
        spans += [(a + len(written), b + len(written), c + len(spoken), d + len(spoken)) for a, b, c, d in sps]
        written += t; spoken += sp
        if n + 1 < len(parts):  # the joining space carries the pause
            tag = f' <break time="{pause:.1f}s" /> '
            spans.append((len(written), len(written) + 1, len(spoken), len(spoken) + len(tag)))
            written += " "; spoken += tag
    return written, spoken, spans


def speak(text, v, path, ff, prev_text=None, next_text=None, pronounce=None, align="auto", parts=None):
    """Voice one chunk of written text into `path` (mp3). Returns (starts, ends) per character of `text`.

    parts=[(text, pause)] voices several pause-separated pieces in one request with break tags (see _breaks)."""
    provider = v.get("provider", "openrouter")
    if provider not in PROVIDERS:
        raise SystemExit(f"Unknown TTS provider {provider!r} (use one of: {', '.join(PROVIDERS)})")
    if parts:
        text, spoken, spans = _join_parts(parts, pronounce)
    else:
        text, spoken, spans = _spoken(text, pronounce, expressive(v) and provider in ("elevenlabs", "openrouter"), v.get("direction"))
    audio, media, chars, words = PROVIDERS[provider](spoken, v, prev_text, next_text)
    _to_mp3(ff, audio, media, path)
    if chars:
        st, en = _map_chars(spoken, chars)
    elif words:
        st, en = _words_to_chars(spoken, words, duration(ff, path))
    else:
        st, en = _align(spoken, path, duration(ff, path), v, align)
    return _unmap(text, spans, st, en)


def _flatten(raw, gap, voices=None):
    """Lines -> chunks [(voice, text, silence_after, parts|None)]: pauses inside a line, line_gap between lines, nothing
    at the end. A line whose voice takes break tags stays one request (parts), so pauses don't break its intonation."""
    chunks = []
    for n, (v, t) in enumerate(raw):
        cs = _chunks(t)
        after_line = gap if n + 1 < len(raw) else 0.0
        if len(cs) > 1 and voices and _breaks(voices[v]) and all(p <= 3 for _, p in cs[:-1]):
            chunks.append((v, " ".join(c for c, _ in cs), cs[-1][1] + after_line, cs))
            continue
        for k, (c, p) in enumerate(cs):
            chunks.append((v, c, p + (after_line if k + 1 == len(cs) else 0.0), None))
    if chunks:
        chunks[-1] = chunks[-1][:2] + (0.0, chunks[-1][3])
    return chunks


def generate(cfg, work, ff, only=(), force=False):
    os.makedirs(os.path.join(work, "audio"), exist_ok=True)
    scenes = cfg["scenes"]; gap = cfg.get("line_gap", 0.35)
    pron, align = cfg.get("pronounce") or {}, cfg.get("align", "auto")
    for i, sc in enumerate(scenes):
        if only and sc["id"] not in only:
            continue
        raw = _raw_lines(sc, cfg)
        for v, _ in raw:
            if v not in cfg["voices"]:
                raise SystemExit(f"Scene {sc['id']}: voice {v!r} is not defined under \"voices\"")
        h = _hash(raw, cfg, sc.get("direction")); meta = os.path.join(work, "audio", sc["id"] + ".json")
        if not force and os.path.exists(meta) and json.load(open(meta, encoding="utf-8")).get("hash") == h:
            print(sc["id"], "unchanged, skipped"); continue
        spend.RUN["scene"] = sc["id"]
        chunks = _flatten(raw, gap, cfg["voices"])
        parts, starts, ends, offset, keep = [], [], [], 0.0, set()
        for n, (v, text, after, sub) in enumerate(chunks):
            prev_t = untag(chunks[n - 1][1]) if n else (scene_text(scenes[i - 1], cfg) if i else None)
            next_t = untag(chunks[n + 1][1]) if n + 1 < len(chunks) else (scene_text(scenes[i + 1], cfg) if i + 1 < len(scenes) else None)
            p = os.path.join(work, "audio", f"{sc['id']}_{n}.mp3")
            vo = dict(cfg["voices"][v])
            if n == 0 and sc.get("direction"):  # one v3/v4 direction tag per scene, on its first request
                vo["direction"] = sc["direction"]
            st, en = speak(text, vo, p, ff, prev_t, next_t, pron, align, sub); parts.append(p)
            if n:  # the joining space sits in the silence before this chunk; it is a scripted pause
                keep.add(len(starts)); starts.append(offset - chunks[n - 1][2]); ends.append(offset)
            if sub:  # the joining spaces of a break-tag request carry scripted pauses too
                k = len(starts)
                for t_, _ in sub[:-1]:
                    k += len(untag(t_)); keep.add(k); k += 1
            starts += [offset + s for s in st]; ends += [offset + e for e in en]
            offset += duration(ff, p) + after
        out = os.path.join(work, "audio", sc["id"] + ".mp3")
        if len(parts) == 1:
            os.replace(parts[0], out)
        else:  # mono + one sample rate so clips from different providers concatenate cleanly
            inputs, flt = [], ""
            for n, p in enumerate(parts):
                inputs += ["-i", p]
                flt += f"[{n}:a]aresample=44100,aformat=channel_layouts=mono,apad=pad_dur={chunks[n][2]}[a{n}];"
            flt += "".join(f"[a{n}]" for n in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1[out]"
            subprocess.run([ff, "-y", "-loglevel", "error", *inputs, "-filter_complex", flt, "-map", "[out]", "-b:a", "192k", out], check=True)
            for p in parts:
                os.remove(p)
        text = scene_text(sc, cfg)
        if len(starts) != len(text):
            raise SystemExit(f"Scene {sc['id']}: timing length {len(starts)} != text length {len(text)} (bug in tts.py)")
        if cfg.get("tighten", True):
            sp, cp = (0.3, 0.22) if cfg.get("pace") == "brisk" else (0.55, 0.32)
            starts, ends = tighten(ff, out, text, starts, ends, keep, sentence=sp, clause=cp)
        starts, ends = trim_silence(ff, out, starts, ends)
        json.dump({"hash": h, "text": text, "start": starts, "end": ends}, open(meta, "w", encoding="utf-8"))
        print(sc["id"], f"{duration(ff, out):.1f}s", f"({len(chunks)} part{'s' if len(chunks) > 1 else ''})", flush=True)


SENT, CLAUSE = ".!?…:", ",;—–"


def tighten(ff, path, text, st, en, keep=(), sentence=0.3, clause=0.22, slack=0.08):
    """Shorten the model's own pauses in place: a sentence pause longer than sentence+slack becomes `sentence` s, a
    clause pause longer than clause+slack becomes `clause` s (R1: 250-350 ms between sentences). Scripted pauses
    (character indices in `keep`) are left alone. The cut is taken from the middle of the silence with 10 ms fades,
    and the timings are shifted to match. Returns (starts, ends)."""
    idx = [k for k, ch in enumerate(text) if ch.isalnum()]
    cuts = []  # (time to cut at, seconds removed)
    for a, b in zip(idx, idx[1:]):
        between = text[a + 1:b]
        want = sentence if any(c in SENT for c in between) else clause if any(c in CLAUSE for c in between) else None
        if want is None or any(k in keep for k in range(a + 1, b)):
            continue
        g = st[b] - en[a]
        if g > want + slack:
            cuts.append(((en[a] + st[b]) / 2, g - want))
    if not cuts:
        return st, en
    total, keepseg, t = duration(ff, path), [], 0.0
    for mid, rm in cuts:
        keepseg.append((t, mid - rm / 2)); t = mid + rm / 2
    keepseg.append((t, total))
    flt = "".join(f"[0:a]atrim={a:.4f}:{b:.4f},asetpts=PTS-STARTPTS,afade=in:d=0.01,afade=out:st={max(0, b - a - 0.01):.4f}:d=0.01[p{n}];"
                  for n, (a, b) in enumerate(keepseg)) + "".join(f"[p{n}]" for n in range(len(keepseg))) + f"concat=n={len(keepseg)}:v=0:a=1[o]"
    tmp = path + ".t.mp3"
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", path, "-filter_complex", flt, "-map", "[o]", "-b:a", "192k", tmp], check=True)
    os.replace(tmp, path)
    shift = lambda x: x - sum(rm if x >= mid + rm / 2 else max(0.0, x - (mid - rm / 2)) if x > mid - rm / 2 else 0.0 for mid, rm in cuts)
    return [shift(x) for x in st], [shift(x) for x in en]


def trim_silence(ff, path, st, en, keep_head=0.05, keep_tail=0.08):
    """Cut leading and trailing silence (ElevenLabs leaves ~0.6 s on the final full stop) and clamp the timings, so
    the last character ends where the voice does. Returns (starts, ends)."""
    d0 = duration(ff, path)
    tmp, rm = path + ".s.mp3", "silenceremove=start_periods=1:start_threshold=-50dB:start_silence={:.2f}"
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", path, "-af", rm.format(keep_head), "-b:a", "192k", tmp], check=True)
    head = max(0.0, d0 - duration(ff, tmp))
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", path, "-af",
                    f"{rm.format(keep_head)},areverse,{rm.format(keep_tail)},areverse", "-b:a", "192k", tmp], check=True)
    d1 = duration(ff, tmp)
    if d1 < 0.2:  # silence detector misfired on a very quiet take: keep the original
        os.remove(tmp); return st, en
    os.replace(tmp, path)
    c = lambda x: min(max(0.0, x - head), d1)
    return [c(x) for x in st], [c(x) for x in en]


def lufs(ff, path):
    """Integrated loudness of a file (EBU R128), for linear gain staging. Silence reads as -70."""
    err = subprocess.run([ff, "-hide_banner", "-i", path, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", err)
    return max(float(m[-1]), -70.0) if m else -70.0


def stream_duration(ff, path, kind):
    """Length of the first video ("v") or audio ("a") stream, read by remuxing it to null (fast, no decode)."""
    err = subprocess.run([ff, "-hide_banner", "-i", path, "-map", f"0:{kind}:0", "-c", "copy", "-f", "null", "-"],
                         capture_output=True, text=True, errors="replace").stderr
    h, m, sec = re.findall(r"time=(\d+):(\d+):([\d.]+)", err)[-1]
    return int(h) * 3600 + int(m) * 60 + float(sec)


def duration(ff, path):
    err = subprocess.run([ff, "-i", path], capture_output=True, text=True).stderr
    h, m, s = err.split("Duration: ")[1].split(",")[0].split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


# ---------- voice catalogue ----------
# Static lists: Deepgram from developers.deepgram.com/docs/tts-models, OpenAI from its audio/speech reference (2026-12).
DEEPGRAM_VOICES = [
    ("aura-2-thalia-en", "female", "American"), ("aura-2-andromeda-en", "female", "American"), ("aura-2-helena-en", "female", "American"),
    ("aura-2-luna-en", "female", "American"), ("aura-2-asteria-en", "female", "American"), ("aura-2-apollo-en", "male", "American"),
    ("aura-2-arcas-en", "male", "American"), ("aura-2-aries-en", "male", "American"), ("aura-2-orpheus-en", "male", "American"),
    ("aura-2-zeus-en", "male", "American"), ("aura-2-pandora-en", "female", "British"), ("aura-2-draco-en", "male", "British"),
    ("aura-2-theia-en", "female", "Australian"), ("aura-2-hyperion-en", "male", "Australian"), ("aura-2-amalthea-en", "female", "Filipino"),
    ("aura-2-celeste-es", "female", "Spanish (Colombian)"), ("aura-2-nestor-es", "male", "Spanish (Peninsular)"),
    ("aura-2-agathe-fr", "female", "French"), ("aura-2-hector-fr", "male", "French"),
    ("aura-2-viktoria-de", "female", "German"), ("aura-2-julius-de", "male", "German"),
]
OPENAI_VOICES = ["marin", "cedar", "alloy", "ash", "ballad", "coral", "echo", "fable", "onyx", "nova", "sage", "shimmer", "verse"]


def list_voices(provider=None):
    """Print voices per provider. ElevenLabs is listed live (needs its key); Deepgram and OpenAI lists are static."""
    want = lambda p: provider in (None, p)
    if want("elevenlabs") or want("openrouter"):
        if find_key("ELEVENLABS_API_KEY"):
            raw, _ = _http("https://api.elevenlabs.io/v2/voices?page_size=100", {"xi-api-key": api_key("ELEVENLABS_API_KEY")}, what="ElevenLabs")
            print("ElevenLabs (provider elevenlabs, or openrouter with an elevenlabs/ model)")
            print(f"  {'voice_id':24} {'name':28} {'gender':7} {'accent':14} {'age':12} use")
            for x in json.loads(raw).get("voices", []):
                l = x.get("labels") or {}
                print(f"  {x['voice_id']:24} {x['name'][:28]:28} {l.get('gender', ''):7} {l.get('accent', ''):14} {l.get('age', ''):12} {l.get('use_case') or l.get('descriptive') or ''}")
        else:
            print("ElevenLabs: set ELEVENLABS_API_KEY to list live voices with accents (references/voices.md has the premade list).")
    if want("deepgram"):
        print("\nDeepgram Aura-2 (provider deepgram, voice = model name)")
        for name, g, acc in DEEPGRAM_VOICES:
            print(f"  {name:24} {g:7} {acc}")
    if want("openai") or want("openrouter"):
        print("\nOpenAI (provider openai, or openrouter with openai/gpt-4o-mini-tts); steer tone with \"instructions\"")
        print("  " + ", ".join(OPENAI_VOICES))


if __name__ == "__main__":
    list_voices(sys.argv[1] if len(sys.argv) > 1 else None)
