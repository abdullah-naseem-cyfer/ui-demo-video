# Changelog

All notable changes to this skill. Versions follow [Semantic Versioning](https://semver.org).

## Unreleased

### Added
- **Cost report.** `demo.py start` marks the beginning of a film and `demo.py report` shows what it took: time worked and waited, paid audio with retakes, and Claude tokens for the main session and each helper, priced from `assets/prices.json`. Every command and paid request is logged to `~/.ui-demo-video/spend.jsonl`.
- `examples/quick-ship`: a three-scene film, the shortest complete example.

### Changed
- **Directed shots replace the reactive camera.** `shot: wide | medium | close` is the default; the camera moves only when cued and never rests on sliced text. `camera: "auto"` is now opt-in.
- Intro and outro cards are drawn by the stage in the film's own theme (the system-font path is gone). Card layouts share one left edge, weights and contrast.
- `review.py` judges the picture: sliced text, orphan annotations, hidden `js` clicks, false click counts, short scenes, restless camera. An independent critic is required (exit 0 passed, 1 failed, 2 critic pending).
- `polish.md`, `visual-language.md` and `production-craft.md` are merged into `references/craft.md`.
- Showcase recut on cached narration: visible confirm step, one continuous take after it, real Undo in the example app.

### Fixed
- Dashed diagram edges no longer show before they are revealed.
- With several devices, a filmed page can load only the devices' own folders, not everything above them; dotfiles and the saved login are never served.
- The media route serves pictures, clips, fonts and the `.json` diagrams a storyboard names, not any file next to the storyboard. Windows stream names (`file::$DATA`) are refused.
- Compare card: the arrow waits for the right column instead of pointing at empty space.
- A stage that loads slowly on a busy computer gets 90 s instead of 30 s, so parallel recordings don't fail.
- `review.py` no longer says "no actions" when every action is followed by a `continue` scene.

### Added
- Several devices in one film: `target.devices`, a scene's `device` (one, or two live side by side) and `on_device` on an action. Each has its own camera and pointer; `continue` keeps the state of all of them.
- Phones: status bar and camera island, a touch dot, no focus ring after a tap, `beside` (text next to a lone phone, lines revealed on cues), and shots that bring the whole phone closer.
- `sign`: a signature written with real pointer events.
- The page can drive the phone's status bar: `data-status-time` and `data-status-signal="none"` on `<html>`.
- Compare card: `emphasis: "left"`.
- `"continue": true` (start from the exact end state of the previous scene), `counter` (counts real clicks), `select` (visible native dropdown).
- `assets/music/first-snow.mp3` (HoliznaCC0, CC0 1.0).
- Captions move away from whatever an annotation points at.
- `captions_at: "top"` keeps captions on the browser bar, never over the app.
- Overlapping cursor actions stop the recording with a clear message, and `review.py` fails any click that lands where the cursor is not.

### Added
- Scene transitions, background music with ducking under the voice, and a vertical (9:16) export in final assembly.
- Theme presets and new deck card layouts for title, section, comparison and stats cards.
- Animated diagrams on the stage (steps, flows and before/after comparisons drawn in time with the narration).
- More voice providers: OpenRouter, ElevenLabs, Deepgram and OpenAI, with forced alignment for providers that return no character timings.
- Camera moves, device frames and on-screen effects (spotlight, highlight) on the recording stage.
- Bundled example app and storyboard (`examples/acme-orders`), `scripts/selftest.py`, install scripts, README.

## 0.1.0 - 2026-12-29

### Added
- Initial skill: storyboard JSON driving a real web UI in a recording stage with an eased cursor, click rings, zooms, chips, tags and burned-in captions.
- Narration via ElevenLabs voices through OpenRouter (default) or the ElevenLabs API, cached per scene by text and voice; multi-voice scenes.
- Commands: `init`, `voices`, `cost`, `check`, `voice`, `record` (with `--draft`), `sheet`, `join`, `login`, `all`.
- Title, step and stats cards; images with slow pans; video clips for "before" footage.
- Final MP4 with chapters per scene and an SRT file.
- Stage plug-in hook: `scripts/stage/*.css` and `*.js` load after the core stage.
