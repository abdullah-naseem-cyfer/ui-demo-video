# Camera, frames, effects and recording quality

What makes a demo look like Screen Studio rather than a screen grab: a device frame, a camera that moves on purpose, a cursor that behaves like a real one, and one clear visual pointer at a time.

## Contents
- Device frames
- Camera (shots, zoom, auto, follow)
- Cursor
- Effects: spotlight, highlight, callout, blur
- Annotations: box, circle, arrow, underline
- Recording quality (scale, fps, retries, typing)
- Event log (for sound effects)
- Which effect when

## Device frames

`target.frame` picks the chrome around the app. The app keeps its own `viewport` size; the frame scales to fit a 1920×1080 canvas.

| `frame` | Looks like | Use for |
|---|---|---|
| `"window"` (default) | Rounded window with a soft shadow | Prototypes, neutral demos |
| `"browser"` | Chrome-style tab strip, traffic lights, URL bar | Web apps; makes it feel "live" |
| `"mac"` | macOS titlebar with traffic lights and the page title | Desktop-style apps, Electron |
| `"phone"` | Phone bezel, centred, on the 16:9 canvas | Mobile viewports, e.g. `[390, 844]` |
| `"none"` | Full-bleed app, no chrome | Viewport already 16:9 (e.g. `[1920, 1080]`), or the frame distracts |

```json
"target": {"url": "http://localhost:3000/app", "viewport": [1440, 900],
           "frame": "browser", "frame_theme": "dark", "url_label": "app.acme.com{path}"}
```

- `url_label`: the text in the URL bar. `{path}` is replaced live with the app's path, query and hash. Without it the real URL shows (`localhost/...` for `file` targets), so set it for anything a client sees.
- `frame_theme`: `"light"` (default) or `"dark"` browser chrome. Match the app (dark app, dark chrome).
- The tab and titlebar show the app's `document.title`.
- `browser` uses 80px of height for chrome, so a 1440×900 app is drawn at 0.98×; 16:10 viewports still fit best.

### A phone

- **Alone, beside text**: `{"beside": {"label": "…", "title": "…", "lines": […]}}` in `setup` (see `storyboard.md`). It fills the empty side of the canvas, and gives the phone room: there, `medium` (1.35×) and `close` (1.8×) bring the whole phone closer instead of cropping inside the bezel.
- **Alone in the middle, or next to another device**: shots stay wide, because a bigger phone would run into the captions or cover its neighbour. Cut to a scene with the phone alone for a close-up.
- **Next to a computer**: `"device": ["phone", "office"]`. A 390×844 phone and a 1280×800 browser fit side by side at about 1:1. Give the apps text of 16 px or more.
- **Touch**: a phone in `target.devices` has a soft round touch dot instead of the arrow, and a tap leaves no focus ring. For a plain target set `"cursor_style": "touch"`.

## Camera

The film is cut in shots. The camera stands still until the storyboard asks for a new one; it never reacts to clicks. This is the default (`"camera": "shots"`).

```json
["set the status", {"shot": "medium", "on": "css:.form"}]
["all five are shipped", {"shot": "close", "on": ["css:tbody tr:nth-child(1) .pill", "css:tbody tr:nth-child(5) .pill"]}]
["back to the list", {"shot": "wide"}]
```

| Shot | Frames |
|---|---|
| `wide` | The whole app, no crop. Every scene opens here unless it says otherwise. |
| `medium` | The target with room around it, up to 1.6×. A form, a dialog, a toolbar. |
| `close` | The target, up to 2.4×. A total, a status, a few cells. |

