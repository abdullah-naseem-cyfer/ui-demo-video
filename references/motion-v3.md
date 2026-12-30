# Motion v3: drift, lift, tilt, kinetic type, pulse

**Read this first.** Everything here is optional seasoning, off by default. A demo's job is to let the viewer read the
UI; each of these effects pulls the eye away from it. Use at most one or two in a film, on the single moment the story
turns on, and never on a scene whose point is something the viewer has to read (a panel opening, a value changing).
The review gate fails a storyboard that uses more than two. When unsure, leave it out: flat and readable is the
professional default.

The v3 stage verbs. All of them run on `requestAnimationFrame`, `performance.now`, CSS or Web Animations, so a
frame-stepped (virtual clock) recording renders them exactly. Plug-ins: `scripts/stage/space.js`, `lift.js`,
`type.js`, `motion.css`; the drift lives in the camera loop in `stage.html`.

## Optional: a shot that is never still

- **Drift** (off by default; `"camera": {"drift": true}` turns it on): while the camera rests it pans on a slow sine (peak speed `camera.drift` frame widths
  per second, `true` = `0.04`) and breathes its zoom by 1–2%. It fades in over about 0.4 s at rest and out during a
  move, so it never fights the spring. It never sweeps edge to edge (amplitude ≤ 28% of the room) and never pushes the
  focused element out of view. A scene starts already drifting, so a hard cut lands on motion.
  `0.02` is gentler, `0.06` livelier. Drift makes small UI text harder to read; prefer it on cards and diagrams.
- **Window float** (with drift): the whole device frame floats a few px.
- **Card breathe** (always on): full-screen cards, kinetic type and diagrams creep their scale slowly (max ~2.8%), so a
  card held under the voice never reads as a frozen frame. The app itself stays still unless drift is on.
- **Parallax**: the canvas background follows the plane at 0.3×, its colour blobs at 0.6×.
- **Grain**: static noise at 9% overlay on the canvas background, cards and kinetic-type fields only. It dithers
  gradient banding. Never over the UI.

## Lift: the hero shot

```json
{"lift": "css:tbody tr.sel", "scale": 2.2, "ms": 550}
{"lift": "css:#bulk", "width": 0.5, "y": 0.62}
{"lift": null, "ms": 450}
```

A live copy of the target (computed styles inlined, the app's fonts copied in) is laid exactly over the original,
then springs to frame centre at ≥ 45% of the frame width (`scale` × its on-screen size, or `width` as a fraction of
the frame; capped at 90% width / 80% height). It gets a growing two-layer shadow; the page behind blurs to 6 px, dims
to 55% and recedes 3%. Cursor, lower third and chips hide while lifted. A `css:` target lifts every visible match as
one rounded card (the five selected rows). The copy re-renders when the app changes (status flips show on the lifted
rows, with a soft wash), and follows rows by `data-id` when the selector stops matching (a cleared selection).
`{"lift": null}` lands it back on where the original is now, dissolving over the last 30% of travel. Any new layer
(card, image, clip) drops a lift instantly. Use it once or twice per film, on the moment the voice calls the payoff.

## Tilt: the house angle

```json
{"tilt": "establish"}
{"tilt": true, "ms": 1200}
{"tilt": {"rx": 6, "ry": -13, "rz": 1.2, "scale": 1.16, "tx": -30, "ty": 10}}
{"tilt": null}
```

One gentle three-quarter angle of the whole browser frame (perspective 1600 px), driven by a critically damped
spring, with a depth shade on the far (top-left) side and a deeper frame shadow. `establish` opens already tilted and
pushes in slowly (1%/s, max 8%) for an establishing shot; `{"tilt": null}` flattens in 1.2 s, ready for the first
click. The cursor, chip, tag and lower third are hidden while tilted. Keep one angle per film and use it at most twice.

## Kinetic type

```json
{"type": {"layout": "stack", "words": ["5 orders.", "20 clicks.", "Every *morning*."], "at": [0, 700, 1400]}}
{"type": {"layout": "swap", "words": ["20", "4"], "at": [0, 1600], "after": "clicks", "kicker": "Five orders"}}
{"type": null}
```

Full canvas on the theme's card colour, display font at weight 750, 84–150 px (`size` overrides), no pill. `stack`:
each line rises from a mask at its `at` (ms after the cue), so it lands on that frame. `swap`: one slot, the old word
leaves upward (160 ms, 3 px blur bridge) and the new one rises (260 ms); numbers count (650 ms, `count: false` to
disable). `*word*` takes the highlight colour. `align: "left" | "center"`, `bg: false` puts type over what is behind.
`{"kinetic": {...}}` is the same verb (the `type` verb with a `[target, text]` list still types into a field).

## Pulse

```json
{"pulse": "css:.pill"}
{"pulse": "css:.card", "watch": true}
{"pulse": null}
```

A 600 ms accent wash with a hairline ring on an element that just changed (every match of a `css:` target, 60 ms
apart). `watch: true` pulses whatever changes inside the region from then on (text or class), so a status flip is
seen at full speed; `{"pulse": null}` stops watching. On a lifted element the pulse lands on the lifted copy.

## Clean frame

- `"captions": "soft"` (top level): no caption pixels in the master; the SRT and a muxed subtitle track carry them
  (off by default in players), and the camera stops reserving a caption band. Burned captions stay the default, since
  most viewers watch a client demo with the sound low or off.
- The cursor fades after 1.2 s without an action and comes back with the next move (`{"cursor_idle": 0}` keeps it).
- Card titles and stat numbers are weight 650–700.
- Chip and tag share the top margin: the tag drops below the chip if they would touch. A lower third rises above the
  caption if they would overlap.
- `zoom` frames the element in context: it centres on the largest ancestor that fits at that scale (a whole form card,
  not a clipped corner of it) and re-measures 380 ms later, after a navigation or re-render.
