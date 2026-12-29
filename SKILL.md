---
name: ui-demo-video
description: Make a polished, narrated, captioned demo video of a web UI (a prototype, a local build, a dev server or a staging site), the kind you send a client to show a redesign, a new flow or a before/after comparison. It scripts the narration, drives the real UI with a smooth cursor and zooms in sync with an AI voice (ElevenLabs via OpenRouter; several voices and accents supported), adds title cards, diagrams and captions, and outputs an MP4 with chapters plus an SRT. Use it whenever someone asks for a demo video, walkthrough video, product tour, screen recording with voiceover, explainer of a UI, "record the prototype", "make a video for the client", or wants to compare an old screen with a new design on video, even if they don't say "skill" or name a tool.
---

# UI demo video

You turn a web UI into a short video that a client can watch without anyone on the call: a voice explains, the cursor moves and clicks in time with the words, the camera zooms into what matters, and captions follow along. The output is an MP4 (1920×1080, chapters per scene), plus an SRT.

Everything is driven by one **storyboard JSON**: the target app, the voices, and a list of scenes. Each scene has narration and **cues**: "when the voice reaches this phrase, do this". The scripts handle serving the app, voice generation, frame-accurate recording and assembly. Your job is the part that makes it good: the story, the words, and the shot list.

Scripts live in `scripts/` next to this file. Run them with `python <skill-dir>/scripts/demo.py <command> <storyboard.json>`.

## Before you start

- **Requirements:** Python 3.10+, `pip install playwright imageio-ffmpeg pillow`, then `python -m playwright install chromium`. ffmpeg comes from `imageio-ffmpeg`, so nothing else is needed.
- **Voice key:** `OPENROUTER_API_KEY` in the environment (default provider). `ELEVENLABS_API_KEY` also works (`"provider": "elevenlabs"` on a voice) and is required for `demo.py voices`. Never print, log or commit a key.
- **Cost:** run `demo.py cost` before generating voice and tell the user the character count. Narration is cached per scene (by text + voice), so re-recording costs nothing, and only edited scenes are re-voiced.
- **Privacy:** the video goes to a client. Use sample or demo data, never real customer records, and hide dev toolbars and internal banners with `target.hide`.

## Workflow

### 1. Brief (ask, don't guess)

Get these before writing anything. Ask in one short message if they aren't clear from context:

