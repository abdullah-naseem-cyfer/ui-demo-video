"""A/V sync harness for the recorder. No TTS, no API keys.

  python -I scripts/synctest.py [--realtime] [--scale2] [--keep]

Each scene has a synthetic narration: a 1 kHz tone starts exactly when the word "FLASH" starts (per the timing file),
and a cue on "FLASH" turns the centre of the frame white. A bar sweeps the top of the frame at constant speed the
whole time. Measures, on the default frame-stepped path (60 fps):
  - clock: stage and app-iframe performance.now step per frame over 180 frames (must be exactly 1000/fps);
  - sync: flash time - tone time per segment (must be within one frame);
  - duplicates: frames mpdecimate would drop on the constant-motion bar (must be 0);
  - speed: frame-loop wall time / video time (target <= 3; a warning, since machine load moves it).
Runs with sync_lead_ms 0, so any offset is the pipeline's own. Also joins and reports the joined offsets (the join is
owned by assemble.py; reported, gated at 100 ms). --realtime tests the v2 screencast path with its old gates
(mean <= 25 ms, worst <= 100 ms).
"""
import json, os, re, shutil, subprocess, sys, tempfile, time, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
FF = __import__("imageio_ffmpeg").get_ffmpeg_exe()
FLASH = "(()=>{const d=document.createElement('div');d.style.cssText='position:fixed;left:660px;top:240px;width:600px;height:600px;background:#fff;z-index:2147483647';document.body.appendChild(d);setTimeout(()=>d.remove(),600);return 'ok'})()"
# Constant motion: a CSS keyframe animation (stepped through getAnimations) moving 32 px per 60 fps frame across the top.
BAR = ("(()=>{const s=document.createElement('style');s.textContent='@keyframes sweep{from{transform:translateX(0)}to{transform:translateX(1824px)}}';"
       "document.head.appendChild(s);const d=document.createElement('div');d.style.cssText='position:fixed;left:0;top:0;width:96px;height:96px;"
       "background:#f0f;z-index:2147483646;animation:sweep 0.95s linear infinite';document.body.appendChild(d);return 'ok'})()")
TEXT = "alpha bravo charlie FLASH delta echo"
WORD_AT = {"s1": 1.20, "s2": 0.60, "s3": 2.00}  # seconds into each narration


