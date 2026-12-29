# Acme Showcase v1: design review and v2 spec

Reviewed: `examples/showcase/out/Acme-Showcase.mp4` (1:40.06, 1920x1080, 30 fps, 9 chapters), its SRT, `storyboard.json`, the per-scene audio and segment files in `.demo-work/storyboard/`, and the skill's own rules in `references/`.

Method: 100 frames at 1 fps tiled into contact sheets, 16 full-resolution frames at key moments, a 100 ms RMS envelope of the final mix, `silencedetect`, `ebur128`, and a cross-correlation of every scene's narration MP3 against the final mix to measure where the voice really lands.

Evidence files (all under `C:/Users/Abdullah Naseem/AppData/Local/Temp/claude/51758eb08f223dfe/c312ceb4-5f81-403c-a589-1d02ca5984a5/scratchpad/review/`):
- `sheet_00.jpg` to `sheet_08.jpg`: 12 frames each, 1 fps. Labels are approximate (within 0.5 s).
- `p_circle.jpg`, `p_cards.jpg`, `p_callout.jpg`, `p_link.jpg`, `p_spot.jpg`, `p_box.jpg`, `p_intro_stats.jpg`: full-resolution pairs.
- `tr/t_<seconds>.jpg`: exact single frames.

## Verdict

The bones are good: a fair before and after, real numbers, a real app, a sensible story. It does not yet feel premium, for three reasons in this order:

1. **The audio is broken at the join, not just rough.** The voice runs progressively ahead of the picture, by 0.33 s in the first scene and 2.55 s in the last. This single bug explains two of the user's five complaints.
2. **Overlays fight the content.** Lower thirds, chips, callouts and annotations sit on top of the things being shown, and the camera often frames the wrong region.
3. **The graphic layer is generic.** Thin type, cards trapped inside a browser window, box-and-arrow diagrams, an off-palette pink, and no audible music.

All five user complaints are confirmed. Details and measurements follow.

---

## 1. Measured findings (the hard evidence)

### 1.1 Audio drift: measured, with root cause

Each scene's narration was located in the final mix by cross-correlation.

| Scene | Picture starts | Voice should start (picture + 0.35) | Voice actually starts | Voice early by |
|---|---|---|---|---|
| open | 2.55 | 2.90 | 2.57 | 0.33 s |
| flow | 15.99 | 16.34 | 15.61 | 0.73 s |
| before | 28.17 | 28.52 | 27.43 | 1.09 s |
| after | 43.07 | 43.42 | 42.00 | 1.42 s |
| link | 60.40 | 60.75 | 58.93 | 1.82 s |
| panel | 72.40 | 72.75 | 70.60 | 2.15 s |
| close | 86.64 | 86.99 | 84.44 | 2.55 s |

Consequences, all visible or audible in v1:
- From scene 2 on, the narrator starts the next scene's first sentence over the previous scene's picture, and the transition lands mid-sentence. This is what "transitions cut the audio" is.
- Every action lands late against the word. Example: the voice says "Pick Ready to ship" at 46.85 s; the click lands at 48.88 s, about 2.0 s later.
- The captions follow the picture timeline, so they trail the voice by the same amount. The last caption ("and we'll put it in the next release") appears at 94.1 s; the words finish at 93.5 s.
- The audio stream is 97.41 s long against 100.06 s of video. The voice ends at 93.54 s, leaving 3.5 s of silent stats card and then a 3 s silent outro: 6.5 s of dead air at the end.
- The first word of each scene sits inside the 450 ms `acrossfade`, so its onset is faded in ("Here's", "This", "Can't", "Each", "To", "Shipping").

Root cause, read from the scripts (not edited):
- `scripts/demo.py:402` adds the 0.35 s lead with `-itsoffset LEAD`, so each segment's audio stream starts at pts 0.329 instead of containing 0.35 s of real silence.
- `scripts/assemble.py:202` then runs `apad=whole_dur=d,atrim=end=d,asetpts=PTS-STARTPTS`. `atrim` cuts by timestamp, so each clip's audio is `d - 0.33` long, and `asetpts` moves the voice to the start. Measured: every segment's audio is 0.31 to 0.44 s shorter than its video.
- `acrossfade` concatenates by sample count, so the shortfall accumulates across the 8 joins.

Fix (one line either side):
- In `demo.py`, replace `-itsoffset` with a real delay in the filter: `[1:a]adelay=350:all=1,apad,atrim=0:{total}...`.
- Or in `assemble.py`, put `aresample=async=1:first_pts=0` first in the per-clip audio chain.
- Then add a hard check after `join`: `abs(audio_duration - video_duration) < 0.03`, and cross-check one known word per scene against its cue time within 80 ms. Fail the build otherwise.

