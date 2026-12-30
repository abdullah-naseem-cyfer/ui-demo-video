"""QC gate: measure a finished demo video against the v3 craft rules. Exit 1 on any FAIL.

  python review.py <storyboard.json> [--video path.mp4] [--no-sheets]

Reads the joined MP4 (storyboard "output") and its work files (.demo-work/<stem>/): timeline.json when assemble.py
wrote one, otherwise segs/chapters.txt plus audio/<scene>.json. Writes .demo-work/<stem>/qc/: report.json, contact
sheets every 0.5 s, a strip of frames at -0.5/0/+0.5 s around every seam, and rubric.md for a vision critic.
Thresholds come from references/qc.md and can be overridden per storyboard with a top-level "qc" object.
Rules and fixes: references/qc.md.
"""
import math, json, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from safepath import asset_path  # noqa: E402
SCENE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
KNOWN_SPECIAL = {"_intro", "_outro", "_credits"}

DEFAULTS = {
    "dead_air_s": 0.8,        # quiet run inside a scene
    "quiet_lu": 10,           # "quiet" = momentary loudness this far under the voice level
    "seam_lu": 6,             # seam hole = momentary loudness this far under the voice level ...
    "seam_flow_s": 0.6,       # ... for longer than this at an in-flow seam (scene "gap" <= 0.5)
    "seam_section_s": 1.0,    # ... or this at a section change
    "voice_late_ms": 150,     # first word after a cut, later than the cut by more than this
    "freeze_s": 3.0,          # picture identical for longer than this (a 1-2 s hold on a result is good pacing)
    "lufs": -16.0, "lufs_tol": 1.0, "true_peak": -1.5,
    "side_mid_db": 20,        # side channel no more than this under mid (mono check)
    "max_overlays": 3,
    "max_effects": 2,         # tilt, lift, kinetic type, stings, pulses: for one hero moment, not every scene
    "hero_max": 0.45,         # aim: hero scene starts before this fraction of the runtime (advice past it)
    "hero_fail": 0.50,        # ... and fails past this one
    "lead": 0.5,              # narration lead inside a clip when no timeline.json (demo.py LEAD)
}
SHOWY_VERBS = {"tilt", "lift", "type", "kinetic", "sting", "pulse"}
OVERLAY_VERBS = {"box", "callout", "circle", "highlight", "spotlight", "underline", "tag", "chip", "lower", "note", "arrow"}


def ff():
    return __import__("imageio_ffmpeg").get_ffmpeg_exe()


def run(args, text=True):
    return subprocess.run([ff(), "-hide_banner", "-nostdin", *args], capture_output=True, text=text, errors="replace" if text else None)


# ---------- scene timeline ----------
def load_timeline(cfg, work, total, lead):
    """[{id, title, start, dur, voice: [[s, e], ...]}] on the final timeline."""
    tj = os.path.join(work, "timeline.json")
    if os.path.exists(tj):
        known = {s["id"] for s in cfg["scenes"]} | KNOWN_SPECIAL
        tl = [t for t in json.load(open(tj, encoding="utf-8")) if isinstance(t, dict) and t.get("id") in known]
        titles = {s["id"]: s.get("title", s["id"]) for s in cfg["scenes"]}
        for t in tl:
            t.setdefault("title", titles.get(t["id"], t["id"]))
        return tl, "timeline.json"
    chap = os.path.join(work, "segs", "chapters.txt")
    if not os.path.exists(chap):
        raise SystemExit(f"no timeline.json or segs/chapters.txt in {work}: join the video first")
    txt = open(chap, encoding="utf-8").read()
    marks = re.findall(r"START=(\d+)\s+END=(\d+)\s+title=(.*)", txt)
    by_title = {s.get("title"): s["id"] for s in cfg["scenes"]}
    tl = []
    for a, b, title in marks:
        sid = by_title.get(title.strip(), "_" + re.sub(r"\W+", "-", title.strip().lower()))
        start, end = int(a) / 1000, int(b) / 1000
        tl.append({"id": sid, "title": title.strip(), "start": start, "dur": end - start,
                   "voice": [[start + x, start + y] for x, y in voice_runs(work, sid, lead)]})
    return tl, "chapters.txt + audio/*.json"


