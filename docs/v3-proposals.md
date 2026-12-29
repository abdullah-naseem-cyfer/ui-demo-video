# v3 proposals: from "automated" to "produced"

Extracted from `docs/video-skills-research.md`. Written against `main` at 583e4a8. `docs/backlog.md` (recorder-tool
research) is still valid; items there are referenced, not repeated. Sibling branches (`feat/audio2`, `feat/fx2`,
`feat/transitions`, `feat/voice`, `feat/visuals2`) were **not** checked: de-duplicate before starting.

**Effort:** S = under half a day, M = 1–2 days, L = 3+ days. **$** = needs a paid API.

The v2 feedback this list answers: transitions feel stuck on, audio cuts between scenes, the voice is not natural,
the voice trails the picture, diagrams are only flow charts, the circle annotation looks bad.

| # | Item | Answers | Pri | Effort | $ |
|---|---|---|---|---|---|
| 1 | Continuous voice track with J-cuts (`audio_lead`) | audio cuts between scenes | P0 | M | |
| 2 | `demo.py sync`: A/V sync report and negative cue offsets | voice trails the picture | P0 | S | |
| 3 | Bundled CC0 sound library with analysis; retire synthesised sfx | sound feels cheap | P0 | M | |
| 4 | In-stage velocity-matched transitions (`push`, `through`) | transitions | P0 | M | |
| 5 | Independent critic pass (`demo.py review`) | overall polish | P0 | S | |
| 6 | Annotation redraw: circle, underline, box | circling was not good | P0 | S | |
| 7 | Icon and shape primitives for diagrams and cards | not just flow charts | P1 | M | |
| 8 | Voice takes and performance presets | natural audio | P1 | S | $ |
| 9 | Per-cue music ducking and gap lift | music under voice | P1 | S | |
| 10 | Lints in `check`: reading floor, rhythm, seams, frozen time | pacing | P1 | S | |
| 11 | Music back-timing and beat-snap of section changes | music | P1 | M | |
| 12 | Poster frame as frame 0 | delivery | P1 | S | |
| 13 | Cursor continuity across cuts and click press | seams | P1 | S | |
| 14 | Generated sound effects and music (ElevenLabs) | sound | P2 | M | $ |
| 15 | Title sequence and end card templates | intro/outro | P2 | M | |
| 16 | Plan template: audio intent and seam column | workflow | P2 | S | |
| 17 | `demo.py inspect` and per-step element crops | wrong targets | P2 | S | |

---

## P0