### 1.2 Music is inaudible

Between words, and across the whole 2.5 s intro where nobody speaks, the mix sits at -59 to -75 dBFS. Integrated loudness is -16.0 LUFS, which is the voice alone. For practical purposes there is no music in v1.

Unverified cause: `volume: 0.08` (-22 dB) on a quiet bed, with a sidechain at `threshold=0.02:ratio=10`. Check by measuring `media/bed.mp3` on its own.

### 1.3 Pauses in the voice

- Sentence gaps in the open are 0.75, 0.86 and 0.99 s. Around 0.45 s is natural for this pace.
- "Edit, [pause 0.5] pick Shipped, [pause 0.6] save" measures as gaps of 0.84 s, 0.60 s and 0.93 s. `voices.md` says each `[pause]` splits the line into separate TTS calls, so the list is three separately generated fragments. That is why it sounds assembled.
- Gaps drop to digital silence (-65 to -75 dBFS) with no bed under them, which makes every pause sound like an edit.

### 1.4 Visual defects confirmed on frames

| Defect | Where | Evidence |
|---|---|---|
| Circle is three open strokes that never close, cross the "Status" label and overshoot the field by about 120 px on each side | 39.5 to 41 s | `p_circle.jpg` lower half |
| Camera frames stale coordinates after the Edit click: the form is half off the left edge, 60% of the frame is empty, and the cursor floats in blank space | 39.0 s | `p_circle.jpg` upper half |
| Cards and diagrams are rendered inside the browser frame, with tab and address bar showing `app.acme.com/index.html` | open, flow, close | `p_cards.jpg`, `p_intro_stats.jpg` |
| White strip leaks outside the right edge of the frame (x 1664 to 1685, y 100 to 357) | about 23 to 27 s | `tr/t_25.0.jpg` |
| Lower third covers content: the "Back to list" node, the big number, the sidebar user, the dialog buttons | all scenes with a lower third | `p_cards.jpg`, `tr/t_25.0.jpg`, `p_callout.jpg` |
| "× 5 orders = 20 clicks" collides with the lower third and is hot pink, a colour that is nowhere else in the theme | 14 to 16 s | `p_cards.jpg` upper half |
| Old steps struck through in pink-red. The skill's own rules ban this ("Don't paint the old version red", "the old version shown in red with a cross through it") | 26 to 28 s | `p_cards.jpg` lower half |
| Callout "One order at a time" sits on top of row 1048's Status cell | 36 to 38 s | `p_callout.jpg` upper half |
| Chip overlaps the app: on the app logo in the wide shot, on the "Orders" heading when zoomed | 28 to 60 s, 72 to 87 s | `p_callout.jpg`, `p_spot.jpg` |
| Box around "Payment captured" cuts through the next line of text | 79 s | `p_box.jpg` upper half |
| Underline under "Ship to" starts while the spotlight is still up (two emphases at once), and underlines the label, not the address | 76 to 77.5 s | `p_spot.jpg` lower half |
| In the link scene the app is shrunk to about 37% of frame width (body text about 7 px tall at 1080p), and slides under the diagram panel with a ghosted sidebar | 63 to 72 s | `p_link.jpg` |
| Camera holds on rows 1047 to 1039 with an idle cursor while the voice says "all 5 go out together"; the toast that proves it is off screen until 58.5 s | 55.5 to 58 s | `sheet_04.jpg` |
| Caption fragments: "5 orders" and "20 clicks." as separate captions; SRT cues overlap in time (2/3, 4/5, 8/9, 10/11, 17/18, 19/20, 30/31) | throughout | SRT |
| Stat numbers are about 56 px and weight 300; the rule says 120 to 180 px | 88 to 97 s | `p_intro_stats.jpg` |
| Third stat ("0 trips back to the list") reveals on "tell us", which is the ask, not the stat | about 92 s | storyboard `close` cues |

---

## 2. Scene-by-scene critique

### Intro card, 0:00 to 0:02.5 (`sheet_00.jpg`, `p_intro_stats.jpg` top)

- **Works:** left-aligned, calm, one accent.
- **Doesn't:**
  - 2.5 s of total silence over a static card. It reads as a loading screen.
  - Title weight is about 300. Thin white type on indigo looks like a default template.
  - The skill's own storytelling rule says no logo card before the point.
  - Composition is top-left heavy with 65% of the frame empty and no motion.
  - It is a different card style from the scene cards (full bleed here, inside a browser there).

### 1. "The job today", 0:02.5 to 0:16 (`sheet_00.jpg`, `sheet_01.jpg`, `p_cards.jpg` top)

