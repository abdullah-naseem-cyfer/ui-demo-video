# Camera, frames, effects and recording quality

What makes a demo look like Screen Studio rather than a screen grab: a device frame, a camera that leans in on what is being used, a cursor that behaves like a real one, and one clear visual pointer at a time.

## Contents
- Device frames
- Camera (manual, auto, follow)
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

## Camera

All zooming runs through one camera, so manual zooms, auto zoom and follow never fight.

**Manual** (unchanged): `{"zoom": "has:Quantity", "scale": 1.6, "ms": 900}`, `{"zoom": [720, 400], "scale": 1.5}`, `{"unzoom": true}`. The view is clamped inside the app.

**Auto** — the Screen Studio behaviour. Top level or per scene (a scene's value wins):

```json
"camera": "auto"
"camera": {"mode": "auto", "scale": 1.6, "idle_ms": 2200}
"camera": "off"
```

- On each `moveclick`, `click` and `type` the camera eases in on the element (default 1.5×; less if the element is big, none if it is nearly frame-wide). On `moveclick` the zoom starts with the cursor move, so both land together.
- While zoomed: a target near the edge of the view makes it pan; a target outside the view makes it dip out and back in on the way (one move, no hard cut).
- After `idle_ms` (default 1800) without actions, it drifts back out. `go` zooms out too.
- A manual `zoom` takes over until the next `unzoom`, then auto resumes. Switch it on or off mid-scene with `{"camera": "auto"}` / `{"camera": "off"}`.

**Follow**: `{"follow": true}` keeps the cursor in view while zoomed (soft dead zone in the middle, no jitter); `{"follow": false}` stops. Use it for a long drag or a cursor tour of a zoomed panel.

## Cursor

- Top-level `"cursor_style"`: `"mac"` (default arrow), `"large"` (1.5× for small-screen viewing), `"dot"` (presentation dot, no arrow). Switch mid-scene with `{"cursor_style": "dot"}`.
- The arrow turns into a hand over anything clickable (links, buttons, `cursor: pointer` elements), like a real browser.
- Clicks show a ripple and the cursor presses in briefly.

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

Strokes in the theme accent that draw on, like a reviewer marking a printout. They stay until cleared (or `ms`).

| Action | Example | Notes |
|---|---|---|
| box | `{"box": "css:.plan-card", "label": "New", "style": "solid"}` | Rounded rectangle. `style`: `solid` (draws on), `dashed` (marching ants), `marker` (highlighter fill). `label` is a badge on the corner. `pad`, `radius`. |
| circle | `{"circle": "Save", "label": "Here"}` | Hand-drawn loop around the element. |
| arrow | `{"arrow": ["Filters", "Icons"]}`, `{"arrow": "Icons", "from": "bottom", "label": "Ten slots"}` | Curved arrow between two targets, or into one target from `left`/`right`/`top`/`bottom` (`distance`, default 160px). `bend` (default 0.18). |
| underline | `{"underline": "has:Total"}` | Hand-drawn line under the element. |
| annotate | `{"annotate": null}` | Clears all annotations, highlights and callouts. `{"box": null}` etc. clear one kind. |

## Recording quality

| Key | Meaning |
|---|---|
| `"scale": 2` (top level) | Renders at device scale 2 (3840×2160) and downsamples to 1080p with lanczos. Noticeably crisper text, especially when zoomed. Slower to record; use for the final take. |
| `"fps": 60` (top level) | Output frame rate (default 30). 60 makes cursor and camera motion silkier. |
| `target.retry_ms` | When a target is not on screen yet, actions keep looking for it up to this long (default 1500) and fire the moment it appears, without delaying anything else. |

Navigation in `setup` (and in `check`) waits for the network to go quiet before the next action. In a recording, `go` cues fire on time; give the page a phrase to load before acting on it.

**Typing**: `{"type": ["label:Search", "Liam Chen"], "ms": 70, "human": true}` varies the delay per key, pauses longer after spaces and punctuation, and hesitates now and then. The variation is fixed, so every take is the same.

## Event log

Every `record` writes `.demo-work/<storyboard>/events/<scene>.json`:

```json
[{"t": 5.367, "type": "click"}, {"t": 6.052, "type": "zoom"}]
```

`t` is seconds from the start of the scene clip (lead-in included; `after` and the move time of `moveclick` are counted). Types: `click`, `type`, `key` (pressed keys with a keycap), `zoom` (`zoom` and `unzoom`), `card`, `go`. Assembly uses it to place optional click and whoosh sounds.

## Which effect when

- **Spotlight** for "look here" when the screen is busy and the voice names one region for a few seconds. Clear it before the next idea.
- **Callout** for a number or a short claim attached to a control ("1 click, was 6"). One at a time, five words or fewer.
- **Box / circle** to point at something without hiding the rest; `marker` for a line of text, `circle` for a single control.
- **Arrow** to connect cause and effect ("this filter changes that count").
- **Highlight** for a quick blink on a control the cursor is about to use.
- **Auto camera** for click-through flows; **manual zoom** for a held detail shot. Don't add a manual zoom on top of auto in the same moment.
- **Don't stack**: one pointer at a time (spotlight *or* callout *or* box). Two pointers means the viewer has to choose, which is the thing we are trying to avoid.
- Blur every real email, phone and name a client shouldn't see, even in a prototype.

## Blur from the first frame

`{"blur": …}` is applied when its cue fires, so anything on screen before that is visible. For data that must never appear, list selectors in `target.blur`; they are blurred at document start in every page, before the first paint:

```json
"target": {"url": "https://staging.example.com", "blur": [".customer-email", "[data-pii]"]}
```

The browser frame's address bar shows only the path by default, because query strings can carry tokens. Set `"url_show_query": true` on `target` to show them, and remember the address bar is part of the exported video.
