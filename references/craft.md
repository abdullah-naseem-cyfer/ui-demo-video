# Craft: how the film should feel

The single source for editing, camera, motion, type, sound and voice judgement. Read it in Phase 3 (planning seams
and sound), Phase 4 (writing cues) and Phase 6 (the checklist at the end). Mechanics live elsewhere: `camera.md`,
`assembly.md`, `themes.md`, `storyboard.md`, `sound-kit.md`.

## What makes a film look directed

1. **Shots are chosen.** The camera moves because the story needs a closer look, never because something was clicked.
2. **Time runs forward.** A scene picks up exactly where the last one ended. The app never jumps back or changes by itself.
3. **Everything claimed is seen.** Each step is a visible click; each number can be counted on screen.
4. **There is one peak.** One moment gets the closest shot and the longest hold. The rest supports it.
5. **It is one film.** Titles, stats, diagrams and end card share type, background and motion.
6. **Someone else checked it.** A reviewer who did not build it looked at the frames.

## Shots

| Shot | Use it for | Hold |
|---|---|---|
| `wide` | Every opening, every flow of clicks, anything where position matters | 2 s or more before the first move |
| `medium` | The part of the screen where the result lands: a table with its toast, a form, a dialog | As long as it is discussed |
| `close` | The one number, control or status the film turns on | 1.5–3 s; once or twice in a film |

- Default to wide. **At most one push-in per scene**, two if it comes back out.
- Move on the result, not on the click: click, let it land, then push in.
- Frame whole things. If text is sliced, choose a bigger region or stay wide. If a target can't earn 1.25×, stay wide.
- Keep targets clear of the bottom 120 px, where captions sit.
- One device frame and one viewport size for the whole film.

## Continuity

- Use `"continue": true` whenever the next scene is the same task. Rebuild state in `setup` only at a real change of
  subject, and mark that with a section break or a card.
- Never drive the app with `js` in a cue. Use `moveclick`, `select`, `type`; the gate fails hidden actions.
- Let `counter` count. Don't type a click count into a `tag`.
- If a result reverses (an undo) or a dialog opens, show it. A skipped confirm step reads as a trick.
- Something should cross every seam: the same screen, the cursor's position, or the voice.

## Pacing

- One action per clause. Arrive, wait about 200 ms, click, then leave the result alone for at least a second.
- No app or diagram scene under 3 s. A `continue` chain counts as one shot. If a line is that short, `continue` it, extend `tail` or merge it.
- Vary scene length. The hero gets the longest hold. Two to four minutes in total; 60 s for one feature.
- Pause 0.3–0.7 s before the payoff. Stillness is what makes it land.
- Inside a task join with `cut`. At a chapter change use one other kind, the same one every time.
- Cut any scene that only repeats what another proved.

| Voice gap | Length |
|---|---|
| Between sentences | 250–350 ms |
| Between scenes in a flow | 300–450 ms |
| At a section change | 700–1,000 ms |
| Before the headline number or the ask | 500–800 ms |

## Emphasis

One thing at a time. Take the lightest tool that works, and clear it before the next:
cursor resting on it → `highlight` → a closer shot → `spotlight` (once per film) → a card.

- `callout` only for a name the UI doesn't show, five words or fewer. `circle` at most once.
- `chip` says which version is on screen; `counter` or `tag` holds the one number the scene proves.
- Motion effects (`lift`, `tilt`, kinetic `type`, `pulse`) are budgeted: two per film at most. See `motion-v3.md`.

## Motion values

| Move | Duration |
|---|---|
| Click feedback, keycap | 100–200 ms |
| Chip, tag, caption, highlight | 200–350 ms |
| Element entering | 250–480 ms, rise 8–16 px, ease out; exits about 65% of that |
| Stagger | 60–100 ms an item, 500 ms in total |
| Cursor | 400–650 ms; 800 ms across the screen; add 25% for tutorials |
| Camera | 900–1,200 ms, ease in and out |
| Count-up | 600–900 ms, finishing as the number is spoken |

No bounce, elastic, glow, looping pulse or constant drift. When one thing moves, the rest is still. A reveal lands
100–200 ms before its word; more than 400 ms early is a spoiler, and late looks broken.

## Cards and type

Sizes and colours are in `design-system.md`. Cards take 10–25% of the runtime: show the product.

- One job per card: a title names, a stat proves, a compare contrasts. Seven words in a title, three stats at most.
- The card is the headline, the voice is the sentence. Never print the narration.
- Hold a label 0.8 s settled, a sentence 0.3 s per word, a whole card at least 3 s.
- "Before" is muted, "after" is accent. Never red for before. Before is always left or first.
- **Opening:** frame 0 is a finished picture and the voice starts within 0.3 s. Open on the problem, not a logo.
- **End card (4–6 s):** one ask, a verb and an object, or the product name. No "Thank you". Voice ends 1–1.5 s before it does.

## Sound

Voice, then effects, then music. You cannot hear, so measure, and never report that something "sounds good".

- **Effects:** a soft click on a real click, and little else. No whoosh on a cut, no hit on a number unless asked.
- **Music:** optional. Use it to carry cards and the gaps between sentences. Warm, steady, no vocals, no build-ups, and it
  must end rather than stop. Keep it subtle: `lufs` −26, `duck_db` 4. `assets/music/first-snow.mp3` (CC0) is a safe
  default: copy it to the storyboard's `media/`. Ask the user to listen before delivery.
- **Licences:** check the licence on the track's own page and read its comments for copyright claims. CC0 can be
  bundled; CC BY needs a credit in the delivery note; "royalty-free" sites usually forbid redistribution. Record the
  source of every file.
- **Final mix:** −16 LUFS integrated, true peak ≤ −1.5 dBTP.

## Voice direction

Words and phrasing are in `script-writing.md`; settings and providers in `voices.md`.

- 8–18 words a sentence, the important word last, contractions always. Start a scene with a short sentence.
- Punctuation directs: a comma is a breath, a full stop is a beat, `[pause 0.4]` is a longer one at a sentence
  boundary. Never `...`, never CAPS.
- For the hook, the headline number and the ask, compare two takes and have the user pick by ear.

## Signs it looks machine-made

Fix any of these before delivery:

- The camera nudges on every click, or text is sliced at the frame edge.
- A result appears without its click, or the app jumps back in time.
- An annotation outlives the thing it points at.
- Every scene has the same length, framing and ending.
- The end card has a different font or background from the titles.
- Purple-to-blue glow by default, emoji as icons, three round-number stats, eyebrow labels on every title.
- Callout, spotlight and tag on screen together.

## Review checklist

Run on every scene's contact sheet, then on the joined film.

- [ ] What the voice names is on screen, whole and unobstructed, and held a second after it settles.
- [ ] Every click lands on the intended control, and its result follows on screen.
- [ ] No sliced text, stray annotation, or control under a caption.
- [ ] App state and cursor carry across every cut inside a task.
- [ ] One hero moment: closest shot, longest hold.
- [ ] The chip matches the version shown; the counter matches the clicks.
- [ ] No real customer data, dev UI, error toast or spinner.
- [ ] Captions read cleanly: digits, names, two lines at most.
- [ ] Every claim is true of the app as recorded.
- [ ] `review.py` passes, including the independent critic (`qc.md`).
- [ ] The delivery note says whether anyone has listened, and names the first seam, the hero and the ending as the places to check.
