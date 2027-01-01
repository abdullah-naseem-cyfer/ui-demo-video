<div align="center">

# ui-demo-video

**Narrated, captioned product demo videos of any web UI, recorded from the real app, by an AI agent.**

<img src="docs/media/demo.gif" alt="Demo: filter to Ready to ship, select all five, mark shipped, confirm, and all five ship at once" width="760">

<sub>From <code>examples/showcase</code>: a one-minute film with two voices, planned shots, an honest click counter, a diagram, music, a vertical cut and 3D end credits, made from one storyboard file.</sub>

</div>

---

`ui-demo-video` is an agent skill (Claude Code and compatible agents). You describe the demo you need, such as "show the client how the new checkout compares with today's". The agent then does the rest:

1. Plans the story and writes the script.
2. Drives your actual app in a browser, with a cursor and camera timed to an AI voice.
3. Adds title cards, animated diagrams, highlights and captions.
4. Delivers an MP4 with chapters, subtitles and an optional vertical or GIF cut.

Because every video is a storyboard file, a demo can be re-recorded in minutes when the UI changes, translated into another language, or re-themed for another client.

<p align="center"><img src="docs/media/tour.jpg" alt="Six frames: the old edit form with a click counter and captions, a loop diagram of the old flow, the new bulk bar, an order opening beside the list, the results card, PieCyfer end credits" width="900"></p>

## Features

| | |
|---|---|
| **Real UI, not screenshots** | Clicks, typing, scrolling and navigation run in Chromium against a local build, a dev server or a staging site (logins supported), captured frame by frame. |
| **Voice that drives the timing** | Actions are cued to words ("when the voice says *Mark shipped*, click it"), so edits and voice changes never break sync. Providers: OpenRouter (default), ElevenLabs, Deepgram, OpenAI. Several voices and accents per video, a pronunciation map and `[pause]` markers. |
| **Camera and cursor** | Planned wide, medium and close shots that never slice text (auto zoom is optional), eased cursor with a hand over clickable elements, click ripples, keycaps, 2× rendering for crisp text, 30 or 60 fps. |
| **Device frames** | Browser (with a live address bar), macOS window, phone, or full-bleed. A phone and a computer can run live side by side in one scene, each with its own camera and pointer. |
| **Pointing at things** | Spotlight, highlight, callout bubble, hand-drawn circle, box, arrow, underline, privacy blur (also from the very first frame). |
| **Slides between screens** | Title, section, before/after compare, stats that count up, checklist, agenda, timeline, quote and big-number cards. Lower thirds. |
| **Illustrated explainers** | Icon diagrams from a short JSON spec: flow, journey, loop, tally, hub, integrations, compare, stack, funnel, orbit, grid and free scenes. 100+ line icons, real brand logos (LinkedIn, AWS, Stripe, Slack…, fetched from Simple Icons with per-mark licences), devices, documents, avatars and metric tiles. Gradient connectors, packets that carry an icon, badges, count-ups, merges. A diagram step can be linked to the real button with a live connector. |
| **Look and feel** | 8 theme presets, a `brand` preset that derives a full palette from one colour, 10 contrast-checked palettes, animated or video backgrounds, logo watermark. |
| **Sound and sync** | Picture leads the voice by 150 ms, measured, not guessed (`demo.py sync`, `synctest.py`). Transitions never touch a word. Natural ElevenLabs delivery with break tags and a calm default pace (room after every step), soft UI clicks only unless you ask for more, optional music ducked from the narration timings, −16 LUFS. |
| **Finishing** | Scene transitions (fade, dip, slide, wipe, zoom, cut), intro and outro cards, and optional end credits, such as the PieCyfer kit with an exact vector mark and a 3D logo animation rendered in Blender. |
| **Outputs** | MP4 with chapters plus SRT; 16:9, 9:16 or 1:1; 1080p, 1440p or 4K; GIF. |
| **Safe by default** | `check` dry-runs every action before any money is spent, `record --draft` gives a free silent cut, narration is cached per scene, and API keys are never printed or stored. |

## Install

### Claude Code

