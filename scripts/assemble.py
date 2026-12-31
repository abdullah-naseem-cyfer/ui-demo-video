"""Final assembly: intro/outro cards, scene transitions, the J-cut voice bus, stings and UI sounds, optional music,
loudness, one final encode, chapters, SRT, timeline.json, format presets and extra exports.

See references/assembly.md for every storyboard key. Entry point: join(cfg, FF, LEAD, scene, timings, captions).

How the join works (v3):
  1. Picture: each clip keeps a window [h, e] of its recording. The head trim h removes the dead lead-in so the next
     scene's voice can start before its picture (J-cut) while staying locked to its own actions; the tail e is cut to
     the seam gap, never before the scene's last click + HOLD.
  2. Voice: every scene's narration is placed on one absolute timeline (adelay + amix), independent of the picture
     graph. Seams get `gap` silence (0.35 s in a flow, 0.8 s at a section change); the voice leads an in-flow cut by
     `audio_lead` (0.3 s). timeline.json, the SRT, chapters, ducking and stings all read this timeline.
  3. Mix: voice EQ chain, stereo SFX from assets/sfx/manifest.json (synth fallback) panned to the cursor, optional
     user music (ducked, speech-band pocket, back-timed, beat-snapped), oversampled limiter, -16 LUFS integrated and
     true peak <= -1.5 dBTP measured on the encoded file.
  4. Encode once: CRF 16, preset slow, tune animation, BT.709 tagged, faststart. Other formats derive from it.
"""
import hashlib, html, json, os, re, subprocess
import tts
from safepath import asset_path

HERE = os.path.dirname(os.path.abspath(__file__))
# Friendly name -> ffmpeg xfade transition. "cut" is a hard cut (concat, no overlap).
# Other ffmpeg xfade names in ALLOWED (e.g. "circleopen", "slideup") are passed through; anything else is rejected.
XFADE = {"fade": "fade", "dip": "fadeblack", "dip-white": "fadewhite", "slide": "slideleft",
         "wipe": "wipeleft", "zoom": "zoomin", "smooth": "smoothleft"}
ALLOWED = set(XFADE.values()) | {"cut", "fadegrays", "fadefast", "fadeslow", "wiperight", "wipeup", "wipedown", "slideright", "slideup", "slidedown",
           "smoothright", "smoothup", "smoothdown", "circleopen", "circleclose", "circlecrop", "rectcrop", "distance", "dissolve", "pixelize", "radial", "hblur"}
FLOW_KINDS = {"cut", "fade", "dissolve", "fadefast"}  # transitions that do not, by themselves, mark a section change
SIZES = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080)}
SCALE = {"1080p": 1, "1440p": 4 / 3, "4k": 2}
BT709 = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
TAG709 = "setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv"  # x264 takes frame tags over -color_*
# Voice bus timing (seconds). PRE/POST keep the breath before the first word and the decay after the last.
PRE, POST, MIN_GAP, HOLD = 0.08, 0.15, 0.3, 0.5
GAP_FLOW, GAP_SECTION, AUDIO_LEAD, MAX_LATE = 0.35, 0.8, 0.3, 0.15
# Pace: how much room each beat gets. "calm" (default) lets a viewer read what just happened before the cut;
# "brisk" is the tight social-cut timing. hold = picture after the last click, after = picture after the last word
# (a scene's own "tail" overrides it), gap_* = silence between two scenes' voices.
PACES = {"calm": {"hold": 1.2, "after": 0.7, "gap_flow": 0.6, "gap_section": 1.0},
         "brisk": {"hold": 0.5, "after": POST, "gap_flow": GAP_FLOW, "gap_section": GAP_SECTION}}


def pace(cfg):
    p = cfg.get("pace", "calm")
    if p not in PACES:
        raise SystemExit(f"pace must be one of {sorted(PACES)}, got {p!r}")
    return PACES[p]
# Voice chain (R3 section 8): rumble cut, less boxiness, presence, air, de-ess, gentle safety compression.
VOICE_CHAIN = ("highpass=f=80:p=2,equalizer=f=300:t=q:w=1.0:g=-2.5,equalizer=f=3200:t=q:w=0.9:g=2,highshelf=f=9000:g=1.5,"
               "deesser=i=0.35:m=0.5:f=0.5:s=o,acompressor=threshold=-24dB:ratio=2.5:attack=8:release=120:knee=6:makeup=2")
# Sound roles: which manifest roles stand in for which (first found wins), and the peak level each lands at (dBFS).
ROLES = {"click": ["click", "select"], "key": ["key", "typing", "type"], "whoosh": ["whoosh", "swish", "riser"],
         "riser": ["riser", "whoosh", "swish"], "hit": ["hit", "impact"], "sting": ["sting", "logo", "bell", "hit"]}
PEAK = {"click": -19, "select": -19, "toggle": -19, "key": -25, "typing": -25, "type": -25, "pop": -20, "whoosh": -21,
        "swish": -21, "riser": -21, "success": -16, "hit": -13, "impact": -13, "sting": -13, "logo": -13, "bell": -15, "error": -18}
