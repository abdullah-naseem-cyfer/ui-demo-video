"""Sound kit: the bundled CC0 recorded effects plus a few short generated stings, and the manifest assemble.py reads.

  python sounds.py kit <raw_dir>        trim + level the recorded CC0 sources into assets/sfx/ (one-off, maintainers)
  python sounds.py generate [--yes]     generate the stings with the ElevenLabs sound-effects API (cached by prompt hash)
  python sounds.py relevel              re-level cached stings from their kept .src.mp3 originals (no API call)
  python sounds.py manifest             re-measure every file and rewrite assets/sfx/manifest.json
  python sounds.py check                print level, duration and loudness per file (the play-check)

Levels are baked into the files: every effect is peak-normalised relative to a voice at -16 LUFS (voice peaks
about -2 dBFS), so a mixer plays them at unity. See references/sound-kit.md.
"""
import hashlib, json, os, re, subprocess, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SFX = os.path.normpath(os.path.join(HERE, "..", "assets", "sfx"))
GEN = os.path.join(SFX, "generated")
MANIFEST = os.path.join(SFX, "manifest.json")
VOICE_PEAK = -2.0  # dBFS: where a -16 LUFS voice peaks; R3 levels are relative to this
KENNEY_IF = "https://kenney.nl/assets/interface-sounds"
KENNEY_IMP = "https://kenney.nl/assets/impact-sounds"
KENNEY_UI = "https://kenney.nl/assets/ui-audio"
KEYS = "https://opengameart.org/content/keyboard-soundpack-1-typing-and-single-keystrokes"
CC0 = "CC0-1.0"

# Recorded kit: name -> (raw file, role, level dB re voice peak, source page). Levels from R3 §5.
KIT = {
    "click":       ("interface_click_002.ogg", "click", -12, KENNEY_IF),
    "click_soft":  ("interface_click_001.ogg", "click_soft", -16, KENNEY_IF),
    "key_1":       ("kb_keypress-001.wav", "key", -18, KEYS),
    "key_2":       ("kb_keypress-002.wav", "key", -18, KEYS),
    "key_3":       ("kb_keypress-003.wav", "key", -18, KEYS),
    "key_4":       ("kb_keypress-004.wav", "key", -18, KEYS),
    "type_burst":  ("kb_human_vel-001.wav", "type", -18, KEYS),
    "toggle":      ("interface_switch_002.ogg", "toggle", -12, KENNEY_IF),
    "tick":        ("ui_click1.ogg", "tick", -13, KENNEY_UI),
    "drop":        ("interface_drop_002.ogg", "drop", -14, KENNEY_IF),
    "notify":      ("interface_bong_001.ogg", "notify", -12, KENNEY_IF),
    "impact_soft": ("impact_impactSoft_medium_001.ogg", "impact", -8, KENNEY_IMP),
    "bell":        ("impact_impactBell_heavy_000.ogg", "bell", -10, KENNEY_IMP),
    "error":       ("interface_error_005.ogg", "error", -12, KENNEY_IF),
}
TYPE_BURST_S = 1.6  # the human-typing take is ~8 s; keep one phrase

# Generated stings: name -> (role, prompt, seconds, prompt_influence, level dB re voice peak). Keep the set <= 8.
STYLE = "clean, modern, minimal, premium tech product, dry, no reverb tail beyond what is described, no voice, no melody unless stated"
STINGS = {
    "logo":    ("logo", f"Short warm musical logo sting: soft felt piano chord with a gentle shimmer swell, resolves and rings out. {STYLE}", 3.5, 0.5, -8),
    "hero":    ("hero", f"Soft cinematic impact hit with a deep warm low thump and a short airy tail, for a product reveal. {STYLE}", 1.6, 0.5, -8),
    "riser":   ("riser", f"Soft short riser: filtered air and gentle tonal swell building up then stopping abruptly at the end. {STYLE}", 1.5, 0.5, -14),
    "success": ("success", f"Gentle two-note success chime, glassy marimba, bright but soft, quick decay. {STYLE}", 1.0, 0.5, -10),
    "whoosh":  ("whoosh", f"Subtle soft air whoosh passing by, smooth swish, mid frequencies, no low rumble. {STYLE}", 0.8, 0.5, -14),
    "whoosh_fast": ("whoosh", f"Quick light swipe whoosh, short airy swish, no low end. {STYLE}", 0.5, 0.5, -15),
    "pop":     ("pop", f"Gentle rounded bubble pop for a UI element appearing, soft and small, very short. {STYLE}", 0.5, 0.5, -14),
}
ELEVEN_SFX = "https://api.elevenlabs.io/v1/sound-generation"
SFX_MODEL = "eleven_text_to_sound_v2"


