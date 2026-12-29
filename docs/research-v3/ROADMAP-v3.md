# ui-demo-video v3 roadmap

Decided 2026-12-29 from R1–R4, `v2-review.md`, `docs/v3-proposals.md`, `docs/backlog.md`, and my own pass over
`examples/showcase/out/Acme-Showcase.mp4` (83.3 s, 1080p30, 1.09 Mb/s video, stream tagged `bt470bg/unknown/unknown`).
Frames I pulled myself: 16.5, 21.9, 30.7, 43.0, 45.5, 53.5, 60.0 and 70.0 s, plus R1's two contact sheets.
Audio numbers are R3's measurements; nobody has listened, including me.

**One-line verdict.** v2 fixed the bugs. What is left is not a bug list: the film has no rhythm, no depth and no
peak. v3 is one release with one aim: **every seam, every hold and one hero moment feel edited by a person.**
Product outputs (guide, interactive export, lock file) wait for v3.1. They are valuable, but they do not change
how the film feels, and that is the complaint.

---

## 1. Diagnosis: what still reads as "automated"

Ranked by how much a viewer notices.

1. **Every seam is the same 2-second hole.** At 7.4, 21.6, 30.5, 48.0, 55.7 and 66.0 s the voice stops, the ducked
   bed sits 15 LU under it for 1.5–2 s, a pink-noise whoosh becomes the loudest thing in the film, and the voice
   comes back 0.8–1.0 s *after* the picture has changed. Six identical holes is a metronome. This is still the
   user's "audio cuts the scenes" and "audio is behind the screen", in a milder form than v1.
2. **The music is a hum, so nothing can be cut to it.** The bed has no energy above 1 kHz, no pulse, and the whole
   mix is mono (side channel −60.8 dB). With no beat there is no reason for any cut to land where it does.
3. **The product is small, flat and far away.** The app is a 70%-wide rectangle in a purple field with ~6 px table
   text (8–12 s, 36–44 s). At 48–55 s a third of the frame is an empty dark panel and the app shrinks further. The
   viewer never gets a legible, frame-filling look at the thing being sold.
4. **There is no hero moment.** The payoff at 45.5 s ("all five go out") is a wide shot where the proof is a thin
   toast and ten tiny green chips. It gets the same framing, speed and sound as "Edit" at 16 s. Then the stats card
   sits still from 66 to 76 s (frames at 72 s and 76 s are identical). Every scene runs about 7 s at one tempo.
5. **The camera is on the wrong thing, or on nothing.** At 16.5 s the zoom frames a blank form with clipped fields
   ("R 97204" cut off at the left edge) and nothing readable. At 43.0 s the voice says "Mark shipped" while the
   frame shows table rows and the bulk bar is out of shot. Between moves the picture is a still screenshot.
6. **Seams are mush and the frame is cluttered.** At 21.9 s the diagram fades in over the live table: two layouts
   double-exposed, plus a chip, a tag and a lower third. The caption pill covers the bottom of the UI at 16.5 s and
   43 s. Lower thirds describe the tool ("Icon diagram: compare, retire, label"), not the product. At 56–64 s the
   blur on fake customer names looks like a rendering fault. The cursor never leaves.
7. **The finish is screen-recording grade.** 30 fps, ±40 ms cue jitter, colour untagged, visible banding in the
   purple gradient at 0–4 s, thin type on the stat numbers. Least noticed item by item, but it is the floor
   everything else stands on.

---

## 2. v3 scope

Four agents, about 45 minutes each, no shared files. Items marked **(cut line)** are dropped first if an agent
runs long.

### File ownership

| Workstream | Owns (nobody else edits) |
|---|---|
| A. Render core | `scripts/demo.py`, new `scripts/vtshim.js`, `scripts/synctest.py`, `scripts/selftest.py` |
| B. Audio and join | `scripts/assemble.py`, `scripts/tts.py`, `scripts/test_tts.py` |
| C. Stage visuals | `scripts/stage.html`, `scripts/stage/*` (new `space.js`, `lift.js`, `type.js`), `scripts/cards.py` |
| D. Sound assets and QC gate (new files only) | new `scripts/music.py`, new `scripts/review.py`, new `assets/sfx/` |

