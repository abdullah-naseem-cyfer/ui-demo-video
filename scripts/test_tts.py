"""Offline self-check for tts.py: parsing, alignment, pronunciation, pauses, mixed providers. Run: python -I scripts/test_tts.py"""
import json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tts

# pauses
assert tts._chunks("Hello. [pause 0.5] Next one [pause] end.") == [("Hello.", 0.5), ("Next one", 0.6), ("end.", 0.0)]
assert tts.scene_text({"say": "Hi [pause 1] there."}, {"voices": {"a": {}}}) == "Hi there."

# pronunciation maps back onto the written text
text = "Open PieCyfer and run SQL."
spoken, spans = tts._pronounce(text, {"PieCyfer": "Pie Cyfer", "SQL": "sequel"})
assert spoken == "Open Pie Cyfer and run sequel.", spoken
st = [i * 0.1 for i in range(len(spoken))]; en = [s + 0.1 for s in st]
ost, oen = tts._unmap(text, spans, st, en)
assert len(ost) == len(text) and ost[text.index("and")] == st[spoken.index("and")]
assert abs(ost[text.index("PieCyfer")] - st[spoken.index("Pie")]) < 1e-9
assert all(b >= a for a, b in zip(ost, ost[1:])), "timings must not go backwards"

# word timings (STT heard "20" as "twenty", dropped "the") still land on every character, in order
text = "We added twenty filters to the list."
words = [("We", 0.0, 0.2), ("added", 0.2, 0.5), ("20", 0.5, 0.9), ("filters", 0.9, 1.3), ("to", 1.3, 1.4), ("list.", 1.6, 2.0)]
st, en = tts._words_to_chars(text, words, 2.1)
assert len(st) == len(text) and all(b >= a - 1e-9 for a, b in zip(st, st[1:]))
assert st[text.index("filters")] == 0.9 and 1.4 <= st[text.index("the")] <= 1.6

# estimate covers the clip and stays ordered
st, en = tts._estimate("First sentence. Second one, with a comma.", 3.0)
assert st[0] < 0.2 and 2.0 < en[-1] <= 3.0 and all(b >= a - 1e-9 for a, b in zip(st, st[1:]))

# v3/v4: [tags] never reach the written text; with a tag the word timings equal the untagged take's (shifted by the tag)
v4 = {"provider": "elevenlabs", "model": "eleven_v4"}
assert tts.expressive(v4) and tts.expressive({"model": "elevenlabs/eleven-v4-turbo"}) and not tts.expressive({"model": "eleven_multilingual_v2"})
assert not tts._breaks(v4) and tts._breaks({"provider": "elevenlabs", "model": "eleven_multilingual_v2"})
assert tts._voice_settings(v4)["stability"] == 0.5 and "previous_text" in tts._eleven_opts(v4, "a", "b")
assert "previous_text" not in tts._eleven_opts({"model": "eleven_v3"}, "a", "b")
assert tts.scene_text({"say": "[confident] Mark shipped. [pleased] All five go out."}, {"voices": {"a": {}}}) == "Mark shipped. All five go out."
w, sp, spans = tts._spoken("[confident] Mark shipped. [pleased] Done.", None, True, "Warm walkthrough")
assert w == "Mark shipped. Done." and sp == "[Warm walkthrough] [confident] Mark shipped. [pleased] Done.", (w, sp)
plain_w, plain_sp, _ = tts._spoken("[confident] Mark shipped. [pleased] Done.", None, False)
assert plain_sp == plain_w == w
st = [i * 0.05 for i in range(len(sp))]; ost, oen = tts._unmap(w, spans, st, [x + 0.05 for x in st])
assert len(ost) == len(w) and ost[0] == st[sp.index("Mark")] and ost[w.index("Done")] == st[sp.index("Done")]

# OpenRouter JSON parsing (fake HTTP)
fake = {"audio": "SUQz", "media_type": "audio/mpeg", "characters": [{"text": c, "start": i * .05, "end": i * .05 + .05} for i, c in enumerate("Hi.")]}
tts._http = lambda *a, **k: (json.dumps(fake).encode(), "application/json")
os.environ.setdefault("OPENROUTER_API_KEY", "test")
audio, media, chars, words = tts._openrouter("Hi.", {"voice": "x"}, None, None)
assert audio == b"ID3" and chars[2][0] == "." and abs(chars[2][2] - 0.15) < 1e-9 and words is None

# end to end generate with fake audio-only + char-timed providers in one scene (needs ffmpeg)
try:
    FF = __import__("imageio_ffmpeg").get_ffmpeg_exe()
except ImportError:
    FF = None
if FF:
    def tone(text):
        p = tempfile.mktemp(suffix=".mp3")
        subprocess.run([FF, "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"sine=d={0.06 * len(text):.2f}", "-ac", "2", p], check=True)
        b = open(p, "rb").read(); os.remove(p); return b
    tts.PROVIDERS["fake_chars"] = lambda t, v, a, b: (tone(t), "audio/mpeg", [(c, i * .06, i * .06 + .06) for i, c in enumerate(t)], None)
    tts.PROVIDERS["fake_audio"] = lambda t, v, a, b: (tone(t), "audio/mpeg", None, None)
    cfg = {"voices": {"n": {"provider": "fake_chars"}, "g": {"provider": "fake_audio"}}, "align": "estimate", "pronounce": {"UI": "you eye"},
           "scenes": [{"id": "s1", "lines": [{"voice": "n", "say": "The UI is here. [pause 0.5] Look."}, {"voice": "g", "say": "Nice, thanks."}]}]}
    work = tempfile.mkdtemp()
    tts.generate(cfg, work, FF)
    m = json.load(open(os.path.join(work, "audio", "s1.json"), encoding="utf-8"))
    assert m["text"] == "The UI is here. Look. Nice, thanks." and len(m["start"]) == len(m["text"]) == len(m["end"])
    assert all(b >= a - 1e-6 for a, b in zip(m["start"], m["start"][1:]))
    look = m["start"][m["text"].index("Look")]; here_end = m["end"][m["text"].index("here.") + 4]
    assert look - here_end >= 0.5, (look, here_end)  # the pause is in the timings
    total = tts.duration(FF, os.path.join(work, "audio", "s1.mp3"))
    assert m["end"][-1] <= total + 0.1, (m["end"][-1], total)
    tts.generate(cfg, work, FF)  # cached: prints "unchanged"
print("tts self-check passed")