- `on` is a target, or a list of targets framed together. `ms` (default 1100) is the length of the move, and the shot lands on its cue word. `"cut": true` jumps instead.
- **Opening shot.** `"shot": {"shot": "medium", "on": "css:.form"}` on a scene frames it from the first frame, after `setup`.
- **Text is never sliced.** The crop is nudged, then widened, until no text is cut by the left, right or top edge (lists may run off the bottom). Buttons, fields and pills are kept whole too when that costs little zoom.
- **A move must earn itself.** If the best clean crop is under 1.25×, the camera stays wide and `check` says so. Full-width tables always do: frame the cells that matter instead of the row.
- **Caption-safe.** The target is kept above the caption band. If it sits at the very bottom of the app, the caption moves to the top.
- **One move.** Eased in and out, no overshoot, over in exactly `ms`. Transitions still running when it starts (a panel sliding in) are measured at their end; script-driven motion is not.
- The crop is chosen for the page as it is when the shot fires. After a click that changes the page, cue the next shot; a crop that has gone bad is logged as `clip` in the event log.

How many: open wide, go in once for the thing the voice names, come back wide for the result. Two or three shots a scene is plenty.

**Zoom by numbers**: `{"zoom": "has:Quantity", "scale": 1.6, "ms": 900}`, `{"zoom": [720, 400], "scale": 1.5}`, `{"unzoom": true}`. Exact scale, but it can cut text; prefer a shot.

