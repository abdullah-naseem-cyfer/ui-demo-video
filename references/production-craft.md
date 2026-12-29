# Production craft: making it feel like a team made it

Read this in Phase 3 (when planning sound and seams), Phase 4 (when writing cues) and Phase 6 (the checklist at the
end). `visual-language.md` and `polish.md` say what each element should do. This file says how the **edit** should
feel: how scenes join, how sound is layered, how the voice is directed.

Sources for every rule are in `docs/video-skills-research.md`. Items marked **(proposed)** are not built yet; they
are specified in `docs/v3-proposals.md`. Until they exist, use the stated workaround.

## Contents

1. The five things that separate produced from automated
2. Editing grammar
3. Motion system
4. Kinetic text
5. Sound design recipe
6. Music bed
7. Voice direction for TTS
8. Title sequence and end card
9. Production team checklist

---

## 1. The five things that separate produced from automated

1. **Seams.** Automated video is a stack of scenes with a fade between each. Produced video hands something across
   every boundary: the voice, a moving object, a direction.
2. **Sound is layered and placed.** Voice, then a few real recorded sounds on real actions, then a quiet bed.
   Automated video has a voice and a loop, or nothing.
3. **Timing has shape.** Fast in, hold, fast out. Short and long scenes. A pause before the result. Automated video
   moves at one speed and gives every scene the same length.
4. **The voice sounds like it means it.** Sentences written for the mouth, pauses where a person breathes, one take
   chosen from several on the lines that matter.
5. **Someone else checked it.** A reviewer who did not build it looked at the frames around every cut and measured the
   audio. Automated video is checked by the thing that made it.

---

## 2. Editing grammar

### Audio leads the picture (J-cut) — default for every scene change

The next scene's first words begin **over the last 250–400 ms of the outgoing picture**. The viewer hears where they
are going, then sees it. This is the single cheapest fix for "the audio cuts between scenes".

- **Today:** each clip starts 0.35 s (`LEAD`) before its first word and ends with `tail` of silence, and `xfade`
  overlaps only those quiet edges. That is why every seam has a hole in the voice of roughly
  `tail + LEAD − transition` (about 0.7 s by default). Workaround now: set `"tail": 0.35` on scenes that continue the
  same thought, and keep `transition_ms` at 350–450. The gap between sentences then lands near 0.3 s, which is a
  natural breath.
- **(proposed) `"audio_lead": 0.3`** top-level or per scene: `assemble.py` places scene *n+1*'s voice 0.3 s before its
  picture. See proposal P0-1.

### Picture leads the audio (L-cut) — for results

When a scene ends on a result (a saved record, a total, a chart), **hold the picture and let the voice finish its
sentence over it**, then let the next scene's picture arrive while the room is quiet. Use `tail` 1.0–1.4 for these
scenes only. Don't L-cut and J-cut the same seam.

### Voice gaps

| Between | Gap |
|---|---|
| Two sentences in one scene | 250–350 ms |
| Two scenes in the same flow | 300–450 ms |
| A section change (new topic, card to app) | 700–1,000 ms, with a whoosh or the music filling it |
| Before the headline number or the ask | 500–800 ms of deliberate silence |
| Anywhere else | Never above 1.5 s without something moving |

A gap of the same length at every seam is the metronome that makes it sound automated. Vary them on purpose.

### Cut on action

Change scene while something is moving, not after everything has settled.

- End a UI scene **300–500 ms after the click that causes the change**, and start the next scene with that change
  already arriving. Don't wait for the modal to finish, settle, sit, then fade.
- The cursor should be in motion or just landed at a cut, not parked.
- `"transition": "cut"` inside a flow. A fade between two steps of one task tells the viewer the task stopped.

### Match cuts and carriers

Something must survive every boundary. In order of strength:

1. **Same object, same place.** The diagram's "Step 2" box sits where the real button is; `dzoom` flies from the
   diagram into the live screen; `dlink` draws the connection. The card's headline number becomes the `tag` in the
   next scene.
2. **Same direction.** Pick one direction for the whole video (left, meaning "next"). Every slide, wipe and card
   entrance moves that way. A reversal needs a reason the viewer can see.