```sh
git clone https://github.com/abdullah-naseem-cyfer/ui-demo-video.git
cd ui-demo-video
./install.sh        # macOS, Linux, Git Bash
.\install.ps1       # Windows PowerShell
```

The installer copies the skill to `~/.claude/skills/ui-demo-video` (override with `CLAUDE_SKILLS_DIR`) and installs the Python dependencies (`playwright`, `imageio-ffmpeg`, `pillow`) and Chromium. Run it again to update. Claude Code picks the skill up automatically. Ask for a demo video and it is used.

### Let your agent install it

Paste this into Claude Code, Codex, Cursor, Gemini CLI or any agent with shell access:

```text
Install the ui-demo-video skill from https://github.com/abdullah-naseem-cyfer/ui-demo-video:
clone it, run install.sh (or install.ps1 on Windows), then run
`python ~/.claude/skills/ui-demo-video/scripts/selftest.py` and tell me whether it passes.
Do not print any API keys.
```

### Other agents

The skill is a folder with a `SKILL.md` (instructions), `references/` (loaded on demand), `assets/` and `scripts/` (a Python CLI). Agents that don't read Claude skills can use it in either of these ways:

- **Codex, Gemini CLI, Cursor and similar:** add one line to the project's `AGENTS.md`, `GEMINI.md` or rules file:
  > For demo, walkthrough or tutorial videos of a web UI, follow `~/.claude/skills/ui-demo-video/SKILL.md` and use its `scripts/demo.py`.
- **Plain CLI:** run `scripts/demo.py` yourself (see the commands below). Everything the agent does is available as a command.

### Voice keys

Set one of these in your environment. They are read at run time and never written anywhere:

| Variable | Provider |
|---|---|
| `OPENROUTER_API_KEY` | OpenRouter, the default (ElevenLabs models, plus others) |
| `ELEVENLABS_API_KEY` | ElevenLabs directly; also lists voices and accents with `demo.py voices` |
| `DEEPGRAM_API_KEY` | Deepgram Aura voices; also used to recover word timings for audio-only providers |
| `OPENAI_API_KEY` | OpenAI `gpt-4o-mini-tts` voices |

No key yet? Everything up to the silent draft cut works without one.

## Quickstart

Ask your agent:

> Make a two-minute demo video of the new checkout in `./prototype/index.html` for the client. Compare it with today's flow, use a British female narrator, and give me a vertical cut for LinkedIn as well.

The agent asks only what it can't infer (audience, goal), shows you the plan and script with a cost estimate, records a free draft, then voices, records and delivers. You approve the words before any credits are spent.

Or drive it yourself:

```sh
S=~/.claude/skills/ui-demo-video/scripts
python $S/demo.py init my-demo                            # starter storyboard
python $S/demo.py check  my-demo/storyboard.json          # dry run: every target must resolve
python $S/demo.py record my-demo/storyboard.json --draft  # free silent cut
python $S/demo.py cost   my-demo/storyboard.json          # characters to be voiced
python $S/demo.py voice  my-demo/storyboard.json          # narration (cached per scene)
python $S/demo.py record my-demo/storyboard.json          # record in sync with the voice
python $S/demo.py sheet  my-demo/storyboard.json          # contact sheets for review
python $S/demo.py join   my-demo/storyboard.json          # final MP4, SRT, extra exports
python $S/demo.py report my-demo/storyboard.json          # time, audio and Claude usage for this film
```

## A storyboard at a glance

```json
{
  "target": { "url": "http://localhost:3000/orders", "frame": "browser" },
  "theme": { "preset": "brand", "accent": "#4f46e5" },
  "voices": { "narrator": { "voice": "XrExE9yKIg1WjnnlVkGX" } },
  "camera": "auto",
  "transition": "fade",
  "scenes": [{
    "id": "bulk",
    "title": "Ship them together",
    "say": "Tick the box at the top, and the actions appear. Mark shipped, and all five go out together.",
    "cues": [
      ["Tick the box", { "moveclick": "label:Select all" }],
      ["the actions appear", { "box": "css:#bulk", "label": "Only when needed" }],
      ["Mark shipped", { "moveclick": "Mark shipped" }],
      ["all five", { "tag": "20 clicks → 4" }]
    ]
  }]
}
```