# Synthesised fallbacks (lavfi, no assets, no licences) when the manifest lacks a role: (source, peak dBFS, landmark s).
SYNTH = {"click": ("aevalsrc='0.22*sin(2*PI*2600*t)*exp(-t*220)+0.08*(random(0)*2-1)*exp(-t*400)':d=0.05:s=48000,highpass=f=900", -14, 0.0),
         "key": ("aevalsrc='0.28*(random(0)*2-1)*exp(-t*420)+0.12*sin(2*PI*1400*t)*exp(-t*260)':d=0.045:s=48000", -12, 0.0),
         "whoosh": ("anoisesrc=d=0.6:c=pink:a=0.6:r=48000,bandpass=f=900:width_type=o:w=2,afade=t=in:d=0.28:curve=qsin,"
                    "afade=t=out:st=0.28:d=0.32:curve=qsin", -10, 0.3),
         "hit": ("aevalsrc='0.7*sin(2*PI*62*t)*exp(-t*7)+0.25*sin(2*PI*124*t)*exp(-t*12)+0.1*(random(0)*2-1)*exp(-t*70)':d=1.2:s=48000", -4, 0.0),
         "sting": ("aevalsrc='0.3*sin(2*PI*880*t)*exp(-t*3.5)+0.18*sin(2*PI*1318.5*t)*exp(-t*4.5)+0.1*sin(2*PI*1760*t)*exp(-t*6)':d=1.8:s=48000", -8, 0.0)}
SYNTH["riser"] = SYNTH["whoosh"]


def fps(cfg):
    return float(cfg.get("fps", 30))


def venc(cfg):
    """The one delivery encode: visually lossless for UI text and flat colour, plays everywhere."""
    return (["-c:v", "libx264", "-preset", "slow", "-tune", "animation", "-crf", "16", "-pix_fmt", "yuv420p"] + BT709
            + ["-r", f"{fps(cfg):g}", "-movflags", "+faststart"])


def srt_time(x):
    x = max(0.0, x)
    return f"{int(x // 3600):02d}:{int(x % 3600 // 60):02d}:{x % 60:06.3f}".replace(".", ",")


def out_size(fmt, res):
    if fmt not in SIZES or res not in SCALE:
        raise SystemExit(f"format must be one of {list(SIZES)} and resolution one of {list(SCALE)}; got {fmt!r} / {res!r}")
    w, h = SIZES[fmt]
    return int(w * SCALE[res]) // 2 * 2, int(h * SCALE[res]) // 2 * 2


def card_clip(cfg, card, path):
    """Intro/outro card, drawn by the stage like every other card (same theme, font, background, title style) and
    frame-stepped by demo.py: lossless, whole frames. The app is not loaded, so no login or dev server is needed."""
    import demo
    from playwright.sync_api import sync_playwright
    c = {k: html.escape(str(card[k])) for k in ("title", "subtitle") if card.get(k)}  # plain text here, unlike scene cards
    if card.get("logo"):
        if os.path.exists(asset_path(cfg, card["logo"])):
            c["logo"] = card["logo"]
        else:
            print(f"  warning: logo not found: {card['logo']}")
    blank = os.path.join(cfg["_work"], "card.html")
    with open(blank, "w", encoding="utf-8") as f:
        f.write("<!doctype html><title>card</title><body></body>")
    show = {"card": c}
    # Shown once in setup so fonts and the logo are loaded, then again on frame 0 so its entrance is recorded.
    sid = os.path.basename(path)[:-4]
    sc, js, secs = {"id": sid, "setup": [show], "camera": "off"}, demo.js_for(show, cfg), float(card.get("seconds", 3))
    logo = open(asset_path(cfg, c["logo"]), "rb").read() if c.get("logo") else b""
    key = hashlib.sha256(repr((demo.stage_html(cfg, ""), js, secs, fps(cfg), cfg.get("scale"))).encode() + logo).hexdigest()
    kf = path + ".key"  # about 30 s to render, so an unchanged card is kept between joins
    if os.path.exists(path) and os.path.exists(kf) and open(kf).read() == key:
        return path
    if os.path.exists(kf):  # an interrupted render must not pass for the old card
        os.remove(kf)
    with sync_playwright() as p:
        demo.record_stepped(p, {**cfg, "target": {"file": blank}, "scenes": [sc]}, sc, sid, secs, [(0.0, js)], True, path, False, [])
    with open(kf, "w") as f:
        f.write(key)
    return path


def fit(fmt, W, H):
    """16:9 scales straight; 9:16 / 1:1 put the picture full-width over a blurred, darkened copy of itself."""
    if fmt == "16:9":
        return f"scale={W}:{H}:flags=lanczos,setsar=1,{TAG709}"
    return (f"split[bg0][fg0];[bg0]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
            f"boxblur=24:3,eq=brightness=-0.18:saturation=0.85[bg];[fg0]scale={W}:-2:flags=lanczos[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,{TAG709}")


def render(FF, cfg, master, mfile, fmt, W, H, path):
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", master, "-i", mfile, "-map_metadata", "1", "-map_chapters", "1",
                    "-vf", fit(fmt, W, H), "-c:a", "copy"] + venc(cfg) + [path], check=True)


def runs(text, st, en, lead, gap=0.25):
    """Speech runs [(start, end)] in clip seconds. Only letters and digits count: punctuation is zero-length, so the
    pause a TTS model hangs on a full stop is never mistaken for speech. Runs merge across pauses shorter than gap."""
    out = []
    for k, ch in enumerate(text):
        if not ch.isalnum():
            continue
        a, b = lead + st[k], lead + max(en[k], st[k])
        if out and a - out[-1][1] < gap:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [tuple(r) for r in out]


