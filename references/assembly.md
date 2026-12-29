# Final assembly (`demo.py join`)

`join` turns the recorded scene clips into the deliverable: intro/outro cards, transitions, music bed, sound effects,
loudness, chapters, SRT, and any extra formats. All keys below are optional; a storyboard with none of them gives a
16:9 1080p MP4 with short fades between scenes.

Everything is driven by `scripts/assemble.py`. Re-running `join` is cheap (no voice or recording cost), so iterate here.

## Full example

```json
{
  "output": "out/demo.mp4",
  "transition": "fade",
  "transition_ms": 450,
  "intro": {"title": "The pipeline, redesigned", "subtitle": "Three changes, fewer clicks", "logo": "media/logo.png", "seconds": 3},
  "outro": {"title": "Thank you", "subtitle": "Questions welcome: team@example.com", "seconds": 3, "transition": "dip"},
  "music": {"file": "media/bed.mp3", "volume": 0.12, "duck": true},
  "sfx": {"click": true, "transitions": true, "volume": 0.35},
  "format": "16:9",
  "resolution": "1080p",
  "also_export": ["9:16", "gif"],
  "gif_range": [4, 16],
  "scenes": [
    {"id": "intro", "...": "..."},
    {"id": "select", "transition": "cut"},
    {"id": "reports", "transition": "dip", "transition_ms": 600}
  ]
}
```

## Transitions

A scene's `transition` is the transition **into** that scene from the one before it. The top-level `transition` and
`transition_ms` set the default (default `fade`, 450 ms). Intro and outro cards take the same two keys.

| Value | ffmpeg xfade | Use it for |
|---|---|---|
| `cut` | none (hard cut) | Consecutive steps of one flow on the same screen. The viewer should feel no break. |
| `fade` | `fade` (crossfade) | The default. Moving to the next topic or screen. |
| `dip` | `fadeblack` | Section changes: "now the reporting side". Also good into the outro card. |
| `dip-white` | `fadewhite` | Same as dip on light-themed videos. |
| `slide` | `slideleft` | "Next" in a sequence (step 1 to step 2, before to after). Use sparingly. |
| `smooth` | `smoothleft` | A softer slide. |
| `wipe` | `wipeleft` | Before/after reveals. Flashy: avoid in B2B demos except for a single comparison. |
| `zoom` | `zoomin` | Going from an overview card into the product. Once per video at most. |

Any other [xfade transition name](https://trac.ffmpeg.org/wiki/Xfade) (`circleopen`, `slideup`, ...) is passed through.

Guidance for client demos: one or two kinds per video. `fade` everywhere, `cut` inside a flow, `dip` at section
breaks is the safe, professional set. 300 to 600 ms reads as smooth; above 800 ms feels slow.

**Timing.** A transition overlaps the end of one clip with the start of the next, so the video gets shorter by the
transition length each time. Chapters and SRT are computed on the overlapped timeline: clip *i* starts at
`start(i-1) + duration(i-1) - transition(i)`. The overlap is capped at 45% of either neighbouring clip, and a
transition shorter than 40 ms becomes a cut.

**Transitions never touch a word.** Each overlap is also clamped to the measured silence on both sides (from the
narration timings): the silence after the outgoing scene's last word and before the incoming scene's first word,
minus 60 ms. Only the picture crossfades. The voice is never crossfaded: each clip's audio is cut at the middle of the
overlap, inside that silence, with 40 ms de-click fades. A scene clip starts 0.5 s (`LEAD`) before its first word and
ends 0.8 s (`tail`, default) after its last, so with the default 450 ms transition there are about 0.85 s of breath
between one scene's last word and the next scene's first. A long transition (above ~700 ms) is shortened to fit the
silence unless you raise the scene's `tail`. `join` prints every boundary with its silence before and after, in ms.

**A/V length check.** `record` and `join` fail if a file's audio and video streams differ by more than 30 ms plus one
frame, the symptom of drift.

## Intro and outro cards

```json
"intro": {"title": "Pipeline redesign", "subtitle": "Review for Acme, December", "logo": "media/logo.png", "seconds": 3}
```

A branded still, rendered with Pillow: the theme background gradient (`theme.bg1` to `theme.bg2`, navy if unset),
large light-weight title, softer subtitle, generous left margin. A thin `theme.accent` rule sits above the title, or
the logo (max 360x96, PNG with transparency is best) when `logo` is given. `seconds` defaults to 3. The card is a
chapter of its own (named after its title) and has silent audio, so music and the whoosh carry it.

Keep titles to a few words. For anything richer (stats, steps, diagrams) use a `card` scene instead.

## Background music

```json
"music": {"file": "media/bed.mp3", "lufs": -22, "duck": true, "duck_db": 9}
```

The bed is measured and gain-staged to `lufs` (default -22 LUFS) where nobody speaks, such as the intro and outro
cards, and sits `duck_db` lower (default 9 dB, so about -31 LUFS) under the -16 LUFS voice. Ducking is computed from
the narration timings rather than a sidechain compressor: the bed starts easing down 0.35 s before a word and comes
back up over 0.6 s after it, and pauses shorter than about a second stay ducked. So it breathes with the script and
never pumps on single syllables. `duck: false` keeps it flat at `lufs`. `volume` (the old linear gain) is still
accepted but ignored: loudness targets work for any file.

A track longer than the video is **back-timed**: it starts late so its own ending lands on the outro. A shorter track
loops. It fades in over 1.5 s and out over 2.5 s. Pick instrumental, low-energy beds; use only music you are licensed
to use.

## Sound effects

```json
"sfx": {"click": true, "transitions": true, "volume": 0.35}
```

Subtle UI sounds, synthesised with ffmpeg (no audio assets, no licensing):

- **click**: a very soft tick at every click, delayed `click_delay_ms` (default 30) so it lands with the ripple,
  which paints a frame after the click.
- **key**: soft keyboard ticks. A `type` event becomes a burst of ticks every ~85 ms for its `dur` (default 0.6 s).
- **whoosh**: a soft filtered-noise swell centred on each non-cut transition.

`click: false` turns off clicks and typing; `transitions: false` turns off whooshes. `volume` scales the whole effects
bus (default 0.35; it stays well under the narration). To use your own sounds: `"click_file": "media/click.wav"`,
`"key_file": ...`, `"whoosh_file": ...`.

Click and typing times come from `.demo-work/<name>/events/<scene>.json`, written during recording:
`[{"t": 3.1, "type": "click"}, {"t": 5.0, "type": "type", "dur": 0.8}]`, with `t` in seconds from the start of the
scene clip. They are shifted onto the overlapped timeline like captions. No events file means no clicks for that scene.

## Loudness and fades

Each scene's voice is brought to -16 LUFS with a measured, linear gain in `record` (a dynamic loudnorm rode the first
syllables). The final mix (voice, music, effects) gets only a true-peak limiter at -1.5 dBTP, not a second loudnorm,
which would lift the music in every pause. Result: about -16 LUFS integrated, which suits web players, Slack,
Loom-style sharing and YouTube. The picture fades in from black over 0.5 s and out over 0.8 s; audio fades
match. Output has chapters (from scene `title`s) and `+faststart` for instant web playback.

