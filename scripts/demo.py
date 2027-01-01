"""ui-demo-video: narrated, captioned product demo videos of any web UI, driven from one storyboard JSON.

  python demo.py start  <storyboard.json>        mark the start of a film for its cost report (before planning)
  python demo.py init   <folder>                 copy the example storyboard into <folder>
  python demo.py voices                          list voices with accents (needs ELEVENLABS_API_KEY)
  python demo.py cost   <storyboard.json>        characters to be spoken, per voice
  python demo.py check  <storyboard.json> [ids]  run every action without audio; report targets that don't resolve
  python demo.py voice  <storyboard.json> [ids] [--force]   generate narration (cached by text + voice)
  python demo.py record <storyboard.json> [ids] [--draft] [--realtime] [--lossless]
                                                 record scenes, frame-stepped at cfg fps (default 60): exact A/V sync.
                                                 --draft: no audio, estimated timing. --realtime: v2 screencast path for
                                                 apps the clock shim can't step. --lossless: PNG frames (slower)
  python demo.py sheet  <storyboard.json> [ids]  contact sheet PNG per recorded scene, for review
  python demo.py sync   <storyboard.json> [ids]  per cue: word time, action fire and land times, how far the picture leads
  python demo.py join   <storyboard.json>        final MP4 with fades, chapters and an SRT file
  python demo.py login  <storyboard.json> --until <url-part>   log in by hand once, save the session for recording
  python demo.py all    <storyboard.json>        voice + record + join
  python demo.py report <storyboard.json>        what the film took: time, audio and Claude usage, as a page
"""
import base64, json, mimetypes, os, re, shutil, subprocess, sys, time, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spend, tts  # noqa: E402
from safepath import asset_path, contained  # noqa: E402

FF = __import__("imageio_ffmpeg").get_ffmpeg_exe()
LEAD, TAIL, CPS = 0.5, 1.6, 15.0  # seconds before narration, seconds after, draft speaking rate (chars/s)
PAINT = 0.05  # evaluate -> repaint -> screencast frame latency, measured with scripts/synctest.py
# LEAD + TAIL - transition (0.45 s) leaves ~0.85 s of breath between scenes, and lets a transition sit in silence.


