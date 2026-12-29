# ui-demo-video

A [Claude Code](https://claude.com/claude-code) skill that turns a web UI into a narrated, captioned demo video you can send to a client. You describe what to show; Claude writes the script, drives the real app in a browser with a visible cursor and zooms timed to an AI voice, and assembles an MP4 with chapters and an SRT. It works on a local HTML prototype, a dev server or a staging site, including apps behind a login.

- One storyboard JSON per video: target app, voices, scenes, and cues ("when the voice says *Mark shipped*, click this").
- Real UI, not screenshots: clicks, typing, scrolling and navigation run in Chromium and are captured frame by frame.
- Eased cursor, click rings, camera zooms, keycaps, version chips ("Today" / "New design") and a callout tag per scene.
- Title, step and stats cards; still images with slow pans; video clips for "before" footage.
- Several voices and accents in one video (a narrator plus a customer asking the question), via OpenRouter or ElevenLabs.
- Free dry runs: `check` executes every action without audio, `record --draft` makes a silent cut with estimated timing.
- Output: 1920×1080 MP4 with chapters, burned-in captions and a matching SRT.

## Example

`examples/acme-orders/` is a complete project you can run without an API key: a small orders app with a "today" screen (`#/old`) and a redesign (`#/new`), and a five-scene storyboard of about 70 seconds.

1. **Shipping orders today**: a card counts the steps, open, change status, save, go back, times five orders: 20 clicks.
2. **Today's screen**: the old list, one order edited and saved on camera, chip "Today".
3. **Ship them together**: a customer voice asks the question; the narrator filters to *Ready to ship*, selects all, and the bulk bar, confirm dialog and toast follow. Tag "20 clicks → 4".
4. **Details without leaving the list**: a row opens the side panel.
5. **The result**: stats card and the ask.

Run `python scripts/selftest.py --keep` to render it as a silent draft and print where the MP4 landed.

## Install

Requirements: Python 3.10+ and Claude Code. ffmpeg is bundled through `imageio-ffmpeg`.

```sh
git clone <this repo> ui-demo-video && cd ui-demo-video
./install.sh            # macOS / Linux / Git Bash
.\install.ps1           # Windows PowerShell
```

Both scripts copy `SKILL.md`, `scripts/`, `references/` and `assets/` into `~/.claude/skills/ui-demo-video` (set `CLAUDE_SKILLS_DIR` to change that), run `pip install playwright imageio-ffmpeg pillow` and `python -m playwright install chromium`. Run them again to update.

Voice keys, read from the environment and never printed or written to disk:

| Variable | Needed for |
|---|---|
| `OPENROUTER_API_KEY` | Default provider (ElevenLabs models through OpenRouter). |
| `ELEVENLABS_API_KEY` | Optional: direct ElevenLabs, voice library voices, `demo.py voices`. |
| `DEEPGRAM_API_KEY`, `OPENAI_API_KEY` | Optional: other providers (see `references/voices.md`). |

## Quickstart

In Claude Code:

> Make a demo video of the new checkout in `./prototype/index.html` for the client. Compare it with today's flow, about two minutes, British female narrator.

Claude asks for anything missing (audience, goal, length, voices), shows you the script before spending credits, and reports the MP4 path when done.

From the command line:

```sh
S=~/.claude/skills/ui-demo-video/scripts
python $S/demo.py init my-demo                       # starter storyboard
python $S/demo.py check  my-demo/storyboard.json     # every action runs once; must report 0 problems
python $S/demo.py record my-demo/storyboard.json --draft   # free silent cut
python $S/demo.py cost   my-demo/storyboard.json     # characters to be voiced
python $S/demo.py voice  my-demo/storyboard.json     # generate narration (cached)
python $S/demo.py record my-demo/storyboard.json     # record in sync with the voice
python $S/demo.py sheet  my-demo/storyboard.json     # contact sheets for review
python $S/demo.py join   my-demo/storyboard.json     # final MP4 + SRT
```

## Storyboard at a glance

```json
{
  "title": "Acme Orders",
  "output": "out/Acme-Orders-Demo.mp4",
  "target": { "file": "app/index.html", "start": "#/new", "viewport": [1440, 900] },
  "voices": { "narrator": { "voice": "XrExE9yKIg1WjnnlVkGX" }, "customer": { "voice": "IKne3meq5aSn9XLyUdCD" } },
  "chips": { "after": { "label": "New design", "color": "#4f46e5" } },
  "scenes": [{
    "id": "after",
    "title": "Ship them together",
    "lines": [
      { "voice": "customer", "say": "Can't I just ship everything that's ready in one go?" },
      { "say": "Now you can. Pick Ready to ship, tick the box at the top, and confirm once." }
    ],
    "setup": [{ "go": "#/new" }, { "chip": "after" }, { "cursor": [700, 420] }],
    "cues": [
      ["Pick Ready to ship", { "moveclick": "has:Ready to ship" }],
      ["tick the box", { "moveclick": "label:Select all" }],
      ["confirm once", { "moveclick": "css:.modal .btn.primary", "after": 400 }]
    ]
  }]
}
```

Full format and every action: [`references/storyboard.md`](references/storyboard.md). Narration rules: [`references/script-writing.md`](references/script-writing.md).

## How it works

```mermaid
flowchart LR
  SB[storyboard.json] --> CHK[check<br/>actions resolve?]
  SB --> TTS[voice<br/>audio + char timings]
  TTS --> REC
  CHK --> REC[record<br/>Chromium stage, cues fire<br/>on the spoken phrase]
  REC --> SH[sheet<br/>contact sheets]
  REC --> J[join<br/>MP4 + chapters + SRT]
```

The app loads in an iframe inside a 1920×1080 "stage" page that draws the cursor, zoom, chips, cards and captions. Local files and the stage are served from one origin through Playwright routing, so no server is needed; for remote URLs, framing headers are stripped for the recording session only. Each scene is captured with the Chrome screencast API and muxed with its narration; `join` concatenates scenes, adds fades, chapters and the SRT.

## Costs and caching

Only `voice` costs money. `demo.py cost` prints the character count per voice before you generate. Audio is cached per scene by text and voice settings, so re-recording, re-timing cues or changing visuals is free, and editing one scene's words re-voices only that scene. `check`, `record --draft`, `sheet` and `join` never call an API.

## Privacy

- Record demo or sample data only. The video leaves your company.
- Hide dev toolbars, internal banners and personal details with `target.hide`.
- `storage_state` files (created by `demo.py login`) hold a live session. Keep them in `.auth/`, which is gitignored, and never commit or share them.
- Keys come from environment variables; nothing is logged.

## Contributing

Run the self-test before opening a pull request. It renders the example as a silent draft in a temp folder and makes no API calls:

```sh
python scripts/selftest.py          # PASS/FAIL table, exit code 0 on success
python scripts/selftest.py --keep   # keep the temp folder to inspect the MP4 and contact sheets
```

Stage features are plug-ins: any `scripts/stage/*.css` and `*.js` is loaded after the core stage, and an unknown storyboard verb `{"verb": arg}` calls `D.verb(arg, options)`. See [`CHANGELOG.md`](CHANGELOG.md) for what's in progress.

## License

MIT, © Piecyfer. See [`LICENSE`](LICENSE).