- **Works:** steps reveal one at a time with the voice. The copy is concrete. Sync is at its best here (only 0.33 s off).
- **Doesn't:**
  - The card lives inside a browser window with a URL bar. A card is not a web page.
  - For the first 6 s the frame shows only a title and a lower third while the voice talks about Jordan's team. Nothing on screen relates to the words.
  - The list is a plain numbered list. This is the moment for icons.
  - The payoff line is pink, 110 px, and crashes into the lower third.
  - "Title card / steps reveal with the voice" stays for the full 13 s.
  - Two-line first caption wraps as "…came in / overnight." and overlaps the frame's bottom edge.

### 2. "The same job as a flow", 0:16 to 0:28 (`sheet_01.jpg`, `sheet_02.jpg`, `tr/t_25.0.jpg`)

- **Works:** before on the left and muted, after on the right in accent. The build order follows the voice.
- **Doesn't:**
  - It is a flowchart: seven identical rounded boxes. No icons, no sense of repetition. The key idea ("repeats for every order") is carried only by a chip that says "per order".
  - All four left nodes glow at once for "all four steps repeat". A glow is not a loop.
  - Red-pink strike-throughs on the old steps.
  - "4 clicks" badge is about 16 px tall and sits on the corner of a node. It is the number the scene proves and it is the smallest thing on screen.
  - The right column is vertically centred while the left is top-aligned, so the two flows do not share a baseline.
  - White strip artefact outside the frame.
  - Voice is 0.73 s early; the next scene's "This is the screen they use today" starts while the diagram is still up.

### 3. "Today's screen", 0:28 to 0:43 (`sheet_02.jpg`, `sheet_03.jpg`, `p_callout.jpg` top, `p_circle.jpg`)

- **Works:** fair to the old version. Real clicks. The line "you're back at the top, looking for the next one" matches a cursor move.
- **Doesn't:**
  - 7 s of static wide shot (28.5 to 35.5 s) with table text about 9 px tall. Nothing is readable on a laptop.
  - The callout covers the data it points at.
  - The zoom after the Edit click frames the wrong region (39.0 s).
  - The circle is the worst single frame in the video.
  - One caption ("Edit, pick Shipped, save, and you're back at the top,") stays up 4.6 s across three separate actions.
  - The lower third covers the sidebar user and stays 15 s.
  - Voice is 1.09 s early.

### 4. "Ship them together", 0:43 to 1:00 (`sheet_03.jpg`, `sheet_04.jpg`, `p_callout.jpg` bottom, `p_box.jpg` bottom)

- **Works:** the second voice is a real question. The bulk bar reveal with "Only when needed" is the best annotation in the video. The toast highlight is clean.
- **Doesn't:**
  - The customer's question plays over the old screen because of the drift (voice 42.0 s, picture 43.07 s).
  - Five camera changes in 17 s (the rule is three). The camera zooms on every click.
  - The Status column is cropped at the right edge while zoomed ("Ready" with no "to ship").
  - 55.5 to 58 s shows the wrong region.
  - The tag "20 clicks → 4" is a white pill that looks like part of the app, and sits beside a clipped "New order" button.
  - "Only when needed" label is about 14 px tall in the wide shot at 52.5 s.

### 5. "From the flow to the screen", 1:00 to 1:12 (`sheet_05.jpg`, `p_link.jpg`)

- **Works:** the idea is the most original in the piece. The connector with a travelling dot is good motion.
- **Doesn't:**
  - The left panel is 580 x 650 px of mostly empty dark box. The app is a thumbnail.
  - The connector crosses the app's sidebar text.
  - The app slides sideways under the panel between the two links, leaving a ghosted sidebar.
  - The first two seconds show the diagram alone inside a browser frame, then a different layout. Two layouts for one idea.
  - Voice is 1.82 s early, so "Select orders is this checkbox" is spoken before the connector draws.

### 6. "Details without leaving the list", 1:12 to 1:27 (`sheet_06.jpg`, `sheet_07.jpg`, `p_spot.jpg`, `p_box.jpg` top)

- **Works:** the spotlight on the items block is clean and correctly sized. The blur is tidy.
- **Doesn't:**
  - Four annotation kinds in 9 s (spotlight, underline, box, blur) on one sentence. It is a feature checklist, and it breaks the "one emphasis at a time" rule at 76 s.
  - The box clips the next line.
  - At 81 to 84 s the panel is pushed off the right edge while the voice says the list "stays where you left it". The point needs both in frame.
  - The blur line belongs to a different idea and a different audience.
  - Voice is 2.15 s early.

### 7. "The result", 1:27 to 1:37 (`sheet_07.jpg`, `sheet_08.jpg`, `p_intro_stats.jpg` bottom)

