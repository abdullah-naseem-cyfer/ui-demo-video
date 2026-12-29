# Backlog from competitive research

Evidence is in `competitive-research.md`. Items below name the tool that does it and link the source there.

**Architecture assumed:** Playwright drives `scripts/stage.html`; the page exposes a `window.D` director; plug-ins live in `scripts/stage/*.js`; `scripts/tts.py` makes the voice and word timings; `scripts/assemble.py` joins with ffmpeg; `scripts/demo.py` is the CLI.

**Effort:** S = under half a day, M = 1–2 days, L = 3+ days.

**Not checked:** sibling branches (`feat/camera`, `feat/voice`, `feat/transitions`, `feat/themes`, `feat/diagrams`) may already cover some items. This list was written against `main` at 919f4df. De-duplicate before starting.

## Summary

| # | Item | Pri | Effort |
|---|---|---|---|
| 1 | Camera leads the click, leaves soon after | P0 | S |
| 2 | Spring cursor with arc path and click press | P0 | M |
| 3 | Motion blur on fast cursor and camera moves | P0 | M |
| 4 | Target assertions and `check` in CI (stale-demo guard) | P0 | M |
| 5 | Word-by-word caption highlight | P0 | S |
| 6 | Single brand kit file | P0 | S |
| 7 | Click and key sounds, tied to the action | P0 | S |
| 8 | Zoom intensity presets and a zoom budget | P0 | S |
| 9 | Written step-by-step guide from the same storyboard | P1 | M |
| 10 | Localisation: one storyboard, many languages | P1 | M |
| 11 | Interactive HTML click-through export | P1 | L |
| 12 | Cursor stays constant size while zoomed; idle hide | P1 | S |
| 13 | Click effect styles | P1 | S |
| 14 | Redaction pass before recording | P1 | M |
| 15 | Seamless GIF loop and size budget | P1 | S |
| 16 | Typing that looks typed | P1 | S |
| 17 | Presenter bubble (photo or avatar clip) | P2 | M |
| 18 | Chapters as YouTube text and hotspots in HTML export | P2 | S |
| 19 | Caption entrance animation and burned-in style presets | P2 | S |
| 20 | View analytics | P2 | skip for now |

---

## P0

### 1. Camera leads the click, leaves soon after
- **Who does it:** Screen Studio zooms on clicks. Its users ask for zoom to "start sooner before mouse clicks" and "end faster after" and cannot set it.
- **Why:** this is the only specific auto-zoom complaint we found, and we can beat it. We know the click time before it happens; a recorder does not.
- **Sketch:** in `demo.py`, where cues become timed actions, give the auto-zoom camera two numbers: `lead_ms` (default 500) and `hold_ms` (default 900 after the last action in the zoomed region). Schedule `D.zoom` at `click_time - lead_ms - zoom_ms` so the camera has settled before the cursor arrives. Merge two zooms on the same region if they are under ~1.5 s apart, so the camera does not pump. Expose both under `camera` in the storyboard.
- **Effort:** S

### 2. Spring cursor with arc path and click press
- **Who does it:** Screen Studio ("steady, natural-looking glide"), Recordly (sway, bounce on click).
- **Why:** `D.moveXY` uses one CSS cubic-bezier on a straight line. Straight lines at constant easing read as a robot. Our cursor is synthetic, so we have no jitter to remove; we need to add life instead.
- **Sketch:** new `scripts/stage/cursor.js`. Replace the CSS transition with a per-frame update driven by the recorder's frame clock, not wall time, so it stays deterministic. Use a critically damped spring (stiffness and damping as two theme numbers) towards the target. Add a small perpendicular offset that peaks mid-move for a slight arc, scaled by distance. On click: scale the cursor to 0.85 for 90 ms and back. Seed any randomness from the scene id.
- **Effort:** M

