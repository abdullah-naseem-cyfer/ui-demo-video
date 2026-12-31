# Storyboard format

One JSON file describes the whole video. Paths inside it (media, output, auth) are relative to the storyboard file. Working files go to `.demo-work/<storyboard-name>/` next to it; add that folder and any `storage_state` file to `.gitignore`.

## Contents
- Top level
- target
- voices and scenes
- Cues and timing
- Actions
- Targets
- Cards
- Patterns

## Top level

| Key | Meaning |
|---|---|
| `title` | Video title (MP4 metadata). |
| `output` | Output MP4 path, e.g. `out/Acme-Demo.mp4`. The SRT is written next to it. |
| `target` | The app to record (below). |
| `voices` | Named voice configs (below). |
| `default_voice` | Voice used when a scene or line doesn't name one. Defaults to the first voice. |
| `line_gap` | Seconds of silence between lines in a multi-voice scene (default 0.35). |
| `theme` | Colours for the stage: `accent`, `bg1`/`bg2`/`bg3` (background gradient), `card`, `card-ink`, `card-soft`, `card-hi`, `alert`, `font`. |
| `chips` | Named labels for the top-left chip, e.g. `{"before": {"label": "Today", "color": "#5b6b7f"}}`. |
| `display` | Caption replacements, applied in order: `{"three hundred and nine": "309", "Pie Cyfer": "PieCyfer"}`. |
| `captions` | `"burn"` (default, also `true`) draws the caption pill; `"soft"` or `false` draws none on the picture; the SRT is written next to the MP4 and also muxed in as a subtitle track that viewers switch on in their player (off by default, and email or social previews never show it). For a client demo, keep `"burn"`: most people watch with the sound low or off. |
| `captions_at` | `"bottom"` (default) or `"top"`: over the app, captions sit on the browser bar and never cover the interface. Best when the action is low on the page (toolbars, bulk bars, chat boxes). Cards keep them at the bottom. |
| `camera` | `"shots"` (default): the camera moves only on `shot` actions. `"auto"` (or `{"mode": "auto", "scale": 1.6, "idle_ms": 2200}`) zooms on clicks and typing by itself; `"off"`. A scene's own `camera` overrides it. See `camera.md`. |
| `cursor_style` | `"mac"` (default), `"large"`, `"dot"`. |
| `scale` | `2` captures real 3840×2160 frames and downsamples them with lanczos (smoother text edges). About 4× slower to record; use for the final take. Default 1. |
| `pace` | `"calm"` (default) or `"brisk"`. Calm: sentence pauses about 0.55 s, each scene holds 1.2 s after its last click and 0.7 s after its last word, 0.6 s between scenes. Brisk: the tight social-cut timing. Changing it re-voices. |
| `min_dwell_ms` | Shortest time an annotation (circle, box, highlight…) stays up, default `1200`. A clear or timer waits it out; a new annotation still replaces it at once. |
| `fps` | Output frame rate, default `60`. Recording is frame-stepped, so every frame is exactly `1/fps` of page time. |
| `scenes` | The scenes, in order. |

## target

