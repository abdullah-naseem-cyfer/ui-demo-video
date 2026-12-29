# R1: Pro craft. What separates top-tier SaaS product films from our pipeline

Written 2026-12-29 against `examples/showcase/out/Acme-Showcase.mp4` (83.3 s, 1080p30). Frame contact sheets at 4 s
intervals live in `scratchpad/r1/sheet01.jpg` (t=0–44 s) and `sheet02.jpg` (t=48–84 s). Timestamps below are from
those sheets.

**On sources.** Written breakdowns of Linear, Vercel, Stripe, Raycast and Arc launch films barely exist. I searched for
them and found job listings and third-party commentary, not process posts. Where I describe what a brand's film
*looks like* from my own knowledge rather than from a cited page, it's marked **[unverified]**. The most concrete
sources I found were the following:
- [ui-perspective-shots skill](https://www.ui-skills.com/skills/pritamux/ui-perspective-shots): a full numeric spec for tilted real-UI shots.
- [Screen Studio](https://screen.studio/): motion blur on zoom, pan and cursor.
- [the GSAP scripted demo post](https://dev.to/vein05/professional-scripted-product-demos-with-gsap-with-claude-32bf).
- [Advids' coding of 80 SaaS release videos](https://advids.co/blog/saas-feature-release-video-styles).
- [Motionographer on Apple's "Don't Blink"](https://motionographer.com/2016/09/14/4-ways-dont-blink-is-a-masterclass-of-type-and-rhythm/).
- [Jitter's depth docs](https://help.jitter.video/en/articles/16072568-create-a-nested-mask-depth-effect).

`docs/v3-proposals.md` already covers J-cuts, sync, the sound library, velocity transitions, annotation redraw and
icon primitives. This doc does **not** repeat those. It covers the *picture* layer they don't touch.

---

## 1. Gap analysis against v2

| # | What our frames show | What a production team does instead |
|---|---|---|
| G1 | **The app is a small flat rectangle in a big purple field.** At t=8–12 s and t=36–44 s the browser frame fills about 70% of the width. Table text is about 6 px tall at delivery size. Roughly 40% of every product frame is empty gradient. | They fill the frame with *the part that matters*: a rebuilt or cropped component at 2–3× scale, or a tilted plane whose UI bleeds off at least 3 of 4 edges ([ui-perspective-shots](https://www.ui-skills.com/skills/pritamux/ui-perspective-shots): "UI visible on at least three of the four edges"). A whole-app wide shot is used once, as the establishing shot. |
| G2 | **Everything is on one plane.** The app, diagram, stat cards and captions are all flat and front-on with no z-separation. The camera can only scale and translate (`camTo` in `stage.html:167` writes a 2D transform). | Depth is the main thing that reads as "produced": perspective tilt, a lifted element casting a shadow, blurred foreground and background layers, parallax as the camera drifts ([Jitter](https://jitter.video/product/): "layer blur for depth-of-field and focus transitions"). |
| G3 | **The camera stops dead between moves.** Auto mode is hold, glide, hold. In the frames, the shot is a still screenshot except during zooms. | Pro shots are never fully still. A 5–8% per second constant-speed drift runs through the hold, and cuts land *on motion* ([ui-perspective-shots](https://www.ui-skills.com/skills/pritamux/ui-perspective-shots): "Cuts land on motion"; "avoid … hold-glide-hold sequences"). |
| G4 | **Seams are crossfades between unrelated layouts.** At t=20 s the flow diagram fades in *over* the live table, a double exposure of two different layouts. At t=24 s the compare diagram leaves the right half empty while the left builds. | Match cuts and morphs. The element being discussed carries across the cut: a table row becomes the diagram node, or a button becomes the step icon. If nothing carries, use a clean hard cut on a beat, not a 400 ms mush. |
| G5 | **Diagram scenes are stylistically a different film.** The compare at t=24–28 s and the icon list at t=48 s are left-aligned, small-type outlined icons on flat navy. The UI scenes are bright white tables. Nothing visually links them. | Explainer graphics are made *from* the UI's own parts (its rows, chips, buttons and colours), so the viewer never leaves the product's world. The Sketch 2021 team built "shapes meant to recur across scenes for visual continuity" ([Sketch](https://www.sketch.com/blog/behind-the-scenes-how-we-made-the-sketch-2021-video/)). |
| G6 | **There is no kinetic type.** Words appear only in caption pills and card titles. The tally (t=0–4 s) and stats (t=72–76 s) are the only type moments, and they are static once built. | Short one-to-three-word beats between scenes, cut to the music. Words are on screen for about 5–7 frames each in Apple's "Don't Blink", and text animates its own meaning ([Motionographer](https://motionographer.com/2016/09/14/4-ways-dont-blink-is-a-masterclass-of-type-and-rhythm/)). |
| G7 | **Every frame has a caption pill.** It sits in the bottom 15% on all product shots, and with the browser chrome, chip and tag on top, the UI competes with four overlays. | Pro films separate *subtitles*, which are a soft-subs file, from *on-screen copy*, which is designed type and used sparingly. Burned-in captions are kept for the muted social cut. |
| G8 | **The cursor is on screen for the whole runtime**, including passive "look at this" moments (t=44 s, t=60 s). | The cursor appears only when an action is the point. State changes are often shown cursor-less, with the UI animating itself (the GSAP post animates state directly; Screen Studio auto-hides a static cursor). |
| G9 | **There's no colour grade, grain or vignette.** The UI is raw sRGB on a clean gradient. It looks like a screenshot, not a film. | A unifying grade: a slight contrast curve, lifted blacks, a 2–3% animated grain and a corner vignette of about 38% ([ui-perspective-shots](https://www.ui-skills.com/skills/pritamux/ui-perspective-shots); [Linear's mobile launch used CSS grain](https://retroswork.substack.com/p/1-study-linear-mobile-launch)). |
| G10 | **Holds are uniform and some are dead.** The stat card frame at t=72 s and t=76 s is identical (8 s with no motion). At t=56–60 s customer names are privacy-blurred, which reads as a rendering bug in a demo of fake data. | Shot-length variance: 0.5 s type beats, 2–4 s action shots and one long hero hold. Stats count up and then *leave*. Use fake data that doesn't need a blur. |
| G11 | **There's no hero moment.** The payoff ("Mark 5 shipped", t=40 s) gets the same framing, speed and sound as "Edit" at t=16 s. | One beat gets special treatment: a speed ramp in, a push-in, the music hitting, and an isolated element with a glow. Everything before it builds tension. |
| G12 | **The structure is linear.** It goes problem, old UI, diagram, new UI, stats, outro, credits, all at one tempo. | Fast cold open, then the problem, a turn, the hero moment, a montage of supporting features at a faster cut, the payoff line and a logo sting. The tempo rises across the film. |

---

## 2. Technique catalogue

Effort: **S** = under ½ day, **M** = 1–2 days, **L** = 3+ days. Impact is 1–5 against the "missing something" complaint.

### Space and depth

**T1. Perspective plane ("tilted app").** M, impact 5
- *Exemplar:* [ui-perspective-shots](https://www.ui-skills.com/skills/pritamux/ui-perspective-shots). Its standard angle is rz −54…−60°, rx 50…54°, perspective 1450–1600 px, dz 540–680, with one angle kept for the whole reel. Linear and Vercel launch hero shots use isometric or tilted UI **[unverified]**.
- *Why it works:* it turns a flat screenshot into an *object*. Depth cues (foreshortening, falloff) signal that someone composed the shot, and the oblique angle lets the UI fill the frame edge to edge.
- *Build:* wrap `#frame` in a `#space` div with `perspective`. Add a `tilt` verb to `stage.html`, for example `{"tilt": {"rx": 52, "rz": -56, "dz": 600, "ms": 1200}}`. It composes with the existing `camTo` spring, so the spring drives a 3D matrix instead of the 2D one. The iframe stays live because Chromium composites 3D iframes fine. Add a depth-falloff gradient overlay (far side 42% black, near side 14%) as a CSS pseudo-element on `#space`. Storyboard key: `scene.space: "flat" | "tilt" | "iso"`, with `tilt_preset` at video level so the angle stays consistent.
- *Ceiling:* cursor coordinates must be projected through the 3D matrix. Simplest is to hide the cursor in tilt shots, which a pro film would do anyway (T9).

**T2. Lift: isolate a component out of the page.** M, impact 5
- *Exemplar:* the classic SaaS hero move where a card, modal or row lifts off the dimmed UI, scales up and floats with a soft shadow. The ui-perspective-shots skill specifies "Popover lift 0.55 s, translateZ 0→22 px". Stripe and Linear feature pages use this pattern heavily **[unverified]**.
- *Why it works:* it is the single clearest "look here". It beats a circle or spotlight because the thing itself moves, not an overlay. It also gives a legible 2–3× view of small UI.
- *Build:* `demo.py` already screenshots pages. Add an element-crop prepass (overlaps v3 #17 `inspect`): `locator.screenshot(scale=2)` → `media/lift-<id>.png`. A new `scripts/stage/lift.js` plug-in adds `{"lift": "label:Mark 5 shipped", "to": "center", "scale": 2.4, "z": 80}`. It places the PNG exactly over the element's bounding rect, then springs it to the target with a `translateZ`, a growing shadow and a 1 px highlight border. Behind it, the frame gets `filter: blur(6px) brightness(.55)` over the same ms. `{"lift": null}` reverses it. Storyboard key: the `lift` cue verb.
- Rebuilt-not-recorded isolation is the same thing done statically. The real-pixel crop gives 90% of the look with zero redraw.

**T3. Depth of field and rack focus.** S, impact 3
- *Exemplar:* [Jitter](https://help.jitter.video/en/articles/14136797-create-advanced-animations) animates layer blur in and out so a layer "comes into focus". The ui-perspective-shots skill uses a band blur of 2–2.2 px near and 6–6.5 px far.
- *Why it works:* it gives a focal plane, so the eye goes where the sharpness is. It's cheaper and calmer than spotlight dimming.
- *Build:* on a flat stage, a `focus` verb puts `filter: blur()` on non-target layers (`#frame` when a card or lift is up, cards when the app is up). In tilt mode, add a masked blur layer: a duplicated `backdrop-filter: blur()` div with a linear-gradient mask along the depth axis. Pure CSS in `effects.css`.

**T4. Parallax background layers.** S, impact 2
- *Exemplar:* a common pattern in dark SaaS films **[unverified]**: soft gradient blobs and a faint grid move at 0.3× the camera.
- *Why it works:* it sells camera motion even on small moves and makes the purple field feel like a space, not a wallpaper.
- *Build:* in `camTo`'s render step, also write `translate(-dx*0.3, -dy*0.3)` to a `#bgfar` layer (and 0.6× to `#bgmid`). Two divs and one line in the spring tick.

### Motion

**T5. Perpetual drift (never-still camera).** S, impact 4
- *Exemplar:* [ui-perspective-shots](https://www.ui-skills.com/skills/pritamux/ui-perspective-shots): "Pans run at constant speed: about 5% of frame width per second for drifts"; "the interface should never be still in a video shot". Ken Burns on stills is the same idea.
- *Why it works:* dead holds read as a screenshot. A slow constant drift keeps the shot alive and makes cuts on motion possible.
- *Build:* in `stage.html` auto mode, when the camera is resting, add a linear drift vector, for example 40 px/s in the scene's `direction`, plus a 0.3%/s scale creep. Storyboard: `camera.drift: 0 | 0.05`, defaulting to about 0.04. Clamp it so the target stays in frame.

**T6. Motion blur on camera moves.** M, impact 3
- *Exemplar:* Screen Studio applies motion blur to "mouse movement, zooms and screen panning", tunable per type ([Screen Studio](https://screen.studio/)). We already blur the cursor (`stage.html:281`) but not the camera.
- *Why it works:* real cameras smear fast motion. Without blur, a 700 ms zoom at 30 fps strobes. It's the cheapest "filmic" cue.
- *Build:* two options. (a) Stage: during `camTo`, set `filter: blur(Npx)` on `#zoom` proportional to spring velocity, clamped to 3 px. That's a directional-ish approximation and S effort. (b) ffmpeg: record at 60 fps, then in `assemble.py` use `tmix=frames=3:weights="1 2 1"` (or `minterpolate` and decimate) on segments flagged as moving, then output at 30. True motion blur, M effort. Do (a) first.

**T7. Speed ramps.** M, impact 4
- *Exemplar:* the hero-moment grammar of sports-style edits applied to UI: real time, then a fast ramp through the boring part (typing, a long list scroll), then a slow-in on the result **[unverified as SaaS-specific]**. Screen Studio offers per-segment speed-up for the same reason.
- *Why it works:* it compresses dull time without a jump cut and adds tension before the payoff.
- *Build:* we record in real time, so ramps belong in `assemble.py`. Storyboard: `{"ramp": [startSec, endSec, 3.0]}` per scene, or a cue verb `{"ramp": 2.5, "until": "phrase"}`. Implement it with `trim` + `setpts=PTS/3` + motion blur via `tmix` on the fast part, then `concat`. The voice is a problem, because narration can't ramp. So only ramp under music-only stretches or voice gaps, and lint that in `check`.

**T8. UI micro-motion grammar (state changes animate, not snap).** S, impact 3
- *Exemplar:* ui-perspective-shots values: "Value change: old text out 0.12 s, new in 0.2 s, 2 px blur bridge, 3 px rise"; "new row highlight 0.15 s rise, 0.35 s hold, 1.1 s settle". The GSAP post: cursor press scale 0.88 over 80 ms, release `back.out(2.2)`.
- *Why it works:* when the status chip flips from "Ready" to "Shipped" (t=44 s) it currently snaps, so the viewer misses it. A 300 ms blur-bridge plus a row pulse makes the change *visible*.
- *Build:* a `pulse` verb in `effects.js` that injects a short CSS keyframe into the iframe document on matched elements (row bg 6% accent, 0.12 s up, 0.9 s settle). Also add a `watch` option that auto-pulses DOM mutations inside a selector, via a MutationObserver injected into the iframe. That's S effort and makes every state change land.

### Cuts and transitions

**T9. Match cut and morph between UI and graphics.** L, impact 5
- *Exemplar:* Apple keynote transitions where the camera passes through an object into the next location, "hard to see exactly where the cut is made" ([9to5Mac](https://9to5mac.com/2023/06/21/apple-keynote-videos-transitions-and-editing/)). In UI films, a button morphs into a diagram node, or a row expands into a full detail view **[unverified exemplar]**. Our own `production-craft.md` §2 asks for "carriers" but we have no mechanism for them.
- *Why it works:* it keeps the viewer's eye in one place across the seam. It's the strongest "a human edited this" signal there is.
- *Build:* a FLIP morph across scenes. At the end of scene A, record the carrier's canvas rect and crop (the T2 crop). Scene B starts with that crop at the same rect and springs it to scene B's target rect (a diagram node, card title or stat) while B's other content fades up behind it. It lives in `stage.html` as `{"carry": "label:Mark 5 shipped", "to": "node:ship"}` on the outgoing scene. `demo.py` passes the rect and PNG to the next stage page, and `assemble.py` uses a hard `cut` at that seam, because the stage did the transition. This shares machinery with v3 #4 (in-stage transitions).

**T10. Mask reveals.** S, impact 3
- *Exemplar:* the Sketch 2021 film used "complex masks [to] morph from shape to shape" ([Sketch](https://www.sketch.com/blog/behind-the-scenes-how-we-made-the-sketch-2021-video/)). Masking reveals are standard AE grammar for wiping a new state in along a shape edge.
- *Why it works:* the incoming shot enters along a meaningful line (the edge of a panel, a growing pill) instead of a uniform fade.
- *Build:* stage-side, a `clip-path: inset()` or `circle()` animated from the cue target's rect to full frame on the incoming layer (`card`, `still`, `diagram`). It's a `reveal` option, `{"reveal": "from:label:New order", "shape": "pill"}`. There's already a `reveal` verb to extend. ffmpeg `xfade` has `circleopen` and friends, but they can't anchor to an element, so do it in the stage.

**T11. Hard cuts on the beat; retire default crossfades.** S, impact 4
- *Exemplar:* Motionographer on "Don't Blink": a percussion-led track drives the pace and there are almost no dissolves. ui-perspective-shots: "Use dissolves only in arc reels".
- *Why it works:* 400 ms fades between unrelated layouts (G4) are the most "template" thing in our output. A clean cut on a beat reads as decisive.
- *Build:* change the default `transition` to `cut`. Snap section-change offsets to music beats in `assemble.py` (this extends v3 #11 beat-snap with a cheap `aubio` or librosa onset list, or BPM from the storyboard: `music.bpm`). Keep fades for time jumps only. Lint: more than 2 fades in a row is a warning.

### Type

**T12. Kinetic type beats.** M, impact 4
- *Exemplar:* "Don't Blink": words on screen "five to seven frames" each, one- and two-syllable words, and text animating its meaning ("the design has been" rebuilds into "re-engineered") ([Motionographer](https://motionographer.com/2016/09/14/4-ways-dont-blink-is-a-masterclass-of-type-and-rhythm/)). Advids found 8 of 9 animated-UI release films and 10 of 12 music-only films use moving text ([Advids](https://advids.co/blog/saas-feature-release-video-styles)).
- *Why it works:* type beats are punctuation. They reset attention between scenes, carry the argument when muted, and let the music breathe.
- *Build:* a `type.js` stage plug-in with layouts `stack` (words slam in per beat), `swap` (one word replaces another in place, which makes "20 clicks → 4 clicks" a word morph rather than a static card), `mask-rise` (lines rise from a baseline mask) and `scale-through` (a word zooms toward the camera into the next scene, like "breaking the plane"). It's driven by a `beats` array or by word timings from TTS. As a scene type, `{"type": "kinetic", "words": ["One", "pass.", "Every", "order."], "on": "beat"}`. Use 64–160 px display type, tight tracking and no pill.

**T13. Captions as subtitles, not overlays.** S, impact 3
- *Build:* storyboard `captions: "burn" | "soft" | "auto"`. With `auto`, captions are burned only into the 9:16 and GIF cuts, and the 16:9 master gets soft subs (we already write the SRT and mux a text track). This removes one of four permanent overlays (G7). Trivial in `assemble.py`.

### Chrome and cursor

**T14. Chrome policy: show it once, then crop in.** S, impact 3
- *Exemplar:* ui-perspective-shots says "never show navigation, titles or status bars on unreleased pages". Pro films show the browser frame on the establishing shot and then work in crops and lifts **[unverified as a general rule; consistent with all sources read]**.
- *Build:* `frame: "browser"` applies to the first app shot of the video. After that, auto mode starts each app scene at `base` 1.35 with the chrome out of frame, unless a scene sets `chrome: true`. That's a `camera.base` per scene plus a `#shell` opacity toggle.

**T15. Cursor-less shots.** S, impact 3
- *Build:* a `cursor: "auto"` policy. The cursor fades out after 1.2 s without an action and when tilt or lift is active, and fades back in 300 ms before the next `move`. Screen Studio does the same ("can also hide a static cursor automatically"). The state changes themselves are animated by T8.

### Rhythm and colour

**T16. Film finish: grade, grain, vignette.** S, impact 4
- *Exemplar:* Linear mobile launch "implemented a grain effect", in CSS ([retroswork](https://retroswork.substack.com/p/1-study-linear-mobile-launch)). ui-perspective-shots: grain at 2.5% reseeded per frame, 38% corner vignette, and "never recolour the captured UI".
- *Why it works:* grain kills gradient banding (visible on our purple at t=0–4 s), unifies cards and UI into one image, and is the cheapest "cinematic" cue.
- *Build:* in the ffmpeg final pass in `assemble.py`: `noise=alls=6:allf=t,vignette=PI/5,eq=contrast=1.04:saturation=1.02` (or a `.cube` LUT via `lut3d`, which gives a `theme.grade` key). Apply the vignette to the full frame, but keep it light enough not to dim the UI. That's one filter chain and S effort. Alternatively, do grain in the stage as an animated SVG-noise overlay so the 9:16 re-render inherits it.

**T17. Back-timed music with a hit on the hero moment.** M, impact 4
- *Exemplar:* "Don't Blink" uses a "crescendo of sound and imagery", then cuts to a quiet lockup with a doorbell chime ([Motionographer](https://motionographer.com/2016/09/14/4-ways-dont-blink-is-a-masterclass-of-type-and-rhythm/)).
- *Build:* this extends v3 #11. Add a storyboard key `hero: "<scene id>"`. `assemble.py` offsets the music so its strongest onset (largest RMS jump, found once with ffmpeg `astats` per 100 ms window) lands on the hero scene's first frame. Then add a 300 ms silence dropout just before it (the "breath before the drop"). The music ending is back-timed to the logo.

### Structure and copy

**T18. Hero-moment structure template.** S (docs plus lint), impact 4
- Structure: cold open (0–5 s: the result, or a type beat with the problem number) → problem (one shot, maybe 10 s) → turn ("So we…" plus a type beat) → **hero** (one action, lifted, slowed, music hit, longest hold) → montage of 3–5 supporting features (2–3 s each, hard cuts on the beat, no voice or one line each) → payoff line → logo sting.
- *Why:* our v2 gives every beat equal weight (G11, G12). Advids: in the common 0:46–1:30 narrated group, 32 of 38 have the first word by 0:02, and the product screen appears by about 0:09 ([Advids](https://advids.co/blog/saas-feature-release-video-styles)). Our first UI frame is at about 6 s, which is fine. Our hero arrives at 40 s, too late for an 83 s film.
- *Build:* add the template to `references/storytelling.md`. A `check` lint that the `hero` scene starts before 45% of the runtime, and that the montage shot length is under 3.5 s.

**T19. Voiceover vs text and music.** S (docs), impact 3
- Data: 65 of 80 SaaS release films are narrated and 15 are music-only. The typical narration pace is 124 wpm and the typical runtime is 1:13 ([Advids](https://advids.co/blog/saas-feature-release-video-styles)). Pexo and Descript advise narration for B2B workflow explanation over about 45 s, and text plus music for muted social and top-of-funnel use ([Atlassian/Loom](https://www.atlassian.com/blog/loom/product-launch-video) and [Descript](https://descript.com/blog/article/product-launch-videos) via search summary).
- Rule: **client walkthrough or explainer → voice. Launch teaser, social or ad under 45 s → no voice, kinetic type plus music. Hybrid → voice in the problem and hero, music-only montage.** The hybrid is what pro launch films most often do **[unverified]**, and our pipeline can do it today if scenes allow empty `say` with `kinetic` type.
- VO style: shorter than ours. 124 wpm average, with sentences of 3–9 words. Never describe what's visible ("Here we click Edit"); say what it *means*. Let the montage run without words.

**T20. Real-device footage and hands.** L, impact 2 (skip)
- Apple and Notion Calendar-style films cut in live footage of hands on a laptop or phone **[unverified]**. It needs filming or generative video, which conflicts with the skill's "not generative AI video" boundary. **Skip.** A cheap substitute is the device-mockup 3D shot from T1 with a Blender-rendered laptop, which the `credits` 3D work already touches.

### Pacing

**T21. Shot-length variance lint.** S, impact 3
- Data: TV commercial average shot length was already under 2 s in 1991 ([MacLachlan & Logan via WARC](https://www.warc.com/Content/421e1376-baa5-472f-aa9d-adc58bea5146)). The ui-perspective-shots reel uses 4.2–4.4 s shots and 1.5–5 s holds. Kinetic type runs 5–7 frames per word. Treat these as order-of-magnitude anchors, not targets, because demo films must stay readable.
- Our v2: about 12 scenes in 83 s, average about 7 s per scene, with a camera hold of up to 8 s with no change (t=72–76 s).
- *Build:* a `check` lint for "frozen time" (already v3 #10) plus a *variance* rule. The standard deviation of shot lengths should be at least 40% of the mean, and at least one shot under 1.5 s (a type beat) should come before the hero.

---

## 3. Top 10 by impact ÷ effort

Effort weights: S=1, M=2, L=4.

| Rank | Technique | Impact | Effort | Score | Notes |
|---|---|---|---|---|---|
| 1 | T16 Film finish: grade, grain, vignette | 4 | S | 4.0 | One ffmpeg chain; fixes banding and unifies cards with UI |
| 2 | T5 Perpetual drift | 4 | S | 4.0 | Kills the "screenshot" feel of holds; enables cut-on-motion |
| 3 | T11 Hard cuts on the beat, retire default fades | 4 | S | 4.0 | Removes the most template-looking seam (t=20 s double exposure) |
| 4 | T18 Hero-moment structure and lint | 4 | S | 4.0 | Docs plus a lint; changes every future storyboard |
| 5 | T8 UI micro-motion pulse on state change | 3 | S | 3.0 | Makes "Shipped" chips and toasts land |
| 6 | T15 Cursor auto-hide, plus T14 chrome-once | 3 | S | 3.0 | Fewer overlays, cleaner frames |
| 7 | T13 Soft captions on the 16:9 master | 3 | S | 3.0 | Removes the permanent caption pill (G7) |
| 8 | T2 Lift an element out of the page | 5 | M | 2.5 | The single biggest "pro" visual; replaces circle annotations |
| 9 | T1 Perspective tilt plane | 5 | M | 2.5 | Depth plus full-frame UI; pairs with T3 and T4 |
| 10 | T12 Kinetic type beats | 4 | M | 2.0 | Punctuation between scenes; carries muted and social cuts |

Next in line: T17 music hit on the hero (2.0), T7 speed ramps (2.0), T3 DoF (3/1, but only worth it alongside T1 or T2), T9 match-cut morph (1.25, but highest ceiling: do it after T2 since it reuses the crop machinery).

Suggested build order: T16, T5 and T11 (one afternoon), then T2 (its crop prepass also feeds T9 and v3 #17), then T1 with T3 and T4 as one "space" package, then T12, then T9.

---

## 4. The three biggest "missing" insights

1. **We film the app; they film the *part of the app that matters*.** Our UI never fills the frame. It's a 70%-width flat rectangle with 6 px text (G1). Pro films isolate and lift the component, tilt the plane so the UI bleeds off the edges, and use the full-app wide shot once. This one change (T2 and T1) moves us more than any audio fix.
2. **Nothing in our picture is ever alive between actions.** We have hold, glide and hold, a still camera, snapping state changes and dead 8 s stat holds. Pro work is never still: there's constant drift, micro-motion on every state change, grain and parallax (T5, T8, T16, T4). "Automated" largely *means* frozen frames between events.
3. **We give every beat equal weight; they build to one hero moment.** Same tempo, same framing and same crossfade from start to finish. Pro films vary shot length hard (type beats under 1 s, a montage at 2–3 s, a long hero hold), cut on the music, and spend their whole toolkit (lift, slow-in, music hit, silence before it) on one moment (T18, T17, T11, T21).
