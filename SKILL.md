---
name: ui-demo-video
description: Turn any web UI (a prototype, local HTML build, dev server, or staging site behind a login) into a polished, narrated, captioned demo video with an AI voice, a smooth cursor, auto-zoom camera, title cards, animated diagrams, scene transitions, music and brand theming, exported as MP4 with chapters plus SRT, and optionally a vertical 9:16 or square social cut or a GIF. Use this skill whenever the user asks for a demo video, product tour, walkthrough, explainer, tutorial or how-to video, feature launch or release video, onboarding video, screen recording with voiceover, before/after or redesign comparison video, a client presentation or pitch video of a UI, "record the prototype", "make a video for the client", "show them how it works on video", or a social cut / reel / short of a feature. Also use it when they mention ElevenLabs, OpenRouter, Deepgram or OpenAI text-to-speech narration over a UI, multiple voices or accents in a product video, or want an existing demo re-voiced, translated, re-themed or re-cut. Use it even if they never say "skill" or name a tool. Not for editing existing footage, slide decks, live screen capture with OBS or Loom, or generative AI video.
---

# UI demo video

You turn a web UI into a short video a client can watch with nobody on the call. A voice explains, the cursor moves and clicks in time with the words, the camera zooms into what matters, captions follow along, and cards and diagrams carry the argument between screens.

One **storyboard JSON** drives everything: the target app, the voices, the theme, and a list of scenes. Each scene has narration and **cues**: "when the voice reaches this phrase, do this". The scripts serve the app, generate the voice, record frame-accurately and assemble the result. Your work is the part that makes it good: the story, the words, the shot list, and the review.

Run commands as `python <skill-dir>/scripts/demo.py <command> <storyboard.json> [scene-ids]`. The scripts are in `scripts/` next to this file.

```
init <folder>      copy a starter storyboard        voices          list voices for the configured provider
check              dry-run every action, no audio   cost            characters to be spoken
record --draft     silent rough cut, free           voice           generate narration (cached per scene)
record [ids]       record in sync with the voice    sheet [ids]     contact sheet per scene
join               final MP4, SRT, extra exports    login           save a signed-in session
all                voice + record + join, for re-running an already approved storyboard
sync [ids]         per cue: word time, when the action fires and lands     icons     cache brand logos (auto before check/record)
scripts/review.py  QC gate on the joined film (seams, late voice, frozen picture, loudness, colour, overlays) + a critic pack
scripts/sounds.py  sound kit: CC0 recorded effects, ElevenLabs stings (generate once, cached)
```

## How to work

The pipeline has three properties that shape every decision below:

- **Voice is the only step that costs money.** Planning, `check`, draft recording, recording and joining are free. So everything that can change the words happens before `voice`, and everything that can be verified silently is verified silently.
- **A wrong target does not raise an error.** `"Save"` can resolve to a column header instead of the button, and the recording will look confident and be wrong. Only looking at the frames catches it.
- **The video goes to a client.** A real customer name, a dev toolbar, a mispronounced brand or a claim the screen doesn't support costs the user more than a late delivery would.

The phases exist to respect those three facts. Skip a phase only when its reason plainly doesn't apply (for example, re-voicing an approved video in another language needs no new brief).

Read reference files when a phase calls for them, not up front. Each is self-contained.

## Phase 0: Setup, keys, cost

- **Requirements:** Python 3.10+, `pip install playwright imageio-ffmpeg pillow`, then `python -m playwright install chromium`. ffmpeg ships with `imageio-ffmpeg`. `install.ps1` / `install.sh` do this for you, and `python scripts/selftest.py` is worth running once on a new machine; it confirms the toolchain before you spend an hour on a storyboard.
- **Voice key:** the default provider is OpenRouter (`OPENROUTER_API_KEY`). ElevenLabs, Deepgram and OpenAI work too, each with its own environment variable; `references/voices.md` lists them. Check that the variable is set without printing it. Keys never go in the storyboard, the logs, a commit or your reply.
- **No key yet?** Keep going. Everything up to and including the draft cut works without one, so the user can approve the plan and the motion while they sort out a key.
- **Privacy:** use sample or demo data. If the only environment has real records, say so and agree what to hide (`target.hide`, the `blur` effect, or a seeded demo account) before recording.

## Phase 1: Brief

Get these before writing anything. If the request already answers them, don't ask again; otherwise ask once, in one short message, and offer the default so the user can just say "defaults are fine".