### 3. Motion blur on fast cursor and camera moves
- **Who does it:** Screen Studio ("optics-based motion blur"), Recordly.
- **Why:** the single most visible difference between a premium recording and a screen capture. Also hides low frame rates during zooms.
- **Sketch:** two levels. (a) Cheap, in the stage: in `cursor.js` compute velocity per frame and apply a directional blur to the cursor element (SVG `feGaussianBlur` with `stdDeviation` on the movement axis, rotated to the direction). (b) Camera blur in `assemble.py`: record zoom segments at 2× frame rate and blend with ffmpeg `tmix=frames=2` (or `minterpolate` off, plain frame blending), only on segments flagged as camera moves so text stays crisp at rest. Start with (a); add (b) if the camera still looks steppy.
- **Effort:** M

### 4. Target assertions and `check` in CI (stale-demo guard)
- **Who does it:** Navattic "Recapture"; Clueso "Auto Updates" (Enterprise add-on); Storylane publishes a guide on demos going stale.
- **Why:** staleness is the complaint every interactive-demo vendor admits to. It is our strongest advantage, and we only own it if a changed UI fails loudly. Today a wrong target records without an error.
- **Sketch:** (1) `demo.py check --strict`: for each target, fail if the query matches more than one visible element or resolves to a different tag/role than last time. (2) `demo.py snapshot`: write `storyboard.lock.json` with, per action, the resolved element's role, text and bounding box. `check` diffs against it and prints "target moved / text changed / gone". (3) Ship a sample GitHub Action in `assets/` that runs `check --strict` on the app's PRs and `all` on release tags. (4) Optional `expect` on an action (`{"click": "Save", "expect": "Saved"}`) so a click that did nothing fails.
- **Effort:** M

### 5. Word-by-word caption highlight
- **Who does it:** Recordly (caption animations), Screen Studio 4 (caption styling), every short-form tool.
- **Why:** expected in social cuts. We already have word timings from alignment in `tts.py`, so this is mostly rendering.
- **Sketch:** pass word start/end times to the stage with each caption. `D.cap(words)` renders one `<span>` per word and a frame-clock loop toggles `.said` / `.now`. Styles in a theme: `caption.style = "plain" | "highlight" | "karaoke" | "pop"`. Default `plain` for 16:9 client videos, `highlight` for 9:16. Keep the SRT output as it is.
- **Effort:** S

### 6. Single brand kit file
- **Who does it:** Arcade Brand Kit, Clueso brand kit on all plans, Trupeer from Scale.
- **Why:** colleagues on other projects will reuse this skill. One file per client is what makes ten videos look like one series.
- **Sketch:** `brand.json` next to the storyboard: logo path, 2–3 colours, heading and body font, cursor style, caption style, intro/outro card, music bed, default voice, pronunciation table. The storyboard takes `"brand": "./brand.json"` and anything in the storyboard overrides it. Loaded once in `demo.py load()`. Move the pronunciation table here so brand names are fixed once per client.
- **Effort:** S

### 7. Click and key sounds, tied to the action
- **Who does it:** Screen Studio and Recordly [unverified for sound specifically]; standard in produced demo videos.
- **Why:** a click you can hear makes the cursor feel real. `assemble.py` already has `sfx_events`; check what it covers and fill the gaps.
- **Sketch:** have the recorder write each `click`, `type` and `press` time to the scene timings file. `sfx_events` maps them to short samples in `assets/sfx/` (soft click, key tick, whoosh on transition). Mix at about −24 dB under the voice. One switch: `sfx: "subtle" | "off"`. Key ticks: at most one every 60 ms, with small volume variation seeded from the scene id.
- **Effort:** S

### 8. Zoom intensity presets and a zoom budget
- **Who does it:** Tella (Adaptive, Subtle, Moderate, Intense).
- **Why:** authors and agents pick raw scales badly and over-zoom. "Cursor-following zoom can tire viewers." A named preset plus a lint is cheaper than a rule in prose.
- **Sketch:** `camera.intensity: "subtle" | "moderate" | "intense"` maps to a max scale (1.35 / 1.7 / 2.2) and a minimum hold. In `check`, warn when a scene has more than one zoom per ~6 s, a zoom shorter than 1.5 s, or a scale where the target's text would render above its native pixel size by more than the device scale factor allows (blurry text).
- **Effort:** S

