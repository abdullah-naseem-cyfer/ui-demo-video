"""End-to-end self-test: check -> record --draft (stepped) -> record --draft --realtime (one scene) -> sheet -> join on the bundled example, in a temp copy. No TTS calls, no API keys.

  python scripts/selftest.py [storyboard.json] [--keep]

Exit code 0 when every assertion passes. --keep leaves the temp folder (path is printed) for inspection.
"""
import json, os, re, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEMO = os.path.join(HERE, "demo.py")
FF = __import__("imageio_ffmpeg").get_ffmpeg_exe()
os.environ["UI_DEMO_LEDGER"] = os.path.join(tempfile.gettempdir(), f"ui-demo-ledger-{os.getpid()}.jsonl")  # keep test runs out of the real cost log

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # the report draws with characters cp1252 lacks


def run(*args):
    t = time.time()
    p = subprocess.run([sys.executable, "-I", DEMO, *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = p.stdout + p.stderr
    return p.returncode, out, time.time() - t


def probe(path):
    """(duration seconds, has video, has audio) from ffmpeg's stream listing (imageio-ffmpeg ships no ffprobe)."""
    err = subprocess.run([FF, "-hide_banner", "-i", path], capture_output=True, text=True, errors="replace").stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
    d = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]) if m else 0.0
    return d, bool(re.search(r"Stream #.*Video: h264", err)), bool(re.search(r"Stream #.*Audio: aac", err))