def ff():
    return __import__("imageio_ffmpeg").get_ffmpeg_exe()


def run(args):
    return subprocess.run([ff(), "-hide_banner", "-nostdin", *args], capture_output=True, text=True, errors="replace")


def peak_db(path):
    m = re.findall(r"max_volume: (-?[\d.]+) dB", run(["-i", path, "-af", "volumedetect", "-f", "null", "-"]).stderr)
    return float(m[-1]) if m else -99.0


def measure(path):
    """dur, sample peak, loudness (padded so a 50 ms click still gets a gated LUFS), landmark (time of the peak sample),
    and the energy share below 150 Hz / above 6 kHz (R3 acceptance for whooshes and repeated sounds)."""
    import numpy as np
    pcm = subprocess.run([ff(), "-v", "error", "-i", path, "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(pcm, dtype=np.float32)
    err = run(["-i", path, "-af", "apad=whole_dur=3,ebur128", "-f", "null", "-"]).stderr
    lu = re.findall(r"I:\s+(-?[\d.]+) LUFS", err)
    spec = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1 / 48000)
    tot = spec.sum() or 1.0
    return {"dur": round(len(x) / 48000, 3), "peak_db": round(float(20 * np.log10(np.abs(x).max() + 1e-9)), 1),
            "lufs": float(lu[-1]) if lu else None, "landmark_s": round(int(np.abs(x).argmax()) / 48000, 3),
            "low_share": round(float(spec[f < 150].sum() / tot), 3), "high_share": round(float(spec[f > 6000].sum() / tot), 3)}


def level(src, dst, level_db, extra=""):
    """Trim leading/trailing silence, fade the tail, peak-normalise to VOICE_PEAK + level_db, write 48 kHz mono OGG."""
    trim = "silenceremove=start_periods=1:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_threshold=-55dB,areverse"
    pre = f"{extra}," if extra else ""
    tmp = dst + ".tmp.wav"
    r = run(["-y", "-i", src, "-af", f"{pre}{trim}", "-ac", "1", "-ar", "48000", tmp])
    if r.returncode:
        raise SystemExit(r.stderr[-800:])
    d = float(re.findall(r"Duration: (\d+):(\d+):([\d.]+)", run(["-i", tmp]).stderr)[0][2])
    gain = VOICE_PEAK + level_db - peak_db(tmp)
    fade = f",afade=t=out:st={max(0.0, d - min(0.03, d / 3)):.3f}:d={min(0.03, d / 3):.3f}"
    r = run(["-y", "-i", tmp, "-af", f"volume={gain:.2f}dB{fade}", "-c:a", "libvorbis", "-q:a", "5", dst])
    os.remove(tmp)
    if r.returncode:
        raise SystemExit(r.stderr[-800:])


def cmd_kit(raw):
    for name, (src, role, lv, url) in KIT.items():
        extra = f"atrim=start=0.35:end={0.35 + TYPE_BURST_S},afade=t=in:d=0.01" if name == "type_burst" else ""
        level(os.path.join(raw, src), os.path.join(SFX, name + ".ogg"), lv, extra)
        print("kit", name)
    cmd_manifest()


def sting_hash(prompt, sec, infl):
    return hashlib.sha1(f"{SFX_MODEL}|{prompt}|{sec}|{infl}".encode()).hexdigest()[:10]


def sting_path(name):
    role, prompt, sec, infl, lv = STINGS[name]
    return os.path.join(GEN, f"{name}-{sting_hash(prompt, sec, infl)}.ogg")


def sting_filter(name):
    """Whooshes sit above the bed and the voice's chest: HP 150 Hz (R3 §5)."""
    return "highpass=f=150:p=2,highpass=f=150:p=2" if STINGS[name][0] == "whoosh" else ""


def cmd_relevel():
    """Re-level cached stings from their kept originals after a level or filter change, with no API call."""
    for n in STINGS:
        src = sting_path(n)[:-4] + ".src.mp3"
        if os.path.exists(src):
            level(src, sting_path(n), STINGS[n][4], sting_filter(n)); print("relevel", n)
    cmd_manifest()


def cmd_generate(yes):
    todo = [n for n in STINGS if not os.path.exists(sting_path(n))]
    if not todo:
        print("all stings cached"); return cmd_manifest()
    secs = sum(STINGS[n][2] for n in todo)
    print(f"will generate {len(todo)} sounds, {secs:.1f} s of audio, billed per generation by your ElevenLabs plan: {', '.join(todo)}")
    if not yes and input("go? [y/N] ").strip().lower() != "y":
        return
    sys.path.insert(0, HERE)
    key = __import__("tts").api_key("ELEVENLABS_API_KEY")
    os.makedirs(GEN, exist_ok=True)
    for n in todo:
        role, prompt, sec, infl, lv = STINGS[n]
        body = json.dumps({"text": prompt, "duration_seconds": sec, "prompt_influence": infl, "model_id": SFX_MODEL}).encode()
        req = urllib.request.Request(ELEVEN_SFX + "?output_format=mp3_44100_128", data=body, method="POST",
                                     headers={"xi-api-key": key, "Content-Type": "application/json", "User-Agent": "ui-demo-video"})
        mp3 = sting_path(n)[:-4] + ".src.mp3"
        with urllib.request.urlopen(req, timeout=120) as r:
            open(mp3, "wb").write(r.read())
            __import__("spend").charge("elevenlabs", SFX_MODEL, 0, r.headers, "sound")
        # stings keep their tails: trim only the lead-in silence; level as the others
        level(mp3, sting_path(n), lv, sting_filter(n))  # the .src.mp3 stays as the paid-for original
        print("generated", n)
    cmd_manifest()


def cmd_manifest():
    out = []
    for name, (src, role, lv, url) in KIT.items():
        p = os.path.join(SFX, name + ".ogg")
        if os.path.exists(p):
            out.append({"name": name, "file": f"{name}.ogg", "role": role, "level_db": lv, "licence": CC0, "source": url,
                        "origin": src, **measure(p)})
    for name, (role, prompt, sec, infl, lv) in STINGS.items():
        p = sting_path(name)
        if os.path.exists(p):
            out.append({"name": name, "file": os.path.relpath(p, SFX).replace("\\", "/"), "role": role, "level_db": lv,
                        "licence": "ElevenLabs-generated (paid-plan commercial use, see LICENSE.md)", "source": ELEVEN_SFX,
                        "prompt": prompt, "prompt_influence": infl, "model": SFX_MODEL, **measure(p)})
    # riser and whoosh align on a moment, not on their start: riser lands at its end, whoosh at its loudest point
    for e in out:
        if e["role"] == "riser":
            e["landmark_s"] = e["dur"]
    json.dump(out, open(MANIFEST, "w", encoding="utf-8"), indent=1)
    print(f"manifest: {len(out)} files -> {MANIFEST}")
    return out


def cmd_check():
    m = cmd_manifest()
    size = sum(os.path.getsize(os.path.join(SFX, e["file"])) for e in m)
    print(f"{'name':12} {'role':10} {'dur':>6} {'peak':>6} {'LUFS':>6} {'mark':>6} {'<150':>5} {'>6k':>5}")
    bad = []
    for e in m:
        print(f"{e['name']:12} {e['role']:10} {e['dur']:6.3f} {e['peak_db']:6.1f} {e['lufs'] or -99:6.1f} {e['landmark_s']:6.3f} "
              f"{e['low_share']:5.2f} {e['high_share']:5.2f}")
        if abs(e["peak_db"] - (VOICE_PEAK + e["level_db"])) > 1.0:
            bad.append(f"{e['name']}: peak {e['peak_db']} != target {VOICE_PEAK + e['level_db']}")
        if e["role"] == "whoosh" and e["low_share"] >= 0.5:
            bad.append(f"{e['name']}: {e['low_share']:.0%} energy below 150 Hz")
        if e["role"] in ("click", "key", "type", "tick") and e["high_share"] >= 0.4:
            bad.append(f"{e['name']}: {e['high_share']:.0%} energy above 6 kHz")
    print(f"kit size {size / 1024:.0f} KB")
    if size > 1024 * 1024:
        bad.append("kit over 1 MB")
    print("\n".join(["FAIL " + b for b in bad]) or "PASS")
    return not bad


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] not in ("kit", "generate", "relevel", "manifest", "check"):
        raise SystemExit(__doc__)
    if a[0] == "kit":
        cmd_kit(a[1])
    elif a[0] == "generate":
        cmd_generate("--yes" in a)
    elif a[0] == "relevel":
        cmd_relevel()
    elif a[0] == "manifest":
        cmd_manifest()
    else:
        sys.exit(0 if cmd_check() else 1)