Docs (`SKILL.md`, `references/*`) and the showcase storyboard are written by the coordinator after the four merge.

### Contracts (agree before anyone starts)

- **Storyboard keys.** Top level: `fps` (30 default, 60 for stepped), `captions: "burn" | "soft"` (default `burn`),
  `audio_lead` (0.3), `hero: "<scene id>"`, `music.bpm`, `music.end_on: "outro"`, `music.generate: {prompt, ...}`.
  Per scene: `audio_lead`, `l_cut`, `gap`, `space: "flat" | "tilt"`, `beats: <n>` (voice-less scene length in
  beats), `camera.drift`.
- **New action verbs.** A adds them to `js_for` in `demo.py` as plain pass-throughs; C implements them on `D`:
  - `{"lift": "<target>" | null, "scale": 2.2, "ms": 550}` → `D.lift(target, opts)`
  - `{"tilt": true | false | {rx, ry, rz}, "ms": 1200}` → `D.tilt(opts)`
  - `{"type": {"layout": "stack" | "swap", "words": [...], "at": [ms, ...]}}` → `D.type(opts)`
  - `{"pulse": "<target>"}` → `D.pulse(target)`
- **Clock.** C drives all new motion from `performance.now`, `requestAnimationFrame`, CSS transitions or WAAPI.
  Nothing else: that is what the shim steps.