def duck_expr(talk, db, up=0.35, down=0.6):
    """ffmpeg volume expression: full bed in gaps, -db under speech. Ramps start `up` s before a word and release over
    `down` s after it, so the bed breathes instead of pumping; gaps shorter than up+down stay ducked."""
    merged = []
    for a, b in sorted(talk):
        if merged and a - up - merged[-1][1] < down:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    depth = 1 - 10 ** (-db / 20)
    terms = "+".join(f"clip((t-{a - up:.3f})/{up},0,1)*clip(({b + down:.3f}-t)/{down},0,1)" for a, b in merged)
    return f"1-{depth:.4f}*min(1,{terms})"


def loudness(FF, path):
    """(integrated LUFS, true peak dBTP) of a file's audio, measured with 4x oversampled true-peak detection."""
    err = subprocess.run([FF, "-hide_banner", "-i", path, "-map", "0:a:0", "-af", "ebur128=peak=true", "-f", "null", "-"],
                         capture_output=True, text=True, errors="replace").stderr
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", err)
    p = re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", err)
    return (float(i[-1]) if i else -70.0), (float(p[-1]) if p and p[-1] != "-inf" else -99.0)


# ---------- clips and layout ----------
def clips_of(cfg, scene, FF, segs):
    """Ordered clips (dicts): path, d (whole frames), title, sid, id, kind and sec of the transition into it, src."""
    F, dflt, dms = fps(cfg), cfg.get("transition", "fade"), cfg.get("transition_ms", 450)
    raw = []
    if cfg.get("intro"):
        raw.append((card_clip(cfg, cfg["intro"], os.path.join(segs, "_intro.mp4")), cfg["intro"].get("title", "Intro"), None, cfg["intro"], "_intro"))
    for s in cfg["scenes"]:
        raw.append((os.path.join(segs, s["id"] + ".mp4"), scene(cfg, s["id"]).get("title", s["id"]), s["id"], s, s["id"]))
    if cfg.get("outro"):
        raw.append((card_clip(cfg, cfg["outro"], os.path.join(segs, "_outro.mp4")), cfg["outro"].get("title", "Outro"), None, cfg["outro"], "_outro"))
    if cfg.get("credits"):  # optional "Developed by ..." end card (scripts/credits.py)
        import credits
        cr = cfg["credits"]
        raw.append((credits.render(cfg, FF, os.path.join(segs, "_credits.mp4")), "Credits", None,
                    {"transition": cr.get("transition", "dip"), "transition_ms": cr.get("transition_ms", 600)}, "_credits"))
    out = []
    for i, (p, title, sid, src, cid) in enumerate(raw):
        d = round(tts.duration(FF, p) * F) / F  # whole frames, so xfade offsets and audio share one grid
        kind = src.get("transition", dflt) if i and not src.get("continue") else "cut"
        if kind not in XFADE and kind not in ALLOWED:
            raise SystemExit(f"Unknown transition {kind!r}. Use one of: {', '.join(sorted(set(XFADE) | ALLOWED))}")
        sec = 0.0 if kind == "cut" else int(min(src.get("transition_ms", dms) / 1000, 0.45 * d, 0.45 * out[-1]["d"]) * F) / F
        if sec < 0.04:
            kind, sec = "cut", 0.0
        out.append({"path": p, "d": d, "title": title, "sid": sid, "id": cid, "kind": kind, "sec": sec, "src": src})
    return out


def starts(clips):
    """Clip j starts at start_(j-1) + (e - h)_(j-1) - overlap_j. Returns the total length."""
    t = 0.0
    for j, c in enumerate(clips):
        t -= c["sec"] if j else 0.0
        c["start"] = t
        t += c["e"] - c["h"]
    return t


