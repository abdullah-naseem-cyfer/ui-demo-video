"""Final assembly: intro/outro cards, scene transitions, music bed, sound effects, loudness, chapters, SRT,
format presets and extra exports.

See references/assembly.md for every storyboard key. Entry point: join(cfg, FF, LEAD, scene, timings, captions).
"""
import json, os, re, subprocess
import tts
from safepath import asset_path

FPS = 30
# Friendly name -> ffmpeg xfade transition. "cut" is a hard cut (concat, no overlap).
# Other ffmpeg xfade names in ALLOWED (e.g. "circleopen", "slideup") are passed through; anything else is rejected.
XFADE = {"fade": "fade", "dip": "fadeblack", "dip-white": "fadewhite", "slide": "slideleft",
         "wipe": "wipeleft", "zoom": "zoomin", "smooth": "smoothleft"}
ALLOWED = set(XFADE.values()) | {"cut", "fadegrays", "fadefast", "fadeslow", "wiperight", "wipeup", "wipedown", "slideright", "slideup", "slidedown",
           "smoothright", "smoothup", "smoothdown", "circleopen", "circleclose", "circlecrop", "rectcrop", "distance", "dissolve", "pixelize", "radial", "hblur"}
SIZES = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080)}
SCALE = {"1080p": 1, "1440p": 4 / 3, "4k": 2}
FONTS = {"light": ["segoeuil.ttf", "HelveticaNeue-Light.otf", "Inter-Light.ttf", "DejaVuSans-ExtraLight.ttf", "DejaVuSans.ttf", "arial.ttf"],
         "regular": ["segoeui.ttf", "HelveticaNeue.ttc", "Inter-Regular.ttf", "DejaVuSans.ttf", "arial.ttf"]}
FONT_DIRS = ["C:/Windows/Fonts", "/System/Library/Fonts", "/Library/Fonts", "/usr/share/fonts/truetype/dejavu",
             "/usr/share/fonts/TTF", os.path.expanduser("~/.fonts")]
VENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-color_range", "tv", "-r", str(FPS), "-movflags", "+faststart"]
# Synthesised sound effects (lavfi, no assets, no licences): short enveloped sine/noise bursts.
SFX = {"click": "aevalsrc='0.5*sin(2*PI*2300*t)*exp(-t*170)+0.25*(random(0)*2-1)*exp(-t*320)':d=0.06:s=48000",
       "key": "aevalsrc='0.28*(random(0)*2-1)*exp(-t*420)+0.12*sin(2*PI*1400*t)*exp(-t*260)':d=0.045:s=48000",
       "whoosh": "anoisesrc=d=0.6:c=pink:a=0.6:r=48000,bandpass=f=900:width_type=o:w=2,afade=t=in:d=0.28:curve=qsin,afade=t=out:st=0.28:d=0.32:curve=qsin"}


def srt_time(x):
    x = max(0.0, x)
    return f"{int(x // 3600):02d}:{int(x % 3600 // 60):02d}:{x % 60:06.3f}".replace(".", ",")


def out_size(fmt, res):
    if fmt not in SIZES or res not in SCALE:
        raise SystemExit(f"format must be one of {list(SIZES)} and resolution one of {list(SCALE)}; got {fmt!r} / {res!r}")
    w, h = SIZES[fmt]
    return int(w * SCALE[res]) // 2 * 2, int(h * SCALE[res]) // 2 * 2


def hexrgb(c, default):
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", str(c or "").strip())
    return tuple(int(m.group(1)[i:i + 2], 16) for i in (0, 2, 4)) if m else default


def font(kind, size):
    from PIL import ImageFont
    for d in FONT_DIRS:
        for f in FONTS[kind]:
            if os.path.exists(os.path.join(d, f)):
                return ImageFont.truetype(os.path.join(d, f), size)
    return ImageFont.load_default(size)


def wrap(draw, text, fnt, maxw):
    lines, cur = [], ""
    for w in str(text).split():
        t = (cur + " " + w).strip()
        if cur and draw.textlength(t, font=fnt) > maxw:
            lines.append(cur); cur = w
        else:
            cur = t
    return lines + ([cur] if cur else [])