3. **Same cursor.** End a scene with the cursor at (x, y) and start the next with `{"cursor": [x, y]}` in `setup`.
   A cursor that jumps across a cut is the most common continuity error we produce.
4. **Same sound.** If nothing visual carries, the voice (J-cut) or one whoosh must.

A fade with nothing carried is a slide change. Budget: at most two "bare" seams per video.

### Direction has meaning

| Move | Means | Our key |
|---|---|---|
| Left (the default) | Next step | `"transition": "slide"` or `"smooth"` |
| Up | A conclusion, a result rising above the detail | `slideup` |
| Push in | Going deeper into the same thing | `"zoom"`, `dzoom`, `zoom` |
| Pull out | Arrival: the bigger picture lands | `unzoom`, `zoomout` **(proposed alias)** |
| Dip to black | A chapter ends | `"dip"` |

Never answer a pull-out exit with a grow-from-small entrance; the eye reads it as a bounce. Two or three kinds per
video, repeated.

### Hold on results; pause before them

- **Stillness before the payoff:** 300–750 ms between the action and its result. Click, beat, then the number.
  `{"reveal": "big", "after": 400}` after the click cue.
- **Hold after:** a result stays at least 500 ms untouched, and long enough to read (below).
- **No idle wobble.** If a scene has finished its moves with seconds of narration left, add a staged reveal or a slow
  3–5 % push (`zoom` with `"scale": 1.04, "ms": 6000`), or shorten the narration. Never add a pulsing glow to fill time.

### Rhythm

- Scene lengths should differ. If every scene is 18–22 s, cut one to 8 and let one run to 35.
- One **burst** per video (three quick related beats in ~2 s: three stats, three screens) and one **rest** (a held
  result with the voice silent for a second).
- Don't end two scenes in a row the same way.
- Frame 0 of the video is a finished composition, never a half-entered word.

---

## 3. Motion system

Use the tokens in `design-system.md`. These are the values; don't invent others.

| Move | Duration | Easing | Notes |
|---|---|---|---|
| Click feedback, keycap | 100–200 ms | ease-out | |
| Cursor press | 100 ms down to 0.84, 220 ms back | in, then out | 1:2 ratio reads as a real tap. Pivot on the tip. |
| Chip, tag, caption swap | 200–350 ms | `--ease-out` `0.16, 1, 0.3, 1` | |
| Element entrance | 250–400 ms, never above 800 | `--ease-out` | Rise of 12–24 px. Longer build = stagger, not a slower element. |
| Element exit | 60–75 % of its entrance | ease-in `0.7, 0, 0.84, 0` | |
| Stagger | 60–100 ms per item, **≤ 500 ms in total** | | With 8+ items, stagger the first few and bring the rest together. |
| Cursor glide | 400–650 ms, 800 across the screen | `--ease-camera` `0.65, 0, 0.35, 1` | |
| Zoom / unzoom | 700–900 ms | `--ease-camera` | Fit the target to ~70 % of the frame, 1.4–2.2×. |
| Scene transition | 350–600 ms | | |
| Reading push on a held card | 3–5 % over the hold | linear is acceptable here only | |

Rules:

- **Fast in, hold, fast out.** Speed changes; nothing drifts at a constant rate.
- **One primary move at a time,** with supporting staggers under it. Never start and stop the whole frame together.
- **No bounce or elastic.** A small overshoot (`0.34, 1.56, 0.64, 1`) is allowed on one branded element, not on text.
- **Similar things move the same way.** One duration and curve for all card items, one for all annotations.
- **Reactions start on the causing frame.** The panel begins opening on the click frame, not "shortly after".
- **Blur only in motion:** 8–10 px peak on text-scale moves, 18–20 px on full-frame moves, zero at rest.

### Annotations (circle, box, arrow, underline)

A hand-drawn circle looks cheap when it is drawn slowly, wobbles, or sits on screen too long.

- Draw-on 350–450 ms, `--ease-out`, starting **150 ms before** the word that names the target.
- One and a quarter turns at most, with the stroke end overshooting the start by 8–12 %. Stroke 3–4 px at 1080p.
- 8–14 px of padding around the target. Never cross the target's own text.
- Hold for the clause, then remove with a 200 ms fade (`{"annotate": null}`). Never leave one up across a cut.
- **Prefer `highlight` or `spotlight` for a control and `underline` for a number.** Use `circle` at most once or
  twice per video, for the one thing the viewer must not miss. If in doubt, `box` with a short `label` reads as
  designed; a circle reads as a teacher's pen.