| Question | Default if they don't care |
|---|---|
| Who watches it, and what should they believe or decide afterwards? | No default. This is the one thing you can't guess. |
| What type of demo is it: redesign proposal (before/after), feature launch, onboarding or tutorial, sales demo or product tour, stakeholder update, social cut? | Infer from the request. |
| What's on screen: URL or file, which flows, any "before" material (today's app, screenshots, a recording)? | The flows the user named, nothing more. |
| Does the app need a login or particular data? | Demo account, sample data. |
| Length and format | 2–4 minutes, 16:9 at 1080p. Social cut: 30–60 s, 9:16. |
| Voice: narrator, accent, a second voice, another language? | One narrator, the default voice in `voices.md`. |
| Brand: logo, colours, font, music? | A neutral theme preset, no logo, no music. |
| Who is speaking ("we", "the team"), and should anyone be credited? | "We", no credits. |

Why ask: the audience and the goal decide the framework, the scene list and the closing ask. A video built on a guess here gets redone from the script up, and that includes paying for the voice twice.

## Phase 2: Understand the UI and gather evidence

Open the app and walk every flow you plan to show, with Playwright screenshots or by reading the code. You are looking for two things.

**The path.** Which screens, in what order, what has to be clicked, what loads slowly, what needs a login (`demo.py login`, see `references/storyboard.md`), and which elements have ambiguous text that will need a `css:` or `label:` target.

**The evidence.** Facts a client can check: clicks or steps before and after, screens removed, fields cut, time saved, errors prevented, what is now visible that wasn't. Count them yourself on the real UI. "Logging a call went from six steps to two" persuades; "a streamlined experience" does not, and a number you can't show on screen will be challenged in the meeting.

Note anything you can't show (a flow that isn't built, a state you can't reach). It goes in the plan and in the delivery note, so nobody discovers the gap while the client is watching.

## Phase 3: Plan, then get approval

Read `references/storytelling.md` and pick the narrative framework for this demo type. Read `references/script-writing.md` before writing a single line of narration; it holds the voice rules and the phrases that make a script sound machine-written. Pick a theme preset from `references/themes.md` that suits the brand and the app's own colours (a dark app on a dark stage loses its edges).

Fill in `assets/plan-template.md` in the project folder. It should end up holding: the brief, the evidence, the framework, the scene list (one idea per scene, 15–45 seconds each), the full narration per scene, voices, theme, format and exports, and what won't be shown.

Write narration the way it should be **spoken**: numbers as words where a voice could stumble ("three hundred and nine"), brand names spelled as said ("Pie Cyfer"). `display` puts digits and correct spelling back in the captions; `pronounce` and `[pause 0.5]` markers are in `voices.md`.

**Gate: show the plan and the full script to the user and wait for approval.** This is the cheapest moment to change anything. Text edits are free now; after `voice` they cost credits, and after `record` they cost a review pass as well. Include the estimated length and a rough character count so the approval covers the cost too.

## Phase 4: Build the storyboard

`demo.py init <folder>` copies a starter storyboard. `examples/acme-orders/` is a complete working project to crib from.

Read `references/storyboard.md` before writing cues; it is the format and every action. The essentials:

- `target`: `file` or `url`, plus `viewport`, `hide`, `ready`, `navigate`, `storage_state`.
- `voices`: named voices. A scene uses `"say"` (one voice) or `"lines"` (several, in turn).
- `scenes[].setup`: actions run before recording starts (navigate, set the chip, place the cursor).
- `scenes[].cues`: `[phrase, action]` pairs. The action fires as the voice starts saying the phrase, so cues survive a change of voice or speed.
- Targets are written the way a person points: `"Save"`, `"has:Left message"`, `"label:Search"`, `"css:tbody tr:nth-child(2) input"`. The first visible match wins, so use `css:` or `label:` whenever a word appears more than once on screen.

Read the other references only for the features this video uses:

| You want | Use | Read |
|---|---|---|
| Camera that zooms to each action by itself, or follows the cursor | `camera: "auto"`, `follow` | `references/camera.md` |
| The app inside a browser, Mac window or phone frame | `target.frame` | `references/camera.md` |
| Point at one thing: dim the rest, outline it, label it | `spotlight`, `highlight`, `callout` | `references/camera.md` |
| Hide sensitive data that has to stay on screen | `blur` | `references/camera.md` |
| Crisp text on zoom, smoother motion | `scale: 2`, `fps: 60` | `references/camera.md` |
| Brand colours, logo watermark, fonts | `theme` with a `preset` | `references/themes.md` |
| Title, section, agenda, checklist, timeline, quote cards | `card` layouts | `references/themes.md` |
| The headline number, stats that count up, a side-by-side comparison | big number, stats and compare cards | `references/themes.md` |
| Name and role of a speaker on screen | `{"lower": "Name", "role": "…"}` | `references/themes.md` |
| A flow, architecture or "six steps → two" diagram that builds as the voice explains | `diagram`, `dreveal`, `dhighlight`, `dflow`, `dstrike`, `dlabel` | `references/diagrams.md` |
| Draw a box, hand-drawn circle, arrow or underline on the real UI | `box`, `circle`, `arrow`, `underline`, `annotate: null` | `references/camera.md` |
| Connect a diagram step to the real button, or fly from a diagram into the live screen | `dlink`, `dzoom` | `references/diagrams.md` |
| A ready-made palette, or a client's brand colours turned into a theme | `assets/palettes/*.json` as `theme`, `brand` preset | `references/design-system.md` |
| Ready-made diagrams (before/after flow, journey, architecture, funnel) | `assets/diagram-templates/` | `references/design-system.md` |
| Data blurred from the very first frame | `target.blur` (CSS selectors) | `references/camera.md` |
| A screenshot or recording of today's app | `image`, `pan`, `clip`, `chip` | `references/storyboard.md` |
| Transitions between scenes | `transition`: fade, dip, slide, wipe, zoom, cut | `references/assembly.md` |
| Opening and closing cards, background music under the voice, sound effects | `intro`, `outro`, `music`, `sfx` | `references/assembly.md` |
| Vertical, square, 4K, or a GIF as well | `format`, `resolution`, `also_export` | `references/assembly.md` |
| A different voice provider, or a provider that returns no word timings | `provider`, `align` | `references/voices.md` |
| Several voices, accents, another language | `voices`, `lines`, `language` | `references/voices.md` |
| A name the voice says wrong, a beat of silence | `pronounce`, `[pause 0.5]` | `references/voices.md` |
| Motion and pacing judgement: when to zoom, how long to hold | | `references/visual-language.md` |

| Icon diagrams, real brand logos (LinkedIn, AWS, Stripe…), integration hubs, loops, tallies | `diagram` layouts `tally`, `loop`, `track`, `hub`, `integrations`, `compare`, `scene` | `references/diagrams.md` |
| A "Developed by" end card (PieCyfer kit with a 3D logo, or your own company) | `credits` | `references/production-craft.md` |
| Three candidate looks to pick from before recording | style preview step, `assets/style-presets/` | `references/slides-and-style-presets.md` |

| Lift a piece of UI out of the page (the hero shot), tilt the window in 3D, kinetic type beats, pulse a state change | `lift`, `tilt`, `type` (`stack` / `swap`), `pulse` | `references/motion-v3.md` |
| Optional camera drift, captions as a switchable track instead of burned in, cursor that hides when idle | `camera.drift`, `"captions": "soft"` (keep the default burned captions for client demos), `cursor_idle` | `references/motion-v3.md` |
| Voice that leads the cut (J-cut), section pauses, a hero hit after a beat of silence, stings | `audio_lead`, `section`, `gap`, `hero`, `sting` | `references/assembly.md`, `references/sound-kit.md` |

### Restraint is the default

A client judges a demo by whether they could follow it, not by how many tricks it used. The defaults are calm on purpose: the camera rests on the whole app and zooms gently only when the subject is small, there is no drift, the only sounds are soft UI clicks, and scenes join with plain cuts. Keep it that way unless the brief asks for more.

- **Shown, not told.** Every sentence the voice says is about something fully on screen: flat, unobstructed, not cropped by a zoom or a frame, and held at least a second after it settles. If the line says "it opens beside the list", the viewer must be able to read what opened. Pace each beat by what has to be read, not by the length of the words.
- **Give it room.** Smooth beats fast. Each step needs about a second and a half for the eye to find it, see it happen and read the result. Write one action per clause with a short pause (`script-writing.md`, "Give each step room"), and keep the default `"pace": "calm"`; the joiner then holds every scene after its last click and keeps annotations up long enough to be seen.
- **One angle.** The app is filmed straight on. `tilt`, `lift`, kinetic `type`, `pulse` and stings are for one hero moment in a film, two at most (the review gate fails more). Never use one on a scene whose point depends on reading the UI.
- **Sound only when it means something.** A click on a click. No whooshes on transitions, no hits on numbers, no logo sting unless the brand asks for one. Silence under the voice is fine.
- **One transition style, one accent colour, a diagram only where a screen can't make the point.** If a feature doesn't help the viewer understand faster, leave it out.

For a chart with real data, or a diagram beyond what `diagrams.md` covers, the `dataviz` and `diagram-design` skills (if installed) can produce an SVG to show on a card.