### 1. Continuous voice track with J-cuts
- **Evidence:** HyperFrames: "Audio is the clock… never rush a read to fit a slot" and "crossfade has no carrier"
  ([motion-doctrine](https://github.com/heygen-com/hyperframes/blob/main/.claude/skills/motion-doctrine/SKILL.md)).
  Standard editing practice (J and L cuts). Our own `assembly.md`: a crossfade "only overlaps quiet edges, never
  words", which is exactly why each seam has ~0.7 s of nothing.
- **Why:** the most audible tell. Every scene ends, goes silent, fades, and the next one starts talking. A voice
  that runs across the picture change makes ten clips one film.
- **Sketch (`scripts/assemble.py`):** stop `acrossfade`-ing per-scene audio. Build the voice bus separately from the
  picture: `adelay` each scene's narration WAV to `starts[i] + LEAD − audio_lead[i]` and `amix` (`normalize=0`).
  Picture keeps `xfade`. New keys: top-level `"audio_lead": 0.3` and per-scene override; per-scene `"gap"` (seconds
  of voice silence wanted before this scene; default 0.35, section change 0.8). `timeline()` computes picture starts
  so that `voice_start(i) = voice_end(i−1) + gap(i)`, then `picture_start(i) = voice_start(i) − LEAD + audio_lead`.
  Guard: `audio_lead ≤ tail(i−1) + transition`. SRT and chapters shift with the voice, not the picture.
  `demo.py record` must keep each scene's app audio events relative to its own clip (unchanged).
- **Check:** assert in `selftest.py` that no two voice segments overlap and every inter-scene voice gap equals `gap`.
- **Effort:** M

### 2. `demo.py sync`: A/V sync report and negative cue offsets
- **Evidence:** guizang measures cue-to-action error in frames and reports rather than silently moving
  ([audio-and-qa](https://github.com/op7418/guizang-product-video-skill/blob/main/references/audio-and-qa.md), ideas
  only). Barty-Bart: "measure the exported MP4". Our `visual-language.md`: "`after` can only delay".
- **Why:** v2's "audio was behind what was on screen" is reveals firing at the start of a clause instead of on the
  key word, and there is no way to see it without watching. Also today you cannot lead a word without re-cueing.
- **Sketch:** (a) allow `"after"` to be negative, and add `"land": true` on `move`/`moveclick`/`zoom` meaning "finish
  on the cue" (schedule at `t_cue − ms`). In `demo.py`, where cues become timed actions, clamp at scene start and
  warn. (b) the recorder already writes `events/<scene>.json`; add every action's fire time and its visible-settle
  time (`t + ms`). (c) `demo.py sync` joins that with the word timings from `tts.py` and prints per cue:
  `scene  action  word  lead_ms`, flagging reveals outside −400…+80 ms and moves that land more than 150 ms after
  their word. Exit non-zero on any flag. Add to Phase 6.
- **Effort:** S

### 3. Bundled CC0 sound library with analysis; retire synthesised sfx
- **Evidence:** brag ships 228 Kenney CC0 files plus `sfx-analysis.json` with high-frequency risk per file and a
  moment→sound table ([audio.md](https://github.com/latent-spaces/brag/blob/main/skills/brag/references/audio.md), MIT;
  assets CC0). motion-video-kit: "synthesized sine sweeps/ticks were rejected"; whooshes must have little energy
  below 150 Hz ([audio.md](https://github.com/echris6/motion-video-kit/blob/main/business-motion-film/references/audio.md)).
  onetake reached the same verdict independently.
- **Why:** our whoosh is `anoisesrc` through a band-pass and our clicks are synthesised ticks. Three sources say
  that is the sound of a cheap video.
- **Sketch:** `assets/sfx/` with a small curated kit (≈25 files, under 1 MB): 5 clicks, 8 keypresses, 3 switches,
  3 pops/drops, 3 soft impacts, 1 bell, 2 whooshes, 1 confirm. Kenney CC0 packs are the source; copy brag's analysis
  approach, not its whole library. `assets/sfx/manifest.json`: `file, role, dur, peak_db, landmark_s, licence,
  source`. In `assemble.py`: replace the synth table with manifest lookups; pick variants with a RNG seeded by scene
  id; align each file by `landmark_s` (onset for clicks, peak for whooshes and impacts); high-pass the bus at 200 Hz;
  drop the second of any two events within 40 ms; ×0.6 within 150 ms. New roles fired from the stage event log:
  `pop` on `reveal`/`dreveal`, `impact` on `{"reveal": "big"}` or an explicit `{"sfx": "impact"}` action, `confirm`.
  `sfx: "subtle" | "full" | "off"` presets on top of the existing keys. Write `CREDITS.txt` next to the MP4.
  Keep the synth as a fallback only if a file is missing.
- **Check:** a script that asserts every manifest file exists, is CC0, and has < 50 % energy below 150 Hz (whooshes)
  or < 40 % above 6 kHz (repeated sounds).
- **Effort:** M. Good whooshes are rare in Kenney; may need two CC0 Freesound files (verify each page).

### 4. In-stage velocity-matched transitions
- **Evidence:** HyperFrames cut-the-curve and zoom-through, with exact numbers
  ([cut-the-curve](https://github.com/heygen-com/hyperframes/blob/main/.claude/skills/cut-the-curve/SKILL.md),
  Apache-2.0). motion-video-kit rule 1: "the foreground becomes the transition". onetake's carry score separating
  accepted from rejected films.
- **Why:** `xfade` blends two finished clips. It cannot move content *inside* the frame, so every seam looks like a
  slide change no matter which name we pick.
- **Sketch:** two new transition kinds rendered by the stage, not ffmpeg. `scripts/stage/transitions.js` exposes
  `D.exit(kind, dir, ms)` and `D.enter(kind, dir, ms)`, both on the frame clock:
  - `push`: exit translate 0 → −12 % of width on `cubic-bezier(0.7,0,0.84,0)`, opacity gone by 30 % of travel,
    8 px blur at the end; enter from +12 % on `cubic-bezier(0.16,1,0.3,1)`, starting at opacity 0.35.
  - `through`: exit scale 1 → 1.2, blur 0 → 18 px, 200 ms; enter scale 0.75 → 1, blur 18 → 0, 500 ms.
  The recorder calls `D.exit` during the last `ms` of scene *n* and `D.enter` during the first `ms` of scene *n+1*;
  `assemble.py` then joins those two with a hard cut (`concat`). Storyboard: `"transition": "push"` /
  `"through"`, plus top-level `"direction": "left"` so every push agrees. Stage background must be opaque (their
  white-flash guard). Carrier variant later: `{"carry": "css:.total"}` keeps one element fixed while the rest moves.
- **Effort:** M

### 5. Independent critic pass
- **Evidence:** motion-video-kit's Gauntlet and its prompts
  ([critic-prompts](https://github.com/echris6/motion-video-kit/blob/main/business-motion-film/references/critic-prompts.md), MIT);
  its list of "checks critics missed and clients caught".
- **Why:** highest quality gain per hour. The builder cannot see its own seams.
- **Sketch:** `demo.py review <storyboard>` produces a review pack in `.demo-work/<name>/review/`: contact sheets at
  0.5 s, every frame in a 1 s window around each chapter boundary, a frozen-stretch list (ffmpeg `freezedetect` or
  `mpdecimate` counts), `ebur128` integrated and per-3 s loudness, silences over 1.5 s (`silencedetect`), and the
  sync table from item 2. SKILL.md Phase 6 then says: hand the pack and the prompt in
  `references/production-craft.md` to a fresh subagent; fix; re-run a verification critic; stop at SHIP or after two
  rounds. No new model dependency.
- **Effort:** S

### 6. Annotation redraw
- **Evidence:** v2 feedback. motion-video-kit quality bar: "pins and callouts sit on the thing they name".
  iart whiteboard draw-on recipes ([draw-on-recipes](https://github.com/iart-ai/explainer-video-skills/blob/main/skills/whiteboard-animation/references/draw-on-recipes.md), MIT, not read in depth).
- **Why:** the circle is the only "human" mark we draw; if it is slow or wobbly it reads as amateur.
- **Sketch (`scripts/stage/effects.js`):** circle = a single SVG path, a slightly squashed ellipse (rx/ry from the
  target box + 10–14 px), rotated −4°, drawn 1.12 turns so the end overlaps the start, stroke 3.5 px round-cap,
  `stroke-dashoffset` animation 400 ms `--ease-out`, no jitter filter. Underline = one stroke with a 2 px mid-rise.
  Box = rounded rect drawn from the top-left corner in 400 ms. All clear with a 200 ms fade. Auto-clear at scene end.
  `check` warns on more than two circles per video or two annotations visible at once. Counter-scale stroke width by
  `1 / zoom`.
- **Effort:** S

---

## P1

### 7. Icon and shape primitives
- **Evidence:** v2 feedback ("not just flow chart but icons and shapes"). motion-video-kit mechanism catalog
  (artifact ring, card stack, wall → one actor, carousel emphasis). iart animated-infographic and isometric skills.
- **Why:** every diagram today is boxes and arrows. Icons carry meaning faster than labelled boxes.
- **Sketch:** (a) bundle an MIT/ISC outline icon set as SVG sprites in `assets/icons/` (Lucide is ISC; ~60 icons
  chosen for SaaS: user, users, mail, phone, calendar, file, search, filter, check, x, clock, chart, database, cloud,
  lock, bolt, arrow). (b) `diagram.js` node gains `"icon": "mail"` and `"shape": "pill" | "circle" | "card" | "chip"`.
  (c) four new card layouts in `cards.js`: `converge` (n icons → one), `unit-grid` (10×10 fill), `nest`,
  `icon-row` with a travelling highlight. (d) templates in `assets/diagram-templates/`. One stroke weight and radius
  from the theme.
- **Effort:** M

### 8. Voice takes and performance presets — $
- **Evidence:** digitalsamba ElevenLabs notes: generate takes; lower stability before anything else; `...` is not a
  pause ([elevenlabs/SKILL.md](https://github.com/digitalsamba/claude-code-video-toolkit/blob/main/.claude/skills/elevenlabs/SKILL.md), MIT).
- **Why:** "natural" is mostly script and takes. One take per line at default settings is the automated sound.
- **Sketch (`scripts/tts.py`, `demo.py`):** `demo.py voice --takes 3 s1 s7` generates N seeds per scene into
  `voice/<scene>.takeN.wav`, prints duration, words per minute and (optional, numpy-free via ffmpeg `astats`) level
  spread, and `demo.py voice --pick s1=2` promotes one. Voice presets: `"delivery": "narrate" | "warm" | "punchy"`
  mapping to stability/style/speed. Lint in `check`: `...`, em dashes, ALL-CAPS words, sentences over 24 words,
  more than one `[pause]` per two sentences. Costs N× characters for those scenes only; `cost` must show it.
- **Effort:** S

### 9. Per-cue ducking and gap lift
- **Evidence:** guizang per-role duck table (ideas only); brag: music 0.30–0.40 without voice, 0.12–0.15 under it;
  onetake: "make room at each accent's instant rather than pushing the whole track down".
- **Why:** one sidechain compressor at ratio 10 pumps between phrases, and effects are not ducked for at all.
- **Sketch (`assemble.py`):** replace `sidechaincompress` with a computed `volume` automation (`volume=eval=frame`
  with an expression, or pre-rendered gain envelope via `asendcmd`): base `music.volume` under speech (from word
  timings, merged across gaps < 600 ms), lift by `music.gap_gain` (default +6 dB) in gaps > 1 s and on cards, 300 ms
  ramps. Add a 3–5 dB dip around `impact`/`confirm` events. Deterministic and inspectable; keep `duck: "sidechain"`
  as the old behaviour.
- **Effort:** S

### 10. Lints in `check`
- **Evidence:** brag reading-time floor; onetake rhythm rules (CV ≥ 0.25, never end two shots alike);
  HyperFrames timing intents (stagger ≤ 500 ms, 2–3 transition kinds).
- **Sketch (`demo.py check`):** warnings, not errors: card text settled for less than `0.3 s × words`; all scene
  lengths within ±15 % of each other; more than three transition kinds; opposing slide directions in consecutive
  seams; cursor end position ≠ next scene's start position inside a flow; stagger total > 500 ms; more than six
  annotations a minute. Each prints the scene id and the rule.
- **Effort:** S

### 11. Music back-timing and beat snap
- **Evidence:** motion-video-kit back-timing ("line the track up so its own final hit lands on the end-card cut");
  brag `analyze_music_cues.py` and ±0.15 s snap rule (MIT).
- **Sketch:** `"music": {"end_on": "outro"}`: `assemble.py` finds the last strong onset (ffmpeg `silencedetect`
  from the tail for the ring-out start; no librosa needed) and offsets the track so it lands on the outro start;
  no looping when the track is long enough. Optional `demo.py beats <file>` using librosa **if installed** writes
  `beats.json`; `join` then nudges section-change `gap`s by up to ±150 ms to the nearest beat. Print the nudges.
- **Effort:** M (S without beat snap)

### 12. Poster frame as frame 0
- **Evidence:** brag [step-4-deliver](https://github.com/latent-spaces/brag/blob/main/skills/brag/references/step-4-deliver.md) (MIT), with the exact ffmpeg overlay command.
- **Sketch:** `"poster": "<scene>@<seconds>"` → `join` extracts that frame to `poster.jpg` and overlays it on frame 0
  only (`overlay=enable='eq(n,0)'`). Skips our 0.5 s fade-in for that one frame.
- **Effort:** S

### 13. Cursor continuity and click press
- **Evidence:** HyperFrames oversized-cursor: press 0.84 in 100 ms, back in 220 ms, pivot on the tip; cursor "enters
  the room" rather than fading in (Apache-2.0). motion-video-kit: "one persistent actor".
- **Sketch (`stage.html` / cursor code):** store the cursor's last position per scene in the work dir; if the next
  scene's `setup` has no `cursor`, start there. Add the press animation with `transform-origin` at the tip. Optional
  `theme.cursor_scale` (1.0–1.8). Overlaps backlog #2 and #12; do them together.
- **Effort:** S

---

## P2

### 14. Generated sound effects and music — $
- **Evidence:** ElevenLabs `POST /v1/sound-generation` (`text`, `duration_seconds` 0.5–30, `prompt_influence`,
  `loop`) <https://elevenlabs.io/docs/api-reference/text-to-sound-effects/convert>; music via `client.music.compose`
  (seen in the digitalsamba skill only). motion-video-kit: generated effects work only with "generate several and
  reject by analysis"; generated music landed timing but lost on taste four rounds running.
- **Sketch:** `demo.py sfx-gen "<prompt>" --role whoosh --n 4` → candidates analysed with the item 3 checks, best one
  written to the project's `media/sfx/` with a manifest entry. `demo.py music-gen --seconds <video length> --mood
  calm` → a bed that ends on the outro. Uses `ELEVENLABS_API_KEY`. **Paid, cost unknown until tested;** print the
  spend and never run without the user's go-ahead. OpenRouter is not known to proxy either endpoint.
- **Effort:** M. Do after item 3; the bundled kit removes most of the need.

### 15. Title sequence and end card templates
- **Evidence:** brag "the hook is everything"; motion-video-kit "frame 0 is a finished composition", end card 1.5–2 s
  readable minimum; HyperFrames waterfall entry for titles.
- **Sketch:** today `intro`/`outro` are Pillow stills. Render them in the stage instead (`cards.js` layouts `title`,
  `section`, `end`) so they animate with the motion tokens, take a pop/impact from item 3 and a `push` from item 4.
  `outro: {"ask": "...", "recap": [...], "contact": "..."}`. Three presets: `clean`, `bold`, `editorial`.
- **Effort:** M

### 16. Plan template: audio intent and seam column
- **Evidence:** brag `brag-plan.md` per-scene `Audio intent` / `Transition mood` (MIT); HyperFrames vector ledger.
- **Sketch:** add to `assets/plan-template.md` scene table: `ends on` (action / result / card), `carries` (voice /
  object / cursor / direction), `gap`, `sound`. One line for the music arc. No code.
- **Effort:** S

### 17. `demo.py inspect` and per-step element crops
- **Evidence:** explainroo `record --inspect` and per-step pictures
  ([product-demos](https://github.com/vincentsch/explainroo/blob/main/docs/product-demos.md), MIT). Complements backlog #4.
- **Sketch:** `demo.py inspect <storyboard> [scene]` lists visible clickable elements with a unique target string in
  our syntax. `check` saves a padded crop of every resolved target to `check/<scene>-<n>.png` and warns when a zoom
  region is > 85 % one colour.
- **Effort:** S

---

## Not proposed, and why

- **Audio-reactive visuals** (brag): noise in a UI walkthrough.
- **Full vector ledger and seam gate** (HyperFrames): too heavy for ten scenes; item 10's lints cover the 80 %.
- **Convolution "room" on effects** (onetake): one dry kit at low level is enough for UI sounds; revisit if effects
  still sit "on top of" the picture.
- **Oversized 134 px cursor:** wrong for a real app; `cursor_scale` up to 1.8 in item 13 is the honest version.
- **Bundling music:** licence burden (CC BY credit) and taste risk. Point to sources in `assembly.md` instead.
- **Remotion / HyperFrames as a renderer:** our value is driving the live app in sync with a voice.

## Suggested order

1 → 2 → 5 (fixes the two loudest complaints and adds the reviewer), then 6 and 3 (visible and audible polish),
then 4 (largest, most visible), then P1 in table order.