# ---------- storyboard ----------
def load(path):
    path = os.path.abspath(path)
    cfg = json.load(open(path, encoding="utf-8"))
    cfg["_dir"] = os.path.dirname(path)
    cfg["_work"] = os.path.join(cfg["_dir"], ".demo-work", os.path.splitext(os.path.basename(path))[0])
    cfg.setdefault("voices", {"narrator": {"voice": "XrExE9yKIg1WjnnlVkGX"}})
    ids = [s["id"] for s in cfg["scenes"]]
    if len(ids) != len(set(ids)):
        raise SystemExit("Scene ids must be unique")
    if cfg["scenes"] and cfg["scenes"][0].get("continue"):
        raise SystemExit(f"Scene {ids[0]}: \"continue\" picks up where the previous scene ended, and this is the first scene")
    bad = [i for i in ids if not isinstance(i, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", i)]
    if bad:
        raise SystemExit(f"Scene ids may use letters, digits, - and _ only: {bad}")
    try:
        cfg["fps"] = float(cfg.get("fps", 60)); cfg["scale"] = int(cfg.get("scale", 1))
    except (TypeError, ValueError):
        raise SystemExit("fps must be a number and scale must be 1 or 2")
    if not 1 <= cfg["fps"] <= 120 or cfg["scale"] not in (1, 2):
        raise SystemExit("fps must be between 1 and 120, and scale must be 1 or 2")
    resolve_devices(cfg)
    return cfg


def resolve_devices(cfg):
    """target.devices: give every scene "_devices", the names it shows (its first one is acted on by default), and refuse names nobody defined."""
    known = list(cfg.get("target", {}).get("devices") or {})
    prev = known[:1]
    for sc in cfg["scenes"]:
        d = sc.get("device", prev if sc.get("continue") else known[:1])
        d = prev = [d] if isinstance(d, str) else list(d)
        bad = [n for n in d if n not in known]
        if bad or (known and not d) or len(set(d)) != len(d):
            raise SystemExit(f"Scene {sc['id']}: \"device\" takes names from target.devices {known}, each once; got {d}")
        if known:
            sc["_devices"] = d
        for a in walk_actions([sc.get("setup", []), [c[1:] for c in sc.get("cues", [])], sc.get("shot") or []]):
            if a.get("on_device", (d or [None])[0]) not in (d or [None]):
                raise SystemExit(f"Scene {sc['id']}: on_device {a['on_device']!r} is not on screen in this scene ({d or 'no target.devices'})")


def walk_actions(x):
    if isinstance(x, list):
        for y in x:
            yield from walk_actions(y)
    elif isinstance(x, dict):
        yield x


def on_stage(cfg, sc):
    """cfg for one scene's actions: in a film with several devices, js_for needs the scene's default one."""
    return {**cfg, "_device": sc["_devices"][0]} if sc.get("_devices") else cfg


def scene(cfg, sid):
    return next(s for s in cfg["scenes"] if s["id"] == sid)


def chain(cfg, sid):
    """[scene ids] to play in one page to reach sid: itself, after every scene it continues from."""
    ids = [s["id"] for s in cfg["scenes"]]
    i = j = ids.index(sid)
    while cfg["scenes"][i].get("continue"):
        i -= 1
    return ids[i:j + 1]


def pick(cfg, ids):
    known = [s["id"] for s in cfg["scenes"]]
    bad = [i for i in ids if i not in known]
    if bad:
        raise SystemExit(f"Unknown scene ids {bad}; known: {known}")
    return ids or known


# ---------- serving the app and the stage from one origin ----------
def targets(cfg):
    """{device: its settings (target's own keys are the shared defaults)}; a film with one plain target is {None: target}."""
    t = cfg["target"]
    base = {k: v for k, v in t.items() if k != "devices"}
    return {n: {**base, **d} for n, d in t["devices"].items()} if t.get("devices") else {None: t}


def origin_and_start(cfg, t=None):
    t = t or cfg["target"]
    if "file" in t:
        f = os.path.join(cfg["_dir"], t["file"])
        # Devices share one server root (the folder that holds all their files), so they share localStorage too.
        root = os.path.commonpath([os.path.dirname(os.path.abspath(os.path.join(cfg["_dir"], x["file"]))) for x in targets(cfg).values() if "file" in x] or [os.path.dirname(f)]) if cfg["target"].get("devices") else os.path.dirname(f)
        return "http://demo.local", "/" + urllib.parse.quote(os.path.relpath(f, root).replace("\\", "/")) + t.get("start", ""), root
    u = urllib.parse.urlsplit(t["url"])
    start = t.get("start") or (u.path or "/") + (("?" + u.query) if u.query else "") + (("#" + u.fragment) if u.fragment else "")
    return f"{u.scheme}://{u.netloc}", start, None


def private(cfg, root, f):
    """A file no page may load: a dotfile, anything in a dot folder, or the saved login session."""
    ss = os.path.join(cfg["_dir"], cfg["target"].get("storage_state") or "")
    return any(p.startswith(".") for p in os.path.relpath(f, os.path.realpath(root)).split(os.sep) if p != ".") or \
        (os.path.isfile(ss) and os.path.isfile(f) and os.path.samefile(ss, f))


MEDIA = re.compile(r"\.(png|jpe?g|gif|webp|avif|svg|mp4|webm|mov|m4v|woff2?|ttf|otf)$", re.I)


def media_file(cfg, path):
    """The file behind /__demo__/media/<path>, or None: pictures, clips and fonts next to the storyboard, a .json the
    storyboard names (a diagram), and the cached brand icons."""
    f = contained(cfg["_dir"], path)
    if not f:
        return None
    if f.endswith(".json") and os.path.dirname(f) == os.path.realpath(os.path.join(cfg["_dir"], ".demo-work", "icons")):
        return f
    named = f.endswith(".json") and json.dumps(path.replace("\\", "/")) in json.dumps(cfg.get("scenes", [])).replace("\\\\", "/")
    return f if (MEDIA.search(f) or named) and not private(cfg, cfg["_dir"], f) else None


def app_file(cfg, root, path):
    """The file a filmed page may load for URL `path`, or None: only from the folders that hold an app's own file (their shared
    root can be a whole project), never a dotfile, never the saved login session."""
    f = contained(root, path)
    if not f or private(cfg, root, f):
        return None
    dirs = [os.path.realpath(os.path.dirname(os.path.join(cfg["_dir"], t["file"]))) for t in targets(cfg).values() if "file" in t]
    return f if any(f == d or f.startswith(os.path.join(d, "")) for d in dirs) else None


def stage_html(cfg, start, device=None):
    """The stage page. With target.devices: device=None is the outer stage, a name is that device's own stage inside it."""
    several = bool(cfg["target"].get("devices"))
    t = targets(cfg)[device] if device or not several else {}
    phone = t.get("frame") == "phone"
    conf = {"viewport": t.get("viewport", [1440, 900]), "start": start, "ready": t.get("ready"), "navigate": t.get("navigate"),
            "hide": t.get("hide", []), "theme": cfg.get("theme", {}),
            "frame": t.get("frame", "window"), "frame_theme": t.get("frame_theme", "light"), "url_label": t.get("url_label"), "url_show_query": bool(t.get("url_show_query")),
            "retry_ms": t.get("retry_ms", 1500), "cursor_style": cfg.get("cursor_style", "mac"), "cursor_blur": cfg.get("cursor_blur", True), "min_dwell_ms": cfg.get("min_dwell_ms", 1200), "captions": cfg.get("captions", True), "captions_at": cfg.get("captions_at", "bottom"),
            "status_bar": t.get("status_bar", bool(device)) and phone,
            "drift": (cfg.get("camera") or {}).get("drift") if isinstance(cfg.get("camera"), dict) else None}
    if device:
        conf.update(device=device, cursor_style=t.get("cursor_style", "touch" if phone else conf["cursor_style"]))
    elif several:
        conf["devices"] = list(cfg["target"]["devices"])
    html = open(os.path.join(HERE, "stage.html"), encoding="utf-8").read()
    html = re.sub(r"/\*DEMO_CONFIG\*/.*?/\*END\*/", lambda m: json.dumps(conf), html, flags=re.S)
    # Load the open fonts a theme names (e.g. "Geist, sans-serif") from Google Fonts; system fonts simply fall back.
    th = cfg.get("theme") if isinstance(cfg.get("theme"), dict) else {}
    fams = {str(th[k]).split(",")[0].strip().strip("'\"") for k in ("font", "font-display") if th.get(k)}
    fams = [f for f in fams if f and re.fullmatch(r"[A-Za-z0-9 ]{2,40}", f) and f.lower() not in ("system-ui", "sans-serif", "serif", "monospace")]
    if fams:
        q = "&".join("family=" + urllib.parse.quote(f).replace("%20", "+") + ":wght@300;400;600;700" for f in fams)
        html = html.replace("</head>", f'<link href="https://fonts.googleapis.com/css2?{q}&display=swap" rel="stylesheet"></head>', 1)
    # Plug-ins: every scripts/stage/*.css is added to the stage's styles, every *.js runs after the core (they extend window.D).
    sd = os.path.join(HERE, "stage")
    files = sorted(os.listdir(sd)) if os.path.isdir(sd) else []
    css = "".join(open(os.path.join(sd, f), encoding="utf-8").read() + "\n" for f in files if f.endswith(".css"))
    js = "".join(f"<script>/* {f} */\n" + open(os.path.join(sd, f), encoding="utf-8").read() + "\n</script>\n" for f in files if f.endswith(".js"))
    return html.replace("</style>", css + "</style>", 1).replace("</body>", js + "</body>", 1)


def open_stage(p, cfg, headless=True, stepped=False):
    """Launch the stage. stepped=True installs scripts/vtshim.js in every frame (passthrough until __vt.arm()) and
    tracks in-flight requests on pg.demo_inflight so the recorder can hold the virtual clock while the app loads."""
    places = {n: origin_and_start(cfg, t) for n, t in targets(cfg).items()}
    if len({(o, r) for o, _, r in places.values()}) > 1:
        raise SystemExit("target.devices must share one origin: all files, or all pages of one site")
    origin, _, root = next(iter(places.values()))
    stage = {n: stage_html(cfg, start, n) for n, (_, start, _) in places.items()}
    stage.setdefault(None, stage_html(cfg, ""))
    args = ["--force-color-profile=srgb", "--font-render-hinting=none", "--disable-partial-raster"] if stepped else []
    b = p.chromium.launch(headless=headless, channel=cfg["target"].get("browser_channel"), args=args)
    ss = cfg["target"].get("storage_state")
    ctx = b.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=cfg.get("scale", 1),
                        storage_state=asset_path(cfg, ss) if ss and os.path.exists(asset_path(cfg, ss)) else None)
    inflight = {}
    if stepped:
        ctx.add_init_script(path=os.path.join(HERE, "vtshim.js"))
        ctx.on("request", lambda r: inflight.__setitem__(r, time.time()))
        ctx.on("requestfinished", lambda r: inflight.pop(r, None))
        ctx.on("requestfailed", lambda r: inflight.pop(r, None))
    blur = [s for t in targets(cfg).values() for s in t.get("blur") or []]
    if blur:  # privacy blur applied at document start in every frame, before the first paint
        sel = ",".join(dict.fromkeys(blur))
        ctx.add_init_script("(()=>{const add=()=>{if(document.getElementById('demo-preblur'))return;const s=document.createElement('style');s.id='demo-preblur';s.textContent=%s+'{filter:blur(8px)!important}';(document.head||document.documentElement).appendChild(s)};add();document.addEventListener('DOMContentLoaded',add)})()" % json.dumps(sel))

    def handle(route):
        url = route.request.url
        path = urllib.parse.unquote(urllib.parse.urlsplit(url).path)
        if path == "/__demo__/stage.html":
            name = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query).get("device", [None])[0]
            return route.fulfill(body=stage[name], content_type="text/html; charset=utf-8")
        if path.startswith("/__demo__/media/"):
            f = media_file(cfg, path[len("/__demo__/media/"):])
            return route.fulfill(path=f) if f and os.path.isfile(f) else route.fulfill(status=404, body="not found")
        if root is not None:  # a local folder served as the app
            f = app_file(cfg, root, path)
            if f is None:
                return route.fulfill(status=404, body="not found")
            if os.path.isdir(f):
                f = os.path.join(f, "index.html")
            if os.path.isfile(f):
                return route.fulfill(path=f, content_type=mimetypes.guess_type(f)[0] or "application/octet-stream")
            return route.fulfill(status=404, body="not found")
        if route.request.resource_type == "document":  # let our own page frame the app
            r = route.fetch()
            h = {k: v for k, v in r.headers.items() if k.lower() != "x-frame-options"}
            for k in list(h):
                if k.lower() == "content-security-policy":
                    h[k] = re.sub(r"frame-ancestors[^;]*;?", "", h[k])
            return route.fulfill(response=r, headers=h)
        return route.fallback()

    ctx.route(origin + "/**", handle)
    pg = ctx.new_page()
    pg.goto(origin + "/__demo__/stage.html", timeout=90000)  # slow when several recordings share the machine
    pg.wait_for_function("() => window.D && D.ready()", timeout=int(cfg["target"].get("ready_timeout", 90)) * 1000)
    pg.wait_for_timeout(1200)
    pg.demo_inflight = inflight
    return b, pg