- **Works:** the headline number returns at the close, and there is one ask.
- **Doesn't:**
  - In a browser frame again.
  - Stats are small, thin, and packed into the bottom-left third. The top 40% of the card is empty.
  - The count-up passes through "20→6", which briefly shows a wrong claim.
  - Third stat is mis-cued.
  - 3.5 s of silence after the voice ends.

### Outro, 1:37 to 1:40

- Silent, static, thin type, and it fades out while still fully legible for only about 2 s.
- "Made with ui-demo-video" is fine for the showcase. It needs the logo, music, and a URL or install line.

---

## 3. Cross-cutting issues, ranked by damage to the premium feel

1. **Cumulative audio drift** (1.1). Nothing else matters until this is fixed.
2. **Voice treated as a clip, not a track.** It is crossfaded at joins, has no bed, and has 6.5 s of nothing at the end.
3. **Actions trail the words by design.** A cue fires at the start of its phrase and then the cursor takes 450 to 600 ms to arrive. Even with the drift fixed, clicks land about 0.6 s late. The rule asks for the picture to lead by 150 ms.
4. **Annotations are not anchored to geometry.** The circle, the box and the callout all collide with text. Stroke widths scale with the zoom.
5. **Camera frames positions, not results.** It zooms on every click, uses stale coordinates after layout changes, crops columns, and looks away from the result.
6. **Cards and diagrams inside browser chrome.** This is the most "generated" tell in the piece.
7. **Typography.** One thin weight everywhere, numbers too small, no tabular figures, titles around weight 300.
8. **Diagrams are flowcharts.** No icons, no shapes that carry meaning.
9. **Persistent overlays.** Lower thirds for 12 to 15 s each, chips over app content, a tag styled like app UI.
10. **Colour discipline.** An unplanned pink; indigo `#4f46e5` strokes on a dark indigo stage have weak contrast; the stage gradient and the card background are nearly the same colour, so the frame has no depth.
11. **No sound design.** No audible bed, no swell at the open or close.
12. **Caption hygiene.** Overlapping cues, orphan fragments, long holds.
13. **Voice performance.** Split TTS calls, long gaps, flat settings.

---

## 4. v2 specifications

All sizes are at 1920x1080 output. "Screen space" means the value does not change with camera zoom.

### 4.1 Audio timeline and boundaries

- Build the voice bus on an absolute timeline: each scene's narration is placed with `adelay` at `scene_start + lead`. Never pass the voice through `acrossfade`.
- Only music and effects cross a transition.
- Last word to transition start: 600 ms minimum, 800 ms preferred.
- Transition end to first word of the next scene: 150 ms minimum, 250 ms preferred.
- Total gap between sentences across a scene change: 1.0 to 1.4 s. More than 1.6 s feels dropped.
- End of video: last word, then 1.2 s hold on the stats, then the end card. No silent stretch longer than 1.5 s anywhere.
- Build check: audio and video durations within 30 ms; one anchor word per scene within 80 ms of its cue.

### 4.2 Picture against voice

- Reveals, highlights, tags, diagram steps: start 120 to 180 ms before the first syllable of the key word. Target 150 ms.
- Cursor: departs at `word_time - move_ms - 200 ms`, arrives 200 ms before the word, clicks on the word or up to 80 ms after it.
- Zoom in: starts `800 ms + 150 ms` before the key word so it has settled as the word lands.
- Implementation: character timings already exist in `audio/<scene>.json`, so cues can be scheduled with a negative offset. Add `"lead": <ms>` per cue, with defaults by action type (reveal 150, move `ms + 200`, zoom `ms + 150`). Remove the note in `visual-language.md` that says `after` can only delay.
- Captions: on 80 ms before the first word, off 120 ms after the last.

### 4.3 Transitions

| Change | Transition | Duration | Easing |
|---|---|---|---|
| App scene to app scene | Crossfade | 250 ms | linear opacity |
| Card or diagram to app, and back | Fade through the stage colour | 400 ms (180 out, 40 hold, 180 in) | ease in, ease out |
| Before to after | Wipe left to right with a 24 px soft edge | 600 ms | `cubic-bezier(0.65, 0, 0.35, 1)` |
| Open and close of the video | Fade from and to stage | 600 ms in, 800 ms out | ease out, ease in |

- Two styles plus the wipe, used once. No others.
- First frame after a transition must be a settled screen: page loaded, cursor parked, chip in place.
- Whoosh effects off by default. If kept: -26 LUFS, 250 ms, low-passed at 4 kHz, only on the wipe.

### 4.4 Music and mix