## Format and resolution

```json
"format": "9:16",
"resolution": "1080p"
```

| `format` | 1080p | 1440p | 4k |
|---|---|---|---|
| `16:9` (default) | 1920x1080 | 2560x1440 | 3840x2160 |
| `9:16` | 1080x1920 | 1440x2560 | 2160x3840 |
| `1:1` | 1080x1080 | 1440x1440 | 2160x2160 |

Scenes are recorded at 1920x1080, so 1440p/4k are high-quality upscales (useful when a platform or client asks for
them; they do not add detail). For `9:16` and `1:1` the 16:9 picture is shown full width over a blurred, darkened copy
of itself (the standard social layout). Burned-in captions shrink with the picture, so for vertical deliverables prefer
the SRT sidecar (platforms render it at a readable size) or use larger stage captions.

## Extra exports

```json
"also_export": ["9:16", "1:1", "gif"],
"gif_range": [0, 15]
```

Written next to the main file: `demo-9x16.mp4`, `demo-1x1.mp4` (each with chapters and its own `.srt` copy) and
`demo.gif`. The GIF is 12 fps, at most 960 px wide, palette-optimised, covering `gif_range` (seconds, default the first
15 s). Keep GIFs short (5 to 15 s): they are for README files, emails and tickets where video does not autoplay.

## Output

`join` prints one line, for example:

```
out/demo.mp4  2:41.3  1920x1080  38.2 MB  (12 chapters, transitions: cut, dip, fade, music, 46 sfx, -16 LUFS)  + demo-9x16.mp4, demo.gif
```

## Sync between picture and voice

The picture should lead the word by 100 to 200 ms (see visual-language.md). `record` handles this per action:

```json
"sync_lead_ms": 150,
"cues": [
  ["Pick Ready to ship", {"moveclick": "#status", "ms": 500}],
  ["the totals", {"zoom": "#totals", "ms": 900}],
  ["one click", {"reveal": "step:2", "lead": 0}]
]
```

- An action fires before its cue word by its own travel time, so its visible result lands on the word: `moveclick`
  by its move + 60 ms (the click lands on the word), `move` by its `ms`, `zoom`/`unzoom` by their ease.
- Plus the global `sync_lead_ms` (default 150), so the picture slightly leads. Set it to 0 for exact sync.
- `"lead": ms` on any action overrides both (0 = fire exactly at the word). `after` still delays.
- Captions are never led: they appear exactly with the voice.
- Every scheduled call fires 50 ms early (`PAINT` in demo.py) to cover the evaluate, repaint and capture latency.

`python demo.py sync <storyboard> [ids]` prints, per cue, the word time, when the action fires, when it lands and how
far the picture leads. `python -I scripts/synctest.py` measures the real offset end to end: a cue flashes the frame
white on a word whose onset is a tone, and it reports flash minus tone in each segment and after `join`. Run it after
touching the recorder or the assembly graph.
