# Polish: motion, pacing and the review checklist

A demo looks professional when the viewer never has to search the screen. Every rule here serves that: the eye should always know where to look.

## Motion

- **The cursor never teleports on camera.** Place it in `setup` with `{"cursor": [x, y]}` near where the first action happens; after that, only `move` / `moveclick`.
- **Move, then click.** `moveclick` (or `move` then `click` 450–600 ms later). A click without a visible approach looks like a glitch.
- **Speed:** 400–650 ms per move. Long trips (across the screen) up to 800 ms. Several quick moves in a row read as frantic; cut actions instead.
- **Zoom with purpose:** zoom when the thing being discussed is smaller than about a fifth of the frame. Scale 1.4–1.8 for a panel, up to 2.2 for a single control. Never zoom past where text stays crisp.
- **Unzoom before travelling.** Moving the cursor to something outside the zoomed area means `unzoom` first (600–900 ms), then move.
- **Auto camera for flows:** `"camera": "auto"` zooms in on each click and typed field and drifts out when idle, so a click-through needs no zoom cues. Keep manual `zoom` for a held detail shot; don't mix both in the same moment. See `camera.md`.
- **One pointer at a time:** spotlight, callout, box or arrow, never two at once. The stage enforces it (a new annotation fades the previous one unless `"keep": true`); still clear it (`{"annotate": null}`) when the voice moves on, so the frame breathes.
- **Circle = a clean ring by default.** Use `"style": "sketch"` only for an informal, reviewer-marking tone, and never on a client video's money shot.
- **Never still, never busy (v3):** drift is on by default; turn it off (`camera.drift: false`) only for a dense table the viewer must read. One hero moment per film gets the `lift`; the establishing shot gets the `tilt`; numbers that change get a kinetic `swap`. State changes get a `pulse`, not a circle. See `motion-v3.md`.
- **Camera budget:** three focus moves per scene (`max_moves`). If a scene needs more, it has two ideas; split it. Pick `intensity`: `subtle` for dense dashboards, `moderate` by default, `strong` for a single control.
- **Frame it:** `"frame": "browser"` with a `url_label` reads as a real product; `"phone"` for mobile viewports. Use `"scale": 2` and `"fps": 60` for the final take.
- **Let things land.** After a click that opens something, give it a beat (cue the next action to the next phrase, not the same word).

## Layers and labels

- **Chips** say which version is on screen ("Today", "Proposal", "New design"). Set the chip whenever the source changes, and clear it on title cards.
- **Tags** (top right) hold the one number a scene proves ("6 steps → 2"). One per scene, cleared at the next scene.
- **Cards** for the cold open, section breaks, diagrams and the close. Keep a card on screen for at least 3 seconds; reveal items as the voice names them.
- **Stills and clips** of the old app get a slow move (`from` 1 → `to` 1.03 over 5–7 s) so they don't look frozen; use `pan` to point at a detail when the voice names it.

## Pacing

- 2–4 minutes total; 15–45 seconds per scene. If a scene runs past a minute, it has two ideas; split it.
- No dead air: if the screen is changing, the voice should be explaining why; if the voice is talking, something on screen should relate to it.
- Hold 0.8 s at the end of each scene (`tail`) so cuts don't feel abrupt; the join adds fades at the very start and end.

## Captions

- Captions are built from the narration, split at sentences and long-clause commas, up to ~72 characters. Use `display` so they show digits and correct brand spelling.
- Auto camera keeps targets above the caption band, and the caption jumps to the top when it would still cover the target. Check the sheet anyway.
- Captions are max 2 lines of about 42 characters. Karaoke (per-word highlight) suits tutorials and social cuts; skip it for calm client walkthroughs.

## Review checklist (run on every contact sheet)

Open `.demo-work/<name>/sheets/<scene>.png` for each scene and check:

1. Is the thing the voice is talking about visible, and is it the focus (zoomed or under the cursor) at that moment?
2. Did every click visibly land on the intended control (ring on the right element, the expected panel or menu open next)?
3. Is anything important cut off by the zoom or hidden behind the caption? (Chips and tags now live above the frame.) Does any annotation stroke cross text?
4. Is the right chip showing for the version on screen?
5. Any real emails, names or phone numbers that should be blurred (`{"blur": "css:…"}`)? Any dev UI, "needs backend" notes, real customer data, error toasts or loading spinners in frame?
6. Do the captions read cleanly (digits, names, no odd breaks)?
7. Is the first frame of each scene a sensible starting point (not mid-transition)?
8. On cards: do the items appear in time with the voice, and is the text big enough to read on a laptop?

Fix the storyboard and re-record just the affected scenes. Then `join` again and spot-check the final MP4 at a few chapter boundaries.