| Key | Meaning |
|---|---|
| `file` | A local HTML file. Its folder is served as the site root, so relative assets work. |
| `url` | A dev server or deployed site, e.g. `http://localhost:3000/app`. Framing protection (X-Frame-Options, frame-ancestors) is stripped for the recording only. |
| `start` | Path or hash to open first (defaults to the URL's own path, or `""` for a file). |
| `viewport` | App size in CSS pixels, default `[1440, 900]`. The stage scales it into a 1536×960 window on a 1920×1080 canvas. Keep 16:10 for the best fit. |
| `ready` | JS expression evaluated in the app; recording waits until it's true. E.g. `"!!document.querySelector('[data-loaded]')"`. |
| `ready_timeout` | Seconds to wait for `ready` (default 90). |
| `navigate` | For apps with a JS router: a template where `{}` is the JSON-quoted argument of `go`, e.g. `"window.router.push({})"`. `go` values starting with `/`, `#` or `http` always do a normal navigation. |
| `hide` | CSS selectors hidden in the app during recording (dev toolbars, cookie banners, prototype chrome). Hidden elements are also never matched as targets. |
| `storage_state` | A saved login session file. Create it once with `demo.py login storyboard.json --until /dashboard` (a browser opens; log in by hand). Treat it like a password. |
| `frame` | Device frame: `window` (default), `browser`, `mac`, `phone`, `none`. See `camera.md`. |
| `frame_theme` | `light` (default) or `dark` browser/mac chrome. |
| `url_label` | Text in the browser URL bar; `{path}` is replaced with the live path. |
| `retry_ms` | How long actions wait for a target to appear (default 1500). |
| `browser_channel` | Optional: `"msedge"` or `"chrome"` to record with an installed browser instead of Playwright's Chromium. |
| `devices` | Several apps in one film, e.g. a phone and a computer (next section). |
| `status_bar` | `phone` frame only: draws the time, camera island and battery above the app, in the app's own top colour. On by default for a phone in `devices`, off for a plain target. Set `false` when the app draws its own. The page can drive it: `<html data-status-time="08:20" data-status-signal="none">` sets the clock and greys out signal and wifi. |

### Several devices

```json
"target": {"devices": {
  "phone":  {"file": "app/phone.html",  "viewport": [390, 844],  "frame": "phone"},
  "office": {"file": "app/office.html", "viewport": [1280, 800], "frame": "browser", "url_label": "app.acme.com"}}}

{"id": "sign",   "device": "phone", ...}
{"id": "arrive", "device": ["phone", "office"], "continue": true,
 "cues": [["taps finish", {"moveclick": "Finish"}],
          ["the office sees it", {"box": "css:#status", "on_device": "office"}]]}
```

- Each device takes every `target` key; keys on `target` itself are shared defaults. All pages must be files, or pages of one site (`target.url` plus a `start` per device). Each page can load files from the folders that hold the devices' own files, and nothing else (no dotfiles). Files share one origin, so they share `localStorage` and hear each other's `storage` events.
- `device` on a scene is one name or a list, left to right; default the first in `devices`, or the previous scene's after `"continue"`. Two devices are both live.
- An action works on the scene's first device; `"on_device": "office"` sends it to another one on screen. Each device has its own camera and pointer; captions, chip, tag, counter and cards belong to the film.
- `"continue": true` keeps the state of every device, also of one that is off screen. A scene without it starts them all fresh.
- With burned captions every device stays above the caption, so nothing is covered.
- `viewport` is a phone's whole screen; with the status bar on, the app gets 52 px less height.

## voices and scenes

```json
"voices": {
  "narrator": {"voice": "XrExE9yKIg1WjnnlVkGX", "speed": 0.97},
  "client":   {"voice": "onwK4e9ZLuTAKqWW03F9", "provider": "elevenlabs"},
  "spanish":  {"voice": "XrExE9yKIg1WjnnlVkGX", "language": "es"}
}
```

Voice keys: `voice` (ElevenLabs voice ID, or a premade name on OpenRouter), `provider` (`openrouter` default, or `elevenlabs`), `model` (default `elevenlabs/eleven-multilingual-v2`), `speed` (0.7–1.2), `stability` (0.5), `similarity` (0.75), `style` (0), `language` (ISO code), `seed`. See `voices.md`.

A scene:

```json
{
  "id": "reorder",                     // unique, used on the command line
  "title": "Reorder in one place",     // chapter name
  "say": "…",                          // one voice; or:
  "lines": [{"voice": "client", "say": "…"}, {"say": "…"}],
  "voice": "narrator",                 // optional voice for "say" / unnamed lines
  "setup": [ actions ],                // run before recording; each waits 700 ms (override with "wait": ms)
  "cues": [ [at, action-or-list], … ],
  "continue": true,                    // optional: start from the exact end state of the previous scene
  "shot": {"shot": "medium", "on": "css:.form"},  // optional opening framing, applied after setup (default: wide)
  "camera": "auto",                    // optional, overrides the top-level camera
  "device": "phone",                   // optional, with target.devices: a name, or ["phone", "office"]
  "tail": 0.8                          // seconds held after the last word
}
```

**Continuing a scene.** Every scene normally opens a fresh page. With `"continue": true` it picks up where the previous scene ended: app state (an open dialog included), cursor, camera, chip, tag and counter. The previous caption and annotations are cleared, then the scene's own `setup` runs, if it has one. Use it whenever two scenes are one flow, so the film never jumps back in time. It can still be recorded alone: the scenes before it are replayed first (which needs their narration, or `--draft`), so a long chain records slower. Re-record the scenes that continue from a scene you change. The first scene can't use it.

## Cues and timing

`at` is one of:
- a phrase from the narration: `"Press it"` fires as the voice starts saying it. For a multi-line scene, the phrase is looked up in all the lines joined with spaces.
- `["phrase", 2]`: the second occurrence.
- a number: seconds after the narration starts.

Each action can carry `"after": ms` to fire later than its cue (e.g. click 450 ms after the move starts). Prefer cueing to a phrase over stacking `after`s; phrases keep working when the voice speed changes.

Recording starts 0.35 s before the first word and holds `tail` seconds after the last.

## Actions

Each action is an object; the verb is its main key.

| Action | Example | Notes |
|---|---|---|
| go | `{"go": "/orders"}`, `{"go": "#pipe"}`, `{"go": "pipe"}` | Navigate the app. A bare word uses `target.navigate`. Also switches back to the app layer. |
| move | `{"move": "Reorder", "ms": 600}` | Glide the cursor to a target. |
| click | `{"click": "Reorder"}` | Click ring + real click. With no target, clicks at the cursor. |
| moveclick | `{"moveclick": "Confirm", "ms": 450}` | Move, then click when the cursor arrives. The usual way to click. |
| sign | `{"sign": "css:#sig", "ms": 1600}` | Writes a signature in the target with real pointer events (`pointerdown`, `pointermove`, `pointerup`) while the pointer follows. `ms` is the writing time. The pen comes down on the cue word; the travel before it is `move` (450). The app must listen to pointer events. |
| beside | `{"beside": {"label": "On site", "title": "Signed at the *door*", "lines": ["One", "Two"]}, "side": "right"}` | In `setup`: puts a lone phone left of centre with text on its right (`"side": "left"` mirrors it). At most 3 lines, hidden until `{"reveal": "line:0"}`, or `"show_all": true`. Captions move under the text. `{"beside": null}` clears. |
| select | `{"select": ["css:#status", "Shipped"], "ms": 450}` | Picks an option of a native `<select>`, by label or value, with two visible clicks: open the list, choose. The first click lands on the cue word, the second `ms` + 410 ms later. Never set a `<select>` with `js`: the viewer sees a value change by itself. |
| shot | `{"shot": "wide"}`, `{"shot": "medium", "on": "css:.form"}`, `{"shot": "close", "on": ["has:Total", "Save"], "ms": 1100}` | Frame the app, an area, or a detail. `"cut": true` jumps. See `camera.md`. |
| type | `{"type": ["label:Search", "Liam"], "ms": 70, "human": true}` | Types character by character (fires input events). `human` varies the rhythm. |
| press | `{"press": "Enter"}`, `{"press": "2", "show": true}` | Key event to the focused element; shows a keycap overlay unless `"show": false`. |
| zoom | `{"zoom": "has:Quantity", "scale": 1.6, "ms": 900}`, `{"zoom": [720, 400], "scale": 1.5}` | Zoom to an exact scale. Can cut text; prefer `shot`. |
| unzoom | `{"unzoom": true, "ms": 700}` | Back to full view. |
| scroll | `{"scroll": 400}`, `{"scroll": "css:.list", "by": 300}` | Smooth-scroll the main scroller or the nearest scrollable parent of a target. |
| into | `{"into": "Save and next"}` | Scroll a target into the centre. |
| cursor | `{"cursor": [900, 300]}`, `{"cursor": false}` | Place (10 ms) or hide the cursor. Use in `setup` to start where the eye should be. |
| chip | `{"chip": "after"}`, `{"chip": null}` | Top-left label naming what's on screen; use a `chips` key or literal text. |
| tag | `{"tag": "≈ 240 → 80 actions"}`, `{"tag": null}` | Top-right callout for the key number of the scene. |
| counter | `{"counter": "Clicks"}`, `{"counter": null}` | Top-right "Clicks: 0" that goes up by one on every click the film shows, so the number is always true. A `tag` replaces it. Put it last in `setup`, or setup clicks count too. |
| card | `{"card": {…}}` | Full-frame title or diagram card (below). |
| reveal | `{"reveal": "step:2"}`, `{"reveal": "stat:0"}`, `{"reveal": "big"}` | Fade in part of the current card (`line:0`: a line beside a phone). |
| image | `{"image": "media/today.png", "fit": "width", "from": 1, "to": 1.03, "ms": 6000, "oy": 300, "ty": 280}` | Still image with a slow Ken Burns move. `fit`: `contain` (default), `width`, `height`. |
| pan | `{"pan": {"to": 1.8, "tx": 600, "ty": 400, "ms": 900}}` | Re-frame the current image (zoom into a detail). |
| clip | `{"clip": "media/today.mp4", "start": 95, "rate": 1.5}` | Play a muted video clip (e.g. a recording of the old app). |
| show | `{"show": "app"}` | Switch layers: `app`, `image`, `clip`, `card`. |
| js | `{"js": "D.tag('Custom')"}` | Escape hatch: any stage JS. Return `'ok'` or `'nf:…'`. |
| wait | `{"wait": 1500}` | Setup only: pause before the next setup action. |
| lift | `{"lift": "has:1048", "scale": 2.2, "ms": 550}`, `{"lift": null}` | Raise an element out of the page while the rest blurs and dims; `null` puts it back. Fires 550 ms (its `ms`) before the cue word so it has landed on the word. |
| tilt | `{"tilt": true, "ms": 1200}`, `{"tilt": {"rx": 14, "ry": -18, "rz": 2}}`, `{"tilt": false}` | Three-quarter 3D angle on the app. Leads its cue by its `ms`. |
| type (kinetic) | `{"type": {"layout": "stack", "words": ["5 orders.", "20 clicks."], "at": [0, 600]}}` | Large display type; `swap` replaces a word or number in place. `at` is ms after the cue fires. The list form `{"type": [target, text]}` still types into a field. |
| pulse | `{"pulse": "has:Shipped"}` | 300 ms accent wash on an element that just changed. |
| camera / follow | `{"camera": "auto"}`, `{"follow": true}` | Auto zoom on or off mid-scene (`"shots"` goes back to the default); keep the cursor in view while zoomed. |
| spotlight, highlight, callout, blur, unblur | `{"spotlight": "css:.totals", "pad": 12}`, `{"callout": "Total", "text": "1 click", "side": "right"}`, `{"blur": "css:.email"}` | Effects that track the element. See `camera.md`. |
| box, circle, arrow, underline, annotate | `{"box": "has:Pool", "label": "New"}`, `{"arrow": "Icons", "from": "bottom"}`, `{"annotate": null}` | Hand-drawn annotations in the accent colour. See `camera.md`. |

Actions wait up to `target.retry_ms` for a target that isn't on screen yet, then act as soon as it appears; the recording clock never waits.

A cue's action can be a list: `["confirm", [{"shot": "wide"}, {"moveclick": "Confirm", "after": 300}]]`.

## Targets

| Form | Matches |
|---|---|
| `"Save"` | Visible button/link/tab/menu item whose text is exactly "Save", then one starting with it, then the shortest other element starting with it. Case-insensitive. |
| `"has:left message"` | First visible clickable or row containing the words. |
| `"label:Search"` | Element whose aria-label or placeholder contains the words (icon buttons, inputs). |
| `"css:tbody tr:nth-child(2) input"` | First visible match of a CSS selector. |

The first visible match wins, so a word that appears in a header and a button will often hit the header. Use `css:` or `label:` when in doubt, and always check the `check` screenshots.

## Cards

```json
{"card": {
  "title": "Logging one call today",
  "subtitle": "Six steps, twenty to fifty times a day",
  "steps": ["Open the contact", "Add the activity", "Come back"],   // reveal with step:N
  "stats": [["309", "screens audited"], ["48", "problems ranked"]], // reveal with stat:N
  "big": "× 20 to 50",                                              // reveal with big
  "image": "media/flow.svg",                                        // a diagram, shown large
  "html_file": "media/compare.html",                                // custom HTML snippet
  "show_all": true                                                  // skip reveals, show everything
}}
```

Titles accept simple HTML (`<br>`, `<b>`).

## Patterns

**Before / after in one scene**
```json
"setup": [{"image": "media/today-form.png", "fit": "width"}, {"chip": "before"}],
"cues": [
  ["fifty fields", {"pan": {"to": 1.6, "tx": 0, "ty": 300}}],
  ["The new version", [{"go": "/new"}, {"chip": "after"}, {"cursor": [700, 300]}]]
]
```

**Click through a flow**
```json
"cues": [
  ["Select two", {"moveclick": "css:tbody tr:nth-child(1) input"}],
  ["two", {"moveclick": "css:tbody tr:nth-child(2) input", "after": 500}],
  ["the actions appear", {"shot": "medium", "on": "css:[role=toolbar]"}],
  ["Clear it", [{"shot": "wide"}, {"press": "Escape", "after": 300}]]
]
```

**Counting card for a cold open**
```json
"setup": [{"card": {"title": "Logging one call today", "steps": ["Open the contact", "Add the activity", "Come back", "Update the status"]}}],
"cues": [["Open the contact", {"reveal": "step:0"}], ["Add the activity", {"reveal": "step:1"}], ["Come back", {"reveal": "step:2"}], ["Update", {"reveal": "step:3"}]]
```