def layout(cfg, clips, sp, events, grid=None):
    """Decide every clip's picture window [h, e], voice offset dv (voice minus picture, s) and start, in place.

    Seam j (into clip j): voice gap = scene `gap`, else 0.35 s in a flow / 0.8 s at a section change. The voice leads
    the picture change (transition midpoint) by `audio_lead` (0.3 s in a flow, 0 at a section change or the hero;
    after an `l_cut` the voice trails instead). The head trim keeps each scene's voice locked to its own picture
    (dv = 0) unless that would cut its first click; then the voice runs early instead, never late.
    A "continue" scene starts on the exact end state of the one before it, so that seam is a hard cut with neither side
    trimmed and the voice locked to its picture: the gap is the outgoing tail plus the lead-in, as recorded.
    grid: film-time downbeats; section seams snap to the nearest one within MAX_LATE by nudging the outgoing tail."""
    F, bpm = fps(cfg), (cfg.get("music") or {}).get("bpm")
    P = pace(cfg)
    for j, c in enumerate(clips):
        prev = clips[j - 1] if j else None
        c["section"] = bool(j == 0 or c["src"].get("section") or not sp.get(c["sid"]) or c["kind"] not in FLOW_KINDS
                            or c["sid"] == cfg.get("hero") or not sp.get(prev["sid"]))
        c["gap"] = float(c["src"].get("gap", P["gap_section"] if c["section"] else P["gap_flow"]))
        lc = float(prev["src"].get("l_cut", 0) or 0) if prev and sp.get(prev["sid"]) else 0.0
        c["lead"] = -(lc + c["gap"]) if lc else float(c["src"].get("audio_lead", 0.0 if c["section"] else cfg.get("audio_lead", AUDIO_LEAD)))
        c["h"], c["e"], c["dv"], c["snap"] = 0.0, c["d"], 0.0, 0.0
        if c["src"].get("continue"):
            c["section"] = False
        r = sp.get(c["sid"])
        acts = [e for e in events.get(c["sid"], []) if e.get("type") in ("click", "key", "type", "sign")]
        ev = [e["t"] for e in acts]
        c["last_ev"] = max((e["t"] + (float(e["dur"]) if e["type"] == "sign" else 0.0) for e in acts), default=0.0)
        if c["src"].get("continue"):
            pass
        elif r and j:
            w0, half = r[0][0], c["sec"] / 2
            h = min(w0 + c["lead"] - half, (min(ev) - 0.15) if ev else 1e9, c["d"] - 1.0)
            c["h"] = max(0.0, int(h * F) / F)
            c["dv"] = min(0.0, c["h"] - w0 - c["lead"] + half)
        elif not r and c["src"].get("beats") and bpm:  # a voice-less scene lasts exactly n beats
            c["e"] = min(c["d"], float(c["src"]["beats"]) * 60 / float(bpm))
    for j in range(1, len(clips)):  # tails: the outgoing picture holds just long enough for the seam
        i, c = clips[j - 1], clips[j]
        if c["src"].get("continue"):
            i["e"] = i["d"]
            continue
        r = sp.get(i["sid"])
        if not r:
            continue
        # lead the next scene actually gets (cut minus its first word), then: gap = e - w1 - sec/2 - lead - dv
        lead = (c["h"] - sp[c["sid"]][0][0] - c["dv"] + c["sec"] / 2) if sp.get(c["sid"]) else 0.0
        e = r[-1][1] + c["gap"] + lead + i["dv"] + c["sec"] / 2
        after = max(POST, float(i["src"].get("tail", P["after"])))
        lo = max(i["last_ev"] + P["hold"], i["h"] + 1.0, r[-1][1] + after - float(i["src"].get("l_cut", 0) or 0))
        i["e"] = round(min(max(e, lo), i["d"]) * F) / F
    starts(clips)
    if grid:
        for j in range(1, len(clips)):
            c, i = clips[j], clips[j - 1]
            if not c["section"]:
                continue
            cut = c["start"] + c["sec"] / 2
            b = min(grid, key=lambda x: abs(x - cut))
            ne = round((i["e"] + b - cut) * F) / F
            if abs(b - cut) <= MAX_LATE and max(i["last_ev"] + P["hold"], i["h"] + 1.0) <= ne <= i["d"]:
                i["e"], c["snap"] = ne, b - cut
                starts(clips)
    prev_end = -1e9  # never overlap two voices: push the later one back (its lead shrinks)
    for c in clips:
        r = sp.get(c["sid"])
        if not r:
            continue
        v0 = c["start"] - c["h"] + c["dv"] + r[0][0]
        if v0 - prev_end < MIN_GAP:
            c["dv"] += MIN_GAP - (v0 - prev_end)
        prev_end = c["start"] - c["h"] + c["dv"] + r[-1][1]


def beat_grid(cfg, D, mlen):
    """(track-time downbeats or None, seconds into the track at film time 0). From beats.json (music.beats, or
    <work>/beats.json) or music.bpm (+ music.offset). Default back-timing: the track ends with the film."""
    mus = cfg.get("music") or {}
    bj = asset_path(cfg, mus["beats"]) if mus.get("beats") else os.path.join(cfg["_work"], "beats.json")
    beats = None
    if os.path.exists(bj):
        beats = json.load(open(bj, encoding="utf-8")).get("downbeats")
    elif mus.get("bpm"):
        bar = 4 * 60 / float(mus["bpm"])
        off = float(mus.get("offset", 0))
        beats = [off + k * bar for k in range(max(1, int((mlen - off) / bar + 1e-6)))]  # only bars that fit: a downbeat on the file's end is silence
    return beats, (mlen - D if mlen > D else 0.0)


# ---------- sounds ----------
def manifest(cfg):
    """{role: [entries]} from assets/sfx/manifest.json (or sfx.manifest); empty when absent."""
    sf = cfg.get("sfx") or {}
    mp = asset_path(cfg, sf["manifest"]) if sf.get("manifest") else os.path.join(os.path.dirname(HERE), "assets", "sfx", "manifest.json")
    out = {}
    if os.path.exists(mp):
        for e in json.load(open(mp, encoding="utf-8")):
            try:  # entries are relative to the manifest's own folder; absolute, drive, UNC or escaping paths are refused
                f = asset_path({"_dir": os.path.dirname(mp)}, e.get("file", ""))
            except SystemExit:
                print(f"sfx: ignoring manifest entry with unsafe path {e.get('file')!r}"); continue
            if os.path.exists(f):
                out.setdefault(e["role"], []).append({**e, "file": f})
    return out


SILENT = {"watch", "sign", "stray", "counter", "shot", "clip", "orphan", "focus"}  # evidence for review.py, not sounds


