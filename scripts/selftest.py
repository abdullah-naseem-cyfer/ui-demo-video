"""End-to-end self-test: check -> record --draft (stepped) -> record --draft --realtime (one scene) -> sheet -> join on the bundled example, in a temp copy. No TTS calls, no API keys.

  python scripts/selftest.py [storyboard.json] [--keep]

Exit code 0 when every assertion passes. --keep leaves the temp folder (path is printed) for inspection.
"""
import json, os, re, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEMO = os.path.join(HERE, "demo.py")
FF = __import__("imageio_ffmpeg").get_ffmpeg_exe()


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
