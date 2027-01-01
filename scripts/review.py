"""QC gate: measure a finished demo video against the v3 craft rules, then require an independent critic's verdict.

Exit codes: 0 = everything passed, critic included. 1 = a rule failed (or bad input). 2 = the measured gate passed but
qc/critic.json is missing or older than the video, so the film is not approved yet.

  python review.py <storyboard.json> [--video path.mp4] [--no-sheets]

Reads the joined MP4 (storyboard "output") and its work files (.demo-work/<stem>/): timeline.json when assemble.py
wrote one, otherwise segs/chapters.txt plus audio/<scene>.json. Writes .demo-work/<stem>/qc/: report.json, contact
sheets every 0.5 s, a strip of frames at -0.5/0/+0.5 s around every seam, and rubric.md for a vision critic.
Thresholds come from references/qc.md and can be overridden per storyboard with a top-level "qc" object.
Rules and fixes: references/qc.md.
"""
import math, json, os, re, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spend  # noqa: E402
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
    "caption_band": 0.16,     # bottom fraction of the frame the burned caption owns
    "clip_s": 0.5,            # sliced text counts once a framing holds it this long
    "min_scene_s": 3.0,       # a narrated app or diagram scene needs at least this much picture
    "result_hold_s": 1.0,     # picture after a scene's last click/key/typing
    "counter_lag_s": 1.0,     # an on-screen click count may lead or trail its click by this much
    "max_framing_changes": 2, # camera moves inside one scene
    "lead": 0.5,              # narration lead inside a clip when no timeline.json (demo.py LEAD)
}
SHOWY_VERBS = {"tilt", "lift", "type", "kinetic", "sting", "pulse"}
OVERLAY_VERBS = {"box", "callout", "circle", "highlight", "spotlight", "underline", "tag", "counter", "chip", "lower", "note", "arrow"}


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
            if "head" not in t:  # written before assemble.py recorded the head trim: recover it from the voice
                rec = voice_runs(work, t["id"], lead)
                t["head"] = max(0.0, t["start"] - t["voice"][0][0] + rec[0][0]) if rec and t.get("voice") else 0.0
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


def film(x, t):
    """Scene-recording seconds -> film seconds (join trims `head` s off the front of the recording)."""
    return x["start"] + t - x.get("head", 0.0)


def load_events(work, sid):
    f = os.path.join(work, "events", sid + ".json")
    return json.load(open(f, encoding="utf-8")) if os.path.exists(f) else None


def cue_seconds(work, sid, at, lead):
    """When a cue's phrase is spoken, in scene-recording seconds; None when it cannot be placed."""
    if isinstance(at, (int, float)):
        return lead + at
    f = os.path.join(work, "audio", sid + ".json")
    if not os.path.exists(f):
        return None
    m, (phrase, occ), i = json.load(open(f, encoding="utf-8")), (at if isinstance(at, list) else (at, 1)), -1
    for _ in range(occ):
        i = m["text"].find(phrase, i + 1)
    return lead + m["start"][i] if i >= 0 else None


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


# ---------- picture rules (storyboard + events/<scene>.json) ----------
HIDDEN_ACTION = re.compile(r"\.click\(|\.value\s*=(?!=)|dispatchEvent|\.(?:requestS|s)ubmit\(")
CLICK_CLAIM = re.compile(r"(\d+)\s*clicks?\b|\bclicks?\b\D{0,3}(\d+)", re.I)


def actions(x):
    """Every action dict in a setup/cue entry, however the groups are nested."""
    if isinstance(x, list):
        for y in x:
            yield from actions(y)
    elif isinstance(x, dict):
        yield x


def claimed(v):
    """The click count an on-screen tag or counter states, or None."""
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, int):
        return v
    m = CLICK_CLAIM.search(" ".join(str(y) for y in v.values()) if isinstance(v, dict) else str(v))
    return int(m[1] or m[2]) if m else None


def layer(sc):
    """What a scene opens on: "app" (also behind a split diagram), "diagram" or "card" (cards, type, stills, clips)."""
    now = "app"
    for a in actions(sc.get("setup", [])):
        if "go" in a or a.get("show") == "app":
            now = "app"
        elif a.get("diagram"):
            now = "app" if a.get("split") else "diagram"
        elif a.get("card") or a.get("image") or a.get("clip") or a.get("kinetic") or isinstance(a.get("type"), dict):
            now = "card"
    return now