def sound_events(cfg, clips, events):
    """[(role, time, pan)] on the final timeline: UI events (panned to the cursor x when an event carries "x", 0..1),
    a riser into each section seam, the hero hit, per-scene `sting`, the credits sting. Of two UI sounds within
    40 ms, the second is dropped."""
    sf, ev = cfg.get("sfx") or {}, []
    for c in clips:
        cut = c["start"] + c["sec"] / 2
        if c is not clips[0] and c["section"] and sf.get("transitions", False) and c["sid"] != cfg.get("hero"):
            ev.append(("riser", cut, 0.0))
        if c["sid"] and c["sid"] == cfg.get("hero"):
            ev.append(("hit", cut, 0.0))
        if c["src"].get("sting"):
            ev.append((c["src"]["sting"], cut, 0.0))
        if c["id"] == "_credits" and sf.get("logo", False):
            ev.append(("sting", c["start"] + c["sec"] + float((cfg.get("credits") or {}).get("sting_at", 0.4)), 0.0))
        if not (c["sid"] and sf.get("click", True)):
            continue
        for e in events.get(c["sid"], []):
            t = c["start"] + float(e.get("t", 0)) - c["h"]
            if not (c["start"] <= t < c["start"] + c["e"] - c["h"]):
                continue  # trimmed away with the picture
            pan = max(-0.3, min(0.3, (float(e["x"]) - 0.5) * 0.6)) if e.get("x") is not None else 0.0
            kind = e.get("role") if e.get("type") == "sfx" else e.get("type")
            if kind == "click":  # the ripple paints a frame after the click: tick with it
                ev.append(("click", t + float(sf.get("click_delay_ms", 30)) / 1000, pan))
            elif kind == "type":  # a burst of soft ticks for the typing duration
                n = max(1, int(float(e.get("dur", 0.6)) / 0.085))
                ev += [("key", t + k * 0.085 + (0.012 if k % 3 == 1 else 0), pan) for k in range(n)]
            elif kind not in SILENT and kind:
                ev.append((kind, t, pan))
    ev.sort(key=lambda x: x[1])
    kept = []
    for e in ev:
        if not kept or e[1] - kept[-1][1] >= 0.04 or e[0] in ("hit", "sting", "riser"):
            kept.append(e)
    return kept


def sfx_graph(cfg, ev, man, D, inputs, g, mute):
    """Append the SFX bus [fx] to the graph. Each event: mono source, HP 200 Hz (LP 8 kHz on repeated sounds), level
    to its role's peak, panned, delayed so its landmark (a whoosh's peak) lands on the event time."""
    sf, srcs, parts, rr = cfg.get("sfx") or {}, {}, [], {}
    for role, t, pan in ev:
        entry = next((man[r] for r in ROLES.get(role, [role]) if r in man), None)
        if entry:
            e = entry[rr.get(role, 0) % len(entry)]; rr[role] = rr.get(role, 0) + 1  # round-robin repeated sounds
            key, spec, peak, mark = e["file"], ["-i", e["file"]], float(e.get("peak_db", -1)), float(e.get("landmark_s", 0))
        elif role in SYNTH:
            src, peak, mark = SYNTH[role]
            key, spec = "synth:" + role, ["-f", "lavfi", "-i", src]
        else:
            print(f"  warning: no sound for role {role!r} (not in the manifest, no synth fallback); skipped")
            continue
        if key not in srcs:
            srcs[key] = [inputs.count("-i"), []]; inputs += spec
        gain = PEAK.get(role, -19) + float(sf.get("gain_db", 0)) - peak
        lp = ",lowpass=f=8000" if role in ("click", "key", "type", "typing") else ""
        hp = 40 if role in ("hit", "impact", "sting", "logo") else 200  # the bed lives below 200 Hz; a hit's body is the point
        L, R = min(1.0, 1 - pan), min(1.0, 1 + pan)
        srcs[key][1].append(f"aformat=sample_rates=48000:channel_layouts=mono,highpass=f={hp}{lp},volume={gain:.2f}dB,"
                            f"pan=stereo|c0={L:.3f}*c0|c1={R:.3f}*c0,adelay={max(0, int(round((t - mark) * 1000)))}:all=1")
    for key, (idx, chains) in srcs.items():
        g.append(f"[{idx}:a]asplit={len(chains)}" + "".join(f"[s{idx}_{j}]" for j in range(len(chains))))
        for j, ch in enumerate(chains):
            g.append(f"[s{idx}_{j}]{ch}[s{idx}d{j}]"); parts.append(f"[s{idx}d{j}]")
    if not parts:
        return False
    g.append("".join(parts) + f"amix=inputs={len(parts)}:normalize=0:duration=longest,apad=whole_dur={D:.3f},atrim=end={D:.3f}{mute}[fx]")
    return True