- One pointer at a time, always.

### Explainer graphics beyond flow charts

Use the shape that matches the claim, and prefer icons with one-word labels to boxes of text.

| Claim | Shape |
|---|---|
| "Six steps became two" | Two rows of step pills; `dstrike` four of them |
| "These three feed that one" | Icons converging on one node, `dflow` along the edges |
| "It checks, then decides" | A scan line over a row of icons, one lighting up |
| "This number moved" | Big number count-up with a small before value beside it |
| "A sits inside B" | Nested rounded rectangles, inner one filling with the accent |
| "Over time" | Timeline with one marker travelling |
| "Part of a whole" | Unit grid (10×10 dots) filling, not a pie |

One stroke weight, one corner radius, one icon family (outline, 2 px, rounded) for the whole video. Icons enter with
the same entrance as text. At most seven nodes on screen. Hand off to `diagram-design` for anything denser.

---

## 4. Kinetic text

- **Reading floor.** A 1–3 word label needs **0.8 s fully settled**. A sentence needs **0.3 s per word, minimum
  1.2 s**. Count settled time only: after the entrance, before the exit. If the scene is too short for its text, cut
  text; never speed it up.
- **Four to seven words per line** on cards. One idea per card.
- **Reveal with the voice, by phrase.** Word-by-word entrances are for a hook or a headline number, once or twice a
  video. A whole paragraph arriving word by word is tiring.
- **Emphasis is one word.** Colour or weight on the single word that carries the point ("two", "one click").
- **Numbers count up over 600–900 ms and finish as the voice says them.** Then hold at least 1 s.
- **Text never sits over moving UI without a backing.**
- **Text and voice don't duplicate.** The card shows the noun and the number; the voice says the sentence.
- **Captions.** 16:9 client video: plain two-line captions, bottom 5–8 % of height, no per-word effects. 9:16: larger, current word tinted
  (**(proposed)** `caption.style: "highlight"`; until then use the SRT sidecar for vertical), centred in the lower third above the platform
  UI (keep the bottom 18 % and top 12 % clear). Captions are an overlay: don't push the app up to make a band for
  them, but keep small critical text out of the bottom-centre 80 px.

---

## 5. Sound design recipe

Claude cannot hear. Choose by data, measure the export, and give the user timestamps to listen to. Never report that
it "sounds good".

### Layers and priority

**Voice > effects > music.** Three layers, never more.

| Layer | Level | Notes |
|---|---|---|
| Voice | The reference. Final mix −16 LUFS integrated, true peak ≤ −1.5 dBTP (what `join` does today). | |
| Effects bus | Peaks 10–14 dB under the voice's peaks. `sfx.volume` 0.25–0.35. | High-pass ~200 Hz so they sit above the bed, not in it. |
| Music under voice | 18–22 dB under the voice. `music.volume` 0.08–0.12 with `duck: true`. | |
| Music in gaps and on cards | Rises 6–8 dB when the voice stops, over 300–400 ms. | Never above `volume` 0.25. |

Calm, explanatory videos can master at −18 LUFS; punchy social cuts at −14. **(proposed)** `"loudness": -16`.

### Where sounds go

| Moment | Sound | Placement |
|---|---|---|
| Click | Soft recorded click | On the frame |
| Typing | Keypress samples, randomised from a set, one tick per 1–3 characters | During `type`; quieter than clicks |
| Toggle, select | Switch or tick | On the frame |
| Scene transition (not `cut`) | Short soft whoosh, rise 80–400 ms, little energy below 150 Hz | Its **peak** on the midpoint, so it starts ~2 frames before the picture moves |
| Card or diagram node entering | Soft pop or drop | 0–100 ms before the first visible frame. Staggered list: first and last only |
| The headline number, the result | One soft impact or bell | When the number is fully visible. The loudest effect in the video, used once or twice |
| Success state (saved, sent) | Two-note confirm | On the state change |
| Outro logo | Let the music's own ending carry it. No separate sting | |

### Rules