def picture_rules(cfg, tl, events, q, when):
    """[(rule, ok, lines)]. events: {scene id: list, or None when never recorded}; when(sid, cue) -> recording seconds."""
    scs, at = cfg["scenes"], {x["id"]: x for x in tl}
    idx = {s["id"]: i for i, s in enumerate(scs)}
    out = []

    def seen(kind):  # an event type nobody emitted proves nothing: SKIP, never PASS
        return any(e.get("type") in (kind, "watch") for ev in events.values() for e in ev or [])

    def shown(x, kind):
        lo = x.get("head", 0.0)
        return [e for e in events.get(x["id"]) or [] if e.get("type") == kind and lo <= e["t"] <= lo + x["dur"]]

    def tc(sid, t):
        return f"{film(at[sid], t):6.2f}s" if sid in at and t is not None else "    ?s "

    # sliced text: a text stays sliced until the framing changes or a later sample no longer lists it
    bad = []
    for x in tl:
        lo, active = x.get("head", 0.0), {}
        hi = lo + x["dur"]

        def close(text, end):
            t0 = max(active.pop(text), lo)
            if min(end, hi) - t0 >= q["clip_s"]:
                bad.append(f"{film(x, t0):6.2f}s {x['id']}: {text!r} cut by the frame edge for {min(end, hi) - t0:.1f} s. "
                           "Frame the whole row or panel, or use a wider shot")
        for e in sorted(events.get(x["id"]) or [], key=lambda e: e["t"]):
            if e.get("type") not in ("clip", "shot"):
                continue
            keep = e.get("texts") or [] if e["type"] == "clip" else [k for k, t in active.items() if e["t"] - t <= 0.05]
            for text in [k for k in active if k not in keep]:
                close(text, e["t"])
            if e["type"] == "clip":
                for text in keep:
                    active.setdefault(text, e["t"])
        for text in list(active):
            close(text, hi)
    out.append(("sliced text", not bad if seen("clip") else None, bad if seen("clip") else ["no clip events in events/*.json"]))

    bad = [f"{film(x, e['t']):6.2f}s {x['id']}: an annotation outlived its target. Clear it ({{\"annotate\": null}}) before the target goes"
           for x in tl for e in shown(x, "orphan")]
    out.append(("orphan annotation", not bad if seen("orphan") else None, bad if seen("orphan") else ["no orphan events in events/*.json"]))

    bad = []
    for sc in scs:
        for cue in sc.get("cues", []):
            for a in actions(cue[1:]):
                m = HIDDEN_ACTION.search(str(a.get("js") or ""))
                if m:
                    bad.append(f"{tc(sc['id'], when(sc['id'], cue[0]))} {sc['id']}: js does {m[0]!r} with no visible cursor. "
                               "Use moveclick/type so the viewer sees it, or move it to setup")
    bad += [f"{film(x, e['t']):6.2f}s {x['id']}: a click lands {e.get('n', '?')} px away from the cursor. Let the cursor arrive first (moveclick)"
            for x in tl for e in shown(x, "stray")]
    out.append(("hidden action", not bad, bad))

    def clicks(sid):
        return [e["t"] for e in events.get(sid) or [] if e.get("type") == "click"]
    def restarts(s):  # {"counter": "Clicks"} counts from zero: in setup (before the recording) or as an n = 0 event
        return ([-1.0] if any(a.get("counter") for a in actions(s.get("setup", []))) else []) + \
               [e["t"] for e in events.get(s["id"]) or [] if e.get("type") == "counter" and e.get("n") == 0]
    bad, checked, blind = [], 0, 0
    for i, sc in enumerate(scs):
        sid, ev, j = sc["id"], events.get(sc["id"]), i
        while j and scs[j].get("continue"):
            j -= 1
        base = since = 0  # clicks shown before this scene: all of them, and since the counter last restarted
        for s in scs[j:i]:
            z = max(restarts(s), default=None)
            base += len(clicks(s["id"]))
            since = sum(c > z for c in clicks(s["id"])) if z is not None else since + len(clicks(s["id"]))
        live = [e for e in ev or [] if e.get("type") == "counter"]
        verbs = ("tag",) if live else ("tag", "counter")  # recorded counter values beat the storyboard's text
        says = [(0.0, claimed(a.get(v))) for a in actions(sc.get("setup", [])) for v in verbs]
        says += [(t + (a.get("after") or 0) / 1000 if t is not None else None, claimed(a.get(v)))
                 for cue in sc.get("cues", []) for t in [when(sid, cue[0])] for a in actions(cue[1:]) for v in verbs]
        for t, n, auto in [(*x, False) for x in says] + [(e["t"], claimed(e.get("n")), True) for e in live]:
            if n is None:
                continue
            if ev is None or t is None:
                blind += 1; continue
            checked += 1
            z = max((x for x in restarts(sc) if x <= t), default=None) if auto else None
            before = 0 if z is not None else since if auto else base
            lo, hi = (before + sum((z is None or c > z) and c <= t + d for c in clicks(sid)) for d in (-q["counter_lag_s"], q["counter_lag_s"]))
            if not lo <= n <= hi:
                bad.append(f"{tc(sid, t)} {sid}: the screen says {n} click(s), the film has shown {lo if lo == hi else f'{lo}-{hi}'}. "
                           "Show every click you count, or drop the number")
    out.append(("click counter honest", False if bad else None if blind or not checked else True,
                bad or [f"{checked} count(s) checked, {blind} not placeable (no events or narration)"]))

    bad = []
    tdev = (cfg.get("target") or {}).get("devices") or {None: {}}
    def on(i):  # the devices a scene shows ([None] in a film with one plain target)
        d = scs[i].get("device") or (on(i - 1) if i and scs[i].get("continue") else list(tdev)[:1])
        return [d] if isinstance(d, str) else d
    def mine(acts, i, n):
        return [a for a in acts if a.get("on_device", on(i)[0]) == n]
    def route(i, n, setup_only=False):
        acts = list(actions(scs[i].get("setup", []))) + ([] if setup_only else list(actions([c[1:] for c in scs[i].get("cues", [])])))
        gos = [a["go"] for a in mine(acts, i, n) if "go" in a]
        return gos[-1] if gos else route(i - 1, n) if i and scs[i].get("continue") else tdev.get(n, {}).get("start", (cfg.get("target") or {}).get("start", ""))
    for i in range(1, len(scs)):  # ponytail: compares routes, not pixels; a screen reached by clicks alone is not recognised
        sc = scs[i]
        redo = [a for n in on(i) if n in on(i - 1) and route(i, n, True) == route(i - 1, n) for a in mine(actions(sc.get("setup", [])), i, n)
                if "click" in a or "moveclick" in a or isinstance(a.get("type"), list)]
        if redo and not sc.get("continue") and layer(sc) == layer(scs[i - 1]) == "app":
            bad.append(f"{tc(sc['id'], at.get(sc['id'], {}).get('head', 0.0))} {sc['id']}: resets {route(i - 1, on(i)[0]) or 'the same screen'} and redoes "
                       f"{len(redo)} step(s) off camera after {scs[i - 1]['id']}. Use \"continue\": true so the app never jumps back in time")
    out.append(("continuity", "warn" if bad else True, bad))

    bad, held = [], False
    for k, x in enumerate(tl):
        sc = scs[idx[x["id"]]] if x["id"] in idx else None
        if not sc or layer(sc) == "card":
            continue
        a = b = k  # a "continue" chain is one uninterrupted shot, so its scenes are timed together
        while a and tl[a]["id"] in idx and scs[idx[tl[a]["id"]]].get("continue"):
            a -= 1
        while b + 1 < len(tl) and tl[b + 1]["id"] in idx and scs[idx[tl[b + 1]["id"]]].get("continue"):
            b += 1
        dur = sum(y["dur"] for y in tl[a:b + 1])
        if x["voice"] and dur < q["min_scene_s"] - 1e-3:
            bad.append(f"{x['start']:6.2f}s {x['id']}: {dur:.1f} s of picture (minimum {q['min_scene_s']} s). Merge it with a neighbour or say more")
        nxt = scs[idx[x["id"]] + 1] if idx[x["id"]] + 1 < len(scs) else {}
        acts = [e["t"] + float(e.get("dur") or 0) for ty in ("click", "key", "type", "sign") for e in shown(x, ty)]
        held = held or bool(acts)
        if acts and not nxt.get("continue"):  # a continuing scene keeps the result on screen
            end = min(x["start"] + x["dur"], tl[k + 1]["start"] if k + 1 < len(tl) else 1e9)
            h = end - film(x, max(acts))
            if h < q["result_hold_s"] - 1e-3:
                bad.append(f"{film(x, max(acts)):6.2f}s {x['id']}: last action's result held {max(h, 0):.2f} s (minimum {q['result_hold_s']} s). Raise the scene's \"tail\"")
    out.append(("long enough to read", not bad, bad + ([] if held else ["result hold not checked: no actions in events/*.json"])))

    bad = []
    for x in tl:
        n = [e for e in shown(x, "shot") if e["t"] - x.get("head", 0.0) > 0.1]  # the opening framing is not a move
        if len(n) > q["max_framing_changes"]:
            bad.append(f"{film(x, n[0]['t']):6.2f}s {x['id']}: {len(n)} framing changes (limit {q['max_framing_changes']}). Hold one framing per idea")
    out.append(("camera restless", ("warn" if bad else True) if seen("shot") else None, bad if seen("shot") else ["no shot events in events/*.json"]))
    return out