# ---------- join ----------
def join(cfg, FF, LEAD, scene, timings, captions):
    segs = os.path.join(cfg["_work"], "segs")
    missing = [s["id"] for s in cfg["scenes"] if not os.path.exists(os.path.join(segs, s["id"] + ".mp4"))]
    if missing:
        raise SystemExit(f"Record these scenes first: {missing}")
    out = os.path.join(cfg["_dir"], cfg.get("output", "demo.mp4")); os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    fmt, res = cfg.get("format", "16:9"), cfg.get("resolution", "1080p")
    W, H = out_size(fmt, res)
    F = fps(cfg)
    sp, tm, events = {}, {}, {}  # sid -> speech runs (clip s); sid -> (text, st, en); sid -> events/<sid>.json
    for s in cfg["scenes"]:
        if os.path.exists(os.path.join(cfg["_work"], "audio", s["id"] + ".json")):
            tm[s["id"]] = timings(cfg, s["id"])
            sp[s["id"]] = runs(*tm[s["id"]], LEAD) or None
        f = os.path.join(cfg["_work"], "events", f"{s['id']}.json")
        events[s["id"]] = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else []
    clips = clips_of(cfg, scene, FF, segs)

    mus = cfg.get("music")
    mf = asset_path(cfg, mus["file"]) if mus and mus.get("file") else None
    if mf and not os.path.exists(mf):
        raise SystemExit(f"music file not found: {mf}")
    layout(cfg, clips, sp, events)
    D, ss = starts(clips), 0.0
    if mf:  # back-timing and beat snap exist only with a music file
        mlen = tts.duration(FF, mf)
        beats, ss = beat_grid(cfg, D, mlen)
        outro = next((c for c in clips if c["id"] == "_outro"), None)
        if beats and mus.get("end_on") == "outro" and outro:
            ss = beats[-1] - (outro["start"] + outro["sec"] / 2)
        if beats:
            layout(cfg, clips, sp, events, [b - ss for b in beats])
            D = starts(clips)
            nudges = [f"{c['title'][:18]!r} {c['snap'] * 1000:+.0f} ms" for c in clips if c["snap"]]
            if nudges:
                print("  beat snap: " + ", ".join(nudges))

    # voice placement: clip time x of a scene plays at start - h + dv + x; the narration mp3's t=0 is clip time LEAD
    placed, talk = [], []
    for c in clips:
        r = sp.get(c["sid"])
        if r:
            off = c["start"] - c["h"] + c["dv"]
            a0, a1 = max(0.0, r[0][0] - LEAD - PRE), r[-1][1] - LEAD + POST
            placed.append((c, a0, a1, off + LEAD + a0))
            talk += [(off + a, off + b) for a, b in r]
    for (_, a0, a1, t1), (c2, _b, _e, t2) in zip(placed, placed[1:]):
        assert t2 >= t1 + (a1 - a0) - 1e-3, f"voice segments overlap at {c2['title']!r}"

    # report, timeline.json, chapters, SRT
    report, tl = [], []
    for j, c in enumerate(clips):
        off = c["start"] - c["h"] + c["dv"]
        tl.append({"id": c["id"], "start": round(c["start"], 3), "dur": round(c["e"] - c["h"], 3), "section": c["section"], "head": round(c["h"], 3),
                   "voice": [[round(off + a, 3), round(off + b, 3)] for a, b in sp.get(c["sid"]) or []]})
        if not j:
            continue
        p, cut = clips[j - 1], c["start"] + c["sec"] / 2
        line = f"  boundary {j}: {p['title'][:22]!r} -> {c['title'][:22]!r}  {c['kind']} {c['sec'] * 1000:.0f} ms  {'section' if c['section'] else 'flow'}"
        if sp.get(c["sid"]):
            v0 = off + sp[c["sid"]][0][0]
            line += f", voice leads picture by {(cut - v0) * 1000:.0f} ms"
            pv = [v for v in tl[:-1] if v["voice"]]
            if pv:
                gap = v0 - pv[-1]["voice"][-1][1]
                line += f", voice gap {gap * 1000:.0f} ms"
                if c["src"].get("continue") and gap > PACES["calm"]["gap_section"] + 0.3:
                    line += f"  LONG: set \"tail\": 0.5 on {p['id']!r} and record it again (join never trims a continued scene)"
        line += f", voice {'early' if c['dv'] < 0 else 'late'} by {abs(c['dv']) * 1000:.0f} ms on its own picture" if abs(c["dv"]) > 0.005 else ""
        line += (f", head -{c['h']:.2f}s" if c["h"] else "") + (f", tail -{p['d'] - p['e']:.2f}s" if p["e"] < p["d"] else "")
        report.append(line)
    json.dump(tl, open(os.path.join(cfg["_work"], "timeline.json"), "w", encoding="utf-8"), indent=1)

    meta, srt = [";FFMETADATA1", f"title={cfg.get('title', '')}"], []
    for j, c in enumerate(clips):
        beg = c["start"] + c["sec"] / 2 if j else 0.0
        end = clips[j + 1]["start"] + clips[j + 1]["sec"] / 2 if j + 1 < len(clips) else D
        meta += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={int(beg * 1000)}", f"END={int(end * 1000)}", f"title={c['title']}"]
        if c["sid"] in tm:
            off = c["start"] - c["h"] + c["dv"] + LEAD
            srt += [(off + a, off + b, txt) for a, b, txt in captions(cfg, *tm[c["sid"]])]
    srt = [f"{n + 1}\n{srt_time(a)} --> {srt_time(min(b, srt[n + 1][0] - 0.02) if n + 1 < len(srt) else b)}\n{t}\n"
           for n, (a, b, t) in enumerate(srt)]  # a J-cut starts the next cue early: never let two cues overlap
    mfile = os.path.join(segs, "chapters.txt"); open(mfile, "w", encoding="utf-8").write("\n".join(meta) + "\n")

    # ---- audio: voice bus + optional bed (or room tone) + sounds -> _mix.wav (float), measured before the encode
    inputs, g = [], []
    for k, (c, a0, a1, t) in enumerate(placed):
        mp3 = os.path.join(cfg["_work"], "audio", c["sid"] + ".mp3")
        idx = inputs.count("-i"); inputs += ["-i", mp3]
        g.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=mono,atrim={a0:.3f}:{a1:.3f},asetpts=PTS-STARTPTS,"
                 f"volume={-16 - tts.lufs(FF, mp3):.2f}dB,afade=in:d=0.015,afade=out:st={max(0, a1 - a0 - 0.05):.3f}:d=0.05,"
                 f"adelay={int(round(t * 1000))}[vp{k}]")
    hero = next((c for c in clips if c["sid"] and c["sid"] == cfg.get("hero")), None)
    mute = ""
    if hero:  # 300 ms of silence before the hero's first frame (bed and sounds), then the hit
        hc = hero["start"] + hero["sec"] / 2
        mute = f",volume=enable='between(t,{hc - 0.3:.3f},{hc - 0.005:.3f})':volume=0"
    if placed:
        g.append("".join(f"[vp{k}]" for k in range(len(placed))) + f"amix=inputs={len(placed)}:normalize=0,{VOICE_CHAIN},"
                 f"apad=whole_dur={D:.3f},atrim=end={D:.3f},aformat=channel_layouts=stereo[voice]")
    else:
        g.append(f"anullsrc=r=48000:cl=stereo,atrim=end={D:.3f}[voice]")
    buses = ["voice"]
    if mf:
        k = inputs.count("-i")
        pre = ""
        if ss > 0 or mlen >= D:  # end_on may leave less track than film: it rings out into silence, never restarts
            inputs += ["-ss", f"{ss:.3f}", "-i", mf]
        elif ss < 0:  # end_on outro with a short track: start it late
            inputs += ["-i", mf]; pre = f"adelay={int(-ss * 1000)}:all=1,"
        else:
            inputs += ["-stream_loop", "-1", "-i", mf]
        gain = float(mus.get("lufs", -22)) - tts.lufs(FF, mf)  # bed level where nobody speaks (default -22 LUFS)
        env = duck_expr(talk, float(mus.get("duck_db", 4))) if mus.get("duck", True) and talk else "1"
        g.append(f"[{k}:a]aformat=sample_rates=48000:channel_layouts=stereo,{pre}apad,atrim=end={D:.3f},asetpts=PTS-STARTPTS,"
                 f"volume={gain:.2f}dB,volume='{env}':eval=frame,afade=in:st=0:d=1.5,afade=out:st={max(0, D - 2.5):.3f}:d=2.5{mute}[bed0]")
        if mus.get("pocket", True) and placed:  # carve the speech band out of the bed only while someone talks
            g += ["[voice]asplit=3[voice][k1][k2]", "[bed0]acrossover=split=250 4000:order=4th[blo][bmid][bhi]",
                  "[bmid][k1]sidechaincompress=threshold=0.015:ratio=6:attack=15:release=380:knee=4[bmidd]",
                  "[blo][k2]sidechaincompress=threshold=0.015:ratio=2:attack=20:release=450:knee=4[blod]",
                  "[blod][bmidd][bhi]amix=inputs=3:normalize=0[bed]"]
        else:
            g.append("[bed0]anull[bed]")
        buses.append("bed")
    elif cfg.get("room_tone", True) and placed:  # digital silence between clips reads as "assembled"
        g.append(f"anoisesrc=c=pink:a=0.0016:r=48000:d={D:.3f}:seed=1[rl];anoisesrc=c=pink:a=0.0016:r=48000:d={D:.3f}:seed=2[rr];"
                 "[rl][rr]amerge=inputs=2,lowpass=f=6000[room]")  # two seeds: a little width, never phasey
        buses.append("room")
    ev = sound_events(cfg, clips, events) if (cfg.get("sfx") or hero) else []
    if ev and sfx_graph(cfg, ev, manifest(cfg), D, inputs, g, mute):
        buses.append("fx")
    g.append("".join(f"[{b}]" for b in buses) + f"amix=inputs={len(buses)}:duration=first:normalize=0,"
             f"afade=in:st=0:d=0.05,afade=out:st={max(0, D - 0.8):.3f}:d=0.8[mix]")
    wav, af = os.path.join(segs, "_mix.wav"), os.path.join(segs, "afilter.txt")
    open(af, "w", encoding="utf-8").write(";".join(g))
    subprocess.run([FF, "-y", "-loglevel", "error"] + inputs + ["-/filter_complex", af, "-map", "[mix]", "-c:a", "pcm_f32le",
                    "-ar", "48000", wav], check=True)
    pre_lufs = loudness(FF, wav)[0]
    mgain = -16 - pre_lufs if pre_lufs > -60 else 0.0

    # ---- picture: each clip cut to its window [h, e], BT.709, then xfade (concat for cuts); one encode
    vin, vg = [], []
    for j, c in enumerate(clips):
        vin += ["-i", c["path"]]
        vg.append(f"[{j}:v]scale=1920:1080:flags=lanczos:in_color_matrix=auto:out_color_matrix=bt709:out_range=tv,setsar=1,format=yuv420p,"
                  f"tpad=stop_mode=clone:stop_duration=2,trim=start={c['h']:.4f}:end={c['e']:.4f},setpts=PTS-STARTPTS,fps={F:g},settb=AVTB[v{j}]")
    va = "v0"
    for j in range(1, len(clips)):
        c = clips[j]
        if c["kind"] == "cut":
            vg.append(f"[{va}][v{j}]concat=n=2:v=1:a=0[vx{j}]")
        else:
            vg.append(f"[{va}][v{j}]xfade=transition={XFADE.get(c['kind'], c['kind'])}:duration={c['sec']:.4f}:offset={c['start']:.4f}[vx{j}]")
        va = f"vx{j}"
    vg.append(f"[{va}]fade=in:st=0:d=0.5,fade=out:st={max(0, D - 0.8):.3f}:d=0.8,trim=end={D:.4f},{TAG709}[vm]")
    vf = os.path.join(segs, "vfilter.txt"); open(vf, "w", encoding="utf-8").write(";".join(vg))
    wi, ci = len(clips), len(clips) + 1
    master = out if (fmt, res) == ("16:9", "1080p") else os.path.join(segs, "_master.mp4")
    limit = 0.79  # -2 dBFS at 4x oversampling; tightened below if the AAC file still overshoots

    def amaster(lim):
        return f"volume={mgain:.2f}dB,aresample=192000,alimiter=limit={lim:.3f}:attack=5:release=80:level=disabled,aresample=48000"
    subprocess.run([FF, "-y", "-loglevel", "error"] + vin + ["-i", wav, "-i", mfile, "-/filter_complex", vf,
                    "-map", "[vm]", "-map", f"{wi}:a", "-af", amaster(limit), "-map_metadata", str(ci), "-map_chapters", str(ci),
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000"] + venc(cfg) + [master], check=True)
    I, TP = loudness(FF, master)
    for _ in range(3):  # measured on the encoded AAC, where inter-sample peaks show up; only the audio is redone
        if TP <= -1.5 and abs(I + 16) <= 0.5:
            break
        limit *= 10 ** (min(0.0, -1.7 - TP) / 20)
        mgain += (-16 - I) if abs(I + 16) > 0.3 else 0.0
        tmp = master[:-4] + ".a.mp4"
        subprocess.run([FF, "-y", "-loglevel", "error", "-i", master, "-i", wav, "-map", "0:v", "-map", "1:a", "-map_metadata", "0",
                        "-map_chapters", "0", "-c:v", "copy", "-af", amaster(limit), "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                        "-movflags", "+faststart", tmp], check=True)
        os.replace(tmp, master)
        I, TP = loudness(FF, master)
    va_, aa_ = tts.stream_duration(FF, master, "v") + 1 / F, tts.stream_duration(FF, master, "a")
    if abs(va_ - aa_) > 0.03 + 1 / F:
        raise SystemExit(f"A/V length mismatch in {master}: video {va_:.3f}s, audio {aa_:.3f}s")
    print("\n".join(report))
    print(f"  loudness {I:.1f} LUFS integrated, true peak {TP:.1f} dBTP (measured on the encoded file)")
    if master != out:
        render(FF, cfg, master, mfile, fmt, W, H, out)

    def write_srt(path):
        if not srt:
            return
        sp = os.path.splitext(path)[0] + ".srt"
        open(sp, "w", encoding="utf-8").write("\n".join(srt))
        if cfg.get("captions", "burn") in ("soft", False) and path.lower().endswith((".mp4", ".mov", ".m4v")):
            # Soft captions: mux a real subtitle track (off by default in players, switchable), keeping chapters.
            tmp = path + ".subs.mp4"
            subprocess.run([FF, "-y", "-loglevel", "error", "-i", path, "-i", sp, "-map", "0:v", "-map", "0:a",
                            "-map", "1:s", "-map_metadata", "0", "-map_chapters", "0", "-c", "copy", "-c:s", "mov_text",
                            "-metadata:s:s:0", f"language={cfg.get('language_code', 'eng')}", "-movflags", "+faststart", tmp], check=True)
            os.replace(tmp, path)
    write_srt(out)

    extras, stem = [], os.path.splitext(out)[0]
    for x in cfg.get("also_export", []):
        if x == "gif":
            a, b = cfg.get("gif_range", [0, min(15, D)])
            p = stem + ".gif"
            subprocess.run([FF, "-y", "-loglevel", "error", "-ss", str(a), "-t", str(b - a), "-i", master,
                            "-vf", "fps=12,scale='min(960,iw)':-2:flags=lanczos,split[s0][s1];[s0]palettegen=stats_mode=diff[p];"
                                   "[s1][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle", p], check=True)
        elif x in SIZES and x != fmt:
            p = f"{stem}-{x.replace(':', 'x')}.mp4"
            render(FF, cfg, master, mfile, x, *out_size(x, res), p)
            write_srt(p)
        else:
            print(f"  skipped also_export entry {x!r} (use 16:9, 9:16, 1:1 or gif, other than the main format)")
            continue
        extras.append(os.path.basename(p))

    kinds = sorted({c["kind"] for c in clips[1:]})
    print(f"{out}  {int(D // 60)}:{D % 60:04.1f}  {W}x{H}  {os.path.getsize(out) / 1048576:.1f} MB  "
          f"({len(clips)} chapters, transitions: {', '.join(kinds) or 'none'}{', music' if mf else ''}"
          f"{f', {len(ev)} sounds' if ev else ''})" + (f"  + {', '.join(extras)}" if extras else ""))


if __name__ == "__main__":  # self-check: a "continue" seam neither skips nor repeats a frame
    def clip(sid, **src):
        return {"sid": sid, "d": 6.0, "kind": "cut", "sec": 0.0, "src": src}
    for mus in ({}, {"bpm": 100}):
        for extra in ({}, {"hero": "b"}, {"pace": "brisk"}):
            cl = [clip("a", l_cut=0.4), clip("b", **{"continue": True, "section": True, "audio_lead": 0.3}), clip("c")]
            layout({"fps": 60, "music": mus, **extra}, cl, {k: [(0.5, 4.0)] for k in "abc"}, {"b": [{"t": 1.0, "type": "click"}]}, [k * 0.1 for k in range(200)])
            a, b, c = cl
            assert a["e"] == a["d"] and b["h"] == 0 and b["dv"] == 0 and b["start"] == a["start"] + a["d"] - a["h"], cl
            assert b["e"] < b["d"] and c["h"] > 0, cl  # an ordinary seam is still trimmed
    print("ok")