def card_png(cfg, card, path):
    """Branded still: theme gradient, thin accent rule (or logo), large light title, softer subtitle."""
    from PIL import Image, ImageDraw
    th = cfg.get("theme", {})
    W, H = SIZES["16:9"]
    c1, c2 = hexrgb(th.get("bg1"), (12, 24, 46)), hexrgb(th.get("bg2"), (26, 46, 86))
    accent = hexrgb(th.get("accent"), (94, 160, 255))
    lin = Image.linear_gradient("L")  # diagonal gradient + faint noise so it never bands
    mask = Image.blend(lin.rotate(90).resize((W, H)), lin.resize((W, H)), 0.4)
    mask = Image.blend(mask, Image.effect_noise((W, H), 64), 0.03)
    im = Image.composite(Image.new("RGB", (W, H), c2), Image.new("RGB", (W, H), c1), mask)
    d = ImageDraw.Draw(im)
    M = 160
    ft, fs = font("light", 96), font("regular", 40)
    title = wrap(d, card.get("title", ""), ft, W - 2 * M)
    sub = wrap(d, card.get("subtitle", ""), fs, W - 2 * M)
    y = (H - (len(title) * 112 + (28 + len(sub) * 56 if sub else 0))) // 2 + 20
    lp = asset_path(cfg, card["logo"]) if card.get("logo") else None
    if lp and os.path.exists(lp):
        lg = Image.open(lp).convert("RGBA"); lg.thumbnail((360, 96))
        im.paste(lg, (M, y - 60 - lg.height), lg)
    else:
        if lp:
            print(f"  warning: logo not found: {lp}")
        d.rounded_rectangle((M, y - 44, M + 72, y - 38), 3, fill=accent)
    for ln in title:
        d.text((M - 4, y), ln, font=ft, fill=(246, 248, 252)); y += 112
    y += 28 if sub else 0
    for ln in sub:
        d.text((M, y), ln, font=fs, fill=(190, 202, 222)); y += 56
    im.save(path)


def card_clip(FF, cfg, card, path):
    card_png(cfg, card, path[:-4] + ".png")
    subprocess.run([FF, "-y", "-loglevel", "error", "-loop", "1", "-framerate", str(FPS), "-i", path[:-4] + ".png",
                    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{float(card.get('seconds', 3)):.3f}",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "aac", path], check=True)
    return path


def fit(fmt, W, H):
    """16:9 scales straight; 9:16 / 1:1 put the picture full-width over a blurred, darkened copy of itself."""
    if fmt == "16:9":
        return f"scale={W}:{H}:flags=lanczos,setsar=1"
    return (f"split[bg0][fg0];[bg0]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
            f"boxblur=24:3,eq=brightness=-0.18:saturation=0.85[bg];[fg0]scale={W}:-2:flags=lanczos[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1")


def render(FF, master, mfile, fmt, W, H, path):
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", master, "-i", mfile, "-map_metadata", "1", "-map_chapters", "1",
                    "-vf", fit(fmt, W, H), "-c:a", "copy"] + VENC + [path], check=True)


def plan(cfg, scene, FF, segs):
    """Ordered clips as (path, duration, chapter title, scene id or None, transition into it, overlap seconds)."""
    dflt, dms = cfg.get("transition", "fade"), cfg.get("transition_ms", 450)
    clips = []
    if cfg.get("intro"):
        clips.append((card_clip(FF, cfg, cfg["intro"], os.path.join(segs, "_intro.mp4")), cfg["intro"].get("title", "Intro"), None, cfg["intro"]))
    for s in cfg["scenes"]:
        clips.append((os.path.join(segs, s["id"] + ".mp4"), scene(cfg, s["id"]).get("title", s["id"]), s["id"], s))
    if cfg.get("outro"):
        clips.append((card_clip(FF, cfg, cfg["outro"], os.path.join(segs, "_outro.mp4")), cfg["outro"].get("title", "Outro"), None, cfg["outro"]))
    out = []
    for i, (p, title, sid, src) in enumerate(clips):
        d = tts.duration(FF, p)
        kind = src.get("transition", dflt) if i else "cut"
        if kind not in XFADE and kind not in ALLOWED:
            raise SystemExit(f"Unknown transition {kind!r}. Use one of: {', '.join(sorted(set(XFADE) | ALLOWED))}")
        sec = 0.0 if kind == "cut" else min(src.get("transition_ms", dms) / 1000, 0.45 * d, 0.45 * out[-1][1])
        if sec < 0.04:
            kind, sec = "cut", 0.0
        out.append((p, d, title, sid, kind, sec))
    return out


