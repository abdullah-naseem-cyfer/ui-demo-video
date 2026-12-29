# Changelog

All notable changes to this skill. Versions follow [Semantic Versioning](https://semver.org).

## Unreleased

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