## Phase 5: Check, draft, voice, record

```
demo.py check  storyboard.json           # every action once, no audio
demo.py record storyboard.json --draft   # silent rough cut with estimated timing
demo.py cost   storyboard.json           # characters to be spoken
demo.py voice  storyboard.json           # narration, cached per scene
demo.py record storyboard.json           # every scene in sync with the voice
demo.py sheet  storyboard.json           # one contact sheet per scene
```

**Timing.** Actions fire early by their own travel time (a `moveclick` by its move, a zoom by its ease) plus `sync_lead_ms` (default 150), so the result lands just before the word. Override per action with `"lead": ms` (0 = exactly on the word). Captions are never led. `demo.py sync` lists every cue with its lead. Transitions never cover a word: overlaps are clamped to the silence around speech, the voice is cut (never crossfaded) inside that silence, and `join` prints each boundary's silence.

**Recording is frame-stepped by default:** a virtual clock advances exactly one frame (60 fps) per screenshot, so cues land on their frame with no jitter. `check` tells you if an app needs `--realtime` instead (web workers, WebSockets, cross-origin iframes). Rendering takes several times real time; drafts are free.

**Gate 1: `check` reports 0 problems, and you have looked at its screenshots.** Open the end-state images in `.demo-work/<name>/check/`. Zero problems means every target resolved to *something*; the screenshots tell you whether it was the right thing. Catching a wrong element here costs seconds. Catching it after the client has watched it costs the user's credibility.

**Gate 2: the draft cut looks right.** `record --draft` is free and shows the motion: cursor paths, zooms, cards, framing. Make sheets from it and review them. For a new client or a long video, offer the draft to the user as well. Fixing motion now means the paid voice is generated once.

**Gate 3: tell the user the cost, then generate.** Run `cost` and report the character count before `voice`. If the user already approved the script with a count and nothing grew, a one-line heads-up is enough. Narration is cached per scene by text and voice settings, so only edited scenes are ever re-voiced, and re-recording never costs anything.

Then `record` and `sheet`.

## Phase 6: Review, fix, re-record

Read every scene's contact sheet yourself (`.demo-work/<name>/sheets/<scene>.png`) against the checklist in `references/polish.md` and the motion rules in `references/visual-language.md`. The questions that matter most:

- Is the thing the voice is talking about on screen and in focus at that moment?
- Did every click land on the intended control, and did the expected thing open?
- Is anything cut off by a zoom, a device frame, or (in 9:16) the crop? Hidden behind a caption, chip or lower third?
- Any dev UI, real customer data, error toasts or spinners in frame?
- Do captions read cleanly: digits, names, sensible breaks?
- Do cards and diagrams reveal in time with the voice, at a size readable on a laptop (or a phone, for a social cut)?

Fix the storyboard and re-record only the scenes that changed: `demo.py record storyboard.json s3 s5`. If you changed narration, run `voice` for those scenes first; `record` refuses stale audio. Repeat until every sheet passes. A scene you haven't looked at isn't done, however clean the log was.

**Gate 4: `python scripts/review.py storyboard.json` passes** after `join`. It fails on 2-second seam holes, a voice that lands late after a cut, frozen picture, loudness or true peak out of range, missing BT.709 tags and overlay clutter, and writes a contact-sheet pack plus `rubric.md` for an independent critic subagent. Fix what it names; see `references/qc.md`.

## Phase 7: Join, export, deliver

`demo.py join storyboard.json` writes the MP4 (chapter per scene), the SRT, and anything listed in `also_export`. Spot-check the final file at a few chapter boundaries: transitions, music level under the voice, the intro and outro.

Report to the user:

- Paths to the MP4, the SRT and each extra export, as `file://` links.
- Length, format, and the chapter list with timestamps.
- Voice provider and characters spent.
- **What isn't shown and why**: flows that weren't built, states you couldn't reach, data you hid. The user needs this before the client asks.
- One or two useful next steps: a 45-second vertical cut, another language or accent, the user's own cloned voice, a GIF for the email.

## Variations

- **Social cut from an existing video:** copy the storyboard, keep the two or three strongest scenes, set `format` to `9:16`, tighten the narration to a hook plus one proof plus one ask, and re-check framing because the crop is narrower than the app. See `assembly.md`.
- **Another language or accent:** copy the storyboard, translate `say`, update cue phrases to the translated words, pick a native voice, run `check` (missing phrases fail loudly), then `voice` and `record`. See `voices.md`.
- **Tutorial:** slower pace, one action per sentence, keycaps shown for shortcuts, a checklist or agenda card up front and a recap at the end. See `storytelling.md`.
- **No UI to drive yet (Figma export, screenshots):** build the video from `image`, `pan`, cards and diagrams. Say in the delivery note that it shows stills, not the working product.

## Troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| `nf:<target>` in check or record | The target wasn't visible at that moment. Look at the check screenshot: the screen may still be loading (add `"after": 400` or a `ready` expression), a menu may need opening first, or the text differs (wrapped, icon-only: use `label:` or `css:`). |
| Check passes but the wrong thing gets clicked | First visible match won. Use a `css:` target or a more specific `has:`. |
| App never loads in the stage | `ready` never became true: fix the expression or raise `target.ready_timeout`. Frame-blocking headers are stripped for `url` targets, but a redirect to a login page means you need `storage_state` from `demo.py login`. |
| Session expired between runs | Run `demo.py login` again. Keep the session file out of git. |
| Action fires too early | The cue phrase occurs earlier in the text than you meant. Use `["phrase", 2]` or a more distinctive phrase. |
| `record` refuses to run | Narration changed since `voice`. Run `voice` for those scenes. |
| Provider error about timestamps, or cues drift | The model returned no character timings. Pick a model that does, or set `align` so timings are recovered another way (`voices.md`). |
| Key not found | The variable isn't visible to this shell. On Windows, `setx` needs a new terminal. Don't paste the key into the storyboard as a workaround; storyboards get shared. |
| Voice mispronounces a name or number | Spell it as spoken in `say` and restore it with `display`, or use `pronounce` (`voices.md`). Only that scene is re-voiced. |
| Text looks soft when zoomed | Set `scale: 2`, or zoom less (`camera.md`). |
| Captions cover the control being discussed | Zoom so the target sits higher, or scroll it up. |
| Music fights the voice | Lower the music level or deepen the ducking (`assembly.md`). If in doubt, no music. |
| A toast, tooltip or menu is gone by the time the voice mentions it | It was triggered in `setup`, which runs before recording starts, so its timer ran out. Trigger anything transient in a cue (`[0, {...}]`), then point at it. |
| Vertical export crops the subject | Re-frame with zoom or `follow` for that scene, or use a phone `frame` (`camera.md`, `assembly.md`). |

## Reference files

| File | Read it when |
|---|---|
| `references/storytelling.md` | Phase 3, choosing the narrative framework for the demo type. |
| `references/script-writing.md` | Phase 3, before writing any narration. |
| `assets/plan-template.md` | Phase 3, the planning document the user approves. |
| `references/storyboard.md` | Phase 4, before writing cues: format, actions, targets, timing, login. |
| `references/camera.md` | Phase 4, for frames, auto camera, spotlight, highlight, callout, blur, cursor, fps and scale. |
| `references/themes.md` | Phases 3–4, for presets, brand theming, logo, lower thirds and card layouts. |
| `references/diagrams.md` | Phase 4, when a scene needs an animated diagram or a before/after flow. |
| `references/assembly.md` | Phases 4 and 7, for transitions, intro/outro, music, formats and extra exports. |
| `references/voices.md` | Phases 0, 1 and 3, for providers, keys, voices, accents, languages, pronunciation, alignment. |
| `references/visual-language.md` | Phases 4 and 6, for motion and visual judgement. |
| `references/polish.md` | Phase 6, the review checklist. |
| `references/design-system.md` | Phases 3–4, for type scale, colour rules, highlight and diagram style, anti-slop visual rules. |
| `references/skill-bridges.md` | When a diagram, chart, brand theme or app polish is beyond this skill: hand off to `diagram-design`, `dataviz`, `brandkit`, `impeccable`. |
| `docs/competitive-research.md`, `docs/backlog.md` | Only when improving this skill itself: what other demo tools do well and badly. |
| `references/production-craft.md` | Phases 3–7: editing grammar, sound design, voice direction, title and end cards, the production checklist. Read it for any client-facing video. |
| `references/slides-and-style-presets.md` | Phase 3: slide segments, style presets and the three-look preview step. |
| `references/motion-v3.md` | Phase 4, for lift, tilt, kinetic type, drift and pulse. |
| `references/sound-kit.md` | Phase 4, for stings and the recorded effects kit. |
| `references/qc.md` | Phase 6, what the review gate checks and how to fix each failure. |
| `docs/research-v3/` | Only when improving the skill: research and the v3 roadmap. |
| `examples/showcase/` | A complete production-grade storyboard using every feature, with PieCyfer credits. |
| `examples/acme-orders/` | Any time you want a complete working storyboard to copy from. |