## P1

### 9. Written step-by-step guide from the same storyboard
- **Who does it:** Scribe, Guidde, Clueso, Trupeer (all export a guide with a screenshot per step).
- **Why:** clients ask for "the doc version". The storyboard already holds the steps, the words and the targets.
- **Sketch:** `demo.py guide`: replay the scenes without voice, and at each `click`/`type` action take a screenshot with the target outlined (reuse the spotlight plug-in). Write `guide.md` and `guide.html` with step text taken from an optional `step` field on the action, falling back to the narration sentence that owns the cue. Images to `guide/`.
- **Effort:** M

### 10. Localisation: one storyboard, many languages
- **Who does it:** Clueso (voice and captions translated together, 150+ languages), Arcade (translate at generation), Trupeer (paid per language).
- **Why:** cues are tied to phrases, so a translated script breaks every cue unless the workflow handles it.
- **Sketch:** `locales/<lang>.json` holding, per scene, translated narration and a cue-phrase map (`"at": "Save"` → the translated phrase). `demo.py voice --lang de` and `record --lang de` produce `out/de/`. `check --lang de` fails on any cue phrase missing from the translated narration. Per-language voice and pronunciation table in the brand kit. If the app has its own locale switch, add `target.locale` so the UI matches the voice. Translation itself is done by the agent, reviewed by a human; say so in SKILL.md.
- **Effort:** M

### 11. Interactive HTML click-through export
- **Who does it:** Arcade, Supademo, Storylane, Navattic. Supademo turns one recording into video and click-through.
- **Why:** lets the client click through at their own pace. Covers the "interactive" loss without a hosted service.
- **Sketch:** `demo.py interactive`: per step, save a screenshot and the target's bounding box (same replay as item 9). Emit one self-contained `demo.html`: image per step, a pulsing hotspot on the box, the caption as a tooltip, next/back, a chapter list, optional per-step audio. No server, no tracking. Screenshot-based only; do not attempt HTML capture.
- **Effort:** L

### 12. Cursor stays constant size while zoomed; idle hide
- **Who does it:** Recordly ("keep cursor size constant"); Screen Studio idle hide [unverified].
- **Why:** a cursor at 2.2× zoom looks huge and cheap. A cursor parked over the content during a long sentence distracts.
- **Sketch:** in `cursor.js`, counter-scale the cursor by `1 / zoom` (or to a chosen fraction). Fade it out after ~2.5 s with no move and no upcoming action within 1 s; fade in 200 ms before the next move. Both known ahead of time from the timings.
- **Effort:** S

### 13. Click effect styles
- **Who does it:** Recordly (ripple, spotlight, burst, rings).
- **Why:** one ring is fine; a themed click effect is a cheap brand touch.
- **Sketch:** CSS-only variants of `#ring` selected by `theme.click = "ring" | "ripple" | "spot" | "none"`, coloured from the brand accent.
- **Effort:** S

### 14. Redaction pass before recording
- **Who does it:** Recordly Redact (emails, phones, faces; warns it can miss things).
- **Why:** the video goes to a client. A leaked real name costs more than any polish gains.
- **Sketch:** in `check`, read `D.text()` per scene and flag email, phone and long-number patterns plus any strings in a `target.sensitive` list. Report them with the scene id; the author adds them to `target.hide` or applies `blur`. Do not auto-blur silently: a missed match gives false comfort.
- **Effort:** M

### 15. Seamless GIF loop and size budget
- **Who does it:** Recordly ("loop cursor", "optimize size").
- **Why:** GIFs go in READMEs, emails and Slack, where size limits bite.
- **Sketch:** in the GIF export in `assemble.py`: two-pass palette (`palettegen` / `paletteuse` with `diff_mode=rectangle`), 12–15 fps, and a `max_mb` option that steps width down until it fits. For a loop, add an end action that returns the cursor and camera to the scene's starting state.
- **Effort:** S