def voice_runs(work, sid, lead, gap=0.25):
    f = os.path.join(work, "audio", sid + ".json")
    if not os.path.exists(f):
        return []
    m = json.load(open(f, encoding="utf-8"))
    out = []
    for ch, a, b in zip(m["text"], m["start"], m["end"]):
        if ch.isspace() or not ch.isalnum():
            continue
        a, b = lead + a, lead + max(a, b)
        if out and a - out[-1][1] < gap:
            out[-1][1] = b
        else:
            out.append([a, b])
    return out


# ---------- measurements ----------
def probe(video):
    err = run(["-i", video]).stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err).groups()
    vs = re.search(r"Video: .*", err).group(0)
    fps = re.search(r"([\d.]+) fps", vs)
    return int(h) * 3600 + int(m) * 60 + float(s), vs, float(fps.group(1)) if fps else 0.0


def loudness(video):
    """Momentary loudness series [(centre_s, M)], integrated, LRA and true peak (decoded from the AAC: post-encode)."""
    err = run(["-i", video, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    series = [(float(t) - 0.2, float(m)) for t, m in re.findall(r"t:\s*([\d.]+)\s+TARGET:.*?M:\s*(-?[\d.]+)", err)]
    summ = err[err.rfind("Summary:"):]
    I = float(re.search(r"I:\s+(-?[\d.]+) LUFS", summ).group(1))
    lra = float(re.search(r"LRA:\s+(-?[\d.]+) LU", summ).group(1))
    tp = float(re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", summ).group(1).replace("-inf", "-99"))
    return series, I, lra, tp


def side_mid(video):
    import numpy as np
    pcm = subprocess.run([ff(), "-v", "error", "-i", video, "-vn", "-ac", "2", "-ar", "24000", "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(pcm, dtype=np.float32).reshape(-1, 2)
    db = lambda v: float(20 * np.log10(np.sqrt(np.mean(v ** 2)) + 1e-9))
    return db((x[:, 0] + x[:, 1]) / 2), db((x[:, 0] - x[:, 1]) / 2)


def freezes(video, d):
    d = float(d)  # numeric only: it goes into an ffmpeg filter
    err = run(["-i", video, "-an", "-vf", f"scale=640:-2,freezedetect=n=0.001:d={d}", "-f", "null", "-"]).stderr
    st = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", err)]
    en = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", err)]
    return [(a, en[i] if i < len(en) else None) for i, a in enumerate(st)]


def runs_below(series, thr, t0, t1):
    """Contiguous runs [(a, b)] of the momentary series below thr, clipped to [t0, t1]."""
    out, cur = [], None
    for t, m in series:
        if t < t0 or t > t1:
            continue
        if m < thr:
            cur = [t, t] if cur is None else [cur[0], t]
        elif cur:
            out.append(tuple(cur)); cur = None
    if cur:
        out.append(tuple(cur))
    return [(a, b + 0.1) for a, b in out]  # each sample covers its 100 ms step


def banding(video, t):
    """Heuristic: in smooth background rows, a dithered gradient changes level every few px; a banded one holds a level
    for long runs then steps by 1. Returns the median flat-run length (px at 1080p) over smooth rows, or None."""
    import numpy as np
    raw = subprocess.run([ff(), "-v", "error", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-vf", "scale=1920:1080,format=gray",
                          "-f", "rawvideo", "-"], capture_output=True).stdout
    if len(raw) < 1920 * 1080:
        return None
    g = np.frombuffer(raw, dtype=np.uint8).reshape(1080, 1920).astype(int)
    lens = []
    for y in range(0, 1080, 24):
        row = g[y]
        for x0 in range(0, 1920 - 480, 480):
            seg = row[x0:x0 + 480]
            d = np.diff(seg)
            if np.abs(d).max() > 1 or seg.max() - seg.min() < 3:
                continue  # not a smooth gradient (content edge, or flat)
            steps = np.flatnonzero(d)
            if len(steps) > 1:
                lens.append(float(np.median(np.diff(steps))))
    return float(np.median(lens)) if len(lens) >= 6 else None


# ---------- overlays (estimated from cues when no overlay events exist) ----------
def overlay_estimate(cfg):
    base = 1 if cfg.get("captions", "burn") in ("burn", True) else 0  # chips are tracked per scene, like tags
    worst = (base, None)
    for s in cfg["scenes"]:
        n0 = base + (1 if s.get("lower") else 0)
        active = set()  # a second tag replaces the first, so count kinds on screen, not calls
        for a in s.get("setup", []):  # what the scene opens with (a chip, a tag)
            if isinstance(a, dict):
                for v in OVERLAY_VERBS & set(a):
                    (active.discard if a[v] in (None, False) else active.add)(v)
        n = n0 + len(active)
        if n > worst[0]:
            worst = (n, s["id"])
        for cue in s.get("cues", []):
            acts = cue[1:] if isinstance(cue, list) else [cue]
            flat = []
            for a in acts:
                flat += a if isinstance(a, list) else [a]
            for a in flat:
                if not isinstance(a, dict):
                    continue
                if "annotate" in a and a["annotate"] is None:
                    active -= {"box", "circle", "arrow", "underline", "highlight", "callout", "spotlight", "note"}
                for v in OVERLAY_VERBS & set(a):
                    (active.discard if a[v] is None else active.add)(v)
                n = n0 + len(active)
                if n > worst[0]:
                    worst = (n, s["id"])
    return worst


# ---------- packs for the vision critic ----------
def sheets(video, out, seams, total):
    from PIL import Image, ImageDraw
    for f in os.listdir(out):
        if f.endswith(".jpg"):
            os.remove(os.path.join(out, f))
    run(["-y", "-i", video, "-an", "-vf", "fps=2,scale=320:-2,tile=6x5:padding=4:margin=4", "-q:v", "4", os.path.join(out, "sheet_%02d.jpg")])
    for k, s in enumerate(seams):
        ims = []
        for dt in (-0.5, 0.0, 0.5):
            t = min(max(0.0, s + dt), total - 0.05)
            p = os.path.join(out, f"_f.jpg")
            run(["-y", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1", "-vf", "scale=640:-2", p])
            im = Image.open(p).convert("RGB"); ImageDraw.Draw(im).text((10, 8), f"{t:.2f}s ({dt:+.1f})", fill=(255, 255, 0))
            ims.append(im)
        strip = Image.new("RGB", (sum(i.width for i in ims) + 8 * 4, ims[0].height + 8), (0, 0, 0))
        x = 8
        for im in ims:
            strip.paste(im, (x, 4)); x += im.width + 8
        strip.save(os.path.join(out, f"seam_{k + 1:02d}_{s:06.2f}.jpg"), quality=85)
    if os.path.exists(os.path.join(out, "_f.jpg")):
        os.remove(os.path.join(out, "_f.jpg"))


RUBRIC = """# Vision critic rubric ({title})

You are a senior motion-design reviewer. You have NOT seen the storyboard; judge only what is on screen.
Files: `sheet_NN.jpg` (contact sheets, one frame every 0.5 s, 30 per sheet, left-to-right then down, sheet 1 starts at
0.0 s), `seam_NN_<t>.jpg` (frames at -0.5 / 0 / +0.5 s around each scene change), `captions.srt` (what the voice says,
with times) and `report.json` (the measured gate).
Runtime {total:.1f} s. Seams at: {seams}.

Score each 1-5 (5 = a production team made it) and give timestamps for every defect:
1. **Legibility of the product**: is the UI large enough to read on a phone (body text cap height >= 14 px at 1080p)?
2. **Shown, not told**: for every caption line, is the thing it names fully on screen, unobstructed and flat, and held
   for at least 1 s before the next cut? A claim the picture never shows is the worst defect in a demo.
3. **Seams**: hard, intentional cuts? Any double exposure (two layouts both above ~20% opacity), flash or mush?
4. **Clutter**: captions, chips, labels or tags covering the focus target; more than 3 overlays at once.
5. **Restraint**: any angle, tilt, lift, zoom, pulse or sound that does not help the viewer read the UI? Count them;
   more than two in a short film is a defect. Plain, flat, readable is the professional default.
6. **Framing**: is the camera on the thing the narration names? Any clipped field, cropped column, empty panel?
7. **Typography and colour**: weight >= 600 for titles and numbers, no thin type, no banding in gradients, palette coherent.
8. **Pace**: does every beat hold long enough to read, or does it cut before the result settles? Calm beats rushed.

Reply with JSON only:
{{"scores": {{"legibility": n, "shown": n, "seams": n, "clutter": n, "restraint": n, "framing": n, "type_colour": n, "pace": n}},
 "defects": [{{"t": seconds, "rule": "...", "what": "...", "fix": "..."}}], "verdict": "ship | fix | redo"}}
Do not award 5 to anything you would not put in a launch video. Measured FAILs in report.json are facts; do not argue them.
"""


# ---------- gate ----------
def main():
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    sb = os.path.abspath(a[0])
    cfg = json.load(open(sb, encoding="utf-8"))
    d = os.path.dirname(sb)
    cfg["_dir"] = d
    bad = [s.get("id") for s in cfg.get("scenes", []) if not isinstance(s.get("id"), str) or not SCENE_ID.fullmatch(s["id"])]
    if bad:
        raise SystemExit(f"scene ids must match {SCENE_ID.pattern}: {bad}")
    work = os.path.join(d, ".demo-work", os.path.splitext(os.path.basename(sb))[0])
    # The storyboard's output must stay inside its folder; only an explicit --video may name a file elsewhere.
    video = a[a.index("--video") + 1] if "--video" in a else asset_path(cfg, cfg.get("output", "demo.mp4"))
    if not os.path.exists(video):
        raise SystemExit(f"video not found: {video}")
    over = cfg.get("qc") or {}
    bad = [k for k, v in over.items() if k not in DEFAULTS or isinstance(v, bool) != isinstance(DEFAULTS[k], bool)
           or (isinstance(DEFAULTS[k], (int, float)) and not isinstance(DEFAULTS[k], bool) and not (isinstance(v, (int, float)) and math.isfinite(v) and v >= 0))]
    if bad:
        raise SystemExit(f"qc overrides must be known numeric thresholds: {bad}")
    q = {**DEFAULTS, **over}
    total, vstream, fps = probe(video)
    tl, tl_src = load_timeline(cfg, work, total, q["lead"])
    series, I, lra, tp = loudness(video)
    voiced = [m for t, m in series if any(s <= t <= e for x in tl for s, e in x["voice"])]
    vref = sorted(voiced)[len(voiced) // 2] if voiced else I
    results = []  # (rule, ok | None for skip, detail lines)

    def add(rule, ok, lines):
        results.append((rule, ok, lines))

    def status(r, ok):
        return "WARN" if ok == "warn" else "SKIP" if ok is None else "PASS" if ok else "WARN" if "advisory" in r else "FAIL"

    gaps = {s["id"]: s.get("gap") for s in cfg["scenes"]}
    seams = [x["start"] for x in tl[1:]]

    # 1 + 2: dead air inside scenes, holes at seams
    dead, holes, seam_rows = [], [], []
    for k in range(1, len(tl)):
        prev, nxt, s = tl[k - 1], tl[k], tl[k]["start"]
        both = prev["voice"] and nxt["voice"]
        flow = gaps.get(nxt["id"]) is not None and gaps[nxt["id"]] <= 0.5
        lim = q["seam_flow_s"] if flow else q["seam_section_s"]
        if cfg.get("pace", "calm") == "calm":  # calm leaves 0.6 s / 1.0 s of silence on purpose; a hole is beyond that
            lim += 0.3
        hole = [r for r in runs_below(series, vref - q["seam_lu"], s - 2.0, s + 2.0) if r[0] <= s + 0.3 and r[1] >= s - 0.3]
        hlen = max((b - a_ for a_, b in hole), default=0.0)
        row = [f"{m:5.0f}" for t, m in series if s - 1.2 <= t <= s + 1.2][::2]
        seam_rows.append(f"seam {s:6.2f} {'flow' if flow else 'sect'} hole {hlen:4.2f}s  M: {' '.join(row)}")
        if both and hlen > lim:
            holes.append(f"{s:6.2f}s  {prev['id']} -> {nxt['id']}: {hlen:.2f} s more than {q['seam_lu']} LU under voice (limit {lim} s)")
    for x in tl:
        if not x["voice"]:
            continue
        a0, b0 = x["start"] + 0.3, x["voice"][-1][1]
        for r0, r1 in runs_below(series, vref - q["quiet_lu"], a0, b0):
            if r1 - r0 > q["dead_air_s"]:
                dead.append(f"{r0:6.2f}-{r1:6.2f}s in {x['id']}: {r1 - r0:.2f} s quiet (< {vref - q['quiet_lu']:.0f} LUFS momentary)")
    add("dead air inside a scene", not dead, dead)
    add("seam holes", not holes, holes + ["  " + r for r in seam_rows])

    # 3: voice late after a cut
    late, sync = [], []
    scenes = {x["id"]: x for x in cfg["scenes"]}
    for k in range(1, len(tl)):
        nxt = tl[k]
        if not nxt["voice"]:
            continue
        dt = (nxt["voice"][0][0] - nxt["start"]) * 1000
        sync.append(f"  {nxt['start']:6.2f}s -> {nxt['id']}: voice {'leads' if dt < 0 else 'trails'} picture by {abs(dt):.0f} ms")
        # Count from the middle of a wipe/dip (the picture is mid-change before that), from the end of
        # an L-cut voice still running over the cut, and let the declared hero keep its deliberate beat.
        sc = scenes.get(nxt["id"], {})
        tr = sc.get("transition", cfg.get("transition", "cut"))
        half = 0 if tr in (None, "cut") else float(sc.get("transition_ms", cfg.get("transition_ms", 500))) / 2
        prev_end = max((e for _, e in tl[k - 1]["voice"]), default=0) if tl[k - 1]["voice"] else 0
        ref = max(nxt["start"] * 1000 + half, prev_end * 1000)
        if nxt["id"] != cfg.get("hero") and nxt["voice"][0][0] * 1000 - ref > q["voice_late_ms"]:
            late.append(f"{nxt['start']:6.2f}s  {nxt['id']}: first word {dt:.0f} ms after the cut (limit {q['voice_late_ms']} ms)")
    add("voice late after a cut", not late, late + sync)

    # 4: frozen picture (outro and credit cards are meant to hold, so only the scenes count)
    ids = {x["id"] for x in cfg["scenes"]}
    content_end = max((x["start"] + x["dur"] for x in tl if x["id"] in ids), default=total)
    fz = [f"{s:6.2f}-{(e if e else total):6.2f}s frozen {((e or total) - s):.2f} s" for s, e in freezes(video, q["freeze_s"])
          if s < content_end - 1.0]
    add("frozen picture", not fz, fz)

    # 5: loudness
    lo = []
    if abs(I - q["lufs"]) > q["lufs_tol"]:
        lo.append(f"integrated {I:.1f} LUFS, target {q['lufs']} +/- {q['lufs_tol']}")
    if tp > q["true_peak"]:
        lo.append(f"true peak {tp:.1f} dBTP (after AAC), limit {q['true_peak']}")
    add("loudness and true peak", not lo, lo or [f"integrated {I:.1f} LUFS, true peak {tp:.1f} dBTP, LRA {lra:.1f} LU"])

    # 6: mono
    mid, side = side_mid(video)
    # A voice-only mix is centred by design; width only matters once a music bed is in.
    add("stereo image (not mono)", (side - mid >= -q["side_mid_db"]) if cfg.get("music") else None,
        [f"mid {mid:.1f} dB, side {side:.1f} dB ({side - mid:.1f} dB apart, limit {q['side_mid_db']})"]
        + ([] if cfg.get("music") else ["no music bed: voice is centred by design, not checked"]))

    # 7: colour tags
    cm = re.search(r"yuv\w*\((?:tv|pc), ([^,)]+)", vstream)
    tags = cm.group(1).split("/") if cm else ["untagged"]
    add("colour tagged BT.709", all(t == "bt709" for t in tags), [f"stream: {vstream[:120]}"])

    # 8: caption over focus target (needs focus rects in events/*.json: {"t", "type": "focus", "rect": [x, y, w, h] 0..1})
    if cfg.get("captions", "burn") == "soft":
        add("caption over focus target", True, ["captions soft: none burned"])
    else:
        hits, have = [], False
        band = 1 - float(q.get("caption_band", 0.16))
        for x in tl:
            f = os.path.join(work, "events", x["id"] + ".json")
            for e in json.load(open(f, encoding="utf-8")) if os.path.exists(f) else []:
                if e.get("type") == "focus" and e.get("rect"):
                    have = True
                    rx, ry, rw, rh = e["rect"]
                    t = x["start"] + e["t"]
                    if ry + rh > band and any(s <= t <= en for s, en in x["voice"]):
                        hits.append(f"{t:6.2f}s {x['id']}: focus rect bottom {ry + rh:.2f} inside caption band (> {band:.2f})")
        add("caption over focus target", (not hits) if have else None, hits if have else ["no focus rects in events/*.json"])

    # 9: overlays at once
    n, where = overlay_estimate(cfg)
    add("overlays at once", n <= q["max_overlays"], [f"up to {n} at once in scene {where!r} (estimated from cues, captions and chips; limit {q['max_overlays']})"])

    # 9b: effects budget. Each of these is a "look at me" moment; spent everywhere they stop meaning anything
    # and pull the eye off the UI the voice is describing.
    used = []
    def walk(x, sid):
        if isinstance(x, list):
            for y in x: walk(y, sid)
        elif isinstance(x, dict):
            for v in SHOWY_VERBS & set(x):
                if x[v] is not None and not (v == "type" and isinstance(x[v], list)):
                    used.append(f"{sid}: {v}")
    for sc in cfg["scenes"]:
        walk(sc.get("setup", []), sc["id"]); walk([c[1:] for c in sc.get("cues", [])], sc["id"])
        if sc.get("sting"): used.append(f"{sc['id']}: sting")
    add("effects budget", len(used) <= q["max_effects"],
        [f"{len(used)} used (limit {q['max_effects']}): " + (", ".join(used) or "none")])

    # 10: hero placement
    hero = cfg.get("hero")
    hx = next((x for x in tl if x["id"] == hero), None)
    if hx:
        f = hx["start"] / total  # a story heuristic: past hero_max it is advice, past hero_fail the payoff is too late
        add("hero placement", True if f <= q["hero_max"] else ("warn" if f <= q["hero_fail"] else False),
            [f"hero {hero!r} at {hx['start']:.1f} s = {f:.0%} of {total:.1f} s (aim <= {q['hero_max']:.0%}, fail > {q['hero_fail']:.0%})"])
    else:
        add("hero placement", None, ["no \"hero\" scene marked in the storyboard"])

    # 11: banding (advisory)
    bd = [(t, banding(video, t)) for t in (0.6, 2.0, 3.5)]
    worst = max((v for t, v in bd if v), default=None)
    add("gradient banding (advisory)", None if worst is None else worst < 24,
        [f"median flat run {v:.0f} px at {t:.1f} s" if v else f"no smooth gradient at {t:.1f} s" for t, v in bd])

    # info: shot rhythm
    durs = [x["dur"] for x in tl]
    mean = sum(durs) / len(durs)
    sd = (sum((v - mean) ** 2 for v in durs) / len(durs)) ** 0.5

    # packs
    out = os.path.join(work, "qc"); os.makedirs(out, exist_ok=True)
    if "--no-sheets" not in a:
        sheets(video, out, seams, total)
    srt = os.path.splitext(video)[0] + ".srt"
    if os.path.exists(srt):
        shutil.copyfile(srt, os.path.join(out, "captions.srt"))
    open(os.path.join(out, "rubric.md"), "w", encoding="utf-8").write(
        RUBRIC.format(title=re.sub(r"[^\w .,:;()&'/-]", "", " ".join(str(cfg.get("title", "")).split()))[:120], total=total, seams=", ".join(f"{s:.2f}" for s in seams)))
    json.dump({"video": video, "duration": total, "fps": fps, "timeline_source": tl_src, "voice_ref_lufs": vref,
               "integrated": I, "true_peak": tp, "lra": lra, "mid_db": mid, "side_db": side,
               "rules": [{"rule": r, "status": status(r, ok), "detail": ln} for r, ok, ln in results]},
              open(os.path.join(out, "report.json"), "w", encoding="utf-8"), indent=1)

    print(f"{os.path.basename(video)}  {total:.1f} s  {fps:g} fps  timeline from {tl_src}  voice level {vref:.1f} LUFS")
    print(f"shots: {len(durs)}, mean {mean:.1f} s, sd {sd:.1f} s ({sd / mean:.0%} of mean)")
    for r, ok, ln in results:
        print(f"{status(r, ok)}  {r}")
        for l in ln:
            print(f"      {l}")
    fails = sum(1 for r, ok, ln in results if status(r, ok) == "FAIL")
    print(f"\n{'FAIL' if fails else 'PASS'}: {fails} rule(s) failed. Packs for the vision critic: {out}")
    sys.exit(1 if fails else 0)


def selftest():
    ser = [(i / 10, -15.0 if i < 10 or i >= 25 else -30.0) for i in range(40)]
    assert runs_below(ser, -21, 0, 4) == [(1.0, 2.5)], runs_below(ser, -21, 0, 4)
    assert runs_below(ser, -21, 2.0, 4) == [(2.0, 2.5)]
    print("selftest ok")


if __name__ == "__main__":
    selftest() if sys.argv[1:] == ["--selftest"] else main()