# ---------- the independent critic ----------
SCORES = ("legibility", "shown", "seams", "clutter", "restraint", "framing", "type_colour", "pace", "continuity", "clicks_visible", "one_film")


def critic(path, video):
    """(True | False | "pending", lines) from qc/critic.json, the JSON rubric.md asks a fresh reviewer for."""
    if not os.path.exists(path):
        return "pending", [f"no critic.json. Give rubric.md and this folder to a fresh reviewer, save its JSON as {path}, run this again"]
    if os.path.getmtime(path) < os.path.getmtime(video):
        return "pending", ["critic.json is older than the video: it judged an earlier cut. Have the new one reviewed"]
    try:
        c = json.load(open(path, encoding="utf-8-sig"))
        scores, verdict = dict(c["scores"]), c["verdict"]
    except (ValueError, KeyError, TypeError) as e:
        return False, [f"critic.json is not the JSON rubric.md asks for: {type(e).__name__} {e}"]
    bad = [f"no score for {k}" for k in SCORES if k not in scores]
    bad += [f"{k}: {v!r} (minimum 4 of 5)" for k, v in scores.items() if isinstance(v, bool) or not isinstance(v, (int, float)) or not 4 <= v <= 5]
    if verdict != "ship":
        bad.append(f"verdict {verdict!r}, not \"ship\"")
    if bad:
        bad += [f"  {d.get('t', '?')}s {d.get('what', '')} -> {d.get('fix', '')}" for d in c.get("defects") or [] if isinstance(d, dict)]
    return not bad, bad or [f"verdict ship, lowest score {min(scores.values())}"]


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
9. **Continuity**: follow the app's data from scene to scene. Does it ever jump back in time (a shipped order pending
   again, a selection undone, a panel reopened) without the film saying so?