**Auto** (optional): leans in on every click by itself. It suits a quick tour nobody has time to direct; it can crop text and it moves more than a directed film. Set it at the top level or per scene (a scene's value wins):

```json
"camera": "auto"
"camera": {"mode": "auto", "intensity": "subtle" | "moderate" | "strong", "idle_ms": 1800, "max_moves": 3}
"camera": {"mode": "auto", "scale": 1.6}
"camera": "off"
```

- **One spring.** Every zoom, pan and follow runs through one critically damped spring, in log-zoom space, on the frame clock. A new target mid-move bends the path instead of restarting it, so there's no in-out-in jitter.
- **Intensity**: `subtle` 1.25× (the default), `moderate` 1.5×, `strong` 1.8×. `scale` overrides it with an exact number.
- **Resting shot.** Auto opens each app scene on the whole app (`base`, default 1; 1.1 crops the edges for a tighter look), and returns there after `idle_ms` without actions. `go` and `unzoom` return to it.
- **Lead and hold.** On `moveclick` the camera settles about 200 ms before the click lands, and holds still for 600 ms after it. A focus request during the hold waits until the hold ends.
- **Re-measure.** About 620 ms after a click, the camera re-reads the target, because a navigation or re-layout leaves the old framing on stale coordinates. If the target is gone, the camera returns to the resting shot.
- **Merge.** A target that is already comfortably in view doesn't move the camera. A target near the edge pans the camera without changing the zoom. When the previous target and the new one fit in one view, the camera widens to hold both. Only a far target dips out and back in.
- **Never crop.** The zoom never exceeds what fits the whole target. A target too big to lean in on gets a pan, or a wider shot, so none of it is cut off.
- **Caption-safe.** The target is kept above the bottom 140 px of the frame, where captions sit.
- **At most `max_moves` (default 3) focus moves per scene.** After that, the camera moves only when a target would be off screen. It goes to the resting shot if that shows the target whole; otherwise it goes to the full view.
- Annotations (`box`, `circle`, `callout`, `spotlight`, `highlight`, `underline`) also bring their target into view, even when it appears late (a toast, for example).
- A `shot` or manual `zoom` takes over until the next `wide` or `unzoom`, then auto resumes. Switch auto on or off mid-scene with `{"camera": "auto"}` / `{"camera": "off"}`.

**Follow**: `{"follow": true}` keeps the cursor in view while zoomed (soft dead zone in the middle, no jitter); `{"follow": false}` stops. Use it for a long drag or a cursor tour of a zoomed panel.

Drift (off by default): `camera.drift: true` (0.04 frame widths per second) makes the resting camera pan slowly and
breathe its zoom, clamped so the focused element stays in view. `zoom` centres on the largest ancestor of
the target that fits at that scale and re-measures after a navigation. Lift, tilt, kinetic type and pulse: see
`motion-v3.md`.

## Cursor

- **`cursor_style`** (top level): `"mac"` (the default arrow), `"large"` (1.5×, for small-screen viewing), `"dot"` (a presentation dot with no arrow), or `"touch"` (a fingertip: the default on a phone in `target.devices`). Switch it mid-scene with `{"cursor_style": "dot"}`.
- **Movement.** The cursor is moved by a slightly underdamped spring (damping 0.8) along a gentle arc, like a wrist turning. It overshoots about 1.5% at three-quarters of `ms` and is settled by `ms`, so a `moveclick` never clicks mid-wobble.
- **Size.** It keeps its on-screen size while the camera zooms, and so does the click ripple.
- **Pointer.** The arrow turns into a hand over anything clickable.
- **Clicks.** A click presses the cursor to 0.9× for 80 ms, and a two-part ripple (a ring and a soft fill) blooms in the annotation colour.
- **Motion blur.** On fast moves, three fading ghost copies trail the cursor; slow moves show none. It is on by default. Turn it off with `{"cursor_blur": false}` as an action (top-level key: see "Config the stage reads").

## Effects

Effects sit in app coordinates inside the camera, so they follow scrolling, re-renders and zoom. Targets use the usual syntax (`"Save"`, `has:`, `label:`, `css:`) and wait for the element like other actions.

| Action | Example | Notes |
|---|---|---|
| spotlight | `{"spotlight": "css:.totals", "pad": 12}` | Dims everything except a rounded cutout. A second spotlight glides to the new target. `{"spotlight": null}` clears. Options: `pad`, `radius`, `dim` (0–1, default 0.58). |
| highlight | `{"highlight": "Save"}` | Glowing outline that pops in and pulses. Gone after `ms` (default 2500; `0` keeps it). `{"highlight": null}` clears. |
| callout | `{"callout": "Total", "text": "Was 6 clicks, now 1", "side": "right"}` | Bubble with an arrow at the element; flips side when it would leave the view. `side`: `right` `left` `top` `bottom`. Replaces the previous callout unless `"keep": true`. `{"callout": null}` clears. Text accepts `<b>`. |
| blur | `{"blur": "css:.email"}`, `{"blur": "has:Liam", "px": 8}` | Privacy blur inside the app. `css:` targets stay blurred through re-renders and navigation; other targets blur that one element. |
| unblur | `{"unblur": "css:.email"}`, `{"unblur": "all"}` | Removes a blur. |

## Annotations

Strokes are drawn in `--annot` (the theme's annotation colour; it falls back to `accent`) and drawn on by the frame clock.

- **Size and crispness.** Strokes are 3 px on screen at any zoom, and they're vector, so they stay crisp at `"scale": 2`.
- **Collisions.** Padding shrinks on any side where a neighbour's text is closer, so a stroke never crosses a label or the next line.
- **Gone with the target.** When the target is removed, hidden, or the app moves to another page, the annotation goes on that same frame, without a fade. A re-render that puts the same thing in the same place keeps it. Applies to every annotation, `highlight`, `spotlight` and `callout`.
- **One emphasis at a time.** A new annotation (`box`, `circle`, `arrow`, `underline`, `highlight`, `callout`, `spotlight`) fades out the previous ones over 250 ms. Add `"keep": true` to stack.
- **Labels.** `label` is a pill in `--annot` with `--annot-ink` text. It sits above the top-left corner and fades in after the stroke lands.

| Action | Example | Look |
|---|---|---|
| circle | `{"circle": "css:#status", "label": "Here"}` | Default: a clean closed ring. A pill for targets up to 84 px tall, a 20 px rounded rect above that. 8 px padding, drawn on in 380 ms with a soft halo. |
| circle, sketch | `{"circle": "Save", "style": "sketch"}` | A hand-drawn loop: one smooth superellipse that spirals about 7% inward, so the overshoot runs beside its start instead of crossing it. A calligraphic stroke, thin at both ends. `width` (default 4.4). |
| box | `{"box": "css:.plan-card", "label": "New"}` | `solid` (the default) draws a rounded rect on in 450 ms; the radius is the element's radius + 4. `dashed` fades in, and doesn't march. `marker` is a translucent highlighter fill that sweeps left to right (multiply on light elements, screen on dark ones). `pad`, `radius`. |
| arrow | `{"arrow": ["Filters", "Icons"]}`, `{"arrow": "Icons", "from": "bottom", "label": "Ten slots"}` | A smooth curve that draws on in 520 ms, then a filled, notched arrowhead lands on the target's edge. `distance` (default 160), `bend` (default 0.2). |
| underline | `{"underline": "has:Total"}` | A marker swipe under the text, drawn left to right; it gets thinner if the next line is close. |
| annotate | `{"annotate": null}` | Clears all annotations, highlights and callouts (not the spotlight). `{"box": null}` and so on clear one kind. |

Effects, updated:

- **spotlight**: a 55% dim with a feathered 14 px inner edge; it fades in over 500 ms and glides to a new target.
- **highlight**: a 2.5 px outline that settles from 1.04 to 1, then two soft pulses (not a loop).
- **callout**: a theme card (`--callout-bg` / `--callout-ink`, falling back to `card` / `card-ink`) with a 16 px radius, a small pointer and a layered shadow. It pops from 0.96 to 1 from the pointer side. It picks the side that fits and covers the least text, and text in the target's own row counts triple, so it never sits on what it points at.

## Captions

- **Look.** A clean pill: `--cap-bg` / `--cap-ink` (defaults: near-black at 80%, and white), 30 px, weight 500, at most 2 lines of about 42 characters, balanced wrap.
- **Dodge.** When the caption would cover the zoomed target or the cursor, it fades out and comes back at the top of the canvas.
- **Karaoke.** `D.capWords([{t, text}, ...])` shows one caption with per-word highlight. `t` is seconds from the call; the word being spoken takes `--cap-hi` (default `card-hi`) and spoken words go to full opacity. It needs `demo.py` to call it (see the hook below).

## Chips, tags and cards

- **Chips and tags** sit in the canvas margin above the device frame, never on the app. The `window`, `browser` and `mac` frames reserve 70 px for them. With `phone` and `none` they stay inside.
- **Cards** show full canvas, with no browser chrome: the device frame is hidden while the card layer is up.

## Config the stage reads (`window.DEMO`)

| Key | Default | Set by |
|---|---|---|
| `cursor_blur` | `true` | Needs `demo.py` to pass it; until then use the `{"cursor_blur": false}` action |
| `captions` | — | `"karaoke"` needs `demo.py` to call `D.capWords` instead of `D.cap` |

## Recording quality

| Key | Meaning |
|---|---|
| `"scale": 2` (top level) | Captures real 3840×2160 frames (CDP `clip.scale: 2`) and downsamples to 1080p with lanczos. Smoother text edges and thin lines; the camera's own zoom is already re-rasterised sharp at 1×. Each frame costs about 4× more to capture; use for the final take. |
| `"fps": 60` (top level) | Output frame rate (default 60). |
| `target.retry_ms` | When a target is not on screen yet, actions keep looking for it up to this long (default 1500) and fire the moment it appears, without delaying anything else. |

Navigation in `setup` (and in `check`) waits for the network to go quiet before the next action. In a recording the clock holds while the app has requests in flight (up to 10 s per request), so a `go` or a fetch never shows as a frozen wait.

### How recording works

`record` is **frame-stepped** by default. `scripts/vtshim.js` is installed in the stage and in every same-origin frame
before any page script runs. Once armed, the page's clock only moves when the recorder says so: `Date`,
`performance.now`, `setTimeout`/`setInterval`, `requestAnimationFrame`, every CSS animation and transition, Web
Animations (pseudo-elements and `::view-transition-*` included) and `<video>` playback. Per frame *i*, the recorder
fires every cue due at `i/fps`, freezes the animations those cues started at their first frame, takes a screenshot
(JPEG q92, or PNG with `--lossless`), pipes it straight to ffmpeg, and advances the clock by `1/fps`. Frame *i* is
page time *i/fps* exactly, so the picture lands on the voice by construction (measured: cue-to-flash within 5 ms,
the MP3 encoder delay, against ±40 ms for the old path), and no frame is ever dropped or doubled under load.

Rendering is CPU-bound: about 45 ms a frame (2.7× real time at 60 fps) on a quiet 12-core box, more when other
renders run. `scale: 2` costs about 4× that.

What the shim cannot step: web workers, WebSockets, `MessageChannel` timing and cross-origin iframes. `check` names
any of these it sees. For those apps use **`record --realtime`**, the v2 screencast path (real time, 30–60 fps,
±40 ms cue jitter).

**Scene segments** (`.demo-work/<storyboard>/segs/<scene>.mp4`) are lossless intermediates: H.264 `-qp 0 -preset
ultrafast`, yuv420p, BT.709 matrix, primaries and transfer, TV range, 1920×1080 at `fps`, with AAC 192 kb/s, 48 kHz stereo
narration at −16 LUFS. They are large; `join` encodes the delivery file once from them.

**Typing**: `{"type": ["label:Search", "Liam Chen"], "ms": 70, "human": true}` varies the delay per key, pauses longer after spaces and punctuation, and hesitates now and then. The variation is fixed, so every take is the same.

## Event log

Every `record` writes `.demo-work/<storyboard>/events/<scene>.json`:

```json
[{"t": 5.367, "type": "click"}, {"t": 6.052, "type": "zoom"}]
```

`t` is seconds from the start of the scene clip (lead-in included; `after` and the move time of `moveclick` are counted). Types: `click` (`select` makes two), `type`, `key` (pressed keys with a keycap), `zoom` (`zoom` and `unzoom`), `card`, `go`. Assembly uses it to place optional click and whoosh sounds.

Read off the picture itself while recording (not with `--realtime`), for the review gate:

| Entry | Meaning |
|---|---|
| `{"t", "type": "shot", "size", "s"}` | A shot has settled. `size` is what was achieved: a medium that stayed wide says `wide`. A scene opening on a shot has one at `t` 0. |
| `{"t", "type": "clip", "texts": [...]}` | The camera is at rest, zoomed in, and these texts are cut by the left, right or top edge. Sampled every 0.5 s; repeats are dropped. |
| `{"t", "type": "orphan"}` | An annotation is visible without its target. |
| `{"t", "type": "counter", "n"}` | The click counter changed. |

## Which effect when

- **Spotlight** for "look here" when the screen is busy and the voice names one region for a few seconds. Clear it before the next idea.
- **Callout** for a number or a short claim attached to a control ("1 click, was 6"). One at a time, five words or fewer.
- **Box / circle** to point at something without hiding the rest; `marker` for a line of text, `circle` for a single control.
- **Arrow** to connect cause and effect ("this filter changes that count").
- **Highlight** for a quick blink on a control the cursor is about to use.
- **Shots** for framing: `medium` for the area being worked in, `close` for the result, `wide` in between. Don't mix them with `zoom` or the auto camera in one scene.
- **Don't stack**: one pointer at a time (spotlight *or* callout *or* box). Two pointers means the viewer has to choose, which is the thing we are trying to avoid.
- Blur every real email, phone and name a client shouldn't see, even in a prototype.

## Blur from the first frame

`{"blur": …}` is applied when its cue fires, so anything on screen before that is visible. For data that must never appear, list selectors in `target.blur`; they are blurred at document start in every page, before the first paint:

```json
"target": {"url": "https://staging.example.com", "blur": [".customer-email", "[data-pii]"]}
```

The browser frame's address bar shows only the path by default, because query strings can carry tokens. Set `"url_show_query": true` on `target` to show them, and remember the address bar is part of the exported video.
