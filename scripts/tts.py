"""Narration: one audio clip per scene, with per-character timings used for cues and captions.

A scene is a list of lines; each line can use a different named voice (accent, gender, language).
Providers: "openrouter" (default, OPENROUTER_API_KEY) and "elevenlabs" (direct, ELEVENLABS_API_KEY).
Keys are read from the environment (and the Windows user environment as a fallback). They are never printed.
"""
import base64, hashlib, json, os, subprocess, sys, urllib.error, urllib.request

UA = "ui-demo-video/1.0"


def api_key(name):
    k = os.environ.get(name)
    if not k and sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as h:
                k = winreg.QueryValueEx(h, name)[0]
        except OSError:
            k = None
    if not k:
        raise SystemExit(f"{name} is not set. Add it to your environment (Windows: setx {name} <key>, then restart the terminal).")
    return k


def _post(url, headers, body, timeout=180):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={**headers, "Content-Type": "application/json", "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        raise SystemExit(f"TTS HTTP {e.code}: {e.read()[:400].decode('utf-8', 'replace')}")


def _get(url, headers):
    req = urllib.request.Request(url, headers={**headers, "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def _voice_settings(v):
    vs = {"stability": v.get("stability", 0.5), "similarity_boost": v.get("similarity", 0.75), "style": v.get("style", 0), "use_speaker_boost": True}
    if v.get("speed") is not None:
        vs["speed"] = v["speed"]
    return vs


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


def synth(text, v, prev_text=None, next_text=None):
    """Return (mp3_bytes, starts, ends) for one line spoken by voice config v."""
    provider = v.get("provider", "openrouter")
    eleven = {"voice_settings": _voice_settings(v), "seed": v.get("seed", 4242)}
    if v.get("language"):
        eleven["language_code"] = v["language"]
    if prev_text:
        eleven["previous_text"] = prev_text
    if next_text:
        eleven["next_text"] = next_text
    if provider == "openrouter":
        body = {"model": v.get("model", "elevenlabs/eleven-multilingual-v2"), "input": text, "voice": v["voice"],
                "response_format": "mp3", "timestamp_granularities": ["character"],
                "provider": {"options": {"elevenlabs": eleven}}}
        r = json.loads(_post("https://openrouter.ai/api/v1/audio/speech",
                             {"Authorization": "Bearer " + api_key("OPENROUTER_API_KEY"), "X-Title": UA}, body))
        audio = r.get("audio") or r.get("audio_base64")
        chars = r.get("characters")
        if not audio or not chars:
            raise SystemExit(f"OpenRouter returned no audio or timings (keys: {sorted(r)}). Check the model supports character timestamps.")
        st, en = _map_chars(text, [(c["text"], c["start"], c["end"]) for c in chars])
        return base64.b64decode(audio), st, en
    if provider == "elevenlabs":
        model = v.get("model", "eleven_multilingual_v2").replace("elevenlabs/", "").replace("-", "_")
        body = {"text": text, "model_id": model, **eleven}
        r = json.loads(_post(f"https://api.elevenlabs.io/v1/text-to-speech/{v['voice']}/with-timestamps?output_format=mp3_44100_128",
                             {"xi-api-key": api_key("ELEVENLABS_API_KEY")}, body))
        a = r["alignment"]
        st, en = _map_chars(text, list(zip(a["characters"], a["character_start_times_seconds"], a["character_end_times_seconds"])))
        return base64.b64decode(r["audio_base64"]), st, en
    raise SystemExit(f"Unknown TTS provider {provider!r} (use openrouter or elevenlabs)")


def scene_lines(scene, cfg):
    """Normalise a scene to [(voice_name, text)]. A scene has either "say" (+ optional "voice") or "lines"."""
    default = scene.get("voice") or cfg.get("default_voice") or next(iter(cfg["voices"]))
    if "lines" in scene:
        return [(l.get("voice", default), l["say"]) for l in scene["lines"]]
    return [(default, scene["say"])]


def scene_text(scene, cfg):
    """The full spoken text of a scene; cues and captions are matched against this."""
    return " ".join(t for _, t in scene_lines(scene, cfg))


def _hash(lines, cfg):
    return hashlib.sha1(json.dumps([[cfg["voices"][v], t] for v, t in lines], sort_keys=True).encode()).hexdigest()[:12]


def generate(cfg, work, ff, only=(), force=False):
    os.makedirs(os.path.join(work, "audio"), exist_ok=True)
    scenes = cfg["scenes"]; gap = cfg.get("line_gap", 0.35)
    for i, sc in enumerate(scenes):
        if only and sc["id"] not in only:
            continue
        lines = scene_lines(sc, cfg)
        for v, _ in lines:
            if v not in cfg["voices"]:
                raise SystemExit(f"Scene {sc['id']}: voice {v!r} is not defined under \"voices\"")
        h = _hash(lines, cfg); meta = os.path.join(work, "audio", sc["id"] + ".json")
        if not force and os.path.exists(meta) and json.load(open(meta, encoding="utf-8")).get("hash") == h:
            print(sc["id"], "unchanged, skipped"); continue
        parts, starts, ends, offset = [], [], [], 0.0
        for n, (v, text) in enumerate(lines):
            prev_t = lines[n - 1][1] if n else (scene_text(scenes[i - 1], cfg) if i else None)
            next_t = lines[n + 1][1] if n + 1 < len(lines) else (scene_text(scenes[i + 1], cfg) if i + 1 < len(scenes) else None)
            mp3, st, en = synth(text, cfg["voices"][v], prev_t, next_t)
            p = os.path.join(work, "audio", f"{sc['id']}_{n}.mp3"); open(p, "wb").write(mp3); parts.append(p)
            if n:  # the joining space between lines sits in the gap
                starts.append(offset - gap); ends.append(offset)
            starts += [offset + s for s in st]; ends += [offset + e for e in en]
            offset += duration(ff, p) + (gap if n + 1 < len(lines) else 0)
        out = os.path.join(work, "audio", sc["id"] + ".mp3")
        if len(parts) == 1:
            os.replace(parts[0], out)
        else:
            inputs, flt = [], ""
            for n, p in enumerate(parts):
                inputs += ["-i", p]
                flt += f"[{n}:a]aresample=44100,apad=pad_dur={gap if n + 1 < len(parts) else 0}[a{n}];"
            flt += "".join(f"[a{n}]" for n in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1[out]"
            subprocess.run([ff, "-y", "-loglevel", "error", *inputs, "-filter_complex", flt, "-map", "[out]", "-b:a", "192k", out], check=True)
            for p in parts:
                os.remove(p)
        json.dump({"hash": h, "text": scene_text(sc, cfg), "start": starts, "end": ends}, open(meta, "w", encoding="utf-8"))
        print(sc["id"], f"{duration(ff, out):.1f}s", f"({len(lines)} line{'s' if len(lines) > 1 else ''})", flush=True)


def duration(ff, path):
    err = subprocess.run([ff, "-i", path], capture_output=True, text=True).stderr
    h, m, s = err.split("Duration: ")[1].split(",")[0].split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def list_voices():
    """List voices with accent labels (needs ELEVENLABS_API_KEY; OpenRouter cannot list voices)."""
    v = _get("https://api.elevenlabs.io/v2/voices?page_size=100", {"xi-api-key": api_key("ELEVENLABS_API_KEY")})
    print(f"{'voice_id':24} {'name':28} {'gender':7} {'accent':14} {'age':12} use")
    for x in v.get("voices", []):
        l = x.get("labels") or {}
        print(f"{x['voice_id']:24} {x['name'][:28]:28} {l.get('gender', ''):7} {l.get('accent', ''):14} {l.get('age', ''):12} {l.get('use_case') or l.get('descriptive') or ''}")