# ---------- actions -> stage calls ----------
def media(src):
    return src if re.match(r"^(https?:|data:)", src) else "/__demo__/media/" + urllib.parse.quote(src.replace("\\", "/"))


from cards import card_html  # noqa: E402


META = ("after", "lead", "wait", "sting", "on_device")  # options any action can carry; the verb is the first other key
# Actions on an app. In a film with several devices they run inside their device's own stage; everything else belongs to the film.
APP_VERBS = {"go", "move", "moveclick", "click", "type", "press", "into", "scroll", "zoom", "unzoom", "cursor", "cursor_style", "cursor_blur", "cursor_idle", "follow",
             "select", "sign", "shot", "lift", "pulse", "spotlight", "highlight", "callout", "box", "circle", "underline", "arrow", "annotate", "blur", "unblur",
             "exists", "js", "beside", "reveal"}


def on_device(js, name):
    return f"D.on({json.dumps(name)}).js({json.dumps(js)})" if name else js


def js_for(a, cfg):
    """One storyboard action (a dict whose first known key is the verb) -> a JS expression on the stage."""
    if isinstance(a, list):
        return "Promise.all([" + ",".join(js_for(x, cfg) for x in a) + "]).then(rs=>rs.find(r=>r&&/^(nf|err)/.test(String(r)))||'ok')"
    j = json.dumps
    dev = a.get("on_device") or cfg.get("_device")
    a = {k: v for k, v in a.items() if k != "on_device"}
    verb = next((k for k in a if k not in ("after", "lead", "sting")), None)  # the verb is the first key; later keys are options
    if verb == "go": s = f"D.go({j(a['go'])})"
    elif verb == "moveclick":
        ms = a.get("ms", 450)
        s = f"D.moveclick({j(a['moveclick'])},{ms})"
    elif verb == "move": s = f"D.move({j(a['move'])},{a.get('ms', 600)})"
    elif verb == "click": s = f"D.click({j(a['click'])})"
    elif verb == "type" and not isinstance(a["type"], list): s = f"D.type({j(a['type'])})"  # kinetic type: a dict, or null to clear
    elif verb == "type": s = f"D.type({j(a['type'][0])},{j(a['type'][1])},{a.get('ms', 70)},{j({'human': bool(a.get('human'))})})"
    elif verb == "press": s = f"D.press({j(a['press'])},{j(a.get('show', True))})"
    elif verb == "zoom":
        z, sc, ms = a["zoom"], a.get("scale", 1.6), a.get("ms", 900)
        s = f"D.zoomAt({z[0]},{z[1]},{sc},{ms})" if isinstance(z, list) else f"D.zoom({j(z)},{sc},{ms})"
    elif verb == "unzoom": s = f"D.unzoom({a.get('ms', 900)})"
    elif verb == "scroll":
        s = f"D.scroll(null,{a['scroll']})" if isinstance(a["scroll"], (int, float)) else f"D.scroll({j(a['scroll'])},{a.get('by', 400)})"
    elif verb == "into": s = f"D.into({j(a['into'])})"
    elif verb == "cursor":
        c = a["cursor"]
        s = f"D.moveXY({c[0]},{c[1]},{a.get('ms', 10)})" if isinstance(c, list) else f"(D.cursor({j(bool(c))}),'ok')"
    elif verb == "chip":
        c = a["chip"]
        if not c: s = "D.chip(null)"
        else:
            d = cfg.get("chips", {}).get(c, {"label": c})
            s = f"D.chip({j(d['label'])},{j(d.get('color'))})"
    elif verb == "tag": s = f"D.tag({j(a['tag'])})"
    elif verb == "lower" and a["lower"] and not a.get("hold"):  # labels get out of the way after a few seconds
        ms = int(a.get("ms", cfg.get("lower_ms", 3000)))
        s = f"(D.lower({j(a['lower'])},{j({k: v for k, v in a.items() if k not in ('lower', 'after', 'lead', 'ms', 'hold')})}),setTimeout(()=>D.lower(null),{ms}),'ok')"
    elif verb == "card": s = f"D.card({j(card_html(a['card'], cfg))})"
    elif verb == "reveal":
        kind, _, n = a["reveal"].partition(":")
        s = f"D.reveal({j({'step': '#s', 'stat': '#t', 'line': '#l'}.get(kind, '#') + (n if n else kind))})"
    elif verb == "image":
        o = {k: v for k, v in a.items() if k not in ("image", "after", "lead")}
        s = f"D.image({j(media(a['image']))},{j(o)})"
    elif verb == "pan": s = f"D.pan({j(a['pan'])})"
    elif verb == "clip": s = f"D.clip({j(media(a['clip']))},{a.get('start', 0)},{a.get('rate', 1)})"
    elif verb == "show": s = f"(D.layer({j(a['show'])}),'ok')"
    elif verb == "exists": s = f"D.exists({j(a['exists'])})"
    elif verb == "js": s = a["js"]
    elif verb == "wait": s = "'ok'"
    else:  # any other verb is a stage plug-in method: {"verb": arg, ...options} -> D.verb(arg, options)
        verb = next((k for k in a if k not in ("after", "wait", "lead", "sting")), None)
        if not verb or not re.match(r"^[A-Za-z_]\w*$", verb):
            raise SystemExit(f"Unknown action {a}")
        opts = {k: v for k, v in a.items() if k not in (verb, "after", "wait", "lead", "sting")}
        s = f"(typeof D.{verb}==='function'?D.{verb}({j(a[verb])},{j(opts)}):'err:unknown action {verb}')"
    if verb in APP_VERBS and not (verb == "type" and not isinstance(a["type"], list)) and not (verb == "reveal" and not a["reveal"].startswith("line:")):
        s = on_device(s, dev)
    if a.get("after"):
        s = f"(setTimeout(()=>Promise.resolve({s}).then(r=>{{if(r&&/^(nf|err)/.test(String(r)))console.warn('DEMO',r)}}),{a['after']}),'ok')"
    return s