def directed(tmp, ok):
    """Shots, honest clicks, dying annotations and "continue", on the bundled app."""
    sys.path.insert(0, HERE)
    import demo
    mc = lambda ms: {"moveclick": "x", "ms": ms}
    ok("overlapping clicks are caught, spaced ones are not",
       demo.crowded([(0.5, mc(450)), (0.35, mc(600))]) and demo.crowded([(0, {"select": ["a", "b"]}), (1.0, mc(450))])
       and not demo.crowded([(0, mc(450)), (0.6, mc(450))]))
    from playwright.sync_api import sync_playwright
    d = os.path.join(tmp, "directed")
    shutil.copytree(os.path.join(ROOT, "examples", "acme-orders", "app"), os.path.join(d, "app"))
    sb = os.path.join(d, "storyboard.json")
    json.dump({"title": "t", "fps": 15, "voices": {"narrator": {"voice": "x"}},
               "target": {"file": "app/index.html", "start": "#/old", "ready": "document.body.dataset.loaded === '1'"},
               "scenes": [
        {"id": "old", "say": "Click edit, then set the status to shipped, and save it. Next one.", "setup": [{"counter": "Clicks"}, {"cursor": [900, 300]}],
         "cues": [["edit", {"moveclick": "label:Edit order 1048"}], ["set", {"shot": "medium", "on": "css:.form"}], ["status", {"select": ["css:#old-status", "Shipped"]}],
                  ["shipped", {"circle": "css:#old-status"}], ["save", {"moveclick": "Save changes"}], ["Next", {"shot": "wide"}]]},
        {"id": "new", "say": "Select them all and press mark shipped.", "setup": [{"go": "#/new"}, {"counter": "Clicks"}],
         "cues": [["all", {"moveclick": "label:Select all"}], ["mark", {"moveclick": "css:#bulk .go"}], ["shipped", {"box": "css:.modal h2"}]]},
        {"id": "confirm", "say": "Confirm.", "continue": True, "cues": [["Confirm", {"moveclick": "css:.modal .btn.primary"}]]}]}, open(sb, "w"))
    cfg = demo.load(sb)
    demo.cmd_record(cfg, ["old"], draft=True)
    ev = json.load(open(os.path.join(cfg["_work"], "events", "old.json")))
    of = lambda k: [e for e in ev if e["type"] == k]
    ok("one order is honestly 4 clicks", len(of("click")) == 4 and [e["n"] for e in of("counter")] == [1, 2, 3, 4], str(ev)[:160])
    ok("clicks fall on their predicted frames", all(abs(a["t"] - b["t"]) < 0.25 for a, b in zip(of("click"), of("counter"))))
    ok("shots settle, nothing orphaned", [e["size"] for e in of("shot")] == ["medium", "wide"] and not of("orphan"))
    with sync_playwright() as p:
        b, pg = demo.open_stage(p, cfg, stepped=True)
        st = demo.Stepper(pg, cfg["fps"]); demo.open_scene(pg, cfg, "confirm", True, st)
        got = pg.evaluate("[!!findEl('css:.modal'), document.getElementById('tag').textContent, document.getElementById('fx').children.length, document.getElementById('cap').classList.contains('on')]")
        ok("continue: dialog and counter carried, box and caption not", got == [True, "Clicks: 2", 0, False], str(got))
        st.ev("D.click('css:.modal .btn.primary')"); st.wait(8000)
        # A crop wherever it lands must leave no text cut; a full-width target has no crop worth making.
        cut = {}
        for size, on in [("medium", "css:.search"), ("close", "css:tbody tr:nth-child(2) .pill"), ("close", "css:.head h1"), ("medium", "css:tbody tr:nth-child(4) .cust"), ("close", "css:.nav-foot")]:
            r = st.ev(f"D.shot('{size}',{{on:{json.dumps(on)},cut:true}})"); pg.evaluate("D.sample(false)")
            cut[on] = [r, pg.evaluate("cam.s"), [e["texts"] for e in pg.evaluate("D.sample(true)") if e["type"] == "clip"][0]]
        # The corner target may have no clean crop next to the dense table; then it must stay wide and say so.
        clean = lambda on, r, s, t: not t and (r == "ok" and s >= 1.25 or on == "css:.nav-foot" and r.startswith("ok:shot") and s == 1)
        ok("shots: zoomed, no text sliced", all(clean(on, *v) for on, v in cut.items()), str(cut))
        ok("clip probe sees a bad crop", pg.evaluate("D.zoomAt(700,450,1.7,0),camFrame(performance.now()),1") and st.wait(3000) is None
           and any(e.get("texts") for e in pg.evaluate("D.sample(true)")))
        r = st.ev("D.shot('close',{on:'css:tbody tr',cut:true})")
        ok("shots: under 1.25x stays wide", r.startswith("ok:") and pg.evaluate("cam.s") == 1, r)
        st.ev("D.box('css:.search')"); st.wait(300); pg.evaluate("D.annotate(null)"); st.wait(1100)  # fading out when the page changes
        up = pg.evaluate("document.getElementById('fx').children.length"); pg.evaluate("win().location.hash='#/old'"); pg.evaluate("D.sample(false)")
        ok("annotation dies with its target, mid-fade too", up == 1 and pg.evaluate("document.getElementById('fx').children.length") == 0, f"up={up}")
        st.ev("D.diagram({layout:'scene',nodes:[{id:'a',label:'A',at:[2,4]},{id:'b',label:'B',at:[9,4]}],edges:[{from:'a',to:'b',style:'dashed'}]},{mode:'manual'})"); st.ev("D.dreveal(['a'])"); st.wait(1500)
        op = "+getComputedStyle(document.querySelector('.de.s-dashed .ln')).opacity"; before = pg.evaluate(op); st.ev("D.dreveal(['b'])"); st.wait(1500)
        ok("dashed edge hidden until revealed", before == 0 and pg.evaluate(op) == 1, f"before={before}")
        b.close()
    try:
        json.dump({"target": {}, "scenes": [{"id": "a", "continue": True}]}, open(sb, "w")); demo.load(sb); msg = ""
    except SystemExit as e:
        msg = str(e)
    ok("continue on the first scene is refused", "first scene" in msg, msg)


PHONE = """<!doctype html><title>Job</title><style>body{margin:0;font:18px sans-serif;background:#f3f5f8}header{height:80px;background:#1d4e89;color:#fff;padding:20px}
section{padding:20px}#sig{display:block;width:350px;height:180px;background:#fff}button{width:350px;height:52px;margin-top:300px}button:focus{outline:4px solid red}</style>
<header>Boiler service</header><section><p>Please sign here</p><canvas id=sig width=350 height=180></canvas><input aria-label=Note><button id=done>Finish job</button></section>
<script>const x=sig.getContext('2d');let on=0;window.log=[];
sig.onpointerdown=e=>{sig.setPointerCapture(e.pointerId);on=1;log.push('down '+e.pointerType);x.beginPath();x.moveTo(e.offsetX,e.offsetY)};
sig.onpointermove=e=>{if(!on)return;log.push('move');for(const p of e.getCoalescedEvents())x.lineTo(p.offsetX,p.offsetY);x.stroke()};sig.onpointerup=()=>{on=0;log.push('up')};
done.onclick=()=>localStorage.job='Done'</script>"""
OFFICE = """<!doctype html><title>Office</title><style>body{margin:0;font:18px sans-serif;background:#fff}main{padding:300px 40px 0 700px}</style><main><h1>Jobs</h1><span id=s>Planned</span> <button id=inv>Invoice</button></main>
<script>addEventListener('storage',()=>s.textContent=localStorage.job);inv.onclick=()=>inv.textContent='Sent'</script>"""


