# Video-skill research: what makes agent-made video look produced

Read on 2026-12-29 against `main` at 583e4a8. Companion files: `references/production-craft.md` (the rules that
came out of this) and `docs/v3-proposals.md` (what to build). `docs/competitive-research.md` covers the recorder
products (Screen Studio, Arcade, Clueso); this file covers agent skills and programmatic-video repos.

**Licence rule used here.** MIT / Apache-2.0 / BSD / ISC: code and text may be adapted with attribution.
AGPL / GPL / PolyForm-NC / no licence: ideas only, nothing copied. Asset licences are separate from repo licences
and are listed per source.

## Licence table

| Source | Repo licence | We may adapt code? | Asset notes |
|---|---|---|---|
| [latent-spaces/brag](https://github.com/latent-spaces/brag) | MIT | Yes | SFX are Kenney CC0 + a CC0 OpenGameArt keyboard pack: bundle freely. Music is CC BY 4.0 (Sascha Ende): **not** covered by MIT, needs the credit line. |
| [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) | Apache-2.0 | Yes (keep NOTICE/attribution) | Vendored pieces carry their own licences, see its `CREDITS.md`. |
| [echris6/motion-video-kit](https://github.com/echris6/motion-video-kit) | MIT | Yes | Points at Mixkit (no redistribution). |
| [vincentsch/explainroo](https://github.com/vincentsch/explainroo) | MIT | Yes | |
| [iart-ai/motion-skills](https://github.com/iart-ai/motion-skills), [iart-ai/explainer-video-skills](https://github.com/iart-ai/explainer-video-skills) | MIT | Yes | |
| [digitalsamba/claude-code-video-toolkit](https://github.com/digitalsamba/claude-code-video-toolkit) | MIT | Yes | |
| [howseen-ai/claude-motion-design](https://github.com/howseen-ai/claude-motion-design) | MIT | Yes | Not read in depth. |
| [charlie947/motion-graphics-skills](https://github.com/charlie947/motion-graphics-skills) | MIT | Yes | Not read in depth. |
| [Barty-Bart/motion-graphics](https://github.com/Barty-Bart/motion-graphics) | MIT text in `LICENSE`, but GitHub reports `NOASSERTION` | Treat as **ideas only** until the licence file is read in full | Bundled SFX are CC0 (Freesound/Kenney). Mixkit files are fetched at runtime, never bundled. |
| [feitangyuan/onetake](https://github.com/feitangyuan/onetake) | PolyForm Noncommercial 1.0.0 | **No.** Ideas only | |
| [op7418/guizang-product-video-skill](https://github.com/op7418/guizang-product-video-skill) | AGPL-3.0 | **No.** Ideas only | |
| [calesthio/OpenMontage](https://github.com/calesthio/OpenMontage) | AGPL-3.0 | **No.** Ideas only | Not read in depth. |
| [remotion-dev/skills](https://github.com/remotion-dev/skills), [vibe-motion/skills](https://github.com/vibe-motion/skills) | none stated | **No.** Ideas only | Remotion itself needs a company licence above a team size. |

---

## 1. brag (latent-spaces/brag) — MIT

**What it is.** A `/brag` skill that reads a project's code and produces a 15–25 s launch video through HyperFrames.
Four steps (inspect → plan → compose → deliver), each with a written gate.

**Standout techniques**

- **Plan file with per-scene audio intent.** `brag-plan.md` has, for every scene, `Audio intent`, `Audio-coupled idea`
  and `Transition mood`, plus a whole-film `Audio arc`. Sound is planned with the storyboard, not added at the end.
  [step-2-plan.md](https://github.com/latent-spaces/brag/blob/main/skills/brag/references/step-2-plan.md)
- **Reading-time floor.** A short label needs ~0.8 s settled; a sentence ~0.3 s per word, minimum 1.2 s. "Fast-in,
  then hold — never fast-in, then gone." Pace comes from motion and cuts, never from pulling text early. Same file.
- **Analysed SFX library.** 228 Kenney CC0 files with a machine-made analysis (`brightness`, `highFrequencyRisk`,
  `envelopeShape`, duration) and "safest picks by use case", so the agent picks sounds it cannot hear by data.
  [sfx-analysis.md](https://github.com/latent-spaces/brag/blob/main/skills/brag/assets/sfx/sfx-analysis.md),
  [audio.md](https://github.com/latent-spaces/brag/blob/main/skills/brag/references/audio.md)
- **Moment → sound table and tone → density table.** Card reveal → card-slide; big reveal → soft impact or bell; user
  action → click/switch; success → bell. `polished` tone = 2–3 very subtle cues; `app-store` = one light cue per card.
- **SFX timing rules.** Align to the **start** of the animation; entry pop 0–100 ms before the first visible frame;
  success ding when the metric is fully visible; for staggered items accent only the first, last or strongest.
- **32 randomised keypress samples** so typing never repeats one tick.
- **Music cue presets.** `analyze_music_cues.py` (librosa) writes a beat grid and `strongCues` per track. Major
  reveals may slide ±0.15 s onto a strong cue, small entrances ±0.10 s onto a beat, 1–3 locks per video, and
  readability always wins. [analyze_music_cues.py](https://github.com/latent-spaces/brag/blob/main/skills/brag/scripts/analyze_music_cues.py)
- **Levels.** Music 0.30–0.40 linear with no voice, never above 0.5; ducks to 0.12–0.15 under voice; SFX 0.55–0.85.
- **Poster frame baked as frame 0.** Slack, X and Discord thumbnail frame 0, so they overlay the best settled frame
  on frame 0 only. [step-4-deliver.md](https://github.com/latent-spaces/brag/blob/main/skills/brag/references/step-4-deliver.md)
- **Grounded claims.** Every name, number and capability on screen must exist in the project; tone and jokes are free.
  [step-3-compose.md](https://github.com/latent-spaces/brag/blob/main/skills/brag/references/step-3-compose.md)
- **Tone presets** change scene count, hold length, transition vocabulary and SFX density together.
  [tones.md](https://github.com/latent-spaces/brag/blob/main/skills/brag/references/tones.md)

**Adopt:** the CC0 SFX library + analysis file (bundle it), the moment→sound table, SFX-on-animation-start timing,
the reading-time floor as a `check` lint, per-scene audio intent in our plan template, poster-as-frame-0, music cue
analysis as an optional step.
**Avoid:** music on by default (wrong for client demos where a voice carries it); 15–25 s structure; the bundled
CC BY tracks unless we print the credit; audio-reactive glows (noise in a UI walkthrough).

**Where they beat us:** sound design depth, plan-level audio direction, thumbnail control.
**Where we beat them:** we drive the real app (they recreate UI in HTML), narration is first-class and cue-synced
(theirs is an opt-in Kokoro track with fixed ducking), captions, chapters, re-recordability.

---

## 2. HyperFrames house skills (heygen-com/hyperframes) — Apache-2.0

**What it is.** HTML-to-MP4 renderer by HeyGen. Its repo-internal skills are the most rigorous motion rules found.

**Standout techniques**

- **The Vector Law.** "How Scene A exits determines how Scene B enters: same axis, same direction, matched speed,
  cut mid-motion on both sides." Settling before the cut or starting from rest after it is "a dead beat".
  [motion-doctrine/SKILL.md](https://github.com/heygen-com/hyperframes/blob/main/.claude/skills/motion-doctrine/SKILL.md)
- **The Current.** One dominant direction per film (house default LEFT) for every ordinary seam. Other vectors are
  reserved and mean something: up = conclusion, Z forward = deeper into the same thought, Z backward = arrival.
  Never two consecutive seams in opposing directions.
- **Cut-the-curve.** The default scene boundary: outgoing content accelerates ~12 % of the frame (≈230 px at 1920)
  on `power4.in`, the cut lands at peak velocity, incoming content continues the same direction on `power4.out`.
  Total ≈ 0.6 s. Exit opacity finishes at 25–30 % of travel. Optional 8–10 px blur.
  [cut-the-curve/SKILL.md](https://github.com/heygen-com/hyperframes/blob/main/.claude/skills/cut-the-curve/SKILL.md)
- **Zoom-through.** Exit scale 1 → 1.2 with blur 0 → 10 px in 0.2 s (`power3.in`), hard swap at peak blur, entry
  0.75 → 1 in 0.5 s (`expo.out`). Blur 10 px for text, 18–20 px for full-frame surfaces. Z direction is a **sign**:
  a shrinking exit answered by a grow-from-small entry is the most common violation.
- **Seam Gate.** A script that numerically verifies every seam from a `ledger.json`: exit still moving at the cut,
  entry mid-flight, direction matches, zero overlap, carrier rect continuity (12 px / 5 % tolerance).
  [seam-gate.md](https://github.com/heygen-com/hyperframes/blob/main/.claude/skills/motion-doctrine/references/seam-gate.md)
- **No idle wobble.** Breathe/float/pulse loops are banned as filler. Every phase between entry and exit is owned by a
  named route: staged reveals, camera with intent, sequenced UI life, animated sequences, cursor-led action.
- **Stillness before climax.** 0.3–0.75 s pause between an action and its result.
- **Timing intents.** Single entry ≤ 800 ms; exit ≈ 75 % of entry; total stagger ≤ 500 ms; `bounce.out` and
  `elastic.out` forbidden; `back.out(1.4–1.7)` allowed; 2–3 transition kinds per film, repeated.
- **Audio is the clock.** Re-time scenes to the VO's real word timestamps; never rush a read to fit a slot.
- **Oversized cursor.** ≈134 px at 1920 (7 % of width) in full-frame scenes; enters from off-screen, never fades in at
  rest; hot-spot is the tip; click = scale 0.84 in 100 ms then back in 220 ms (1:2 ratio), pivoting on the tip.
  [oversized-cursor/SKILL.md](https://github.com/heygen-com/hyperframes/blob/main/.claude/skills/oversized-cursor/SKILL.md)
- **White-flash guard.** Any transition where summed opacity dips below 1 shows the page background. Paint the stage.
  [seam-craft/SKILL.md](https://github.com/heygen-com/hyperframes/blob/main/.claude/skills/seam-craft/SKILL.md)
- **Captions are an overlay, not a reserved band;** rail (verbatim, small) vs embed (one big earned word per beat).
  [captions-overlay/SKILL.md](https://github.com/heygen-com/hyperframes/blob/main/.claude/skills/captions-overlay/SKILL.md)

**Adopt:** the vector law and the current as our transition rule; cut-the-curve and zoom-through as in-stage
transitions (our ffmpeg `xfade` is a crossfade, which they ban for having no carrier); the click press numbers;
stillness-before-climax; a simplified seam check.
**Avoid:** GSAP-specific machinery, the full ledger for a 10-scene demo, oversized cursors over a *real* UI (ours must
read as the user's pointer; 1.4–1.8× is the honest version).

**Where they beat us:** scene-to-scene continuity, by a wide margin. This is the largest single gap.
**Where we beat them:** nothing here records a live app in sync with a voice.

---

## 3. motion-video-kit (echris6/motion-video-kit) — MIT

**What it is.** A skill kit distilled from 28 professional SaaS launch films and several rounds of real client
rejections. The most honest audio guidance found, because every rule has a rejection attached.

**Standout techniques**

- **Independent critic loop ("Gauntlet").** Render → send to a **fresh** agent that did not build it → it extracts
  frames every 0.2 s plus dense 1/30 s windows around every transition, computes frame-difference for frozen
  stretches, measures audio with `ebur128`, returns KEEP/REVISE/REJECT with timestamps → a verification critic then
  marks each item FIXED / PARTLY / STILL PRESENT and ends with SHIP or ONE MORE PASS (max 3 fixes).
  [critic-prompts.md](https://github.com/echris6/motion-video-kit/blob/main/business-motion-film/references/critic-prompts.md)
- **Measured quality bar.** Frozen time ≤ ~1 s per 30 s; no hold > 0.6 s except the CTA; loudness −14 LUFS punchy /
  −16 calm; effects about +4 dB **in their own frequency band** over the music-only mix; determinism test.
  [quality-bar.md](https://github.com/echris6/motion-video-kit/blob/main/business-motion-film/references/quality-bar.md)
- **Whoosh spec.** "One short, soft, rumble-free whoosh on every real transition." Little energy below 150 Hz, rise of
  80–400 ms. Rejected whooshes had 35–83 % of their energy below 150 Hz and "sounded like a repeated boom".
  [audio.md](https://github.com/echris6/motion-video-kit/blob/main/business-motion-film/references/audio.md)
- **Synthesised sounds get rejected.** "Loosely prompted AI effects and synthesized sine sweeps/ticks were rejected."
  Real recordings, high-passed 150–220 Hz, low-passed 9–11 kHz, with click-free fades. AI effects work only when you
  generate several and reject by analysis (boomy > 50 % below 150 Hz; hissy > 40 % above 6 kHz).
- **Replace, don't remove.** A client who dislikes a sound wants a cleaner one, not silence.
- **Soften clusters.** Sounds within ~0.15 s of each other get ×0.6.
- **Music matches the buyer, not "tech launch".** Chill still needs a pulse. Deliver 2–3 options at identical loudness.
- **Back-timing.** Line the track up so its own final hit lands on the end-card cut and play it uncut from zero; move
  picture cuts onto the beat grid rather than chopping the track. Splices and dead stops were rejected as
  "unnecessary sudden cuts".
- **ElevenLabs Music** composition plans timed per section landed within 150 ms mechanically, but four style rounds
  were judged "not the brand's style"; library tracks edited to picture won. No brand or artist names in prompts.
- **Six motion rules from 28 films:** the foreground becomes the transition; one persistent actor; density from
  hierarchy; change speed, don't drift; hard cuts work when subject, scale and direction match; cause → effect.
  [motion-grammar.md](https://github.com/echris6/motion-video-kit/blob/main/business-motion-film/references/motion-grammar.md)
- **Frame 0 is a finished composition.** Lead subject fills 60–85 % of the frame. Slow 3–5 % push on reading holds.

**Adopt:** the critic loop (highest value per hour), frozen-time and loudness measurement, the whoosh spec, real
recordings instead of our `anoisesrc` whoosh and synthesised ticks, back-timing the music to the outro.
**Avoid:** the −30 LUFS music numbers as universal (they are for voiceless films); Three.js material.

**Where they beat us:** review rigour and sound. **Where we beat them:** live UI, voice sync, cost (free until voice).

---

## 4. onetake (feitangyuan/onetake) — PolyForm Noncommercial: ideas only

**What it is.** A skill for "films that never cut to the next slide", with a continuity score measured by a probe.

**Ideas worth taking (no code)**

- **Carry score.** At every boundary, does something survive and move (carried), survive unchanged (anchored), or
  does nothing survive (bare)? Films with identical rhythm were accepted or rejected as "PPT" on this number alone:
  0.00 rejected, 0.40 half-accepted, 0.75 accepted. They fail under 0.5.
  [rhythm.md](https://github.com/feitangyuan/onetake/blob/main/references/rhythm.md)
- **Rhythm needs variance.** Shot-length coefficient of variation ≥ 0.25 "or it is a metronome". At least one rest,
  at least one burst. "Never end a shot the same way twice in a row."
- **One room.** A single shared reverb (1.1 s T60, 12 ms pre-delay), sent at 15–70 % by distance, "is what makes
  disparate sounds one film". [sound.md](https://github.com/feitangyuan/onetake/blob/main/references/sound.md)
- **Pan with the picture.** Screen x maps to ±0.6 pan.
- **Fewer events than beats.** If two sounds land within 40 ms, keep one. Keys: one in three, random velocity.
  Mouse down and up as two hits 60 ms apart.
- **Score from the composition's own event export, not retyped times,** so a retimed beat takes its sound with it.
  We already have this in `.demo-work/<name>/events/<scene>.json`.
- **Two layers at one level in one band read as noise.** Put SFX ~4 LU under the music **in a different band**
  (high-pass the foley at ~220 Hz, lift from 3 kHz).
- **Bus LUFS says nothing about transients.** Twice the user could not hear effects that measured fine.

---

## 5. Barty-Bart/motion-graphics `sound-effects` — licence unclear: ideas only

- **"Claude can't hear. So this skill never judges sound by feel."** It measures everything and hands the user the
  **5 riskiest timestamps** to check with headphones. It never says "it sounds good".
  [SKILL.md](https://github.com/Barty-Bart/motion-graphics/blob/main/skills/sound-effects/SKILL.md)
- **Cue-type → category map with offsets:** movement and scene cuts → whoosh starting **2 frames early**; appear →
  pop on the frame; build-up → riser that **ends** on the next hit; reveal → impact, the loudest SFX.
- **Mix priority: voiceover > SFX > music.** Music ~−12 dB under SFX, ducking 8–12 dB under voice. −16 LUFS, true
  peak below −4 dBFS measured **on the exported MP4**, plus a mono check.
- **Beat-grid sanity check:** librosa often locks to the off-beat; low-pass under 120 Hz and compare kicks to the grid.
- **Licence hygiene:** `CREDITS.txt` written per run; a source table of what may be bundled (CC0: Freesound CC0
  filter, Kenney) vs runtime-only (Mixkit, Pixabay, Sonniss, YouTube Audio Library).

---

## 6. guizang-product-video-skill (op7418) — AGPL-3.0: ideas only

- **Per-cue ducking by role** instead of one global sidechain, as volume automation with known cue times:
  click/pop ~3 dB (40 ms pre-duck / 100–120 ms hold / 200–240 ms release); transition ~4 dB; completion/notification
  5–6 dB (350–450 ms hold); brand ending ~5 dB. Overlapping cues take the deepest duck, never the product.
  [audio-and-qa.md](https://github.com/op7418/guizang-product-video-skill/blob/main/references/audio-and-qa.md)
- **`syncOffset`:** a sound file's audible landmark is not its first sample. `cue.at + syncOffset = action time`.
  Clicks land on their onset; whooshes and impacts on their **peak**, so they start before the picture.
- **Three listens:** SFX stem alone, master, encoded MP4. And honesty: if nobody listened, say so.
- **`soundRequired: true`** on the one state change per feature that most needs feedback.
- **4–6 sound roles per 30–60 s film,** not one sound per word.

---

## 7. explainroo (vincentsch/explainroo) — MIT

**What it is.** The closest thing to us: script → local Kokoro voice → Whisper word timing → canvas renderer, with a
`record` command that drives a real app through Playwright. Fastest in the awesome-list test (2.0 minutes).

- **`record --inspect <url>`** lists every clickable or typeable element with a text and selector that match only it.
  [product-demos.md](https://github.com/vincentsch/explainroo/blob/main/docs/product-demos.md)
- **A picture of each step's matched element** saved per step, "because a step that found the wrong element still
  records". A warning when a zoom shows mostly one colour (zoomed into empty space).
- **Zoom fits the element to ~70 % of the frame,** clamped 1.4–2.5×, with `align` to hold an edge.
- **Length estimate before any voice:** ~13 letters a second, +1.05 s per scene for lead and hold, +0.3 s per sentence,
  +0.55 s per paragraph. [writing.md](https://github.com/vincentsch/explainroo/blob/main/docs/writing.md)
- **`targetSeconds`:** spare time is spread evenly into scene holds.
- **Music per look**, generated locally; user tracks are loudness-matched to the built-in level.
  [music.md](https://github.com/vincentsch/explainroo/blob/main/docs/music.md)
- **Writing rules** nearly identical to our `script-writing.md` (8–18 words, no em dashes, no "not X, but Y").

**Adopt:** `--inspect`, per-step element crops in `check`, the empty-zoom warning, zoom-fit-to-70 %.
**Where we beat them:** multi-provider cloud voices, diagrams and annotations, themes, device frames, transitions.
**Where they beat us:** zero-cost local voice, element discovery, speed.

---

## 8. iart-ai/motion-skills — MIT

- **Named easing library with exact beziers** (easeOutExpo `0.16, 1, 0.3, 1` for "premium arrival"; easeInOutCubic
  `0.65, 0, 0.35, 1`; easeOutBack `0.34, 1.56, 0.64, 1`) and spring presets (snappy 300/30, gentle 120/20, stiff
  500/50). [easing-curves.md](https://github.com/iart-ai/motion-skills/blob/main/skills/animation-principles/references/easing-curves.md)
- Skills for animated infographics, chart animation, lower thirds, whiteboard draw-on and isometric diagrams
  ([explainer-video-skills](https://github.com/iart-ai/explainer-video-skills)). Not read in depth; candidates when we
  build the icon and shape system.

Our `design-system.md` tokens already match these curves. Nothing to change; cite it as corroboration.

---

## 9. digitalsamba/claude-code-video-toolkit — MIT

- **Scene review before voiceover** as an interactive gate: approve / adjust / refine / flag per scene.
  [scene-review.md](https://github.com/digitalsamba/claude-code-video-toolkit/blob/main/.claude/commands/scene-review.md)
- **ElevenLabs voice notes** ([elevenlabs/SKILL.md](https://github.com/digitalsamba/claude-code-video-toolkit/blob/main/.claude/skills/elevenlabs/SKILL.md)):
  - `...` is **not** a reliable pause; it can be vocalised. Use paragraph breaks (~0.3–0.5 s) or add silence in post.
  - `<break time="1.5s" />` works on flash models only, max 3 s; many breaks cause speed artefacts.
  - Stability 0.85 is "steady but flat"; lower stability first to get range back (0.45 worked for them).
  - v3/v4 take audio tags (`[warm]`, `[long pause]`); a tag can be read aloud or as a sound effect, so test takes.
  - Generate several takes of a line and pick.
- **Sound effects and music APIs:** `client.text_to_sound_effects.convert(text, duration_seconds, prompt_influence)`
  and `client.music.compose(prompt, music_length_ms)`, 10 s to 5 min, `force_instrumental=True`.

---

## 10. awesome-claude-video-skills (zhuyansen) — the index

778 repos. Its own test is the useful part: 16 skills and **Claude Code with no skill** all produced a passing
15-second promo; the no-skill run took 4.4 minutes. "A skill earns its place with a look, a workflow, or footage."
Six of sixteen came out looking like the no-skill default (teal, waves, centred white type). 9 of 16 added sound.
<https://github.com/zhuyansen/awesome-claude-video-skills#tested>

Takeaway: capability is not the differentiator. A distinct look, a review loop and sound are.

---

## 11. ElevenLabs APIs (paid)

- **Sound effects:** `POST https://api.elevenlabs.io/v1/sound-generation`, body `text` (required), `duration_seconds`
  (0.5–30, optional), `prompt_influence` (0–1, default 0.3), `loop` (bool), `model_id`
  (`eleven_text_to_sound_v2` default, or `_v3`). Returns audio bytes.
  <https://elevenlabs.io/docs/api-reference/text-to-sound-effects/convert>
- **Music:** `client.music.compose(...)`, seen only through the digitalsamba skill and motion-video-kit's notes.

---

## Could not verify

- ElevenLabs' own "prompting controls" page returned HTTP 502. The pause, break-tag and stability claims above come
  from the digitalsamba skill, not from ElevenLabs directly. Its mention of an `eleven_v4` model is also unverified.
- The ElevenLabs music endpoint path, limits and pricing. Credit cost of sound-effect generation.
- Whether OpenRouter proxies ElevenLabs sound effects or music. Assume it does not until tested.
- Barty-Bart's licence: the file starts as MIT but GitHub does not classify it. Read the whole file before copying.
- Nothing here was **listened to**. Every audio claim is another team's reported experience or a measured number.
- Not opened: remotion-dev/skills (no licence), vibe-motion/skills, OpenMontage, claude-motion-design,
  charlie947/motion-graphics-skills, and the remaining ~760 repos in the index.
- Star counts were read from the GitHub API on the day and are not used as evidence of quality.