def timeline(clips):
    """Clip i starts at t_(i-1) + d_(i-1) - overlap_i. Returns (starts, total)."""
    starts, t = [], 0.0
    for i, c in enumerate(clips):
        t -= c[5] if i else 0.0
        starts.append(t); t += c[1]
    return starts, t


def sfx_events(cfg, clips, starts):
    """[(kind, seconds on the final timeline)] from events/<scene>.json plus one whoosh per transition."""
    sf, ev = cfg.get("sfx") or {}, []
    for i, (p, d, title, sid, kind, sec) in enumerate(clips):
        if sf.get("transitions", True) and kind != "cut":
            ev.append(("whoosh", max(0.0, starts[i] + sec / 2 - 0.3)))  # whoosh peaks mid-transition
        f = os.path.join(cfg["_work"], "events", f"{sid}.json")
        if not (sid and sf.get("click", True) and os.path.exists(f)):
            continue
        for e in json.load(open(f, encoding="utf-8")):
            t = starts[i] + float(e.get("t", 0))
            if e.get("type") == "click":
                ev.append(("click", t))
            elif e.get("type") == "key":
                ev.append(("key", t))
            elif e.get("type") == "type":  # a burst of soft ticks for the typing duration
                n = max(1, int(float(e.get("dur", 0.6)) / 0.085))
                ev += [("key", t + k * 0.085 + (0.012 if k % 3 == 1 else 0)) for k in range(n)]
    return [(k, t) for k, t in ev if t < starts[-1] + clips[-1][1]]