- Voice: -16 LUFS integrated, true peak -1.5 dBTP.
- Bed under voice: -32 to -30 LUFS (14 to 16 dB below the voice).
- Bed with no voice for more than 1.2 s, and on the open and end card: -22 LUFS.
- Duck depth 8 to 10 dB, attack 80 ms, release 600 ms. Ramps between levels 400 ms.
- Normalise the voice bus alone, then mix the bed. Do not `loudnorm` the sum.
- Bed starts at 0:00 with an 800 ms fade in and ends with a 2.5 s fade on the end card.
- Click effect: -30 LUFS, one soft tick. No typing sounds.
- Choose a bed at 90 to 110 bpm with no melody in the 1 to 4 kHz range, so it does not compete with speech.

### 4.5 Voice

- Model: `eleven_multilingual_v2` for consistency, or `eleven_v3` if a more conversational read is wanted. Test both on scene 1.
- Settings: stability 0.40 to 0.45, similarity 0.80, style 0.15, speaker boost on, speed 1.00. (v1 used the defaults plus speed 0.97; `voices.md` recommends style 0, which is what makes it flat.)
- Do not split a sentence across TTS calls. Replace `[pause]` inside a sentence with punctuation or an inline `<break time="0.3s"/>`. Keep `[pause]` only between sentences.
- Pass `previous_text` and `next_text` across scene boundaries as well as within a scene, so the first line of a scene does not restart at headline pitch.
- Target gaps: 250 to 350 ms at commas, 400 to 500 ms at full stops, 700 ms before a headline number. Trim any generated gap above 600 ms.
- Processing: high-pass at 80 Hz, 3:1 compression with about 4 dB of gain reduction, de-ess at 6 to 8 kHz.
- Generate three takes of the first and last lines and keep the best.
- Customer voice: one line only, 1.5 dB quieter than the narrator, 150 ms gap before the narrator answers.

### 4.6 Annotations

Replace the hand-drawn circle with a **focus ring** as the default. Keep a hand-drawn style only as an opt-in, with the constraints below.

**Focus ring (default for `circle` and `box`)**
- Shape: rounded rectangle around the target's bounding box, padding 8 px, radius = target radius + 6 px (minimum 10 px).
- Stroke: 3 px in screen space, colour accent. On light UI use `#4f46e5`; on the dark stage use `#818cf8`.
- Halo: 0 0 0 5 px accent at 18% opacity.
- In: stroke draws clockwise from the top-left corner in 380 ms, `cubic-bezier(0.65, 0, 0.35, 1)`. Halo fades in over the last 150 ms.
- Hold: 1.5 to 3 s. Out: 180 ms opacity, ease in.
- Geometry rules: one closed path; expand the box to include any text line it would otherwise cut; clamp to the visible frame with a 16 px inset; never cross a label that belongs to the target (include the label in the box or stay below it).

**Hand-drawn ellipse (opt-in, `"style": "sketch"`)**
- One continuous path, `rx = w/2 + 14`, `ry = h/2 + 10`, rotated -2 degrees, ends overlapping by 8% of the perimeter with a 6 px radial offset.
- Jitter at most 2 px. Stroke 4 px, round caps. Draw in 450 ms.
- Refuse to draw (fall back to the ring) if the target is wider than 480 px or the aspect ratio exceeds 6:1. The v1 failure was a 650 px wide select with a 16:1 ratio.

**Callout**
- Placed outside the target with a 12 px gap. Try right, left, above, below; pick the first side that covers no text in the target's row or column.
- Background `#0f0d2e`, text white 26 px weight 600, radius 10 px, padding 10 x 16 px, 8 px pointer notch.
- In: 250 ms fade plus 12 px rise, ease out. Out: 160 ms, ease in. Five words at most.

**Spotlight**
- Dim `rgba(8, 6, 30, 0.55)`, cutout radius 12 px, padding 14 px. In 300 ms, out 200 ms. Once per scene.

**Underline**
- Goes under the value, not the label. 3 px, 6 px below the baseline, draws left to right in 300 ms. Width equals the text width.

