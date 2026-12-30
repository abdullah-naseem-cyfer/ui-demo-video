# QC gate: `review.py`

Run it on every finished film before you hand it over:

```
python scripts/review.py path/to/storyboard.json
python scripts/review.py storyboard.json --video other.mp4 --no-sheets
```

It reads the joined MP4 and the work folder (`.demo-work/<stem>/`): `timeline.json` when `assemble.py` wrote one,
otherwise `segs/chapters.txt` plus `audio/<scene>.json` (narration placed `lead` = 0.5 s into each clip). It prints
PASS, FAIL, WARN, SKIP or PENDING per rule with timestamps, and writes `.demo-work/<stem>/qc/`:

- `report.json`: every measurement and rule result;
- `sheet_NN.jpg`: contact sheets, one frame every 0.5 s, 30 per sheet;
- `seam_NN_<t>.jpg`: frames at −0.5, 0 and +0.5 s around every scene change;
- `rubric.md`: the prompt for a vision critic. Its answer goes in `critic.json`, next to it.

| Exit code | Verdict | Meaning |
|---|---|---|
| 0 | PASS | every measured rule and the critic passed. The only code that means "hand it over" |
| 1 | FAIL | a rule failed, the critic scored something under 4 or did not say `ship`, or the input is wrong |
| 2 | PENDING | "measured gate passed, critic pending": `critic.json` is missing or older than the video |

**The critic is required.** Hand the `qc/` folder to a **fresh** subagent with `rubric.md` as its prompt (it must not see
the storyboard or your opinion), save its JSON reply as `qc/critic.json`, and run the gate again. Every score the rubric
lists must be there. A new `join` makes the old review stale. Never write `critic.json` yourself. A measured FAIL is not
up for debate.

SKIP means the evidence is missing (an older or `--realtime` recording was not sampled for them), not that the film is
fine: look at the sheets for that rule.

## Thresholds

Override any of them with a top-level `"qc": {...}` in the storyboard, and say why in the plan.