- **Real recordings, not synthesised tones.** Synthesised sweeps and ticks are consistently rejected as cheap. Our
  built-in ffmpeg `anoisesrc` whoosh and ticks are placeholders. Until the bundled library lands (proposal P0-3),
  point `sfx.click_file`, `sfx.key_file` and `sfx.whoosh_file` at CC0 recordings (Kenney interface sounds; Freesound
  with the CC0 filter) and keep `sfx.volume` at or under 0.3.
- **One family.** Every click is the same click (with small variation); every whoosh is the same whoosh.
- **Four to six sound roles per video,** not a sound per event. Budget for a 2–4 minute demo: clicks on real clicks,
  typing, one whoosh per section change, 3–6 pops on card reveals, 1–2 impacts.
- **Fewer events than beats.** Two sounds within 40 ms: keep one. Sounds within 150 ms of each other: the second at
  ×0.6.
- **A sound only where something visibly happens.** No whoosh on a `cut`. No sound for a caption change.
- **Replace a disliked sound with a cleaner one; don't delete it.** Viewers notice the hole.
- **Nothing harsh.** Avoid sounds with strong 2–8 kHz energy for anything repeated (clicks and ticks spiking there
  are what people call annoying).
- **Every asset has a licence line.** CC0 may be bundled. Mixkit and Pixabay may be used in a video but never
  committed to the skill. CC BY needs the credit in the delivery note.

---

## 6. Music bed

- **Default for a client walkthrough is still no music.** Add a bed when the video has cards, a title sequence, or
  gaps a voice does not fill. A social cut nearly always wants one.
- **Match the audience, not "tech launch".** Finance or HR tooling: warm, mid-tempo, felt piano or soft electric
  piano. Developer tools: restrained electronic pulse. Never ukulele-and-whistle, never "epic", no vocals, no risers.
- **It needs a pulse.** Beatless ambient sounds sleepy under UI motion and has to be turned up to be heard. 84–110 BPM.
- **Back-time it.** Choose a track with a clean ending, align that ending to the outro card, and let it play uncut
  from the start. The video may open mid-track. Don't loop a 30 s clip six times, and don't splice.
  **(proposed)** `"music": {"end_on": "outro"}`. Today: trim the file yourself so its ending lands on the outro.
- **Section changes land on the beat when they can.** Move the picture ±150 ms; never chop the music.
- **Ducking should be invisible.** Attack ≤ 20 ms, release 350–450 ms, 8–12 dB of reduction. If the bed audibly pumps
  between every phrase, lower `volume` instead of deepening the duck.
- **Fade in 1–1.5 s under the intro, out 2–3 s under the outro** (current behaviour).
- **Offer two options at identical loudness** when the user cares about music; they compare by ear, we cannot.
- **Generated music (ElevenLabs, paid)** is good for exact length and a planned ending, weaker on taste. Prompt with
  tempo, instruments, density and "no vocals, starts on the first beat, resolved final chord"; never name an artist.

---

## 7. Voice direction for TTS

The words are in `script-writing.md`. This is how to get a performance out of them.

### Write for breath

- One idea per sentence, 8–18 words. A sentence the voice cannot finish in one breath will sound read.
- Put the important word **last** in the sentence; TTS stresses sentence endings naturally.
- Contractions always ("it's", "you'll"). A list of three is read with a rising pattern; write two, or four.
- Start a scene's narration with a short sentence. The first words after a cut carry the J-cut.

### Punctuation is your only director

| Want | Write |
|---|---|
| A short breath | A comma |
| A full stop with a beat | A full stop and a new sentence |
| A longer beat between thoughts | A new line in `lines`, or `[pause 0.4]` at a sentence boundary |
| Silence before the headline number | `[pause 0.6]` before the sentence that holds it |
| Stress on one word | Put it at the end of a short sentence. As a last resort, write it as its own sentence: "Two. Not six." |
| A question that sounds like one | End with "?" and keep it under ten words |

- **Never use `...` for a pause.** It can be voiced as a sound. Never use em dashes; some voices swallow them.
- **Don't use CAPS for stress** unless the model documents it; test one line first.
- `[pause]` splits the line into separate calls, so keep it at sentence boundaries and under about one per two
  sentences, or the intonation resets too often.
- Numbers and names: `pronounce` first, `display` for captions.

### Settings