### 16. Typing that looks typed
- **Who does it:** Screen Studio speeds up typing [unverified].
- **Why:** `D.type` uses a fixed 70 ms per character. Even spacing looks mechanical; long strings waste seconds.
- **Sketch:** seeded variation of ±35% per character, longer after spaces and punctuation; cap any single `type` at ~1.8 s by raising the rate. Pair with the key sound from item 7.
- **Effort:** S

## P2

### 17. Presenter bubble (photo or avatar clip)
- **Who does it:** Screen Studio and Recordly (webcam layouts), Synthesia/HeyGen/Clueso (avatars).
- **Why:** a face raises trust for sales demos. Avatars also draw the "stiff" complaint, so keep it optional and off by default.
- **Sketch:** `presenter: {image | clip, corner, shape}`. Stage draws a circular bubble; with a still image, pulse a ring from the voice amplitude so it reads as "speaking". With a clip (user-supplied, from HeyGen or a real recording), overlay in `assemble.py` and shrink it while zoomed. Do not integrate an avatar API until someone asks.
- **Effort:** M

### 18. Chapters as YouTube text and hotspots in the HTML export
- **Who does it:** interactive-demo tools (chapters, hotspots).
- **Why:** MP4 chapters exist already; most viewers meet chapters as a YouTube or Loom description.
- **Sketch:** write `chapters.txt` in `00:00 Title` form next to the MP4. Hotspots come free with item 11.
- **Effort:** S

### 19. Caption entrance animation and burned-in style presets
- **Who does it:** Recordly (fade, rise, pop).
- **Sketch:** CSS classes on `#cap`, chosen by theme. Follows item 5.
- **Effort:** S

### 20. View analytics
- **Who does it:** Loom, Supademo, Storylane, Navattic. About 83 G2 reviews of AI video tools ask for analytics.
- **Why not now:** needs hosting, which a local skill does not have. Hand the MP4 to whatever the team already uses (Loom, Wistia, YouTube unlisted) and note that in SKILL.md.
- **Effort:** skip

---

## Anti-patterns to avoid

1. **Zooming on everything.** Zoom is for targets smaller than about a fifth of the frame. A zoom on a wrong target is worse than none. Budget: roughly one zoom per 6 seconds at most.
2. **Late zoom.** The camera must be settled before the click. Arriving with the click, or after, is the documented Screen Studio complaint.
3. **Silent wrong targets.** Our equivalent of a misclick. A recording that looks confident and clicks the wrong "Save" is the worst output we can produce. Strict `check` and frame review are not optional.
4. **Stale video.** Do not ship a storyboard that nobody can re-run. Commit the storyboard, the brand kit and the lock file with the app.
5. **Mispronounced brand and product names.** The clearest tell of AI voice. Fill the pronunciation table before paying for `voice`.
6. **Avatar by default.** Stiff avatars are a cited complaint. A clean voice over a real UI beats an uncanny face.
7. **Watermarks, credits and upsell in the output.** No "made with" badge, ever. It is the most common free-tier complaint.
8. **Generic template look.** Stock gradient plus default font says "tool output". Use the client's brand kit, or a neutral theme with no decoration.
9. **Effects that fight the content.** Motion blur on text at rest, bouncing captions on a 16:9 client video, music louder than the voice, transitions on every cut.
10. **Hidden or paywalled controls.** G2 reviewers call out advanced options that are buried. Every knob we add gets a line in `references/` and a sane default.
11. **Non-deterministic motion.** Anything driven by wall-clock time or unseeded randomness will flicker or differ between takes (Remotion documents the same failure). Drive all animation from the frame clock.
12. **Real customer data on screen.** Run the redaction check; prefer a seeded demo account.
13. **Copying AGPL code.** Recordly is AGPL-3.0. Use it as a feature list, not a source.
14. **Uniform, mechanical input.** Constant typing speed, straight-line cursor paths, identical move durations.
15. **Huge outputs.** Give GIFs a size budget and keep MP4s at a sensible bitrate; a client's mail server is the real limit.
