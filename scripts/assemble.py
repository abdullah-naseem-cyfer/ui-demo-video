"""Final assembly: join scene clips, transitions, fades, chapters, SRT."""
import os, subprocess
import tts


def join(cfg, FF, LEAD, scene, timings, captions):
    def srt_time(x):
        return f"{int(x // 3600):02d}:{int(x % 3600 // 60):02d}:{x % 60:06.3f}".replace(".", ",")
    
    
    def _join():
        ids = [s["id"] for s in cfg["scenes"]]
        segs = os.path.join(cfg["_work"], "segs")
        missing = [i for i in ids if not os.path.exists(os.path.join(segs, i + ".mp4"))]
        if missing:
            raise SystemExit(f"Record these scenes first: {missing}")
        out = os.path.join(cfg["_dir"], cfg.get("output", "demo.mp4")); os.makedirs(os.path.dirname(out), exist_ok=True)
        open(os.path.join(segs, "list.txt"), "w").write("".join(f"file '{i}.mp4'\n" for i in ids))
        joined = os.path.join(segs, "_joined.mp4")
        subprocess.run([FF, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(segs, "list.txt"), "-c", "copy", joined], check=True)
        D = tts.duration(FF, joined)
        meta, srt, t0, n = [";FFMETADATA1", f"title={cfg.get('title', '')}"], [], 0.0, 1
        for sid in ids:
            sc = scene(cfg, sid); d = tts.duration(FF, os.path.join(segs, sid + ".mp4"))
            meta += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={int(t0 * 1000)}", f"END={int((t0 + d) * 1000)}", f"title={sc.get('title', sid)}"]
            mf = os.path.join(cfg["_work"], "audio", sid + ".json")
            if os.path.exists(mf):
                text, st, en = timings(cfg, sid)
                for a, b, t in captions(cfg, text, st, en):
                    srt.append(f"{n}\n{srt_time(t0 + LEAD + a)} --> {srt_time(t0 + LEAD + b)}\n{t}\n"); n += 1
            t0 += d
        mfile = os.path.join(segs, "chapters.txt"); open(mfile, "w", encoding="utf-8").write("\n".join(meta) + "\n")
        subprocess.run([FF, "-y", "-loglevel", "error", "-i", joined, "-i", mfile, "-map_metadata", "1", "-map_chapters", "1",
                        "-vf", f"fade=in:0:15,fade=out:st={D - 0.8:.2f}:d=0.8", "-af", f"afade=in:st=0:d=0.3,afade=out:st={D - 0.8:.2f}:d=0.8",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)
        if srt:
            open(os.path.splitext(out)[0] + ".srt", "w", encoding="utf-8").write("\n".join(srt))
        print(f"{out}  {int(D // 60)}:{D % 60:04.1f}  {os.path.getsize(out) / 1048576:.1f} MB  ({len(ids)} chapters)")
    return _join()