| Goal | Setting |
|---|---|
| Default narration | `speed` 0.95–1.0, `stability` 0.45–0.55, `style` 0 |
| Flat, bored read | Lower `stability` toward 0.4 before touching anything else |
| Uneven, over-acted read | Raise `stability` toward 0.65 |
| Dense screen, many values | `speed` 0.92, and shorter sentences |
| Hook or closing line | A second voice entry with `stability` 0.4, used for that scene only |

Keep `previous_text` / `next_text` context on (default with `lines`) so each line is read as part of a paragraph.

### Takes

For the three lines that matter (the hook, the headline number, the ask), generate two or three takes and pick.
**(proposed)** `demo.py voice --takes 3 <scene>` writes numbered takes and a duration and pitch-range table; today,
change `seed` on a copy of the voice and compare. Choose by: no clipped first syllable, natural length (within 10 %
of the estimate), falling pitch at the end of statements. Then ask the user to listen to those three lines.

### Sync: the voice must not trail the picture

The complaint "the audio was behind what was on screen" means visuals arrived before their words.

- A cue fires when the voice **starts** the phrase, and `after` can only delay. So cue on the key word itself, not
  the clause before it, for anything that *reveals* (cards, stats, tags, annotations, diagram nodes).
- Reveals lead their word by **100–200 ms at most**. More than 400 ms early is a spoiler.
- Moves are the opposite: the cursor must **arrive** on the word, so it starts one move-duration early. Cue the move
  on the word before.
- Zooms finish before the key word. Clicks land on the verb.
- Never reveal a whole list while the voice is on item one.
- **(proposed)** `demo.py sync` reports, per cue, the gap between the action's visible frame and its word's start
  time, and fails outside −400 ms … +80 ms.

---

## 8. Title sequence and end card

### Cold open (0–6 s)

1. **0.0 s** Frame 0 is finished and readable: the problem as one line, or the product already on screen. Not a logo
   on a gradient, not a fade from black to nothing.
2. **0.0–0.3 s** The voice starts. Don't wait for an animation to complete.
3. **2–5 s** The proof or the question: the number, the before state, the one click.
4. **5–8 s** Title: product or feature name, a subtitle of at most six words, logo small. 2.0–2.5 s is enough. Music
   lifts here if there is any.

Put the title **after** the hook for a sales or social video. Put it first only for a formal client review, and then
keep it under 3 s.

### Title card pattern

- Accent rule or logo, then title, then subtitle, entering in that order 80 ms apart, rising 16 px.
- One soft impact as the title settles (not as it starts).
- Exit in the video's direction, into the first app scene with `"transition": "zoom"` (push in) once.

### Section cards

1.5–2.5 s, a number and two or three words ("2 · Bulk update"). Same layout every time. One whoosh in, none out.

### End card (4–6 s)

- **One ask.** A verb and an object: "Reply with a time for Thursday", "Try it at app.example.com".
- The ask is readable at phone size for at least 1.5 s, and stays until the fade.
- Recap in at most three lines, or none. The headline number may return once.
- Logo, then contact. No "Thank you" as the title; it wastes the most-watched still.
- The voice ends 1–1.5 s before the picture does. Music resolves under the card and rings out.
- **Poster frame:** pick the strongest settled frame (usually the headline number or the after state) and make it the
  thumbnail. **(proposed)** `"poster": "s4@12.5"` bakes it as frame 0 and writes `poster.jpg`.

### Brand kit

One accent colour, one type family, one corner radius, one cursor, one click sound, one transition direction, one
caption style. Set them once in `theme` and never override per scene.

---

## 9. Production team checklist

Run after `join`, on the exported MP4. Each role is a pass with one question.

### Editor

- [ ] Frame 0 is a finished, readable composition.
- [ ] Every seam carries something (voice, object, direction or cursor). At most two bare seams.
- [ ] No seam has more than ~0.5 s of dead voice unless it is a section change.
- [ ] No scene ends the same way as the one before it. Scene lengths differ.
- [ ] Flow steps use `cut`; section changes use one other kind. Two or three kinds in total, one direction.
- [ ] Cursor position is continuous across every cut inside a flow.
- [ ] Every result has a beat before it and at least 500 ms after it.
- [ ] No motionless stretch over ~2 s with the voice silent; no pulsing filler.