10. **Clicks visible**: for every change in the app, can you see the cursor go there and click? Does any on-screen count
    match the clicks you saw? A result that appears by itself is a defect.
11. **One film**: put the opening title, any stats or section card, and the end card side by side. Same typeface, weight,
    background, margins? A closing "Developed by" credit may carry its own brand, but must not clash.

Reply with JSON only (it is saved as `critic.json` in this folder; every score is required, 4 or more passes):
{{"scores": {{"legibility": n, "shown": n, "seams": n, "clutter": n, "restraint": n, "framing": n, "type_colour": n, "pace": n,
  "continuity": n, "clicks_visible": n, "one_film": n}},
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
        return "PENDING" if ok == "pending" else "WARN" if ok == "warn" else "SKIP" if ok is None else "PASS" if ok else "WARN" if "advisory" in r else "FAIL"

    gaps = {s["id"]: s.get("gap") for s in cfg["scenes"]}
    seams = [x["start"] for x in tl[1:]]
    events = {s["id"]: load_events(work, s["id"]) for s in cfg["scenes"]}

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
        if sc.get("continue"):
            continue  # no visible cut: the picture simply runs on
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
    if cfg.get("captions", "burn") == "soft" or cfg.get("captions_at") == "top":
        add("caption over focus target", True, ["captions soft or at the top: none over the app"])
    else:
        hits, have = [], False
        band = 1 - q["caption_band"]
        for x in tl:
            for e in events.get(x["id"]) or []:
                if e.get("type") == "focus" and e.get("rect"):
                    have = True
                    rx, ry, rw, rh = e["rect"]
                    t = film(x, e["t"])
                    c = e.get("cap")  # a phone beside text, or several devices: the layout keeps captions off the apps and says where they can be: judge the real overlap
                    if (rx < c[0] + c[2] and rx + rw > c[0] and ry < c[1] + c[3] and ry + rh > c[1] if c else ry + rh > band) and any(s <= t <= en for s, en in x["voice"]):
                        hits.append(f"{t:6.2f}s {x['id']}: focus rect bottom {ry + rh:.2f} inside caption band (> {c[1] if c else band:.2f})")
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
        [f"median flat run {v:.0f} px at {t:.1f} s" if v else f"no smooth undithered gradient at {t:.1f} s" for t, v in bd])

    # 12: the picture itself: what the viewer can read, see happen and follow
    results.extend(picture_rules(cfg, tl, events, q, lambda sid, at: cue_seconds(work, sid, at, q["lead"])))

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
    add("independent critic", *critic(os.path.join(out, "critic.json"), video))
    fails = sum(status(r, ok) == "FAIL" for r, ok, ln in results)
    pending = any(ok == "pending" for r, ok, ln in results)
    verdict = "FAIL" if fails else "PENDING" if pending else "PASS"
    json.dump({"video": video, "verdict": verdict, "duration": total, "fps": fps, "timeline_source": tl_src, "voice_ref_lufs": vref,
               "integrated": I, "true_peak": tp, "lra": lra, "mid_db": mid, "side_db": side,
               "rules": [{"rule": r, "status": status(r, ok), "detail": ln} for r, ok, ln in results]},
              open(os.path.join(out, "report.json"), "w", encoding="utf-8"), indent=1)

    print(f"{os.path.basename(video)}  {total:.1f} s  {fps:g} fps  timeline from {tl_src}  voice level {vref:.1f} LUFS")
    print(f"shots: {len(durs)}, mean {mean:.1f} s, sd {sd:.1f} s ({sd / mean:.0%} of mean)")
    for r, ok, ln in results:
        print(f"{status(r, ok)}  {r}")
        for l in ln:
            print(f"      {l}")
    print("\n" + {"FAIL": f"FAIL: {fails} rule(s) failed.", "PASS": "PASS: measured gate and critic both passed.",
                  "PENDING": "*** PENDING: measured gate passed, critic pending. Not approved yet. ***"}[verdict] + f" Critic pack: {out}")
    sys.exit({"PASS": 0, "FAIL": 1, "PENDING": 2}[verdict])


def selftest():
    ser = [(i / 10, -15.0 if i < 10 or i >= 25 else -30.0) for i in range(40)]
    assert runs_below(ser, -21, 0, 4) == [(1.0, 2.5)], runs_below(ser, -21, 0, 4)
    assert runs_below(ser, -21, 2.0, 4) == [(2.0, 2.5)]

    def rules(scenes, ev, tl=None, **over):
        tl = tl or [{"id": s["id"], "start": 10.0 * i, "dur": 8.0, "head": 0.5, "voice": [[10.0 * i, 10.0 * i + 5]]} for i, s in enumerate(scenes)]
        res = picture_rules({"scenes": scenes}, tl, ev, {**DEFAULTS, **over}, lambda sid, at: at)
        return {r: (ok, ln) for r, ok, ln in res}
    app, E = {"id": "a"}, lambda t, ty, **k: {"t": t, "type": ty, **k}
    # nothing emitted: SKIP, never PASS
    r = rules([app], {"a": None})
    assert all(r[k][0] is None for k in ("sliced text", "orphan annotation", "camera restless", "click counter honest")), r
    # sliced text: held = FAIL at film time (head trimmed), gone with the next framing or an empty sample = fine
    r = rules([app], {"a": [E(2.0, "clip", texts=["Order 10"])]})["sliced text"]
    assert r[0] is False and "1.50s a: 'Order 10'" in r[1][0], r
    assert rules([app], {"a": [E(2.0, "clip", texts=["x"]), E(2.3, "shot", size="wide", s=1)]})["sliced text"][0] is True
    assert rules([app], {"a": [E(2.0, "clip", texts=["x"]), E(2.2, "clip", texts=[])]})["sliced text"][0] is True
    assert rules([app], {"a": [E(2.0, "clip", texts=["x"]), E(2.0, "shot", size="tight", s=2)]})["sliced text"][0] is False
    assert rules([app], {"a": [E(3.0, "orphan")]})["orphan annotation"][0] is False
    r = rules([app], {"a": [E(3.0, "stray", n=600)]})["hidden action"]
    assert r[0] is False and "600 px" in r[1][0], r
    # hidden action: cues only, comparisons and reads are fine
    js = lambda code, where="cues": {"id": "a", where: [[1.0, [{"js": code}]]] if where == "cues" else [{"js": code}]}
    for code in ("b.click()", "e.value='x'", "e.dispatchEvent(new Event('input'))", "f.submit()"):
        assert rules([js(code)], {"a": []})["hidden action"][0] is False, code
        assert rules([js(code, "setup")], {"a": []})["hidden action"][0] is True, code
    assert rules([js("e.value==='x'")], {"a": []})["hidden action"][0] is True
    # click counter: matches visible clicks, across a "continue" chain
    tag = lambda sid, t, text, **k: {"id": sid, "cues": [[t, {"tag": text}]], **k}
    one = {"a": [E(2.0, "click"), E(5.0, "click")], "b": [E(1.0, "click")]}
    assert rules([tag("a", 5.0, "Clicks: 2")], one)["click counter honest"][0] is True
    assert rules([tag("a", 5.0, "Clicks: 4, per order")], one)["click counter honest"][0] is False
    assert rules([app, tag("b", 1.5, "3 clicks", **{"continue": True})], one)["click counter honest"][0] is True
    assert rules([app, tag("b", 1.5, "3 clicks")], one)["click counter honest"][0] is False
    assert rules([app], {"a": [E(2.0, "click"), E(2.1, "counter", n=3)]})["click counter honest"][0] is False
    fromzero = [E(1.0, "click"), E(3.0, "counter", n=0), E(5.0, "click"), E(5.0, "counter", n=1)]
    assert rules([app, {"id": "b", "continue": True}], {"a": fromzero, "b": [E(4.0, "click"), E(4.0, "counter", n=2)]})["click counter honest"][0] is True
    # continuity
    redo = {"id": "b", "setup": [{"go": "#/x"}, {"click": "Row"}]}
    first = {"id": "a", "setup": [{"go": "#/x"}]}
    assert rules([first, redo], {})["continuity"][0] == "warn"
    assert rules([first, {**redo, "continue": True}], {})["continuity"][0] is True
    assert rules([{"id": "a", "setup": [{"go": "#/y"}]}, redo], {})["continuity"][0] is True
    # several devices: each has its own route, and a signature is an action whose result must be held
    def two(scenes):
        res = picture_rules({"target": {"devices": {"p": {}, "o": {}}}, "scenes": scenes}, [], {}, DEFAULTS, lambda sid, at: at)
        return next(ok for r, ok, _ in res if r == "continuity")
    assert two([{"id": "a", "device": "p"}, {"id": "b", "device": "o", "setup": [{"click": "Row"}]}]) is True
    assert two([{"id": "a", "device": "p"}, {"id": "b", "device": ["o", "p"], "setup": [{"click": "Row", "on_device": "p"}]}]) == "warn"
    assert rules([app], {"a": [E(5.0, "sign", dur=2.6)]})["long enough to read"][0] is False
    # too short, and a result cut off; cards are exempt
    short = [{"id": "a", "start": 0.0, "dur": 1.6, "head": 0.0, "voice": [[0, 1]]}]
    assert rules([app], {}, short)["long enough to read"][0] is False
    assert rules([{"id": "a", "setup": [{"card": {"title": "T"}}]}], {}, short)["long enough to read"][0] is True
    assert rules([app], {"a": [E(7.8, "click")]})["long enough to read"][0] is False
    assert rules([app], {"a": [E(7.4, "click")]})["long enough to read"][0] is True
    shots = [E(t, "shot", size="tight", s=1.5) for t in (0.5, 2, 3, 4)]
    assert rules([app], {"a": shots})["camera restless"][0] == "warn"
    assert rules([app], {"a": shots[:3]})["camera restless"][0] is True
    # critic
    with tempfile.TemporaryDirectory() as d:
        v, c = os.path.join(d, "v.mp4"), os.path.join(d, "critic.json")
        open(v, "w").close()
        assert critic(c, v)[0] == "pending"
        good = {"scores": {k: 4 for k in SCORES}, "defects": [], "verdict": "ship"}
        for body, want in ((good, True), ({**good, "verdict": "fix"}, False), ({**good, "scores": {**good["scores"], "pace": 3}}, False),
                           ({**good, "scores": {"pace": 5}}, False), ([], False)):
            json.dump(body, open(c, "w")); os.utime(v, (1, 1))
            assert critic(c, v)[0] is want, (body, critic(c, v))
        os.utime(c, (1, 1)); os.utime(v, (9, 9))
        assert critic(c, v)[0] == "pending"
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"] or len(sys.argv) < 2:
        selftest() if len(sys.argv) > 1 else main()
    else:
        with spend.timed(sys.argv[1], "review"):
            main()