def devices(tmp, ok):
    """A phone and a computer in one film: routing, sync, "continue", touch, signing, text beside the phone."""
    import demo
    from playwright.sync_api import sync_playwright
    d = os.path.join(tmp, "devices"); os.makedirs(os.path.join(d, "app"))
    for f, body in (("phone", PHONE), ("office", OFFICE)):
        open(os.path.join(d, "app", f + ".html"), "w").write(body)
    sb = os.path.join(d, "storyboard.json")
    film = {"title": "t", "fps": 15, "voices": {"narrator": {"voice": "x"}},
            "target": {"devices": {"phone": {"file": "app/phone.html", "viewport": [390, 844], "frame": "phone"},
                                   "office": {"file": "app/office.html", "viewport": [1280, 800], "frame": "browser"}}},
            "scenes": [
        {"id": "site", "say": "The customer signs on the phone, right there.", "setup": [{"beside": {"label": "On site", "title": "Signed at the door", "lines": ["One", "Two"]}}, {"counter": "Clicks"}],
         "cues": [["signs", {"sign": "css:#sig", "ms": 900}], ["right", {"reveal": "line:0"}]]},
        {"id": "both", "say": "Then finish the job, and the office can send the invoice at once.", "device": ["phone", "office"], "continue": True,
         "cues": [["finish", {"moveclick": "Finish job"}], ["office", {"moveclick": "Invoice", "on_device": "office"}], ["send", {"spotlight": "css:#s", "on_device": "office"}]]}]}
    json.dump(film, open(sb, "w"))
    cfg = demo.load(sb)
    sign = {"sign": "css:#sig", "ms": 900}
    ok("sign: leads by its travel and keeps the pointer busy", demo.action_lead(sign, {}) == 0.66 and demo.crowded([(0, sign), (1.0, {"moveclick": "x"})]) and not demo.crowded([(0, sign), (1.5, {"moveclick": "x"})]))
    demo.cmd_record(cfg, ["both"], draft=True)
    ev = json.load(open(os.path.join(cfg["_work"], "events", "both.json")))
    xs = [e.get("x") for e in ev if e["type"] == "click"]
    ok("devices: each click lands on its own device, none astray", len(xs) == 2 and xs[0] < 0.3 < 0.5 < xs[1] and not [e for e in ev if e["type"] in ("stray", "orphan")], str(xs))
    foc = [e for e in ev if e["type"] == "focus"]
    ok("devices: focus targets come with the caption's real place", len(foc) == 1 and foc[0]["rect"][0] > 0.5 and foc[0]["cap"][1] > 0.86, str(foc))
    ok("devices: one honest counter for both", [e["n"] for e in ev if e["type"] == "counter"] == [1, 2])
    with sync_playwright() as p:
        b, pg = demo.open_stage(p, cfg, stepped=True); st = demo.Stepper(pg, cfg["fps"]); demo.open_scene(pg, cfg, "site", True, st)
        on = lambda dev, js: pg.evaluate(demo.on_device(js, dev))
        act = lambda i, a: st.ev(demo.js_for(a, demo.on_stage(cfg, cfg["scenes"][i])))
        on("phone", "doc().querySelector('input').focus()"); r = act(0, sign); held = on("phone", "doc().activeElement.tagName"); log = on("phone", "win().log")
        ink = on("phone", "[...doc().querySelector('#sig').getContext('2d').getImageData(0,0,350,180).data].filter((v,i)=>i%4==3&&v>99).length")
        ok("sign: pointer events draw two strokes", r == "ok" and log[0] == "down touch" and [x for x in log if x != "move"] == ["down touch", "up"] * 2 and ink > 400 and held == "BODY", f"{r}, {ink} px of ink, {len(log)} events")
        text = lambda: pg.evaluate("(()=>{const r=D.on('phone').js(`document.querySelector('#beside>div').getBoundingClientRect().toJSON()`),f=D.on('phone').js(`$('shell').getBoundingClientRect().toJSON()`),c=$('cap').getBoundingClientRect();return [r.left-f.right,c.top-r.bottom,c.left-f.right]})()")
        pg.evaluate("D.cap('A caption that is long enough to need two whole lines of text in its narrow column.')"); before = text()
        r = act(0, {"shot": "close", "on": "css:#sig"}); st.wait(1300); after = text(); s = on("phone", "cam.s")
        ok("beside: phone, text and caption stay apart, also up close", r == "ok" and s > 1.5 and min(before + after) > 15, f"s={s}, gaps {[round(v) for v in before + after]}")
        a = act(0, {"reveal": "line:1"}), act(0, {"reveal": "line:7"}), act(0, {"beside": {"title": "x", "lines": list("abcd")}})
        ok("beside: lines reveal, a missing or fourth one is reported", a[0] == "ok" and a[1].startswith("nf") and a[2].startswith("err"), str(a))
        act(0, {"moveclick": "label:Note"}); st.wait(700); field = on("phone", "doc().activeElement.tagName")
        act(0, {"moveclick": "Finish job"}); st.wait(700)
        look = on("phone", "[doc().activeElement.tagName, getComputedStyle(document.querySelector('#cursor .dot')).display, getComputedStyle(document.querySelector('#cursor .arrow')).display, $('cursor').classList.contains('pointer')]")
        ok("touch: a dot, no hand, no focus left on a tapped button", field == "INPUT" and look == ["BODY", "block", "none", False], f"{field}, {look}")
        demo.run_setup(pg, cfg, cfg["scenes"][1], print, st.ev, st.wait)
        ok("devices: the hidden one heard the phone, and the phone kept its state", on("office", "doc().querySelector('#s').textContent") == "Done" and len(on("phone", "win().log")) == len(log))
        gap = pg.evaluate("(()=>{const r=n=>D.on(n).js(`$('shell').getBoundingClientRect().toJSON()`),p=r('phone'),o=r('office');return [p.left,o.left-p.right,1920-o.right,940-p.bottom,940-o.bottom]})()")
        ok("devices: side by side, clear of the captions", min(gap) > 10, str([round(v) for v in gap]))
        act(1, {"shot": "close", "on": "css:#s", "on_device": "office"}); st.wait(1200)
        ok("devices: a shot moves only its own device", on("office", "cam.s") > 1.25 and on("phone", "cam.s") == 1)
        on("office", "D.zoomAt(1040,330,2.4,0)"); st.wait(300)
        ok("devices: the clip probe watches the second device too", any(e.get("texts") for e in pg.evaluate("D.sample(true)")))
        b.close()
    msgs = []
    for bad in ({"device": "tablet"}, {"cues": [["signs", {"click": "x", "on_device": "office"}]]}):
        json.dump({**film, "scenes": [{**film["scenes"][0], **bad}]}, open(sb, "w"))
        try:
            demo.load(sb)
        except SystemExit as e:
            msgs.append(str(e))
    pr = os.path.join(tmp, "project")
    for f in ("phone/index.html", "office/index.html", "office/js/a.js", "office/.env", "office/auth.json", "secret.txt", "office-old/x.js"):
        os.makedirs(os.path.dirname(os.path.join(pr, f)), exist_ok=True); open(os.path.join(pr, f), "w").close()
    c = {"_dir": pr, "target": {"storage_state": "office/auth.json", "devices": {"p": {"file": "phone/index.html"}, "o": {"file": "office/index.html"}}}}
    root = demo.origin_and_start(c, demo.targets(c)["p"])[2]
    got = [f for f in ("phone/index.html", "office/js/a.js", "office/.env", "office/auth.json", "secret.txt", "office-old/x.js", "../project/secret.txt", "office/auth.json::$DATA", "office/AUTH.JSON", "office/auth.json.") if demo.app_file(c, root, "/" + f)]
    ok("devices: a page reads only the apps' own folders, no dotfile or login", got == ["phone/index.html", "office/js/a.js"], str(got))
    for f in (".env", "media/a.PNG", "media/flow.json", "keys.json", ".demo-work/icons/x.json", ".demo-work/s/audio.json"):
        os.makedirs(os.path.dirname(os.path.join(pr, f)), exist_ok=True); open(os.path.join(pr, f), "w").close()
    c["scenes"] = [{"setup": [{"diagram": "media/flow.json"}]}]
    got = [f for f in ("media/a.PNG", "media/flow.json", ".demo-work/icons/x.json", ".demo-work/s/audio.json", ".env", "keys.json", "secret.txt", "office/auth.json", "secret.txt::$DATA") if demo.media_file(c, f)]
    ok("media: pictures, named diagrams and icons only", got == ["media/a.PNG", "media/flow.json", ".demo-work/icons/x.json"], str(got))
    ok("devices: unknown or off-screen names are refused", len(msgs) == 2, str(msgs))