def nowait(s):
    """Fire an action without blocking the recording clock: a pending (retrying) action reports its result to the console."""
    return f"(()=>{{const r=({s});if(r&&typeof r.then==='function'){{r.then(v=>{{if(v&&/^(nf|err)/.test(String(v)))console.warn('DEMO',v)}});return 'ok'}}return r}})()"


def camera_js(cfg, sc):
    """Scene "camera" overrides top-level "camera": "shots" (default) | "auto" | "off" | {"mode": "auto", "scale": 1.5, "idle_ms": 1800}."""
    c = sc.get("camera", None if sc.get("continue") else cfg.get("camera"))  # a continued scene keeps the camera it inherits
    if not c:
        return None
    c = c if isinstance(c, dict) else {"mode": c}
    return f"D.camera({json.dumps(c.get('mode', 'auto'))},{json.dumps({k: v for k, v in c.items() if k != 'mode'})})"


def run_setup(pg, cfg, sc, report, ev=None, wait=None):
    """Setup actions, then the opening shot. ev runs JS and returns its result, wait lets page time pass: real time unless
    the page's clock is already being stepped (a "continue" scene), see Stepper."""
    ev, wait, cfg = ev or pg.evaluate, wait or pg.wait_for_timeout, on_stage(cfg, sc)
    if sc.get("continue"):
        ev("D.wipe()")
    if sc.get("_devices"):
        ev(f"D.devices({json.dumps(sc['_devices'])})")
    cj = camera_js(cfg, sc)
    if cj:
        ev(cj)
    for a in sc.get("setup", []):
        r = ev(js_for(a, cfg))
        if isinstance(a, dict) and "go" in a:
            settle(pg)
        wait(a.get("wait", 700) if isinstance(a, dict) else 700)
        if r and str(r).startswith(("nf", "err")):
            report(r)
    if sc.get("shot"):
        r = str(ev(js_for({**sc["shot"], "cut": True}, cfg)))
        if r.startswith(("nf", "err", "ok:")):
            report(r)


def run_cues(pg, cfg, sc, report):
    """Every cue in order, in real time, waiting for each to finish: check, and the scenes a --realtime "continue" replays."""
    cfg = on_stage(cfg, sc)
    for at, act in sc.get("cues", []):
        for a in act if isinstance(act, list) else [act]:
            r = pg.evaluate(js_for(a, cfg))
            if isinstance(a, dict) and "go" in a:
                settle(pg)
            pg.wait_for_timeout(max(900, a.get("ms", TRAVEL["shot"]) if "shot" in a else 0) + (a.get("after", 0) or 0) if isinstance(a, dict) else 900)
            if r and str(r).startswith(("nf", "err", "ok:")):
                report(at, r)


def settle(pg, ms=5000):
    """After a navigation: wait for the network to go quiet in the page and the app frame (best effort)."""
    for f in pg.frames:
        try:
            f.wait_for_load_state("networkidle", timeout=ms)
        except Exception:
            pass


EVENT_TYPES = {"click": "click", "moveclick": "click", "select": "click", "type": "type", "press": "key", "zoom": "zoom", "unzoom": "zoom", "card": "card", "go": "go", "sign": "sign"}


def event_type(a):
    if isinstance(a, dict):
        if a.get("press") and a.get("show") is False or ("type" in a and not isinstance(a["type"], list)):  # hidden key, kinetic type: no sound
            return None
        return next((EVENT_TYPES[k] for k in a if k in EVENT_TYPES), None)


# ---------- timing, cues and captions ----------
TRAVEL = {"lift": 550, "tilt": 1200, "shot": 1100}  # v3 stage verbs that move before their result reads (ms, default durations)
# pulse and kinetic type read on their first frame, so they get only sync_lead_ms.


SELECT_OPEN = 350  # how long select.js holds the open list before the cursor sets off for the option


def sign_travel(a):
    """ms from firing a "sign" to the pen touching down (its "ms" is the writing that follows)."""
    return a.get("move", 450) + 60


def click_offsets(a):
    """Seconds from firing an action to each click it makes (a signature: to the pen touching down)."""
    if "sign" in a:
        return [sign_travel(a) / 1000]
    ms = a.get("ms", 450)
    if "moveclick" in a:  # clicks when the cursor arrives
        return [(ms + 60) / 1000]
    return [(ms + 60) / 1000, (2 * ms + 120 + SELECT_OPEN) / 1000] if "select" in a else [0]


def action_lead(a, cfg):
    """Seconds to fire an action before its cue word, so its visible result lands with the word.

    "lead": ms on the action overrides; otherwise motion that has to travel first starts early by its travel time
    (moveclick, select: move + 60 ms to the (first) click, move: the move, zoom/unzoom/shot: the ease), plus the global
    "sync_lead_ms" (default 150) so the picture leads the word slightly. Captions never lead."""
    g = cfg.get("sync_lead_ms", 150)
    if isinstance(a, list):
        return max((action_lead(x, cfg) for x in a), default=g / 1000)
    if a.get("lead") is not None:
        return a["lead"] / 1000
    verb = next((k for k in a if k not in META), None)
    travel = (sign_travel(a) if "sign" in a else a.get("ms", 450) + 60 if "moveclick" in a or "select" in a else 0 if verb == "shot" and a.get("cut") else a.get("ms", 600) if "move" in a
              else a.get("ms", 900) if ("zoom" in a or "unzoom" in a) else a.get("ms", TRAVEL[verb]) if verb in TRAVEL else 0)
    return (travel + g) / 1000


def crowded(acts):
    """acts: [(fire s, action)]. One cursor can't do two things at once: a move or click that starts before the previous
    one has landed steals the cursor, and the first click then happens with nobody there. Returns [(fire, busy until)]."""
    spans = sorted((t, t + (max(click_offsets(a)) + a.get("ms", 1600) / 1000 if "sign" in a else max(click_offsets(a)) if "moveclick" in a or "select" in a else a.get("ms", 600) / 1000 if "move" in a else 0))
                   for t, a in acts if isinstance(a, dict) and any(k in a for k in ("move", "moveclick", "click", "select", "sign")))
    return [(b[0], a[1]) for a, b in zip(spans, spans[1:]) if b[0] < a[1] - 0.02]


