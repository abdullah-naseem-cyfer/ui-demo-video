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