def join(cfg, FF, LEAD, scene, timings, captions):
    segs = os.path.join(cfg["_work"], "segs")
    missing = [s["id"] for s in cfg["scenes"] if not os.path.exists(os.path.join(segs, s["id"] + ".mp4"))]
    if missing:
        raise SystemExit(f"Record these scenes first: {missing}")
    out = os.path.join(cfg["_dir"], cfg.get("output", "demo.mp4")); os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    fmt, res = cfg.get("format", "16:9"), cfg.get("resolution", "1080p")
    W, H = out_size(fmt, res)
    clips = plan(cfg, scene, FF, segs)
    starts, D = timeline(clips)

    # chapters + SRT on the overlapped (shortened) timeline
    meta, srt = [";FFMETADATA1", f"title={cfg.get('title', '')}"], []
    for i, (p, d, title, sid, kind, sec) in enumerate(clips):
        end = starts[i + 1] if i + 1 < len(clips) else D
        meta += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={int(starts[i] * 1000)}", f"END={int(end * 1000)}", f"title={title}"]
        if sid and os.path.exists(os.path.join(cfg["_work"], "audio", sid + ".json")):
            text, st, en = timings(cfg, sid)
            for a, b, txt in captions(cfg, text, st, en):
                srt.append(f"{len(srt) + 1}\n{srt_time(starts[i] + LEAD + a)} --> {srt_time(starts[i] + LEAD + b)}\n{txt}\n")
    mfile = os.path.join(segs, "chapters.txt"); open(mfile, "w", encoding="utf-8").write("\n".join(meta) + "\n")

    # graph: normalise each clip to exactly d seconds, then chain xfade + acrossfade (concat for cuts)
    inputs, g = [], []
    for i, (p, d, *_r) in enumerate(clips):
        inputs += ["-i", p]
        g.append(f"[{i}:v]scale=1920:1080:out_range=tv,setsar=1,format=yuv420p,tpad=stop_mode=clone:stop_duration=2,trim=end={d:.3f},setpts=PTS-STARTPTS,fps={FPS},settb=AVTB[v{i}]")
        g.append(f"[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo,apad=whole_dur={d:.3f},atrim=end={d:.3f},asetpts=PTS-STARTPTS[a{i}]")
    va, aa = "v0", "a0"
    for i in range(1, len(clips)):
        kind, sec = clips[i][4], clips[i][5]
        if kind == "cut":
            g += [f"[{va}][v{i}]concat=n=2:v=1:a=0[vx{i}]", f"[{aa}][a{i}]concat=n=2:v=0:a=1[ax{i}]"]
        else:
            g += [f"[{va}][v{i}]xfade=transition={XFADE.get(kind, kind)}:duration={sec:.3f}:offset={starts[i]:.3f}[vx{i}]",
                  f"[{aa}][a{i}]acrossfade=d={sec:.3f}:c1=tri:c2=tri[ax{i}]"]
        va, aa = f"vx{i}", f"ax{i}"
    g.append(f"[{va}]fade=in:st=0:d=0.5,fade=out:st={max(0, D - 0.8):.3f}:d=0.8[vm]")
    g.append(f"[{aa}]afade=in:st=0:d=0.3,afade=out:st={max(0, D - 0.8):.3f}:d=0.8[voice]")
    buses = ["voice"]

    mus = cfg.get("music")
    if mus:
        mf = asset_path(cfg, mus["file"])
        if not os.path.exists(mf):
            raise SystemExit(f"music file not found: {mf}")
        k = inputs.count("-i"); inputs += ["-stream_loop", "-1", "-i", mf]
        g.append(f"[{k}:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=end={D:.3f},asetpts=PTS-STARTPTS,"
                 f"volume={float(mus.get('volume', 0.12))},afade=in:st=0:d=1.5,afade=out:st={max(0, D - 2.5):.3f}:d=2.5[bed]")
        if mus.get("duck", True):  # voice is the sidechain: the bed dips whenever someone speaks
            g += ["[voice]asplit[vo][sc]", "[bed][sc]sidechaincompress=threshold=0.02:ratio=10:attack=15:release=400[bd]"]
            buses = ["vo", "bd"]
        else:
            buses.append("bed")

    sf = cfg.get("sfx")
    ev = sfx_events(cfg, clips, starts) if sf else []
    if ev:
        sources = {}
        for kind in sorted({k for k, t in ev}):
            f = sf.get(f"{kind}_file")
            sources[kind] = inputs.count("-i")
            inputs += ["-i", asset_path(cfg, f, must_exist=True)] if f else ["-f", "lavfi", "-i", SFX[kind]]
        parts = []
        for kind, idx in sources.items():
            ts = [t for k, t in ev if k == kind]
            g.append(f"[{idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit={len(ts)}" + "".join(f"[{kind}{j}]" for j in range(len(ts))))
            for j, t in enumerate(ts):
                g.append(f"[{kind}{j}]adelay={int(t * 1000)}:all=1[{kind}d{j}]"); parts.append(f"[{kind}d{j}]")
        g.append("".join(parts) + f"amix=inputs={len(parts)}:normalize=0:duration=longest,volume={float(sf.get('volume', 0.35))},"
                 f"apad=whole_dur={D:.3f},atrim=end={D:.3f}[fx]")
        buses.append("fx")

    if len(buses) > 1:
        g.append("".join(f"[{b}]" for b in buses) + f"amix=inputs={len(buses)}:duration=first:normalize=0[mix]")
        buses = ["mix"]
    g.append(f"[{buses[0]}]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[am]")

    ci = inputs.count("-i"); inputs += ["-i", mfile]
    master = out if (fmt, res) == ("16:9", "1080p") else os.path.join(segs, "_master.mp4")
    graph = ";".join(g)
    if len(graph) > 6000:  # Windows command-line limit: pass the graph as a file
        open(os.path.join(segs, "filter.txt"), "w", encoding="utf-8").write(graph)
        fc = ["-/filter_complex", os.path.join(segs, "filter.txt")]
    else:
        fc = ["-filter_complex", graph]
    subprocess.run([FF, "-y", "-loglevel", "error"] + inputs + fc + ["-map", "[vm]", "-map", "[am]",
                    "-map_metadata", str(ci), "-map_chapters", str(ci), "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
                   + VENC + [master], check=True)
    if master != out:
        render(FF, master, mfile, fmt, W, H, out)

    def write_srt(path):
        if srt:
            open(os.path.splitext(path)[0] + ".srt", "w", encoding="utf-8").write("\n".join(srt))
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
            render(FF, master, mfile, x, *out_size(x, res), p)
            write_srt(p)
        else:
            print(f"  skipped also_export entry {x!r} (use 16:9, 9:16, 1:1 or gif, other than the main format)")
            continue
        extras.append(os.path.basename(p))

    kinds = sorted({c[4] for c in clips[1:]})
    print(f"{out}  {int(D // 60)}:{D % 60:04.1f}  {W}x{H}  {os.path.getsize(out) / 1048576:.1f} MB  "
          f"({len(clips)} chapters, transitions: {', '.join(kinds) or 'none'}{', music' if mus else ''}"
          f"{f', {len(ev)} sfx' if ev else ''}, -16 LUFS)" + (f"  + {', '.join(extras)}" if extras else ""))