def timings(cfg, sid, draft=False):
    text = tts.scene_text(scene(cfg, sid), cfg)
    meta = os.path.join(cfg["_work"], "audio", sid + ".json")
    if not draft:
        if not os.path.exists(meta):
            raise SystemExit(f"No narration for {sid}. Run: demo.py voice <storyboard> {sid}   (or record --draft)")
        m = json.load(open(meta, encoding="utf-8"))
        if m["text"] != text:
            raise SystemExit(f"Narration for {sid} is out of date with the storyboard. Run: demo.py voice <storyboard> {sid}")
        return text, m["start"], m["end"]
    st = [i / CPS for i in range(len(text))]
    return text, st, [t + 1 / CPS for t in st]


def cue_time(text, st, at, sid):
    if isinstance(at, (int, float)):
        return float(at)
    phrase, occ = (at[0], at[1]) if isinstance(at, list) else (at, 1)
    i = -1
    for _ in range(occ):
        i = text.find(phrase, i + 1)
    if i < 0:
        raise SystemExit(f"Scene {sid}: cue phrase not found in narration: {phrase!r}")
    return st[i]


def captions(cfg, text, st, en, width=72):
    disp = cfg.get("display", {})
    parts, chunks = re.findall(r"[^.!?…:]+[.!?…:]*\s*", text), []
    for sp in parts:
        sub = re.findall(r"[^,;]+[,;]?\s*", sp) if len(sp) > width else [sp]
        buf = ""
        for x in sub:
            if buf and len(buf + x) > width:
                chunks.append(buf); buf = x
            else:
                buf += x
        if buf:
            chunks.append(buf)
    out, pos = [], 0
    for c in chunks:
        i = text.find(c, pos); pos = i + len(c); k = i + len(c.rstrip()) - 1
        shown = c
        for a, b in disp.items():
            shown = shown.replace(a, b)
        shown = re.sub(r"\s+", " ", shown.replace("…", "")).strip()
        if shown:
            out.append((st[i], en[min(k, len(en) - 1)] + 0.25, shown))
    merged = []
    for a, b, t in out:  # no caption fragments under three words: fold them into the previous cue
        if merged and len(t.split()) < 3 and len(merged[-1][2]) + len(t) < width + 12:
            merged[-1] = (merged[-1][0], b, merged[-1][2] + " " + t)
        else:
            merged.append((a, b, t))
    return [(a, min(b, merged[n + 1][0] - 0.02) if n + 1 < len(merged) else b, t) for n, (a, b, t) in enumerate(merged)]


# ---------- commands ----------
def cmd_check(cfg, ids):
    from playwright.sync_api import sync_playwright
    out = os.path.join(cfg["_work"], "check"); os.makedirs(out, exist_ok=True)
    problems = 0
    with sync_playwright() as p:
        for sid in ids:
            sc = scene(cfg, sid); text = tts.scene_text(sc, cfg)
            b, pg = open_stage(p, cfg)
            warns, unstepped = [], set()
            pg.on("console", lambda m: m.text.startswith("DEMO") and warns.append(m.text))
            pg.on("worker", lambda w: unstepped.add("a web worker"))
            pg.on("websocket", lambda w: unstepped.add("a WebSocket"))
            for at, _ in sc.get("cues", []):
                try:
                    cue_time(text, list(range(len(text))), at, sid)
                except SystemExit as e:
                    print("  " + str(e)); problems += 1
            bad = []
            for s in chain(cfg, sid):  # "continue": play the scenes before it first; their own check reports their problems
                warns.clear(); bad.clear()
                run_setup(pg, cfg, scene(cfg, s), lambda r: bad.append(("setup", r)))
                run_cues(pg, cfg, scene(cfg, s), lambda at, r: bad.append((f"cue {at!r}:", r)))
                if s != sid and s not in ids:
                    problems += sum(not r.startswith("ok:") for _, r in bad)
                    for where, r in bad:
                        print(f"  {s} (before {sid}) {where} {r}")
            for where, r in bad:  # ok: something the author should know, not a fault
                print(f"  {sid} {where} {r}"); problems += not r.startswith("ok:")
            for w in warns:
                print(f"  {sid} delayed action: {w}"); problems += 1
            pg.wait_for_timeout(600); pg.screenshot(path=os.path.join(out, sid + ".png"))
            stage_origin = urllib.parse.urlsplit(pg.url).netloc
            unstepped |= {"a cross-origin iframe" for f in pg.frames if f.url.startswith("http") and urllib.parse.urlsplit(f.url).netloc != stage_origin}
            b.close()
            print(sid, "checked;", f"uses {', '.join(sorted(unstepped))}: its timing isn't stepped, try record --realtime if it looks wrong"
                  if unstepped else "record path: frame-stepped")
    print(f"{problems} problem(s). End-state screenshots: {out}")
    return problems


