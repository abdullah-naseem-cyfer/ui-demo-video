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
transition shorter than 40 ms becomes a cut. Because the scene clip starts 0.35 s (`LEAD`) before narration and ends
with a tail of silence, a 450 ms crossfade only overlaps quiet edges, never words. If you set long transitions
(above ~700 ms), raise the scene's `tail` so the last word is not crossfaded.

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
"music": {"file": "media/bed.mp3", "volume": 0.12, "duck": true}
```

The file is looped or trimmed to the video length, fades in over 1.5 s and out over 2.5 s. `volume` is linear gain
(0.08 to 0.15 sits well under a voice). With `duck` (default true) a sidechain compressor keyed on the narration lowers
the bed whenever someone speaks and lets it back up in pauses. Pick instrumental, low-energy beds; use only music you
are licensed to use.

## Sound effects

```json
"sfx": {"click": true, "transitions": true, "volume": 0.35}
```

Subtle UI sounds, synthesised with ffmpeg (no audio assets, no licensing):

- **click**: a short tick at every click.
- **key**: soft keyboard ticks. A `type` event becomes a burst of ticks every ~85 ms for its `dur` (default 0.6 s).
- **whoosh**: a soft filtered-noise swell centred on each non-cut transition.

`click: false` turns off clicks and typing; `transitions: false` turns off whooshes. `volume` scales the whole effects
bus (default 0.35; it stays well under the narration). To use your own sounds: `"click_file": "media/click.wav"`,
`"key_file": ...`, `"whoosh_file": ...`.

Click and typing times come from `.demo-work/<name>/events/<scene>.json`, written during recording:
`[{"t": 3.1, "type": "click"}, {"t": 5.0, "type": "type", "dur": 0.8}]`, with `t` in seconds from the start of the
scene clip. They are shifted onto the overlapped timeline like captions. No events file means no clicks for that scene.

## Loudness and fades

The final mix (voice, music, effects) is normalised to -16 LUFS integrated, -1.5 dBTP, which suits web players,
Slack, Loom-style sharing and YouTube. The picture fades in from black over 0.5 s and out over 0.8 s; audio fades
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
