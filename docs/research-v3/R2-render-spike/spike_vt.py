"""Spike: deterministic 60 fps capture of the ui-demo-video stage via CDP virtual time.
usage: python spike_vt.py [--fmt png|jpeg] [--sub N] [--secs 3] [--out DIR]
Read-only use of the repo: imports demo.py helpers, never writes into the repo.
"""
import argparse, base64, json, os, sys, time
REPO = "C:/Users/Abdullah Naseem/Desktop/Codes/ui-demo-video"
sys.path.insert(0, REPO + "/scripts")
import demo  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--fmt", default="png"); ap.add_argument("--sub", type=int, default=1)
ap.add_argument("--secs", type=float, default=3.0); ap.add_argument("--fps", type=int, default=60)
ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"))
ap.add_argument("--fast", action="store_true", help="fast cursor sweep for the motion-blur test")
A = ap.parse_args()

cfg = demo.load(REPO + "/examples/acme-orders/storyboard.json")
cfg["_work"] = A.out  # keep anything demo writes out of the repo
sc = demo.scene(cfg, "before")
os.makedirs(A.out, exist_ok=True)
for f in os.listdir(A.out):
    if f.endswith((".png", ".jpg")): os.remove(os.path.join(A.out, f))

# A scripted timeline (scene seconds): CSS transition (chip + caption fade) plus a click.
if A.fast:
    sched = [(0.10, "D.moveXY(200,200,1)"), (0.30, "D.moveXY(1700,850,180)"), (0.70, "D.moveXY(250,850,180)")]
else:
    sched = [(0.20, "D.cap('Frame-stepped capture test')"),
             (0.50, demo.nowait(demo.js_for({"move": "label:Edit order 1048", "ms": 650}, cfg))),
             (1.30, demo.nowait(demo.js_for({"click": "label:Edit order 1048"}, cfg))),
             (2.40, "D.cap('')")]
PROBE = """(()=>{const f=document.getElementById('app');const w=f&&f.contentWindow;
  const c=document.getElementById('cap');return [performance.now(), w?w.performance.now():-1, document.timeline.currentTime,
  +getComputedStyle(c).opacity, Date.now()]})()"""

with sync_playwright() as p:
    b, pg = demo.open_stage(p, cfg)
    print("stage open", flush=True)
    demo.run_setup(pg, cfg, sc, lambda r: print("SETUP", r))
    pg.wait_for_timeout(800)
    cdp = pg.context.new_cdp_session(pg)
    expired = []
    cdp.on("Emulation.virtualTimeBudgetExpired", lambda e: expired.append(1))
    cdp.send("Emulation.setVirtualTimePolicy", {"policy": "pause"})

    def advance(ms):
        expired.clear()
        cdp.send("Emulation.setVirtualTimePolicy", {"policy": "advance", "budget": ms})
        t = time.time()
        while not expired:
            pg.wait_for_timeout(1)  # pumps CDP events (client-side sleep, not page time)
            if time.time() - t > 10: raise SystemExit("budget never expired")

    def shot():
        d = cdp.send("Page.captureScreenshot", {"format": A.fmt, **({"quality": 92} if A.fmt == "jpeg" else {}),
                                                 "optimizeForSpeed": True})["data"]
        return base64.b64decode(d)

    n = int(A.secs * A.fps); dt = 1000 / A.fps; k = 0; probes = []; t0 = time.time(); bytes_ = 0
    for i in range(n):
        frames = []
        for s in range(A.sub):
            tsub = (i + s / A.sub) / A.fps
            while k < len(sched) and sched[k][0] <= tsub + 1e-9:
                pg.evaluate(sched[k][1]); k += 1
            if s == 0: probes.append(pg.evaluate(PROBE))
            if i < 2: print("shot", i, s, flush=True)
            data = shot(); bytes_ += len(data)
            if i < 2: print("shot ok", flush=True)
            frames.append(data)
            advance(dt / A.sub)
        if A.sub == 1:
            open(os.path.join(A.out, f"f{i:05d}.{A.fmt[:3]}"), "wb").write(frames[0])
        else:  # average sub-frames -> motion blur
            import io
            import numpy as np
            from PIL import Image
            acc = sum(np.asarray(Image.open(io.BytesIO(x)).convert("RGB"), dtype=np.float32) for x in frames) / len(frames)
            Image.fromarray(acc.round().astype("uint8")).save(os.path.join(A.out, f"f{i:05d}.png"))
    wall = time.time() - t0
    b.close()

# timing accuracy: page clock step per frame vs the ideal 1000/fps
import statistics as st
pn = [x[0] for x in probes]; ifr = [x[1] for x in probes]; tl = [x[2] for x in probes]
steps = [b - a for a, b in zip(pn, pn[1:])]; isteps = [b - a for a, b in zip(ifr, ifr[1:])]; tsteps = [b - a for a, b in zip(tl, tl[1:])]
op = [round(x[3], 3) for x in probes]
res = {"frames": n, "sub": A.sub, "fmt": A.fmt, "wall_s": round(wall, 2), "render_x_realtime": round(wall / A.secs, 2),
       "ms_per_frame": round(wall * 1000 / n, 1), "MB_per_s_of_video": round(bytes_ / A.secs / 1e6, 1),
       "stage_clock_step_ms": [round(min(steps), 3), round(st.mean(steps), 3), round(max(steps), 3)],
       "iframe_clock_step_ms": [round(min(isteps), 3), round(st.mean(isteps), 3), round(max(isteps), 3)],
       "timeline_step_ms": [round(min(tsteps), 3), round(st.mean(tsteps), 3), round(max(tsteps), 3)],
       "caption_opacity_first_40": op[:40]}
print(json.dumps(res, indent=1))
json.dump({"res": res, "probes": probes}, open(os.path.join(A.out, "probe.json"), "w"))