SEG_V = ["-c:v", "libx264", "-qp", "0", "-preset", "ultrafast", "-pix_fmt", "yuv420p",  # lossless intermediate: B encodes once
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
SEG_A = ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
LOOP_STATS = {}  # scene -> (frame-loop wall seconds, video seconds), for synctest's speed gate
HOLD_S = 10.0  # in-flight requests younger than this hold the virtual clock (stepped); older ones (streams, long polls) don't


# Evaluated on the stage at an event's frame (stepped path only); results merge into events/<scene>.json.
PROBE_X = "(()=>{const p=toCanvas({left:cursorXY.x,top:cursorXY.y,right:cursorXY.x,bottom:cursorXY.y});return {x:+Math.min(1,Math.max(0,p.l/1920)).toFixed(3)}})()"
PROBE_RECT = ("(()=>{const e=findEl(%s);if(!e)return {};const r=toCanvas(e.getBoundingClientRect());"
              "return {rect:[r.l/1920,r.t/1080,(r.r-r.l)/1920,(r.b-r.t)/1080].map(v=>+v.toFixed(3)),...(UP.capBox()?{cap:UP.capBox()}:{})}})()")


def scene_plan(cfg, sid, draft, stepped):
    """(total seconds, [(t, js)] sorted, events) for one scene. Cues fire action_lead() before their word."""
    sc = scene(cfg, sid)
    cfg = on_stage(cfg, sc)
    devs = sc.get("_devices")
    text, st, en = timings(cfg, sid, draft)
    caps = captions(cfg, text, st, en)
    total = LEAD + en[-1] + sc.get("tail", TAIL)
    sched, events, acts = [], [], []
    for at, act in sc.get("cues", []):
        for a in act if isinstance(act, list) else [act]:
            t_ = max(0.0, LEAD + cue_time(text, st, at, sid) - action_lead(a, cfg))
            sched.append((t_, nowait(js_for(a, cfg))))
            ev = event_type(a)
            after = ((a.get("after", 0) or 0) if isinstance(a, dict) else 0) / 1000
            acts.append((t_ + after, a))
            for extra in click_offsets(a) if ev else []:
                e = {"t": round(t_ + after + extra, 3), "type": ev}
                if ev == "sign":
                    e["dur"] = a.get("ms", 1600) / 1000
                if ev in ("click", "key", "type", "sign"):
                    e["_probe"] = on_device(PROBE_X, devs and (a.get("on_device") or devs[0]))  # cursor x at that frame (stepped path), for panned SFX
                events.append(e)
            if isinstance(a, dict):  # where the result lands: the travel time after firing
                land = round(t_ + after + max(0.0, action_lead(a, cfg) - cfg.get("sync_lead_ms", 150) / 1000), 3)
                if a.get("lift") or "pulse" in a:
                    events.append({"t": land, "type": "sfx", "role": "pop"})
                q = next((a[k] for k in ("zoom", "lift", "spotlight") if isinstance(a.get(k), str)), None)
                if q:
                    events.append({"t": land, "type": "focus", "_probe": on_device(PROBE_RECT % json.dumps(q), devs and (a.get("on_device") or devs[0]))})
    mine = lambda a, n: isinstance(a, dict) and (a.get("on_device") or (devs or [None])[0]) == n  # every device has a pointer of its own
    for t, until in [c for n in devs or [None] for c in crowded([x for x in acts if mine(x[1], n)])]:
        msg = f"{sid}: a cursor action starts at {t:.2f}s but the previous one only lands at {until:.2f}s. Give it a later cue, or a shorter \"ms\""
        if not draft:
            raise SystemExit(msg)
        print("  CROWDED", msg)  # draft timing is a guess: warn only
    if cfg.get("captions", True) and cfg.get("captions") != "soft":  # soft: SRT and the muxed track only, no pill
        sched += [(LEAD + a, f"D.cap({json.dumps(t)})") for a, b_, t in caps] + [(LEAD + b_, "D.cap('')") for a, b_, t in caps]
    if not stepped:  # real time: a call shows up on screen ~PAINT s after it is made. Stepped: same frame, by construction
        sched = [(max(0.0, t - PAINT), js) for t, js in sched]
    sched.sort(key=lambda x: x[0])
    return total, sched, sorted(events, key=lambda e: e["t"])


def audio_args(cfg, sid, total, draft, vin="[0:v]", vf="null"):
    if draft:
        return ["-f", "lavfi", "-t", f"{total:.6f}", "-i", "anullsrc=r=48000:cl=stereo"], f"{vin}{vf}[v];[1:a]anull[a]"
    mp3 = os.path.join(cfg["_work"], "audio", sid + ".mp3")
    # adelay writes real silence; -itsoffset only shifted timestamps, which loudnorm then discarded (voice early by LEAD).
    # Linear gain to -16 LUFS (measured), not a dynamic loudnorm that rides the first syllables.
    return ["-i", mp3], (f"{vin}{vf}[v];[1:a]aresample=48000,adelay={int(LEAD * 1000)}:all=1,apad,atrim=0:{total:.6f},"
                         f"volume={-16 - tts.lufs(FF, mp3):.2f}dB,alimiter=limit=0.84:level=disabled,asetpts=PTS-STARTPTS[a]")


def check_seg(outp, sid, fps):
    dv, da = tts.stream_duration(FF, outp, "v") + 1 / fps, tts.stream_duration(FF, outp, "a")  # last packet start -> end
    if abs(dv - da) > 0.03 + 1 / fps:
        raise SystemExit(f"{sid}: A/V length mismatch, video {dv:.3f}s audio {da:.3f}s")


def cmd_record(cfg, ids, draft=False, realtime=False, lossless=False):
    """Default: frame-stepped. Frame i is page time i/fps exactly (vtshim.js), so audio alignment is exact by construction.
    --realtime: the v2 screencast path, for apps the shim can't step (workers, WebSockets, cross-origin iframes)."""
    from playwright.sync_api import sync_playwright
    segs = os.path.join(cfg["_work"], "segs"); os.makedirs(segs, exist_ok=True)
    edir = os.path.join(cfg["_work"], "events"); os.makedirs(edir, exist_ok=True)
    with sync_playwright() as p:
        for sid in ids:
            sc = scene(cfg, sid)
            total, sched, events = scene_plan(cfg, sid, draft, not realtime)
            outp = os.path.join(segs, sid + ".mp4")
            t_wall = time.time()
            if realtime:
                record_realtime(p, cfg, sc, sid, total, sched, draft, outp, lossless)
            else:
                record_stepped(p, cfg, sc, sid, total, sched, draft, outp, lossless, events)
            for e in events:
                e.pop("_probe", None)
            events.sort(key=lambda e: e["t"])
            json.dump([e for e in events if e["type"] != "focus" or "rect" in e], open(os.path.join(edir, sid + ".json"), "w"), indent=0)
            check_seg(outp, sid, cfg["fps"])
            print(sid, f"{total:.1f}s", "(draft)" if draft else "", f"rendered in {time.time() - t_wall:.0f}s", "->", outp, flush=True)


class Stepper:
    """Moves an armed page's clock one frame at a time, holding it while the app loads."""
    def __init__(self, pg, fps):
        self.pg, self.dt, self.held = pg, 1000 / fps, 0.0

    def step(self):
        h0, infl = time.time(), self.pg.demo_inflight  # a `go`, a fetch: the video never shows it waiting
        while any(time.time() - s0 < HOLD_S for s0 in list(infl.values())) and time.time() - h0 < HOLD_S:
            self.pg.wait_for_timeout(10)
        self.held += time.time() - h0
        self.pg.evaluate(f"__vt.advance({self.dt})")

    def wait(self, ms):
        for _ in range(round(ms / self.dt)):
            self.step()

    def ev(self, js):
        """Evaluate JS whose promise only resolves as the stepped clock moves (waiting for it outright would hang)."""
        self.pg.evaluate("(()=>{window.__r=null;Promise.resolve(%s).then(r=>window.__r=String(r),e=>window.__r='err:'+e)})()" % js)
        for _ in range(round(10000 / self.dt)):
            r = self.pg.evaluate("window.__r")
            if r is not None:
                return r
            self.step()
        return "err:no answer within 10 s"

    def fire(self, sched, t, k):
        """Run every scheduled call due by t; returns the index of the next one."""
        k0 = k
        while k < len(sched) and sched[k][0] <= t + 1e-9:
            r = self.pg.evaluate(sched[k][1])
            if r and str(r).startswith(("nf", "err")):
                print(f"  STEP {sched[k][0]:.2f}s {r}")
            k += 1
        if k > k0:
            self.pg.evaluate("__vt.hold()")  # animations the cues started sit at their t=0 in this frame
        return k


def open_scene(pg, cfg, sid, draft, stepper):
    """Bring an armed page to sid's first frame. Scenes sid continues from are played for real, only not captured, so their
    end state (open dialogs, running timers, cursor, camera) is exactly the one their own recording ends on."""
    ids = chain(cfg, sid)
    for s in ids:
        report = lambda r, s=s: print("  SETUP", r if s == sid else f"({s}) {r}")
        if s == ids[0]:
            run_setup(pg, cfg, scene(cfg, s), report)
            pg.wait_for_timeout(800); pg.evaluate("__vt.arm()")
        else:
            run_setup(pg, cfg, scene(cfg, s), report, stepper.ev, stepper.wait)
        if s != sid:
            total, sched, _ = scene_plan(cfg, s, draft, True)
            k = 0
            for i in range(max(1, round(total * cfg["fps"]))):
                k = stepper.fire(sched, i / cfg["fps"], k); pg.evaluate("D.sample(false)"); stepper.step()


def record_stepped(p, cfg, sc, sid, total, sched, draft, outp, lossless, events):
    fps = cfg["fps"]; n = max(1, round(total * fps)); total = n / fps  # whole frames; audio is cut to the same length
    two = cfg.get("scale", 1) == 2
    b, pg = open_stage(p, cfg, stepped=True)
    pg.on("console", lambda m: m.text.startswith("DEMO") and print("  LATE", m.text))
    stepper = Stepper(pg, fps); open_scene(pg, cfg, sid, draft, stepper)
    cdp = pg.context.new_cdp_session(pg)
    shot = {"format": "png"} if lossless else {"format": "jpeg", "quality": 92, "optimizeForSpeed": True}
    shot["captureBeyondViewport"] = False
    if two:  # clip.scale renders the page at 2x: real 3840x2160 pixels, downscaled with lanczos below
        shot["clip"] = {"x": 0, "y": 0, "width": 1920, "height": 1080, "scale": 2}
    vf = "scale=1920:1080:flags=lanczos:out_color_matrix=bt709:out_range=tv" if two else "scale=out_color_matrix=bt709:out_range=tv"
    aud, flt = audio_args(cfg, sid, total, draft, vf=vf + ",format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv")
    ff = subprocess.Popen([FF, "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", f"{fps:g}",
                           "-c:v", "png" if lossless else "mjpeg", "-i", "-", *aud, "-filter_complex", flt,
                           "-map", "[v]", "-map", "[a]", *SEG_V, *SEG_A, "-r", f"{fps:g}", "-t", f"{total:.6f}", outp],
                          stdin=subprocess.PIPE)
    k, stepper.held, texts = 0, 0.0, []
    t_loop = time.time()
    try:
        t0 = pg.evaluate("D.sample(false),__vt.now"); opening = pg.evaluate("D.framing()")
        events.append({"t": 0.0, "type": "watch"})  # the picture was sampled: no clip or orphan event means clean
        if opening:
            events.append({"t": 0.0, **opening})
        for i in range(n):
            t = i / fps
            k = stepper.fire(sched, t, k)
            for e in pg.evaluate(f"D.sample({json.dumps(i % max(1, round(fps / 2)) == 0)})"):
                e = {"t": round((e.pop("at") - t0) / 1000 if "at" in e else t, 3), **e}
                if e["type"] == "clip":
                    if e["texts"] == texts:
                        continue
                    texts = e["texts"]  # an empty list says everything is whole again
                events.append(e)
            for e in events:
                if e.get("_probe") and e["t"] <= t + 1e-9:
                    try:
                        e.update(pg.evaluate(e.pop("_probe")) or {})
                    except Exception:  # a stage without the helpers: the event just has no position
                        pass
            ff.stdin.write(base64.b64decode(cdp.send("Page.captureScreenshot", shot)["data"]))
            stepper.step()
    finally:
        ff.stdin.close(); rc = ff.wait(); b.close()
    if rc:
        raise SystemExit(f"{sid}: ffmpeg failed ({rc})")
    if stepper.held > 0.5:
        print(f"  {sid}: held the clock {stepper.held:.1f}s for network requests")
    loop = time.time() - t_loop
    LOOP_STATS[sid] = (loop, total)
    print(f"  {sid}: {n} frames in {loop:.1f}s, {loop / total:.2f}x real time")


def record_realtime(p, cfg, sc, sid, total, sched, draft, outp, lossless):
    fdir = os.path.join(cfg["_work"], "frames", sid)
    assert os.path.commonpath([os.path.realpath(cfg["_work"]), os.path.realpath(fdir)]) == os.path.realpath(cfg["_work"])
    shutil.rmtree(fdir, ignore_errors=True); os.makedirs(fdir)
    b, pg = open_stage(p, cfg)
    pg.on("console", lambda m: m.text.startswith("DEMO") and print("  LATE", m.text))
    for s in chain(cfg, sid):  # ponytail: predecessors replay action by action, not on their recorded timing; the stepped path is exact
        run_setup(pg, cfg, scene(cfg, s), lambda r: print("  SETUP", r))
        if s != sid:
            run_cues(pg, cfg, scene(cfg, s), lambda at, r: print(f"  STEP ({s}) {at!r} {r}"))
    pg.wait_for_timeout(800)
    frames, cdp = [], pg.context.new_cdp_session(pg)

    def on_frame(e):
        frames.append((e["metadata"]["timestamp"], e["data"]))
        try:
            cdp.send("Page.screencastFrameAck", {"sessionId": e["sessionId"]})
        except Exception:  # a late frame after the browser closed
            pass
    cdp.on("Page.screencastFrame", on_frame)
    cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": 1920 * cfg.get("scale", 1), "maxHeight": 1080 * cfg.get("scale", 1), "everyNthFrame": 1})
    pg.wait_for_timeout(300); t0 = time.time(); k = 0
    while True:
        now = time.time() - t0
        while k < len(sched) and sched[k][0] <= now:
            r = pg.evaluate(sched[k][1])
            if r and str(r).startswith(("nf", "err")):
                print(f"  STEP {sched[k][0]:.2f}s {r}")
            k += 1
        if now >= total:
            break
        pg.wait_for_timeout(15)
    cdp.send("Page.stopScreencast"); b.close()
    # Chrome only sends a frame when the page repaints. The picture at t=0 is the last frame from before t0;
    # placing the first post-t0 frame at 0 instead shifted the whole scene earlier than its voice.
    pre = [d for ts, d in frames if ts < t0]
    fr = ([(0.0, pre[-1])] if pre else []) + [(ts - t0, d) for ts, d in frames if ts >= t0]
    if not fr:
        raise SystemExit(f"{sid}: no frames captured")
    fr[0] = (0.0, fr[0][1])  # ponytail: with no pre-t0 frame the first frame stands in from 0 (page was idle)
    lst = os.path.join(fdir, "list.txt")
    with open(lst, "w") as L:
        for n, (ts, d) in enumerate(fr):
            fn = f"f{n:05d}.jpg"; open(os.path.join(fdir, fn), "wb").write(base64.b64decode(d))
            nxt = fr[n + 1][0] if n + 1 < len(fr) else total
            L.write(f"file '{fn}'\nduration {max(nxt - ts, 0.001):.4f}\n")
        L.write(f"file 'f{len(fr) - 1:05d}.jpg'\n")
    vf = ("scale=1920:1080:flags=lanczos," if cfg.get("scale", 1) != 1 else "") + f"fps={cfg['fps']:g},tpad=stop_mode=clone:stop_duration=1,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv"  # the last frame holds to the end (cut by -t)
    aud, flt = audio_args(cfg, sid, total, draft, vf=vf)
    subprocess.run([FF, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, *aud, "-filter_complex", flt,
                    "-map", "[v]", "-map", "[a]", *SEG_V, *SEG_A, "-t", f"{total:.3f}", outp], check=True)
    shutil.rmtree(fdir, ignore_errors=True)


def cmd_sync(cfg, ids):
    """Per cue: when the word is spoken, when the action fires and when its visible result lands (all scene seconds)."""
    for sid in ids:
        sc = scene(cfg, sid); text, st, en = timings(cfg, sid)
        print(sid)
        for at, act in sc.get("cues", []):
            word = LEAD + cue_time(text, st, at, sid)
            for a in act if isinstance(act, list) else [act]:
                lead = action_lead(a, cfg); fire = max(0.0, word - lead)
                land = fire + lead - cfg.get("sync_lead_ms", 150) / 1000 + ((a.get("after", 0) or 0) / 1000 if isinstance(a, dict) else 0)
                verb = next(iter(a), "?") if isinstance(a, dict) else "group"
                print(f"  {str(at)[:28]:30} word {word:6.2f}  fire {fire:6.2f}  lands {land:6.2f}  picture leads {(word - land) * 1000:+5.0f} ms  {verb}")


def cmd_sheet(cfg, ids):
    from PIL import Image, ImageDraw
    out = os.path.join(cfg["_work"], "sheets"); os.makedirs(out, exist_ok=True)
    for sid in ids:
        v = os.path.join(cfg["_work"], "segs", sid + ".mp4")
        if not os.path.exists(v):
            print(sid, "not recorded"); continue
        d = tts.duration(FF, v); n = max(6, min(12, int(d / 4)))
        tiles = []
        for i in range(n):
            t = min(d * (i + 0.5) / n, max(d - 0.3, 0)); f = os.path.join(out, f"_{sid}_{i}.png")
            subprocess.run([FF, "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", v, "-frames:v", "1", f], check=False)
            if not os.path.exists(f):
                continue
            im = Image.open(f); im.thumbnail((640, 360)); tiles.append((t, im.copy())); os.remove(f)
        cols = 3; rows = (len(tiles) + cols - 1) // cols
        S = Image.new("RGB", (cols * 645, rows * 365), "white"); dr = ImageDraw.Draw(S)
        for i, (t, im) in enumerate(tiles):
            x, y = (i % cols) * 645, (i // cols) * 365; S.paste(im, (x, y))
            dr.rectangle([x + 4, y + 4, x + 70, y + 26], fill="black"); dr.text((x + 9, y + 9), f"{t:5.1f}s", fill="white")
        p = os.path.join(out, sid + ".png"); S.save(p); print(p)



def cmd_join(cfg):
    import assemble
    return assemble.join(cfg, FF, LEAD, scene, timings, captions)


def cmd_cost(cfg):
    per = {}
    for sc in cfg["scenes"]:
        for v, t in tts.scene_lines(sc, cfg):
            per[v] = per.get(v, 0) + len(t)
    for v, c in per.items():
        vc = cfg["voices"].get(v, {})
        print(f"{v:14} {c:6} chars  {vc.get('provider', 'openrouter')}  {vc.get('model', '(provider default)')}")
    tot = sum(per.values())
    print(f"total {tot} chars, about {tot / CPS / 60:.1f} min of speech. Check the model's per-character price on its provider page.")


def cmd_login(cfg, until):
    from playwright.sync_api import sync_playwright
    t = cfg["target"]
    if "url" not in t or not t.get("storage_state"):
        raise SystemExit("login needs target.url and target.storage_state in the storyboard")
    with sync_playwright() as p:
        b = p.chromium.launch(headless=False, channel=t.get("browser_channel")); ctx = b.new_context(); pg = ctx.new_page(); pg.goto(t["url"])
        print(f"Log in in the browser window. Waiting until the URL contains {until!r} (10 min max)...")
        end = time.time() + 600
        while time.time() < end and until not in pg.url:
            pg.wait_for_timeout(1000)
        if until not in pg.url:
            raise SystemExit("Timed out waiting for login")
        ctx.storage_state(path=os.path.join(cfg["_dir"], t["storage_state"])); b.close()
    print("Saved session to", t["storage_state"], "(treat it like a password; do not commit it)")


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__); return
    cmd = argv[1]
    if cmd == "voices":
        return tts.list_voices(argv[2] if len(argv) > 2 else None)
    if cmd == "init":
        dst = os.path.abspath(argv[2] if len(argv) > 2 else ".")
        os.makedirs(os.path.join(dst, "media"), exist_ok=True)
        f = os.path.join(dst, "storyboard.json")
        if os.path.exists(f):
            raise SystemExit(f"{f} already exists")
        shutil.copy(os.path.join(HERE, "..", "assets", "storyboard.example.json"), f)
        print("Created", f); return
    if len(argv) < 3:
        raise SystemExit(__doc__)
    if cmd in ("start", "report"):
        return getattr(spend, cmd)(argv[2])
    cfg = load(argv[2])
    rest, flags, pos = argv[3:], [], []
    for n, a in enumerate(rest):
        if a.startswith("--"):
            flags.append(a)
        elif not (n and rest[n - 1] == "--until"):
            pos.append(a)
    ids = pick(cfg, [] if cmd == "login" else pos)
    if cmd in ("check", "record", "all", "icons") and "--no-icons" not in flags:
        brands = set(re.findall(r'"(?:brand|icon)"\s*:\s*"(?:brand:)?([a-z0-9.+-]+)"', json.dumps(cfg)))
        if brands and (cmd == "icons" or '"brand' in json.dumps(cfg)):
            try:
                import icons
                icons.main([None, os.path.join(cfg["_dir"], os.path.basename(argv[2]))])
            except Exception as e:  # logos fall back to monochrome tiles; never block a recording
                print("icons: could not cache brand logos:", str(e)[:120])
        if cmd == "icons":
            return
    if cmd == "check":
        sys.exit(1 if cmd_check(cfg, ids) else 0)
    elif cmd in ("voice", "tts"):
        tts.generate(cfg, cfg["_work"], FF, set(ids) if len(ids) < len(cfg["scenes"]) else (), "--force" in flags)
    elif cmd == "record":
        cmd_record(cfg, ids, "--draft" in flags, "--realtime" in flags, "--lossless" in flags)
    elif cmd == "sheet":
        cmd_sheet(cfg, ids)
    elif cmd == "sync":
        cmd_sync(cfg, ids)
    elif cmd == "join":
        cmd_join(cfg)
    elif cmd == "cost":
        cmd_cost(cfg)
    elif cmd == "login":
        cmd_login(cfg, argv[argv.index("--until") + 1])
    elif cmd == "all":
        tts.generate(cfg, cfg["_work"], FF); cmd_record(cfg, ids, realtime="--realtime" in flags, lossless="--lossless" in flags); cmd_join(cfg)
    else:
        raise SystemExit(f"Unknown command {cmd}\n{__doc__}")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] in spend.STEPS:
        with spend.timed(sys.argv[2], sys.argv[1]):
            main(sys.argv)
    else:
        main(sys.argv)