**Tag (the scene's number)**
- Lives on the stage, outside the browser frame, top right. Dark pill `#0f0d2e` with a 1 px `#818cf8` border, number 34 px weight 700, tabular. It must not look like app UI.

**Sequencing**
- A new emphasis starts at least 200 ms after the previous one has fully left.
- At most three emphasis moments per scene, and at most two kinds per scene.

### 4.7 Camera

- Compute the zoom target after the click's layout has settled (wait for the navigation or animation, then measure). Never reuse pre-click coordinates.
- The target, with its label and its result, must fit inside a safe area: the central 84% of the frame width and the upper 70% of its height.
- If the target does not fit at the requested scale, reduce the scale. Never crop a column that is being read.
- Scales: establishing 1.0; panel, table or dialog 1.3 to 1.4; row or toolbar 1.5 to 1.6; single control 1.8 maximum.
- Zoom in 800 ms, out 700 ms, `cubic-bezier(0.45, 0, 0.25, 1)`.
- Three camera moves per scene at most, with a 2 s hold between them. `auto` should merge clicks that fall inside the current view into one hold.
- After a click that produces a result elsewhere (a toast, a bar, a panel), the camera goes to the result within 400 ms, or pulls out to 1.0.
- Open each app scene at 1.15, not 1.0, so table text is about 12 px tall on a laptop. A 1.0 wide shot may last 2 s at most.

### 4.8 Cards, type and colour

- Cards and diagrams are full bleed on the stage. No browser frame, tab or URL bar.
- The browser frame's URL should read like a product: `app.acme.com/orders`, not `/index.html`.
- One typeface. Weights 400 for body and 600 for everything that matters. Remove weight 300.

| Element | Size | Weight | Notes |
|---|---|---|---|
| Card title | 76 px | 600 | Line height 1.1, letter spacing -0.02em |
| Kicker | 22 px | 600 | Uppercase, spacing 0.14em, colour `#a5b4fc` |
| List item | 40 px | 500 | Icon 36 px to the left, 20 px gap |
| Stat number | 148 px | 600 | Tabular figures |
| Stat label | 30 px | 400 | Colour `#c7d2fe` |
| Chip | 22 px | 600 | 36 px tall pill |
| Caption | 34 px | 600 | See 4.10 |

- Margins: 144 px left and right, 120 px top and bottom. Content block vertically centred, not pinned top-left.
- Colour roles:
  - Stage: radial gradient `#2a2670` at centre-top to `#0f0d2e` at the edges.
  - Card surface: `#16133a`, one step darker than the stage so cards and the frame separate.
  - Ink `#ffffff`. Secondary `#c7d2fe`. Muted (the "before") `#94a3b8`.
  - Accent on dark `#818cf8`, accent on light `#4f46e5`.
  - Remove the pink entirely. The headline number is white, weight 600, with a 6 px accent underline that draws in 400 ms.
- Removed steps in a diagram: fade to 35% opacity and slide 8 px left over 300 ms, with a muted "×5" badge that fades with them. No strike-through, no red.
- Count-ups: 700 ms, ease out, and they must only pass through values between the two ends in the right direction. For "20 → 4", show "20" static, then count the right-hand number down from 20 to 4.

### 4.9 Diagrams with icons

Add an icon field to nodes and three new layouts. Use one outline icon set (Lucide or Phosphor, 2 px stroke, round caps), rendered as inline SVG.

- **Node anatomy:** 44 px icon in a 72 px circle (`#1f1b4d` fill, 1.5 px `#818cf8` at 40% border), label 28 px weight 600 beneath or to the right, optional 20 px muted sub-label. No box around the whole node.
- **Connectors:** 2 px line, `#818cf8` at 60%, arrowhead 8 px, draws in 300 ms per segment. A travelling 6 px dot marks the active step.
- **Layouts to add:**
  - `loop`: nodes on a circle with a rotating arrow and a centre badge ("× 5"). Use for anything that repeats.
  - `track`: a horizontal row of icon nodes on one baseline. Use for a short linear flow.
  - `tally`: a grid of small unit icons that fill as a count rises (5 parcels, 4 dots each = 20). Use for the cold open.
  - `split`: diagram on the left 30%, live app on the right 70%, for the link scene.
- **Compare:** both sides share a top baseline and the same node size. Before is muted (`#94a3b8` strokes, 70% opacity), after is accent.
- **Icon picks for this video:** open order `folder-open`, change status `refresh-cw`, save `save`, back to list `corner-up-left`, select orders `check-square`, mark shipped `truck`, customers notified `mail-check`, order `package`.
- **Build rule:** one node per spoken phrase, 280 ms in (fade plus 16 px rise, ease out), 80 ms stagger when several arrive together.

### 4.10 Captions

- 34 px, weight 600, white, on a pill of `rgba(10, 8, 34, 0.78)`, radius 10 px, padding 10 x 18 px.
- One line preferred, two at most, 42 characters per line. Break at a clause, never before a single word.
- Position: centred, baseline 64 px above the bottom edge, always on the stage below the browser frame. If the frame leaves no room, raise the frame by 24 px.
- No two cues overlap in time. Minimum duration 1.0 s, maximum 3.5 s.
- No cue shorter than three words: merge "5 orders" and "20 clicks." into "5 orders, 20 clicks."
- One cue per action in a list: "Edit." / "Pick Shipped." / "Save." each get their own cue timed to the click.
- Fade 100 ms in and out. No slide.

### 4.11 Lower thirds, chips and the logo

- **Client video:** lower-third feature labels off. They are clutter.
- **Showcase:** keep them, as a quiet feature label, because they tell the viewer which capability they are watching. Redesign:
  - Position: bottom-left of the stage, in the caption row, aligned to the frame's left edge. Never over the app.
  - Style: 8 px accent dot, name in 22 px weight 600 `#c7d2fe`, no second line, no box.
  - On for 2.5 s at the start of the scene, then fade out over 250 ms.
  - One label per scene, three words at most ("Auto camera", "Linked diagram", "Two voices").
- **Chip:** move it out of the app. Place it on the stage, top-left, above the frame's top-left corner (shrink the frame 28 px to make room), or in the browser's tab strip on the right. It must never cover app content at any zoom.
- **Logo:** remove the persistent corner logo. Show it on the first card and the end card only, as the skill's own rule says.

### 4.12 Intro and outro

- **Open (no logo card):** start on the cold open itself with the bed fading in. The first spoken word lands at 0.6 s. The logo appears small (40 px) with the kicker.
- **End card, 3.0 s:**
  - 0 to 400 ms: fade through from the stats.
  - Logo 72 px, title 64 px weight 600, one line 30 px beneath ("One storyboard file. Recorded from the real app."), and a 26 px monospaced install or repo line.
  - Elements rise 16 px with an 80 ms stagger.
  - Music lifts to -22 LUFS and fades over the last 2.5 s.
  - Picture fades to stage over the last 800 ms.

---

## 5. v2 showcase storyboard outline

Target: about 96 s, 205 words, 7 scenes plus an end card. Every v1 feature still appears, but each one is used because the story needs it.

Timeline: 0:00 cold open, 0:10 today, 0:24 flow, 0:37 after, 0:56 link, 1:07 panel, 1:20 result, 1:33 end card, 1:36 out.

### Scene 1. Cold open: "Twenty clicks" (0:00 to 0:10)

- **Narration:** "Every morning, Jordan's team ships about five orders. On today's screen, that takes twenty clicks."
- **Visual:** full-bleed card. Kicker "Acme fulfilment team" with the small logo. `tally` diagram: five `package` icons arrive one per beat on "five orders"; four dots fill under each on "twenty clicks"; the number counts 0 to 20 at 148 px and gets the accent underline.
- **Annotation:** none. The count is the emphasis.
- **Feature label:** "Title card".
- **Transition out:** fade through stage, 400 ms.

### Scene 2. "Today's screen" (0:10 to 0:24)

- **Narration:** "Here's why. The list is clear, and nobody needs training on it. But each order is opened, changed and saved on its own. Edit. Shipped. Save. Then back to the top for the next one."
- **Visual:** browser frame, chip "Today" on the stage. Opens at 1.15. Camera to the Edit column at 1.5 on "on its own", follows into the form at 1.4 (measured after navigation), back out to 1.15 on "back to the top".
- **Annotation:** focus ring on the Status select on "Shipped". A click-counter tag on the stage counts 1, 2, 3, 4 with each action.
- **Feature label:** "Auto camera".
- **Transition out:** fade through stage.

### Scene 3. "The same job, drawn" (0:24 to 0:37)

- **Narration:** "Drawn out, it's a loop. Four steps, five times round. The new design picks the orders first, then ships them once."
- **Visual:** full-bleed compare. Left: `loop` of four muted icon nodes with a "× 5" centre badge and one rotation of the arrow on "five times round". Right: `track` of three accent icon nodes (check-square, truck, mail-check) building one per phrase. On "once", the left loop fades to 35% and the right gets a "4 clicks" tag at 34 px.
- **Annotation:** none beyond the build.
- **Feature label:** "Animated diagram".
- **Transition out:** wipe left to right, 600 ms. This is the before to after moment and the only wipe.

### Scene 4. "Ship them together" (0:37 to 0:56)

- **Narration:**
  - Customer: "Can't I just ship everything that's ready in one go?"
  - Narrator: "Now you can. Filter to Ready to ship and tick the box at the top. The actions show up only when something's selected. Mark shipped, confirm once, and all five go out, each with an email to the customer."
- **Visual:** chip "New design". Wide at 1.15 during the question, cursor parked. Camera 1.4 on the filter row and table header for the two clicks (one hold). Pull to 1.15 so the bulk bar is in frame as it appears. Stay there for the dialog. After confirm, camera goes to the toast at 1.4.
- **Annotation:** focus ring with the label "Only when needed" on the bulk bar. Highlight on the toast. Stage tag "20 → 4" on "all five go out".
- **Feature label:** "Two voices".
- **Transition out:** crossfade, 250 ms.

### Scene 5. "The flow is the screen" (0:56 to 1:07)

- **Narration:** "Each step in that flow is a real control. Select is this checkbox. Ship is this button."
- **Visual:** `split` layout. The three-icon track from scene 3 stands vertically in the left 30%; the app holds still in the right 70% at full frame height. Connector draws from the active node to the control, 500 ms, with the travelling dot. The app does not move between the two links.
- **Annotation:** focus ring on the checkbox, then on the button. The connector routes around text, entering each target from the nearest free edge.
- **Feature label:** "Linked diagram".
- **Transition out:** crossfade.

### Scene 6. "Check before you ship" (1:07 to 1:20)

- **Narration:** "Need to check an order first? Click its row. The items, the address and the payment open beside the list, and the list stays where you left it."
- **Visual:** camera at 1.25 with both the list and the panel in frame for the whole scene. No re-zoom.
- **Annotation:** spotlight on the panel as it opens, released on "beside the list". Then an underline on the address value. Two kinds only.
- **Feature label:** "Spotlight".
- **Blur:** applied silently to customer names from the first frame of this scene, with a 1.5 s stage label "Names blurred". It is shown, not narrated, so the script stays on the client's story.
- **Transition out:** fade through stage.

### Scene 7. "The result" (1:20 to 1:33)

- **Narration:** "Twenty clicks, now four. One screen in place of two. If that's how your team works, say yes, and it goes into the next release."
- **Visual:** full-bleed stats card, vertically centred. Three stats at 148 px: "20 → 4 clicks", "2 → 1 screens", "0 trips back to the list". Stat 1 on "Twenty clicks", stat 2 on "One screen", stat 3 arrives 300 ms after stat 2 without narration. The ask appears as one 40 px line under the stats on "say yes".
- **Annotation:** accent underline on "4".
- **Feature label:** "Stats card".
- **Transition out:** fade through stage, 1.2 s after the last word.

### End card (1:33 to 1:36)

- Logo, "Made with ui-demo-video", "One storyboard file. Recorded from the real app.", install line. Music lifts and fades. No voice.

### Script check against `script-writing.md`

- First sentence is 9 words and the headline number is in the second, both inside 8 s.
- 205 words over about 90 s of narrated time is roughly 140 wpm with room for action.
- Headline number is said at the open, at the result and at the close.
- No banned openers or hype words. "Now you can" is kept because it answers the customer's question directly.
- One second-voice line, in one scene.
- The old screen gets credit before the criticism.

---

## 6. Top 10 fixes, in priority order

1. **Fix the cumulative audio drift.** Replace `-itsoffset LEAD` with a real `adelay` (or add `aresample=async=1:first_pts=0` before `apad` in `assemble.py`), then fail the build if audio and video durations differ by more than 30 ms. Removes up to 2.55 s of error.
2. **Stop crossfading the voice.** Place narration on an absolute timeline, cross only music and effects, enforce 600 ms after the last word and 150 ms before the first, and cut the 6.5 s of silence at the end.
3. **Make the picture lead by 150 ms.** Schedule cues from the character timings with a per-action lead: reveals 150 ms, cursor `move + 200 ms`, zoom `duration + 150 ms`.
4. **Replace the circle with a geometry-aware focus ring.** 3 px screen-space stroke, 8 px padding, closed path, 380 ms draw, collision rules for text. Apply the same rules to box, callout and underline.
5. **Fix camera framing.** Measure targets after layout settles, keep target and result inside the safe area, cap at three moves per scene, open app scenes at 1.15, and never crop a column in use.
6. **Take cards and diagrams out of the browser frame** and rebuild the type scale: weight 600 titles at 76 px, stats at 148 px tabular, content centred, card surface `#16133a`.
7. **Ship icon diagrams.** Add node icons and the `loop`, `track`, `tally` and `split` layouts. Remove red strike-throughs; fade removed steps to 35%.
8. **Make the music audible and mix it properly.** Bed at -31 LUFS under the voice and -22 LUFS on the open and end card, 8 to 10 dB duck, normalise the voice bus before mixing.
9. **Improve the voice read.** No TTS splits inside a sentence, stability 0.40 to 0.45, style 0.15, speed 1.00, context passed across scenes, gaps trimmed to 400 to 500 ms at full stops.
10. **Clean the overlay layer.** Feature labels move to the stage for 2.5 s, chip and tag leave the app area, the corner logo goes, captions follow the new rules, the pink goes, the white edge artefact in the diagram scene is fixed, and the intro card is replaced by the cold open plus a proper end card.