### Motion designer

- [ ] Every reveal lands within 200 ms before its word; nothing more than 400 ms early; nothing late.
- [ ] All text meets the reading floor (0.8 s label, 0.3 s per word).
- [ ] One pointer at a time. Circles: two at most, drawn in under 450 ms, cleared before the cut.
- [ ] Total stagger under 500 ms. No bounce. Exits faster than entrances.
- [ ] No text over text in the middle of any transition (step through the frames).
- [ ] Zoomed text is crisp. Nothing important under captions, chips or the 9:16 crop.

### Sound designer

- [ ] `ffmpeg -nostats -i out.mp4 -af ebur128=peak=true -f null -` reads −16 ± 1 LUFS, true peak ≤ −1.5 dBTP.
- [ ] Mono check passes (`-ac 1`), since phones and laptops sum to mono.
- [ ] Every visible click has a click. No sound without a visible cause.
- [ ] No two effects within 40 ms. Whooshes only on non-cut transitions.
- [ ] Music is inaudible as a distraction under speech and present in the gaps; it ends, it does not stop.
- [ ] Every sound and track has its source and licence in the delivery note.

### Voice director

- [ ] Brand and product names said correctly (listen, or check the alignment transcript).
- [ ] No clipped first word after a cut; no sentence cut by a transition.
- [ ] The hook, the number and the ask were chosen from more than one take.
- [ ] Pace: 140–165 words a minute overall for a client demo.

### Producer

- [ ] Every claim on screen or in the voice is true of the app as recorded.
- [ ] No real customer data, dev UI, error toasts or spinners.
- [ ] One ask on the end card. Poster frame chosen.
- [ ] **A fresh reviewer who did not build it** has looked at contact sheets plus dense frames around each seam and
      returned SHIP. Use the prompt below.
- [ ] The delivery note says honestly whether anyone **listened**, and lists the five timestamps most worth a human
      ear: the first seam, the loudest effect, the densest typing, the headline number, the music's ending.

### Independent reviewer prompt

Send to a fresh subagent with no build context:

```
You did not build this video. Judge rendered pixels and measured audio, not intentions.
Artifact: <path to mp4> (<duration>, 1920x1080). It is a <demo type> for <audience>; they should <goal>.
Method: with ffmpeg, extract a frame every 0.5 s into contact sheets, and every frame in a 1 s window around each
chapter boundary (<list times>). Find frozen stretches by frame difference. Measure loudness with ebur128, overall
and per 3 s window. For each boundary say what carries across it: voice, object, direction, cursor, or nothing.
Report in under 600 words:
1. Per scene: time range, what is on screen, problems ranked, seconds it could lose.
2. Seams: carried or bare, and any frame where two texts overlap or the cursor jumps.
3. Sync: any reveal visibly ahead of or behind its caption.
4. Audio: loudness, any window more than 6 LU from the average, any silence over 1.5 s.
5. The six highest-value fixes, concrete and ranked.
End with SHIP or ONE MORE PASS (at most three fixes).
```

## End credits (`credits`)

An optional "Developed by" card after the last scene or outro, rendered by `scripts/credits.py` and joined with a dip.

```json
"credits": {"preset": "piecyfer", "style": "3d", "line": "Developed by", "seconds": 5}
"credits": {"preset": "piecyfer", "style": "minimal"}
"credits": {"name": "Acme Studio", "logo": "media/logo.svg", "url": "acme.studio", "tagline": "Product design",
            "line": "Designed by", "colors": {"bg": "#0b0f17", "accent": "#e11d48"}, "theme": "dark"}
```

- `style`: `minimal` (the vector mark animates in: pieces swing into place, the dot pops), `3d` (a Blender-rendered logo animation with alpha, cached as `assets/credits/<kit>/logo3d.webm`; re-render with `blender -b -P assets/credits/<kit>/blender_logo.py -- <dir>`), or `wordmark` (text only).
- The PieCyfer kit (`assets/credits/piecyfer/`) holds the exact vector mark (`mark.py` → `mark.svg`, `mark-white.svg`), the site logos, and the Blender script. New kits follow the same shape and are registered in `PRESETS` in `credits.py`.
- Credits are for the maker of the video. Leave them off a client's own release video unless they asked for them.