| Key | Default | Meaning |
|---|---|---|
| `dead_air_s` / `quiet_lu` | 0.8 s / 10 LU | quiet run inside a narrated scene |
| `seam_lu`, `seam_flow_s`, `seam_section_s` | 6 LU, 0.6 s, 1.0 s | hole at a seam (in-flow when the next scene's `gap` ≤ 0.5) |
| `voice_late_ms` | 150 | first word after a cut |
| `freeze_s` | 3.0 | identical picture (freezedetect, n = 0.001) |
| `lufs`, `lufs_tol`, `true_peak` | −16, 1.0, −1.5 | integrated loudness and true peak, decoded from the AAC |
| `side_mid_db` | 20 | side channel no more than 20 dB under mid |
| `max_overlays` | 3 | captions + chips + annotations + tags at once |
| `max_effects` | 2 | tilt, lift, kinetic type, stings and pulses in the whole film |
| `hero_max`, `hero_fail` | 0.45, 0.50 | hero scene starts before this fraction of the runtime: WARN past the first, FAIL past the second |
| `caption_band` | 0.16 | bottom fraction of the frame the burned caption owns |
| `clip_s` | 0.5 s | sliced text counts once a framing holds it this long |
| `min_scene_s` | 3.0 s | picture a narrated app or diagram scene needs; a `continue` chain is one shot and counts together |
| `result_hold_s` | 1.0 s | picture after a scene's last click, key or typing |
| `counter_lag_s` | 1.0 s | how far an on-screen click count may lead or trail its click |
| `max_framing_changes` | 2 | camera moves in one scene |

"Voice level" is the median momentary loudness while the narration speaks (falls back to integrated loudness).

## Rules and how to fix each failure

| Rule | Fails when | Fix |
|---|---|---|
| **Dead air inside a scene** | momentary loudness > 10 LU under the voice for > 0.8 s between the scene's start and its last word | Long pauses in the TTS: remove `[pause]`s and sentence-final ellipses, re-take with `previous_text`. Or the scene waits on a slow action: shorten the action, or let a sound (`notify`, `success`) or the music carry the gap |
| **Seam holes** | > 6 LU under the voice for > 0.6 s (in-flow) / 1.0 s (section) at a cut where both sides speak | The voice's tail and lead are both silent: trim TTS tails, set scene `gap` (0.35 in-flow, 0.8 section), J-cut with `audio_lead` 0.3. A `riser` that ends on the cut fills a section change. The table under the rule shows momentary loudness every 0.2 s from −1.2 s to +1.2 s |
| **Voice late after a cut** | first word > 150 ms after the picture changes | J-cut: `audio_lead` 0.3 (voice starts before the cut). The boundary report from `assemble.py` must read "voice leads picture by 250–400 ms" |
| **Frozen picture** | the frame is identical for > 3 s inside the scenes (end cards may hold) | Camera drift while resting (stage C1); split long holds; on a stats card, build tiles one per beat with `swap` counters; shorten the outro |
| **Loudness and true peak** | integrated outside −16 ±1 LUFS, or true peak above −1.5 dBTP after AAC | Oversampled master limiter (`aresample=192000,alimiter…,aresample=48000`) or limit at 0.79; normalise the voice bus before mixing |
| **Stereo image** | side more than 20 dB under mid (the film is mono) | Pan SFX to cursor x (±0.3); use a stereo bed or stereo stings; keep the voice centred |
| **Colour tagged BT.709** | the stream's matrix/primaries/transfer are not all bt709 | Final encode with `-colorspace bt709 -color_primaries bt709 -color_trc bt709` (and `scale=out_color_matrix=bt709`) |
| **Caption over focus target** | a focus rect overlaps the caption band while a caption shows. SKIP when events carry no `{"type": "focus", "rect": [x, y, w, h]}` (fractions of the frame) | frame the target higher (camera `pad`) or move the cue; switch to `captions: "soft"` only if the client agrees to captions off by default |
| **Overlays at once** | more than 3 of: burned caption, chips, lower third, `counter`, annotations (`box`, `callout`, `circle`, `highlight`, `spotlight`, `underline`), `tag`. Estimated from cues: an `{"annotate": null}` clears annotations | Clear annotations before adding new ones; drop chips and lower thirds; use `soft` captions on busy scenes |
| **Hero placement** | the `hero` scene starts after 50% of the runtime (WARN after 45%). SKIP when no `hero` is marked (mark one) | Cut the setup: fewer "today" beats, shorter cold open. The payoff belongs near the middle with a montage after it |
| **Gradient banding (advisory)** | in smooth background rows the luma holds flat for ≥ 24 px between 1-level steps, at 0.6/2.0/3.5 s. WARN only; SKIP when grain hides every flat run, which is what you want | The `--dither` grain in `stage/cards.css` covers the canvas, cards and kinetic type; re-record scenes made before it |
| **Sliced text** | a `clip` event's text stays cut by the frame edge for ≥ `clip_s`, until a new `shot` or a `clip` without it | Frame the whole row or panel, or use a wider shot |
| **Orphan annotation** | an `orphan` event: a box, circle or callout outlived its target | `{"annotate": null}` before the target goes |
| **Hidden action** | a cue's `js` contains `.click(`, `.value=`, `dispatchEvent` or `.submit(` (`setup` is exempt), or a click lands where the cursor is not | `moveclick` or `type`, so the cursor is seen doing it |
| **Click counter honest** | a `tag`/`counter` text ("Clicks: 4", "4 clicks") or a `counter` event differs from the click events shown so far in the scene and the `"continue": true` chain before it | Show every click you count, or drop the number |
| **Continuity** (WARN) | a scene opens on the route the previous one ended on, without `"continue": true`, and redoes clicks or typing in `setup` | `"continue": true` |
| **Long enough to read** | a narrated app or diagram scene under 3.0 s of picture, or a last action held < 1.0 s (not checked when the next scene continues) | Merge it with a neighbour; raise `tail` |
| **Camera restless** (WARN) | more than 2 `shot` events in one scene after its opening framing | One framing per idea |
| **Independent critic** | see above | Fix what it lists, `join`, review again |

Events live in `events/<scene>.json` in recording seconds. `timeline.json` carries each clip's `head` (seconds trimmed
off its front), so film time = `start + t - head`.

Also printed (info): shot count, mean length and standard deviation. The showcase target is sd ≥ 40% of the mean.

## Known limits

- Frozen picture uses frame difference at 640 px wide, so a slow drift under ~1 px/frame at that scale can read as
  frozen. Real drift (4% of width per second) passes.
- Overlay count is an estimate from the storyboard, not from pixels. Once the stage emits overlay on/off events it
  should use those.
- Seam and dead-air checks use loudness, so a loud bed hides a voice gap. That is intended: what matters is whether
  the viewer hears a hole.
- Hidden actions are found by pattern, so a `js` that calls a helper in the app is not caught. Continuity compares routes,
  not pixels. The critic covers both.
