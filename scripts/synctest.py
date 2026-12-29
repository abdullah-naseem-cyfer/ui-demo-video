"""A/V sync harness: measures picture-vs-voice offset in recorded segments and after join. No TTS, no API keys.

  python -I scripts/synctest.py [--keep]

Each scene has a synthetic narration: a 1 kHz tone starts exactly when the word "FLASH" starts (per the timing file),
and a cue on "FLASH" turns the whole frame white. Reports, per scene, flash time - tone time in ms (negative = the
picture leads). Runs with sync_lead_ms 0, so any offset is the pipeline's own. Exit 1 if the mean offset exceeds 25 ms or any single one 100 ms (capture jitter is 1-2 frames).
"""
import json, os, shutil, subprocess, sys, tempfile, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
FF = __import__("imageio_ffmpeg").get_ffmpeg_exe()
FLASH = "(()=>{const d=document.createElement('div');d.style.cssText='position:fixed;inset:0;background:#fff;z-index:2147483647';document.body.appendChild(d);setTimeout(()=>d.remove(),600);return 'ok'})()"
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


def onsets(path, n_expected):
    """(flash times, tone times) in seconds: frames whose centre goes white, audio where the 1 kHz tone starts."""
    raw = subprocess.run([FF, "-loglevel", "error", "-i", path, "-vf", "crop=200:200:860:440,scale=8:8,format=gray", "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, 64).mean(1)
    rate = 30.0  # outputs are 30 fps
    flash = [i / rate for i in range(1, len(fr)) if fr[i] > 200 and fr[i - 1] <= 200]
    pcm = np.frombuffer(subprocess.run([FF, "-loglevel", "error", "-i", path, "-ac", "1", "-ar", "48000", "-f", "s16le", "-"],
                                       capture_output=True, check=True).stdout, "<i2").astype(float)
    env = np.abs(pcm[:len(pcm) // 48 * 48]).reshape(-1, 48).max(1)  # 1 ms blocks
    on = env > 0.1 * env.max()
    tone = [i / 1000 for i in range(1, len(on)) if on[i] and not on[max(0, i - 200):i].any()]
    return flash, tone


def main(argv):
    import demo
    tmp = tempfile.mkdtemp(prefix="ui-demo-synctest-")
    open(os.path.join(tmp, "app.html"), "w").write("<html><body style='margin:0;background:#000;height:100vh'></body></html>")
    sb = {"title": "sync", "output": "out/sync.mp4", "target": {"file": "app.html", "frame": "none"}, "captions": False,
          "voices": {"narrator": {"voice": "x"}}, "sync_lead_ms": 0, "transition": "fade", "scale": 2 if "--scale2" in argv else 1,
          "intro": {"title": "Sync", "seconds": 2},
          "scenes": [{"id": s, "say": TEXT, "cues": [["FLASH", {"js": FLASH}]]} for s in WORD_AT]}
    p = os.path.join(tmp, "storyboard.json"); json.dump(sb, open(p, "w"))
    cfg = demo.load(p)
    for s, t in WORD_AT.items():
        fake_audio(cfg["_work"], s, t)
    demo.cmd_record(cfg, list(WORD_AT))
    worst, rows, offs = 0.0, [], []
    for s in WORD_AT:
        f, t = onsets(os.path.join(cfg["_work"], "segs", s + ".mp4"), 1)
        off = (f[0] - t[0]) * 1000 if f and t else float("nan")
        rows.append(f"segment {s}: flash {f[:1]} tone {t[:1]} offset {off:+.0f} ms"); worst = max(worst, abs(off)); offs.append(off)
    demo.cmd_join(cfg)
    f, t = onsets(os.path.join(tmp, "out", "sync.mp4"), 3)
    for k, (a, b) in enumerate(zip(f, t)):
        rows.append(f"joined #{k + 1}: flash {a:.3f} tone {b:.3f} offset {(a - b) * 1000:+.0f} ms"); worst = max(worst, abs(a - b) * 1000); offs.append((a - b) * 1000)
    if len(f) != len(t):
        rows.append(f"joined: {len(f)} flashes vs {len(t)} tones"); worst = float("inf")
    print("\n".join(rows))
    mean = sum(offs) / len(offs) if offs else float("nan")
    ok = abs(mean) <= 25 and worst <= 100  # capture jitter is one to two frames either way; a real offset moves the mean
    print("PASS" if ok else "FAIL", f"mean offset {mean:+.0f} ms, worst |offset| {worst:.0f} ms")
    if "--keep" in argv:
        print("kept", tmp)
    else:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