def fake_audio(work, sid, t_word):
    """Narration = silence + 0.4 s tone at t_word; char timings place 'FLASH' at t_word."""
    os.makedirs(os.path.join(work, "audio"), exist_ok=True)
    sr, dur = 44100, t_word + 1.5
    x = np.zeros(int(sr * dur))
    a = int(t_word * sr); x[a:a + int(0.4 * sr)] = 0.5 * np.sin(2 * np.pi * 1000 * np.arange(int(0.4 * sr)) / sr)
    wav = os.path.join(work, "audio", sid + ".wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((x * 32767).astype("<i2").tobytes())
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", wav, "-b:a", "192k", os.path.join(work, "audio", sid + ".mp3")], check=True)
    i = TEXT.index("FLASH"); n = len(TEXT)
    st = [max(0.05, t_word - 0.02 * (i - k)) for k in range(i)] + [t_word + 0.06 * (k - i) for k in range(i, n)]
    json.dump({"hash": "synctest", "text": TEXT, "start": st, "end": [s + 0.05 for s in st]}, open(os.path.join(work, "audio", sid + ".json"), "w"))


def info(path):
    """(fps, width, height) of the first video stream, from ffmpeg's stream listing (imageio-ffmpeg ships no ffprobe)."""
    err = subprocess.run([FF, "-hide_banner", "-i", path], capture_output=True, text=True, errors="replace").stderr
    m = re.search(r"Video:.*?(\d{3,5})x(\d{3,5}).*?([\d.]+) fps", err)
    return float(m[3]), int(m[1]), int(m[2])


def onsets(path):
    """(flash times, tone times) in seconds: frames whose centre goes white, audio where the 1 kHz tone starts."""
    rate = info(path)[0]
    raw = subprocess.run([FF, "-loglevel", "error", "-i", path, "-vf", "crop=200:200:860:440,scale=8:8,format=gray", "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, 64).mean(1)
    flash = [i / rate for i in range(1, len(fr)) if fr[i] > 200 and fr[i - 1] <= 200]
    pcm = np.frombuffer(subprocess.run([FF, "-loglevel", "error", "-i", path, "-ac", "1", "-ar", "48000", "-f", "s16le", "-"],
                                       capture_output=True, check=True).stdout, "<i2").astype(float)
    env = np.abs(pcm[:len(pcm) // 48 * 48]).reshape(-1, 48).max(1)  # 1 ms blocks
    on = env > 0.1 * env.max()
    tone = [i / 1000 for i in range(1, len(on)) if on[i] and not on[max(0, i - 200):i].any()]
    return flash, tone


def duplicates(path):
    """Frames mpdecimate drops on the top strip (where the bar sweeps): 0 means every frame moved."""
    err = subprocess.run([FF, "-hide_banner", "-i", path, "-vf", "crop=1920:96:0:0,mpdecimate,showinfo", "-f", "null", "-"],
                         capture_output=True, text=True, errors="replace").stderr
    kept = len(re.findall(r"\bn:\s*\d+", err))
    raw = subprocess.run([FF, "-loglevel", "error", "-i", path, "-vf", "crop=8:8:0:0,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    return len(raw) // 64 - kept


def clock_steps(cfg, fps, n=180):
    """Stage and app-iframe performance.now deltas per advance, (min, mean, max) ms each."""
    import demo
    from playwright.sync_api import sync_playwright
    probe = "[performance.now(), document.getElementById('app').contentWindow.performance.now()]"
    with sync_playwright() as p:
        b, pg = demo.open_stage(p, cfg, stepped=True)
        pg.evaluate("__vt.arm()"); pg.evaluate("__vt.advance(0)")  # arms the iframe
        xs = []
        for _ in range(n + 1):
            xs.append(pg.evaluate(probe)); pg.evaluate(f"__vt.advance({1000 / fps})")
        b.close()
    out = []
    for c in (0, 1):
        d = [b_[c] - a_[c] for a_, b_ in zip(xs, xs[1:])]
        out.append((min(d), sum(d) / len(d), max(d)))
    return out


def main(argv):
    import demo
    realtime = "--realtime" in argv
    tmp = tempfile.mkdtemp(prefix="ui-demo-synctest-")
    open(os.path.join(tmp, "app.html"), "w").write("<html><body style='margin:0;background:#000;height:100vh'></body></html>")
    sb = {"title": "sync", "output": "out/sync.mp4", "target": {"file": "app.html", "frame": "none"}, "captions": False,
          "voices": {"narrator": {"voice": "x"}}, "sync_lead_ms": 0, "transition": "fade", "scale": 2 if "--scale2" in argv else 1,
          "fps": 30 if realtime else 60, "intro": {"title": "Sync", "seconds": 2},
          "scenes": [{"id": s, "say": TEXT, "setup": [{"js": BAR, "wait": 50}], "cues": [["FLASH", {"js": FLASH}]]} for s in WORD_AT]}
    p = os.path.join(tmp, "storyboard.json"); json.dump(sb, open(p, "w"))
    cfg = demo.load(p); fps = cfg["fps"]; frame = 1000 / fps
    for s, t in WORD_AT.items():
        fake_audio(cfg["_work"], s, t)
    rows, fails, offs = [], [], []
    if not realtime:
        (smin, smean, smax), (imin, imean, imax) = clock_steps(cfg, fps)
        rows.append(f"clock step stage  min/mean/max {smin:.3f}/{smean:.3f}/{smax:.3f} ms (target {frame:.3f})")
        rows.append(f"clock step iframe min/mean/max {imin:.3f}/{imean:.3f}/{imax:.3f} ms")
        if max(abs(v - frame) for v in (smin, smax, imin, imax)) > 1e-6:
            fails.append("clock step not exact")
    t0 = time.time()
    demo.cmd_record(cfg, list(WORD_AT), realtime=realtime)
    wall = time.time() - t0
    video = 0.0
    for s in WORD_AT:
        seg = os.path.join(cfg["_work"], "segs", s + ".mp4")
        r, w, h = info(seg); f, t = onsets(seg); dup = duplicates(seg)
        video += demo.tts.duration(FF, seg)
        off = (f[0] - t[0]) * 1000 if f and t else float("nan")
        offs.append(off)
        rows.append(f"segment {s}: {w}x{h} @ {r:g} fps, flash {f[:1]} tone {t[:1]} offset {off:+.1f} ms, duplicated frames {dup}")
        if (w, h, r) != (1920, 1080, fps):
            fails.append(f"{s}: {w}x{h} @ {r:g}")
        if not realtime and dup:
            fails.append(f"{s}: {dup} duplicated frames")
        if not realtime and not abs(off) <= frame + 0.5:  # 0.5 ms: AAC/mp3 onset quantisation
            fails.append(f"{s}: offset {off:+.1f} ms > 1 frame")
    rows.append(f"render: {wall:.1f}s wall for {video:.1f}s of video = {wall / video:.2f}x real time including browser start-up")
    if not realtime:
        lw, lv = (sum(x[i] for x in demo.LOOP_STATS.values()) for i in (0, 1))
        rows.append(f"render: frame loop {lw:.1f}s for {lv:.1f}s = {lw / lv:.2f}x real time (gated at 3x)")
    if not realtime and lw / lv > 3:  # a CPU-bound measurement: warn, don't fail (other renders on the box move it)
        rows.append("WARN render slower than 3x real time (machine busy?)")
    demo.cmd_join(cfg)
    f, t = onsets(os.path.join(tmp, "out", "sync.mp4"))
    for k, (a, b) in enumerate(zip(f, t)):
        rows.append(f"joined #{k + 1}: flash {a:.3f} tone {b:.3f} offset {(a - b) * 1000:+.0f} ms")
        if abs(a - b) * 1000 > 100:
            fails.append(f"joined #{k + 1} offset")
        if realtime:
            offs.append((a - b) * 1000)
    if len(f) != len(t):
        fails.append(f"joined: {len(f)} flashes vs {len(t)} tones")
    if realtime:
        mean = sum(offs) / len(offs)
        if abs(mean) > 25 or max(abs(o) for o in offs) > 100:
            fails.append(f"realtime mean {mean:+.0f} ms")
    print("\n".join(rows))
    print("PASS" if not fails else "FAIL " + "; ".join(fails))
    if "--keep" in argv:
        print("kept", tmp)
    else:
        shutil.rmtree(tmp, ignore_errors=True)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
