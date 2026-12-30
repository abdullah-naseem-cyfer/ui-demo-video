# Final assembly (`demo.py join`)

`join` turns the recorded scene clips into the deliverable: intro/outro cards, transitions, the voice timeline (J-cuts),
stings and UI sounds, optional music, loudness, one final encode, chapters, SRT, `timeline.json` and any extra formats. All keys below are optional; a storyboard with none of them gives a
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
  "audio_lead": 0.3,
  "hero": "ship",
  "sfx": {"click": true, "transitions": true, "logo": true},
  "format": "16:9",
  "resolution": "1080p",
  "also_export": ["9:16", "gif"],
  "gif_range": [4, 16],
  "scenes": [
    {"id": "intro", "...": "..."},
    {"id": "select", "transition": "cut"},
    {"id": "ship", "audio_lead": -0.6},
    {"id": "reports", "transition": "dip", "transition_ms": 600, "section": true, "gap": 1.0}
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

**Timing.** A transition overlaps the end of one clip with the start of the next. Clip *j* starts at
`start(j-1) + length(j-1) - transition(j)`; the overlap is capped at 45% of either neighbouring clip, and a transition
shorter than 40 ms becomes a cut. The "cut" of a seam, for chapters and voice timing, is the transition's midpoint.

## Seams and the voice timeline

The voice is not cut with the picture. Every scene's narration is placed on **one absolute timeline** and mixed on
its own bus; the picture is planned against it. For each seam `join` decides:

| | In a flow | At a section change |
|---|---|---|
| Voice gap (last word to first word) | 0.35 s | 0.8 s |
| Voice leads the picture change by (`audio_lead`) | 0.3 s (J-cut: you hear the next scene first) | 0 |

A seam is a **section change** when the incoming scene sets `"section": true`, is the `hero`, uses a transition other
than `cut`/`fade`/`dissolve`, or either side has no voice (cards, credits, voice-less scenes). Per scene, the seam
*into* it takes `gap` (seconds of voice silence), `audio_lead` (negative = the voice starts after the cut, for a beat
of picture or a hit first), and the outgoing scene can set `l_cut` (seconds its voice runs on over the next picture;
that seam then gets no J-cut).

To get there `join` trims each recording: the **head** loses the dead lead-in (the 0.5 s `LEAD` plus the J-cut lead)
so the voice stays locked to its own picture, and the **tail** is cut to the gap. It never trims past a scene's first
click (the voice then runs a little early on that scene instead, never late) or within 0.5 s of its last click or
key, and never extends a recording. Two voices never overlap (asserted). The boundary report prints, per seam:
transition, flow or section, `voice leads picture by X ms`, the voice gap, any early/late voice and the trims.

**`"continue": true`** scenes start on the exact end state of the scene before them, so that seam is always a hard cut,
neither side is trimmed (`transition`, `gap`, `audio_lead`, `l_cut` and `section` do not apply) and the voice stays locked
to its picture. The voice gap is therefore what was recorded: the outgoing scene's `tail` plus the 0.5 s lead-in. Set
`"tail": 0.5` on a scene that is continued (the default 1.6 leaves about 2 s of silence; the report marks it `LONG`).

Narration files are tight to begin with: `voice` trims leading and trailing TTS silence (ElevenLabs hangs ~0.6 s on
the final full stop) and shortens the model's own pauses to 0.3 s between sentences and 0.22 s at commas, leaving
`[pause]` and line gaps alone (`"tighten": false` to keep the raw takes). Punctuation counts as zero-length speech.

`join` writes `.demo-work/<name>/timeline.json`, read by other tools (music generation, review):
`[{"id": "open", "start": 0.0, "dur": 7.0, "section": true, "head": 0.0, "voice": [[0.5, 3.41], [3.89, 6.15]]}, ...]` (seconds on
the final film; `head` is what was trimmed off the front of the recording; cards are `_intro`, `_outro`, `_credits`). SRT cues and chapters come from the same timeline, and a
cue never overlaps the next one.

**A/V length check.** `record` and `join` fail if a file's audio and video streams differ by more than 30 ms plus one
frame, the symptom of drift.

## Intro and outro cards

```json
"intro": {"title": "Pipeline redesign", "subtitle": "Review for Acme, December", "logo": "media/logo.png", "seconds": 3}
```

Drawn by the recording stage as a `title` card, so it has the same theme, font, background, margins and title weight as
every other card in the film, and recorded frame by frame with one staggered rise. `title` and `subtitle` are plain text;
`logo` (from the storyboard folder, max 360x96, SVG or transparent PNG) sits above the title. `seconds` defaults to 3,
rounded to whole frames. With no `theme` it uses `midnight`. The app is not loaded, so no login is needed.

A card takes about 30 s to render (3 s at 60 fps) and is kept until its text, logo, theme, `fps` or the stage changes. It
is a chapter of its own (named after its title) and carries no voice.

Keep titles to a few words. For anything richer (stats, steps, diagrams) use a `card` scene instead.

## Music (optional)

The default film has **no music bed**: a short sting or hit does the work, and an empty bed is not filler. When you do
supply a track you are licensed to use:

```json
"music": {"file": "media/bed.mp3", "lufs": -22, "duck_db": 4, "pocket": true, "bpm": 100, "end_on": "outro"}
```

The bed is gain-staged to `lufs` (default -22 LUFS) where nobody speaks and eased down `duck_db` (default 4 dB) around
words, from the narration timeline (0.35 s ahead of a word, 0.6 s release). `pocket` (default on) also carves the
250 Hz-4 kHz speech band out of the bed with a sidechain keyed by the voice, so only the speech band moves and the
bed never pumps. `duck: false` turns the envelope off.

A track longer than the film is **back-timed** (it starts late so its ending lands on the film's end); `end_on:
"outro"` instead lands its last downbeat on the outro's first frame and lets the
track ring out from there. Without `end_on`, a shorter track loops. With a beat grid,
section seams snap to the nearest downbeat when it is within 150 ms (the outgoing tail is nudged; printed as `beat
snap:`), and a voice-less scene with `"beats": n` lasts exactly n beats. The grid comes from `music.beats` (a
`beats.json`: `{"bpm", "offset", "downbeats": [s, ...], "end"}`), else `.demo-work/<name>/beats.json`, else
`bpm` (+ `offset`). No music file means no snap and no back-timing.

## Sounds: stings and UI

```json
"hero": "ship",
"sfx": {"click": true, "transitions": true, "logo": true, "gain_db": 0}
```

Sounds come from `assets/sfx/manifest.json` (`[{"file", "role", "dur", "peak_db", "landmark_s", "licence",
"source"}]`, or `sfx.manifest`). Each is levelled from its `peak_db` to its role's peak, high-passed at 200 Hz (hits
and stings at 40 Hz), low-passed at 8 kHz if it repeats, and placed so its `landmark_s` (a whoosh's peak) lands on the
event. Several files of one role play round-robin. A role missing from the manifest falls back to a synthesised sound
(click, key, whoosh/riser, hit, sting).

| Placement | Role (fallbacks) | When |
|---|---|---|
| UI events | `click` (select), `key` (typing) | every click/key/type in `events/<scene>.json`; any other event `type`, or `{"type": "sfx", "role": "pop"}`, plays that role |
| Section seams | `riser` (whoosh, swish) | on the cut of each section seam, never at in-flow seams (`transitions: false` to drop) |
| Hero | `hit` (impact) | `"hero": "<scene id>"`: 300 ms of silence on the bed and sounds, then the hit on the hero's first frame |
| Per scene | any role | `"sting": "hit"` on a scene plays it on that scene's cut |
| Credits | `sting` (logo, bell, hit) | `credits.sting_at` s (default 0.4) into the credits card; `logo: false` to drop |

Events carry `t` (seconds into the scene recording) and optionally `x` (cursor x, 0-1 of the frame): the sound is
panned to it (±0.3). Of two UI sounds within 40 ms the second is dropped. Events in trimmed picture are dropped with
it. `gain_db` shifts every sound. Without music, a very low pink-noise room tone sits under the voice so gaps are
never digital silence (`"room_tone": false` to remove).

## Loudness, encode and fades

Each scene's voice is brought to -16 LUFS with a measured linear gain, then the voice bus gets an EQ chain (80 Hz
high-pass, -2.5 dB at 300 Hz, +2 dB at 3.2 kHz, air shelf, de-esser, gentle 2.5:1 compression). The whole mix is
measured, gained to -16 LUFS integrated and limited at 4x oversampling; then the **encoded** file is measured and the
audio redone (video copied) until true peak is at most -1.5 dBTP and loudness is within ±0.5 LU. `join` prints both.

The picture is encoded once, from the scene intermediates: H.264 CRF 16, `preset slow`, `tune animation`, yuv420p,
BT.709 matrix, primaries and transfer tagged, TV range, `+faststart`, at `fps` (default 30). Intermediates should be
lossless (`-qp 0`); cards are. Other formats and resolutions are scaled from that master. The picture fades in from
black over 0.5 s and out over 0.8 s; the audio fades out with it.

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

`join` prints the seam report, the measured loudness and one summary line, for example:

```
  boundary 1: 'Twenty clicks' -> "Today's screen"  fade 400 ms  flow, voice leads picture by 300 ms, voice gap 346 ms, head -0.60s, tail -0.77s
  boundary 3: 'The same job, drawn' -> 'Ship them together'  wipe 600 ms  section, voice leads picture by 0 ms, voice gap 788 ms, head -0.20s, tail -0.43s
  loudness -16.1 LUFS integrated, true peak -1.8 dBTP (measured on the encoded file)
out/demo.mp4  2:41.3  1920x1080  38.2 MB  (12 chapters, transitions: cut, dip, fade, 46 sounds)  + demo-9x16.mp4, demo.gif
```

## Sync between picture and voice

The picture should lead the word by 100 to 200 ms (see craft.md). `record` handles this per action:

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

## End credits (`credits`)

An optional "Developed by" card after the last scene or outro, rendered by `scripts/credits.py` and joined with a dip.

```json
"credits": {"preset": "piecyfer", "style": "3d", "line": "Developed by", "seconds": 5}
"credits": {"preset": "piecyfer", "style": "minimal"}
"credits": {"name": "Acme Studio", "logo": "media/logo.svg", "url": "acme.studio", "tagline": "Product design",
            "line": "Designed by", "colors": {"bg": "#0b0f17", "accent": "#e11d48"}, "theme": "dark"}
```

- `style`: `minimal` (the vector mark animates in: pieces swing into place, the dot pops), `3d` (a Blender-rendered logo animation with alpha, cached as `assets/credits/<kit>/logo3d.webm`; re-render with `blender -b -P assets/credits/<kit>/blender_logo.py -- <dir>`), or `wordmark` (text only).
- The PieCyfer kit (`assets/credits/piecyfer/`) holds the exact vector mark (`mark.py` → `mark.svg`, `mark-white.svg`), the site logos, and the Blender script. New kits follow the same shape and are registered in `PRESETS` in `credits.py`.
- Credits are for the maker of the video. Leave them off a client's own release video unless they asked for them.