- **`beats.json`** (written by D's `music.py`, read by B): `{"bpm": 100, "offset": 0.0, "downbeats": [s, ...], "end": s}`.
- **`timeline.json`** (written by B on every join, read by D): `[{"id", "start", "dur", "voice": [[s, e], ...]}]`.
- **`assets/sfx/manifest.json`** (written by D, read by B): `[{"file", "role", "dur", "peak_db", "landmark_s", "licence", "source"}]`.
  B falls back to today's synth when a role or the manifest is missing.
- **Segments.** A writes lossless H.264 (`-qp 0 -preset ultrafast`) at `cfg.fps`; B encodes once.

### A. Render core: frame-stepped capture

| # | Item | Acceptance | Effort | Depends on |
|---|---|---|---|---|
| A1 | **Port the R2 shim** (`research-v3/R2-render-spike/vtshim.js`) to `scripts/vtshim.js`; add pseudo-element seek and an in-flight-request hold. `open_stage(stepped=True)` installs it before `new_page`, with `--force-color-profile=srgb --font-render-hinting=none`. | Stage and app-iframe `performance.now` step exactly 16.667 ms (min = mean = max) over 180 frames. | 15 min | — |
| A2 | **Stepped `cmd_record` loop**: arm, then per frame fire cues with `t <= i/fps`, screenshot, advance. JPEG q92 piped to ffmpeg. Stepped is the default; `--realtime` keeps today's path. | `synctest` cue jitter ≤ 1 frame (16.7 ms; today ±40 ms). Zero duplicated frames on a constant-motion test clip (`mpdecimate` drops 0). Output is 1920×1080 at 60 fps. Single-worker render ≤ 3× real time. `selftest` passes on both paths. | 20 min | A1 |
| A3 | **Sharp zooms.** Capture at 2× when `scale: 2` (try Playwright `scale="device"`, then CDP `clip.scale`) and let B downscale with lanczos. | A 2.2× camera shot of table text is not softer than v2's at the same framing (side-by-side crop). If neither route works in 10 minutes, ship 1× and report it. | 10 min | A2 |
| A4 | `js_for` pass-throughs for `lift`, `tilt`, `type`, `pulse`; pass `captions` and `camera.drift` into the stage config; `check` accepts the new keys. | `check` passes on a storyboard using all four verbs; unknown verbs still fail. | 5 min | Contract |

Not in A for v3: parallel scene workers, adaptive motion blur, in-stage transitions.

### B. Audio and join

| # | Item | Acceptance | Effort | Depends on |
|---|---|---|---|---|
| B1 | **Fix the seams.** Trim TTS tails at generation (`silenceremove` on the reversed file), store the true last-word time, make punctuation zero-length in `runs()`. Default `gap` 0.35 s inside a flow, 0.8 s at a section change. | Per-file trailing silence ≤ 80 ms. In the re-joined v2 storyboard, no seam has momentary loudness more than 6 LU under the voice for longer than 0.6 s (in-flow) or 1.0 s (section change). Today: 1.5–2 s at 15 LU. | 10 min | — |
| B2 | **J-cut voice bus.** Place each scene's voice absolutely (`adelay` + `amix normalize=0`) as in R3 §7; picture graph unchanged. `audio_lead` 0.3 default, `l_cut` per scene, section seams 0. SRT, ducking and chapters shift with the voice. Write `timeline.json`. | Boundary report prints `voice leads picture by X ms`: 250–400 ms on every in-flow seam, and never later than +150 ms on any seam. No two voice segments overlap (asserted). `abs(audio_dur − video_dur) < 30 ms`. | 15 min | B1 |
| B3 | **Mix.** Voice chain (R3 §8). Bed: 4 dB envelope duck plus the band-split sidechain pocket. SFX from the manifest, high-passed at 200 Hz, panned to cursor x (±0.3), second of two events within 40 ms dropped. Oversampled master limiter. | −16 ±0.5 LUFS integrated; true peak ≤ −1.5 dBTP measured **after** AAC (today −1.2); side channel within 20 dB of mid (today 40 dB apart); no synthesised whoosh or tick when the manifest exists. | 10 min | D2 (falls back) |
| B4 | **Beat snap and back-timing.** Read `beats.json`. Nudge section seams to the nearest downbeat (≤ 150 ms, by `gap`/`tail`). Scenes with `beats: n` and no voice last exactly `n × 60/bpm`. `end_on: "outro"` puts the track's last downbeat on the outro's first frame. `hero` gets a 300 ms music dropout before its first frame. | Every section seam and every `beats` scene boundary is within ±1 frame of a beat; the last downbeat is within ±1 frame of the outro start; nudges are printed. | 10 min | D1 (skipped when no `beats.json`) |
| B5 | **Final encode.** One encode from lossless segments: CRF 16, `preset slow`, `tune animation`, yuv420p, BT.709 matrix, primaries and transfer tagged, `cfg.fps`. | `ffprobe` shows `yuv420p(tv, bt709)` at 60 fps; plays in QuickTime, Chrome and Firefox. | 5 min | A2 |
| B6 | **(cut line)** v4 branch in `tts.py`: treat `eleven_v4*` like v3 for breaks, strip `[tags]` from the alignment. Default model stays `eleven_multilingual_v2` at stability 0.5. | `test_tts.py`: a v4 response with tags yields the same word timings as the untagged text. | 10 min | — |

### C. Stage visuals

| # | Item | Acceptance | Effort | Depends on |
|---|---|---|---|---|
| C1 | **Never still.** Constant-speed drift while the camera rests (about 4% of frame width per second plus 0.3%/s scale), clamped so the target stays in frame. Two parallax background layers (0.3× and 0.6×). Static noise texture on the background only, to dither the gradient. | `freezedetect=n=0.001:d=0.5` reports nothing in any app or diagram scene. No visible banding at 0–4 s. Drift never pushes the cue target outside the safe area. | 8 min | — |
| C2 | **Lift.** `D.lift(target)`: the target rises out of the page (in-iframe clone with computed styles, real fonts), scales up with a growing shadow, and the page behind goes `blur(6px) brightness(.55)`; the camera pushes in. `D.lift(null)` reverses. If the clone is not solid in 20 minutes, ship the fallback: a hole-cut backdrop that blurs and dims everything except the target, plus the push-in. | On the showcase hero and bulk-bar shots: lifted element is ≥ 45% of frame width, body text cap-height ≥ 14 px at 1080p, in and out in 550 ms, nothing else sharp. Works on a `tr`, a modal, a toast and a fixed bar. | 15 min | A4 |
| C3 | **Tilt.** `#space` wrapper with perspective; `D.tilt()` springs to one house angle (start from `rotateX(14deg) rotateY(-18deg) rotateZ(2deg)`, perspective 1600 px, scale so the UI bleeds off the frame). Depth-falloff gradient. Cursor hidden while tilted. | On the showcase establishing shot: UI touches at least 2 frame edges, no browser chrome in frame after the first second, no cursor, drift continues through the hold. Tilt in or out takes 1.2 s without a text-sharpness pop at the end. | 10 min | A4 |
| C4 | **Kinetic type.** `type.js` with two layouts: `stack` (words land one per timestamp) and `swap` (a word or number replaces another in place, counting when numeric). Display weight 700, 96–160 px, no pill. | Each word appears within ±1 frame of its `at` time. `swap` "20" → "4" is legible for ≥ 0.8 s at each end. | 8 min | A4 |
| C5 | **Clean frame.** `captions: "soft"` hides the pill (SRT and the muxed track remain). Cursor fades out after 1.2 s idle and under tilt or lift, back 300 ms before the next move. `D.pulse(target)`: 300 ms accent wash on a changed element. Stat numbers and card titles move to weight 600+. | With `soft`, no caption pixels in the master. No cursor visible in any shot without an action. The "Ready → Shipped" flip is visible at 100% playback without pausing. | 6 min | A4 |
| C6 | **(cut line)** Default seam is a hard cut; an incoming scene starts already drifting. | No frame in the film shows two layouts above 20% opacity at once (the 21.9 s fault). | 3 min | — |

### D. Sound assets and QC gate

| # | Item | Acceptance | Effort | Depends on |
|---|---|---|---|---|
| D1 | **`scripts/music.py`**: read `timeline.json`, build an ElevenLabs Music composition plan (sections sized to the scene groups, BPM in the prompt, an explicit ending section on the outro, instrumental), generate, write `media/bed.mp3` and `beats.json`. Print the cost and ask before spending. Reads the key with `tts.find_key`; never prints it. User-supplied file plus `music.bpm` is the fallback path and must work with no API call. | Track length within ±0.5 s of the cut. Band RMS at 1–4 kHz above −45 dB in voice gaps (today −64). `beats.json` grid matches the audible onsets within ±40 ms on a spot check of 8 beats (onset envelope, numpy). | 20 min | B2's `timeline.json` format; open question 1 |
| D2 | **`assets/sfx/`**: about 12 recorded CC0 files (Kenney Interface and Impact packs, a CC0 keyboard pack, one CC0 soft whoosh) with `manifest.json` and a `CREDITS.txt`. | Every file exists, is CC0 with its source URL recorded, whooshes have < 50% energy below 150 Hz, repeated sounds have < 40% above 6 kHz. Kit under 1 MB. | 12 min | — |
| D3 | **`scripts/review.py`**: the measurable gate for this whole release. From a finished MP4 it writes contact sheets at 0.5 s, the frames ±0.5 s around each seam, a `freezedetect` list, the per-seam momentary-loudness table, LUFS and true peak, the side/mid level, and the sync table. Exit non-zero when a threshold in this document fails. | Run on v2 it fails on at least: seam holes, true peak, mono, frozen stats card. Run on the v3 showcase it passes. | 13 min | — |

### Build order

All four start together. Integration order afterwards: D2 → B3, A2 → B5, B2 → D1 → B4, then A4 + C, then the
showcase (§5), then `review.py` on the result. Budget one further round for the showcase and fixes.

---

## 3. After v3

### v3.1: the product round (R4), ranked

1. `demo.py capture` → `steps.json` + step crops. Everything below reads it.
2. Lock file and `check --strict` (stale-UI guard). Our clearest moat.
3. Written guide export (MD, single-file HTML, PDF through Chromium).
4. PII and secrets lint on captured DOM text and URLs.
5. Local `review.html` with timecoded comments → `review.json` → `demo.py feedback`.
6. Vision-judge rubric on top of `review.py` (fresh subagent, scored, two rounds).
7. Three-take voice selection (WER, pace, pause, pitch range) and `eleven_v4` as the premium voice, once it passes a listen.
8. Parallel scene workers (render time back under real time).
9. Word-pop captions for the 9:16 cut, −14 LUFS social master.
10. Plugin manifests for Claude, Codex and Cursor.

### v4: ranked

1. Match-cut carriers across scenes (`carry`): the lifted element becomes the diagram node or stat. Highest ceiling.
2. In-stage `push` and `through` transitions, rendered at the boundary in one page.
3. Adaptive sub-frame motion blur on camera moves and cursor flicks.
4. Interactive HTML click-through export.
5. Speed ramps under music-only stretches.
6. Localisation: one storyboard, N languages, in the film, guide and interactive export.
7. `scout` from a URL and `import` from a Chrome Recorder JSON.
8. Brand kit file, templates per demo type, style gallery.
9. Docker image and GitHub Action for re-render on deploy.
10. Accessibility bundle: VTT per language, transcript, described-audio track.

---

## 4. Cut or refuse

| Refused | Why |
|---|---|
| Remotion or HyperFrames as the renderer | Neither can drive a live app; Remotion needs a paid licence above 3 people. Our own shim does the job in 65 lines. |
| `beginFrame` / headless-shell capture | Unsupported, breaks between Chrome releases, no cross-site iframes. |
| Full-frame grade and grain over the UI | Dirties text and inflates bitrate at 60 fps. Dither the background only. "Never recolour the captured UI." |
| 4:4:4 or 10-bit as the delivery file | Does not play in QuickTime or Firefox. Keep it as a `--master` flag later, if anyone asks (question 3). |
| Steep isometric tilt (−56°) as the default | Text is unreadable at that angle in a product walkthrough. One gentle three-quarter angle, used twice per film. |
| Motion blur in v3 | 4 sub-frames strobe and 16 cost 19× real time. 60 fps removes most of the judder that blur was meant to hide. |
| Speed ramps in v3 | Narration cannot ramp, so it needs voice-free stretches and a lint. Cut the dull time in the storyboard instead. |
| Bundled music library, Suno, Udio, Pixabay fetch | Licence burden or no legal API. Generate, or take the user's file. |
| Hosting, share links, analytics, A/B measurement | Needs a server. Against the skill's file-based position. |
| Avatar or presenter API, real-device footage | "Stiff" complaints, per-minute cost, and outside the skill's stated boundary. |
| Audio-reactive visuals, convolution room on SFX, synthetic breaths | Noise. None of it reads as "produced" in a UI film. |
| Lower thirds that name the tool's own features | They made the v2 showcase a feature list. The v3 showcase proves features by using them; the list goes in the README. |
| More diagram layouts | v2 added them. The remaining problem is that diagrams look like a different film, which C2 and the showcase address by building graphics from the UI's own parts. |
| Guide, interactive export, lock file in v3 | Right features, wrong round: none of them changes a frame of the film. They lead v3.1. |

---

## 5. The v3 showcase

Same app (`examples/acme-orders`), same story, re-cut around one hero moment. **75 s, 60 fps, 100 BPM** (one beat
0.6 s, one bar 2.4 s). Every section change sits on a downbeat. About 120 spoken words, down from about 190, so
the picture and the music carry more. `captions: "soft"`. No lower thirds. No blur (the data is fake). Cursor only
during actions. Times are targets; B4 snaps the real ones within ±150 ms.

| # | Bars | Time | Picture | Sound | Proves |
|---|---|---|---|---|---|
| 1. Cold open | 1–3 | 0.0–7.2 | Kinetic `stack` on the dark field: **"5 orders."** **"20 clicks."** **"Every morning."** One line per downbeat. Five box icons fill under the first line; the counter runs 0 → 20 under the second. | Music from bar 1, light pulse. Voice starts at 0.3 s. Soft impact on "20". | Kinetic type, beat-cut, icons |
| 2. Today | 4–8 | 7.2–19.2 | Hard cut on the downbeat into a **tilt** establishing shot of the old Orders list, drifting, no cursor, UI off three edges (2 bars). The plane flattens as the camera pushes to the Edit button. Edit, Shipped, Save: three clicks, each with a `swap` counter (1, 2, 3) top right, each state change pulsed. The form is framed whole this time. | Voice leads the cut by 300 ms (J-cut). Recorded clicks, panned to the cursor. | Tilt, drift, J-cut, pulse, panned SFX |
| 3. The turn | 9–10 | 19.2–24.0 | Cut to graphics made from the UI's parts: four icon tiles (Open, Change status, Save, Back) with **"× 5"** swapping to **"20"**. The tiles strike through left to right. | Customer voice over the graphic. The bed thins to pad only in bar 10, then drops out for the last 300 ms. | Icons and shapes, two voices, the silence before the drop |
| 4. Hero | 11–17 | 24.0–40.8 | New design, flat, 1.35× with no chrome. Filter, tick the top box (five rows tint, pulsed). Mark shipped. Confirm. **On the bar-15 downbeat (33.6 s, 45% in)** the five rows **lift** out of the page at 2.2×, the page blurs and dims behind them, and the five chips flip Ready → Shipped in a 60 ms stagger. `swap` type beside them: **20 → 4**. The longest hold in the film: 4.8 s, drifting. Then the toast lifts: "Customers notified". | The music's full arrangement lands on 33.6 s with one soft impact. 0.6 s of music alone, then the last voice line. Confirmation chime on the toast. | Lift, hero structure, music hit, back-timing |
| 5. Montage | 18–22 | 40.8–52.8 | Hard cut every bar, no fades. (a) Empty list at rest, then one tick and the bulk bar lifts. (b) **Tilt**: a row click, the side panel slides in and lifts. (c) The Undo button in the toast lifts and pulses. (d) Two bars: the three-icon track (Select, Mark shipped, Customers notified) with connectors drawing into the live checkbox and button. | Music up 4 dB, voice sparse: three short lines L-cut across the cuts. Pop on each lift. | Beat-cut, L-cut, lift and tilt again, diagram linked to the live app |
| 6. Payoff | 23–27 | 52.8–64.8 | Dark field, three stat tiles built one per bar with `swap` counting: **20 → 4** clicks, **2 → 1** screens, **0** trips back. Tiles drift; nothing sits still. The ask sets as a single type line: **"Say yes."** | Music pulls back under the voice. | Kinetic numbers, no frozen card |
| 7. Outro | 28–29 | 64.8–69.6 | "Made with ui-demo-video. One storyboard file. Recorded from the real app." | **The track's final downbeat lands on 64.8 s** and rings out. | `end_on: "outro"` |
| 8. Credits | — | 69.6–75.0 | PieCyfer 3D credits (`credits.preset: "piecyfer"`, `style: "3d"`, "Developed by", piecyfer.com), 5.4 s. | Ring-out tail, then silence for the last second. | Credits kit, unchanged |

### Narration

Narrator: the v2 voice at stability 0.5 (see question 2). Customer: the v2 customer voice.

1. **Open.** "Every morning, Jordan's team ships five orders. On today's screen, that takes twenty clicks."
2. **Today.** "The list is clear, and nobody needs training on it. But each order is opened, changed and saved on its
   own. Edit. Shipped. Save. Then back to the top."
3. **Turn.** Customer: "Can't I just ship everything that's ready in one go?"
4. **Hero.** "You can. Filter to Ready to ship, and tick the box at the top. Mark shipped. Confirm once."
   *(music alone for one beat after the lift)* "All five go out, each with an email to the customer."
5. **Montage.** "The actions show up only when something's selected." / "An order opens beside the list." /
   "And there's an undo." / "Each step is a real control on the screen."
6. **Payoff.** "Twenty clicks, now four. One screen in place of two. If that's how your team works, say yes, and
   it goes into the next release."

`display` keeps the v2 number spellings (20, 4, 5, 1 screen, of 2).

### Music brief (for `music.py`)

Instrumental, 100 BPM, 4/4, felt piano and soft Rhodes over a light brushed pulse, warm pad. Sections: intro 3 bars
(pulse and piano) · build 5 bars · thin 2 bars (pad only, drop out at the end) · **full 7 bars, entering hard on
bar 15** · lift 5 bars (brighter, claps) · settle 5 bars · ending 2 bars with a clear final hit on its first beat ·
tail 5 s ring-out.

### Showcase passes when

`review.py` exits 0, and: hero starts before 45% of the runtime; no shot is still for 0.5 s; shot lengths have a
standard deviation of at least 40% of the mean; at least four cuts sit within one frame of a downbeat; the lifted
rows are readable on a phone.

---

## 6. Risks and open questions

### Risks

1. **The R2 spike was in a temp folder.** I copied `vtshim.js`, the three spike scripts and the comparison images
   to `research-v3/R2-render-spike/`. Workstream A starts from that copy.
2. **The shim will not suit every app.** Workers, WebSockets and cross-origin iframes are not stepped. `--realtime`
   stays as the fallback and `check` should say which path a storyboard gets.
3. **The lift clone is the riskiest visual.** Table rows and elements inside stacking contexts clone badly. The
   hole-cut fallback is specified so the showcase is not blocked.
4. **Generated music may lose on taste.** motion-video-kit reported that generated beds landed the timing and lost
   on taste four rounds running. Budget three generations and keep the user-file path working.
5. **Nobody has listened to anything.** Every audio claim in R3 is a measurement. The v3 mix needs one human listen
   before it is called done.
6. **60 fps doubles frames.** Expect roughly 2.25× real-time capture on one worker and a larger file. Acceptable
   for v3; parallel workers are first in line for v3.1 if render time hurts.
7. **Integration is the real schedule risk.** Four agents meet at `js_for`, `timeline.json`, `beats.json` and the
   manifest. The contracts in §2 are the mitigation; a fifth, short integration pass is still needed.

### Questions for the user

1. **ElevenLabs Music on the Starter plan.** The Music Terms list extra restrictions for lower tiers, and exclude
   film, TV and games on all self-serve plans. Can you confirm Starter covers commercial client demo videos, or
   should we plan on an upgrade, or on you supplying a licensed track? Until you answer, `music.py` generates for
   the showcase only and the skill tells users to check their own plan.
2. **v4 or v2 voice, by ear.** Four takes of the same line are in `R3-audio-spike/` (`v2.mp3`, `v3.mp3`, `v4.mp3`,
   `v4turbo.mp3`). v4 measures livelier and has shorter pauses, but its pitch sits 30 Hz higher on the same voice
   ID, which may mean the voice sounds like a different person. Which do you prefer? The v3 showcase stays on v2 at
   stability 0.5 unless you pick v4.
3. **Do 4:4:4 masters matter to you?** They keep coloured text and thin lines crisper (SSIM 0.9969 against 0.9949)
   but will not play in QuickTime or Firefox. Our plan is 4:2:0 for everything and no master flag until someone
   hands the file to an editor. Is anyone doing that?
4. **Do you want a narrator-less mode?** Music plus kinetic type, under 45 s, for social and launch teasers. v3
   gives us the parts (type beats, beat-cut, `beats` scenes). Making it a supported mode with its own template is
   about half a day in v3.1. Worth it, or is narrated the only product?
5. **Is it acceptable that the v3 showcase ships 16:9 only?** With soft captions on the master, the 9:16 cut has no
   burned captions until the word-pop style lands in v3.1.