The full format and every action are documented in [`references/storyboard.md`](references/storyboard.md).

## Examples

| Folder | What it shows |
|---|---|
| [`examples/showcase`](examples/showcase) | Every feature in one 1:40 video: brand theme, title and stats cards, a before/after flow diagram, a diagram linked to the live UI, browser frame with auto camera, callouts, circle, box, spotlight, blur, two voices, transitions, intro and outro, music, sound effects, and a 9:16 cut. |
| [`examples/how-it-works`](examples/how-it-works) | A 2:45 technical explainer: architecture, retry flow and idempotency diagrams built step by step with the voice, a second voice, then the same flow live in the app (sample data) |
| [`examples/quick-ship`](examples/quick-ship) | The shortest complete example: three scenes, about 20 seconds, one voice, 248 characters. |
| [`examples/acme-orders`](examples/acme-orders) | A focused 70-second redesign demo. The sample app it records lives here too (a "today" screen and a redesign). |

Re-render the showcase with `python scripts/demo.py all examples/showcase/storyboard.json` (it needs a voice key; outputs go to `examples/showcase/out/`).

## How it works

```mermaid
flowchart LR
  A[Brief + evidence] --> B[Plan + script<br/>you approve]
  B --> C[storyboard.json]
  C --> D[check<br/>dry run]
  D --> E[draft cut<br/>free]
  E --> F[voice<br/>cached per scene]
  F --> G[record<br/>Chromium + stage]
  G --> H[review<br/>contact sheets]
  H -->|fix scenes| G
  H --> I[join<br/>transitions, music, exports]
```

The app runs inside a 1920×1080 stage page that adds the frame, cursor, camera, cards and effects. Each scene is captured frame by frame with timestamps, so the picture stays in sync with the narration regardless of machine speed. ffmpeg (bundled through `imageio-ffmpeg`) assembles the result.

## Documentation

| | |
|---|---|
| [`SKILL.md`](SKILL.md) | The workflow the agent follows, with its quality gates |
| [`references/storytelling.md`](references/storytelling.md), [`script-writing.md`](references/script-writing.md) | Narrative frameworks per demo type; narration rules |
| [`references/storyboard.md`](references/storyboard.md) | Storyboard format, actions, targets, timing |
| [`references/camera.md`](references/camera.md) | Shots, frames, cursor, effects, annotations |
| [`references/themes.md`](references/themes.md), [`design-system.md`](references/design-system.md) | Presets, cards, brand, type and colour rules |
| [`references/diagrams.md`](references/diagrams.md) | Animated diagrams and linking them to the UI |
| [`references/assembly.md`](references/assembly.md) | Transitions, intro and outro, music, sound, formats |
| [`references/voices.md`](references/voices.md) | Providers, voices and accents, languages, pronunciation |
| [`references/craft.md`](references/craft.md) | Shots, continuity, pacing, motion, sound, and the review checklist |
| [`docs/competitive-research.md`](docs/competitive-research.md) | How other demo tools compare, and the backlog |

## Costs and privacy

- **Costs:** only narration costs money. A two-minute video is roughly 1,500–2,000 characters. Narration is cached per scene, so editing one scene re-voices only that scene, and recording, reviewing and re-joining are free.
- **Data:** record against demo data. Use `target.hide` for dev UI, and `target.blur` or the `blur` action for anything personal. The browser frame shows only the URL path unless you opt in to the query string.
- **Logins:** saved login sessions (`demo.py login`) are credentials. Keep them out of git (the default `.gitignore` covers `.auth/`).

## Development

```sh
python scripts/selftest.py     # check, draft record, sheet and join on the example; no API calls
python scripts/test_tts.py     # offline voice-layer tests
```

The stage is plug-in based: every `scripts/stage/*.js` extends the `window.D` director, and any storyboard action with an unknown verb is routed to `D.<verb>(arg, options)`. A new effect is a single JS file plus a section in `references/`.

## License

MIT © Piecyfer