def main(argv):
    keep = "--keep" in argv
    args = [a for a in argv[1:] if not a.startswith("--")]
    src = os.path.abspath(args[0] if args else os.path.join(ROOT, "examples", "acme-orders", "storyboard.json"))
    tmp = tempfile.mkdtemp(prefix="ui-demo-selftest-")
    shutil.copytree(os.path.dirname(src), tmp, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".demo-work", "out"))
    sb = os.path.join(tmp, os.path.basename(src))
    cfg = json.load(open(sb, encoding="utf-8"))
    ids = [s["id"] for s in cfg["scenes"]]
    work = os.path.join(tmp, ".demo-work", os.path.splitext(os.path.basename(sb))[0])
    rows, logs = [], []

    def ok(name, cond, detail=""):
        rows.append((name, bool(cond), detail))

    rc, out, t = run("check", sb); logs.append(out)
    m = re.search(r"(\d+) problem\(s\)", out)
    ok("check: 0 problems", rc == 0 and m and m[1] == "0", f"{m[1] if m else '?'} problems, {t:.0f}s")

    rc, out, t = run("record", sb, "--draft"); logs.append(out)
    ok("record --draft exits 0", rc == 0, f"{t:.0f}s")
    nf = [l for l in out.splitlines() if "nf:" in l or "err:" in l]
    ok("record: no nf:/err: lines", not nf, "; ".join(nf)[:120])
    for sid in ids:
        f = os.path.join(work, "segs", sid + ".mp4")
        d, v, a = probe(f) if os.path.exists(f) else (0, False, False)
        ok(f"scene {sid}.mp4 > 1s", d > 1, f"{d:.1f}s")

    rc, out, t = run("record", sb, ids[0], "--draft", "--realtime"); logs.append(out)
    f = os.path.join(work, "segs", ids[0] + ".mp4")
    d, v, a = probe(f) if os.path.exists(f) else (0, False, False)
    ok("record --draft --realtime (v2 path) exits 0", rc == 0 and d > 1, f"{ids[0]} {d:.1f}s, {t:.0f}s")

    rc, out, t = run("sheet", sb); logs.append(out)
    missing = [s for s in ids if not os.path.exists(os.path.join(work, "sheets", s + ".png"))]
    ok("sheet: PNG per scene", rc == 0 and not missing, ", ".join(missing))

    rc, out, t = run("join", sb); logs.append(out)
    final = os.path.join(tmp, cfg.get("output", "demo.mp4"))
    d, v, a = probe(final) if os.path.exists(final) else (0, False, False)
    ok("join: final MP4 exists", rc == 0 and os.path.exists(final), f"{d:.1f}s")
    ok("final: h264 video + aac audio", v and a, f"video={v} audio={a}")

    directed(tmp, ok)
    devices(tmp, ok)

    p = subprocess.run([sys.executable, os.path.join(HERE, "spend.py"), "--selftest"], capture_output=True, text=True)
    ok("cost maths, retakes, time and helpers", p.returncode == 0, (p.stderr or p.stdout).strip()[-120:])
    rc, out, t = run("report", sb); logs.append(out)
    ok("report: every step logged, page written", rc == 0 and "ui-demo-video ─" in out and "Full report:" in out and os.path.exists(os.path.join(work, "cost-report.html")), out.strip().splitlines()[-1][:120])
    if os.path.exists(os.environ["UI_DEMO_LEDGER"]):
        os.remove(os.environ["UI_DEMO_LEDGER"])

    w = max(len(r[0]) for r in rows)
    print(f"\n{'CHECK'.ljust(w)}  RESULT  DETAIL")
    for name, passed, detail in rows:
        print(f"{name.ljust(w)}  {'PASS' if passed else 'FAIL'}    {detail}")
    failed = [r for r in rows if not r[1]]
    print(f"\n{len(rows) - len(failed)}/{len(rows)} passed. {'PASS' if not failed else 'FAIL'}")
    if failed:
        print("\n--- command output ---\n" + "\n".join(logs)[-4000:])
    if keep or failed:
        print("Work folder:", tmp)
    else:
        shutil.rmtree(tmp, ignore_errors=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