1. **Audience and goal:** who watches it, and what they should believe or decide afterwards ("approve the new checkout", "see that onboarding takes 3 steps now").
2. **What's on screen:** the URL or file, which flows, and whether there's a "before" (today's app, screenshots, a recording, a competitor proposal) to compare against.
3. **Length:** default to 2–4 minutes. One idea per scene, 15–45 seconds per scene.
4. **Voice:** narrator voice and accent, and whether a second voice is wanted (a customer asking the question, a second presenter, another language). Defaults: Matilda (American, professional female) as narrator; see `references/voices.md`.
5. **Perspective:** who is speaking ("we", "the team", "the design"). If AI agents did the work and the user wants that credited, say it plainly, once or twice, where it explains something; don't make it the theme of every line.

### 2. Learn the UI and find the argument

Open the app (Playwright screenshots, or read the code) and walk the flows you'll show. For each flow, collect **evidence a client can check**: number of clicks or steps before vs. after, number of screens, fields removed, time saved, errors prevented, what is now visible that wasn't. A demo persuades through concrete numbers and visible differences. "Logging a call went from 6 steps to 2" beats "a streamlined experience".

Pick 4–8 scenes. A shape that works:
- **Cold open (10–15s):** the problem today, ideally shown or counted ("Here's what logging one call takes today. Six steps.").
- **Context (one line):** what was done and how. Not a sales pitch.
- **3–6 feature scenes:** each one shows one change, with the evidence, on the real UI.
- **Close (10–15s):** the overall result in numbers, and what happens next (what you want from the client).

### 3. Write the narration

Read `references/script-writing.md` first; it holds the voice and style rules this team has learned (short, human, specific, no AI-sounding phrasing). Write `say` text as it should be **spoken**: numbers as words where the voice could stumble ("three hundred and nine"), product names spelled the way they're said ("Key Hires"). Then add `display` replacements so the captions show digits and proper names again.

Show the script to the user before generating voice. It's the cheapest point to change things.

### 4. Build the storyboard

`demo.py init <folder>` copies an example storyboard into a folder. The full format and every action are in `references/storyboard.md`. Read it before writing cues. The essentials:

- `target`: `file` (a local HTML build) or `url` (a dev server or staging site), plus `viewport`, `hide`, `ready`, `navigate`, and `storage_state` for apps behind a login (create it with `demo.py login`).
- `voices`: named voices; scenes use `"say"` (one voice) or `"lines"` (several voices, one after another).
- `scenes[].setup`: actions run before recording starts (navigate, set the chip, place the cursor).
- `scenes[].cues`: `[phrase, action]` pairs. The action fires when the voice starts saying that phrase.

Targets are written the way a person would point: `"Save"` (button or link text), `"has:Left message"` (contains), `"label:Search"` (aria-label or placeholder), `"css:tbody tr:nth-child(2) input"`. Prefer `css:` or a distinctive label whenever a word appears more than once on screen, because the first visible match wins.

**Diagrams, charts and before/after visuals:** for a flow diagram, an architecture sketch or a "6 steps → 2 steps" comparison, use the `diagram-design` skill (or `dataviz` for charts) to make an SVG or PNG. Put it in the storyboard folder and show it with `{"card": {"image": "media/flow.svg"}}` or `{"image": "media/flow.png"}`. For "before" material, use screenshots (`image` with a slow pan) or a screen recording (`clip`), and mark which version is on screen with a chip.

### 5. Check, voice, record, review

```
demo.py check  storyboard.json      # every action runs once, no audio; lists targets and phrases that don't resolve
demo.py record storyboard.json --draft   # optional: silent rough cut with estimated timing, to review motion for free
demo.py cost   storyboard.json      # characters to be spoken; tell the user
demo.py voice  storyboard.json      # generates narration (cached)
demo.py record storyboard.json      # records every scene in sync with the voice
demo.py sheet  storyboard.json      # contact sheet per scene
demo.py join   storyboard.json      # final MP4 + SRT
```

`check` must report 0 problems before you spend credits. Also open its end-state screenshots (`.demo-work/<name>/check/*.png`), because a target can resolve to the *wrong* element (a column header instead of a button) without any error.

**Review every scene's contact sheet yourself** (read the PNGs) before calling it done, using the checklist in `references/polish.md`: is the thing being talked about on screen and in focus, did each click land, is nothing cut off by a zoom, do captions fit on one line, is the right chip showing. Fix the storyboard and re-record only the scenes that need it (`record storyboard.json s3 s5`). Recording is free; only `voice` costs.

### 6. Deliver

Report the MP4 and SRT paths (as file:// links), the length, and the chapter list. Mention anything you couldn't show and why. Offer the next step: a shorter cut, another language, or a version with the user's own voice ID.

## When things go wrong

- **`nf:<target>`** in check or record: the target wasn't visible at that moment. Look at the check screenshot; the screen may not have finished loading (add `"after": 400`), a menu may need opening first, or the text differs (wrapped, different case, an icon-only button: use `label:` or `css:`).
- **App won't load in the stage:** `ready` never became true. Check the JS expression, or raise `target.ready_timeout`. Sites that block framing are handled automatically for `url` targets, but a login redirect means you need `storage_state`.
- **Voice and action out of sync:** the cue phrase appears earlier in the text than you meant. Use `["phrase", 2]` for the second occurrence, or a more distinctive phrase.
- **Narration out of date:** `record` refuses if `say` changed since `voice`; run `voice` again for that scene.
- **OpenRouter error about timestamps:** use a model that returns character timings (`elevenlabs/eleven-multilingual-v2`, `eleven-v3`, `eleven-v4`), or switch the voice to `"provider": "elevenlabs"`.

## Reference files

- `references/script-writing.md`: narration voice, structure and the phrases to avoid. Read before writing `say`.
- `references/storyboard.md`: the storyboard format, every action, targets, timing. Read before writing cues.
- `references/polish.md`: motion, zoom, captions, pacing rules and the review checklist. Read before reviewing sheets.
- `references/voices.md`: voices with accents, multi-voice scenes, languages, OpenRouter vs. ElevenLabs.
- `assets/storyboard.example.json`: a complete two-scene example with two voices.
