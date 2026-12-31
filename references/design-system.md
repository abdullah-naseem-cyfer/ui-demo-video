# Design system for demo videos

Rules for everything the stage draws on top of the app (cards, captions, chips, tags, highlight boxes, diagrams, charts) on a 1920×1080 canvas. They come from the installed design skills and are adapted for video. Video is harder on design than a web page: the viewer can't scroll back, reads at the narrator's pace, and often watches on a laptop at 50% size.

## Contents
- Pick a palette
- Type scale
- Spacing and safe areas
- Colour rules
- Highlights, boxes and callouts
- Anti-slop rules
- Charts and stat tiles
- Diagrams
- Motion tokens

## Pick a palette

`assets/palettes/*.json` holds 10 palettes. Each one has passed a contrast check (`python -I assets/palettes/check_contrast.py`), and each file's `_contrast` field records the ratios. Paste the whole object as the storyboard `theme`. Every key becomes a CSS variable (`--bg1`, `--card-ink`, …). `name`, `mood` and `_contrast` become harmless unused variables.

| Palette | Use for | Font / display |
|---|---|---|
| `midnight` | Default; any B2B client | Hanken Grotesk |
| `paper` | Design-led clients, redesign stories | Geist / Instrument Serif |
| `graphite` | Dev tools, dashboards, infra | Geist |
| `ocean` | Friendly SaaS, fintech, health | Manrope |
| `forest` | Sustainability, ops, "growth" | Hanken Grotesk / Fraunces |
| `sunrise` | Consumer apps, marketplaces | Outfit |
| `mono` | Executive, numbers-first | Archivo |
| `editorial` | Agencies, premium brands, long explainers | Geist / Newsreader |
| `swiss` | Bold grids, big numbers | Archivo / Archivo Black |
| `terminal` | APIs, CLIs, developer audiences | IBM Plex Sans / IBM Plex Mono |

Choose by the client's brand first, then by the app. If the app is light, a dark palette frames it best: the window stands out against a dark ground. A light palette suits a dark app, or a client whose brand is light. When the client has a brand, derive a palette from it (see `skill-bridges.md`, brand bridge) and run the checker on it.

Every font listed is open (SIL OFL) and on Google Fonts. A font only renders if the stage loads it. Today the stage loads only Hanken Grotesk, so any other `font` falls back to `system-ui` until the stage loads the family named in the theme.

## Type scale (1920×1080)

Sizes are CSS px on the 1920 canvas. Halve them to picture a laptop at 50% size; nothing should drop below about 15px there.

| Role | Size / line-height | Weight | Colour | Limits |
|---|---|---|---|---|
| Card title | 88px / 1.05, tracking −0.02em | display 400 (serif) or 600 (sans) | `card-ink` | ≤ 2 lines, ≤ 42 characters |
| Card subtitle | 34px / 1.3 | 400 | `card-soft` | 1 line |
| Step row | 44px / 1.25; number in `card-hi` | 400 | `card-ink` | ≤ 6 rows per card |
| Stat numeral | 112–128px / 1 | as the title (650–700) | `card-hi` | ≤ 3 per card |
| Stat label | 26px | 400 | `card-soft` | sentence case, no trailing colon |
| Big / alert figure | 128–144px | 650–700 | `alert` | one per card |
| Caption | 30–32px / 1.3 on `rgba(7,20,36,.82)` | 400 | `#fff` | 1 line, ≤ 64 characters (72 is the hard cap) |
| Chip (top left) | 20px | 600 | `#fff` on `accent` or the chip colour | 1–2 words |
| Tag (top right) | 26px / 1.2 | 600 | dark on white | one number per scene |
| Diagram (1600 viewBox) | title 48 · node 26/600 · sublabel 18 mono · edge label 15 mono caps | — | see Diagrams | edge label ≤ 14 characters |

- **Pairings** (all open): Geist + Geist Mono (product, dev); Hanken Grotesk alone (neutral default); Geist + Instrument Serif, or Newsreader for titles (editorial); Hanken Grotesk + Fraunces (warm); Archivo + Archivo Black (Swiss); IBM Plex Sans + Plex Mono (terminal). At most two families plus one mono.
- **Banned as a default:** Inter, Roboto, Arial, Open Sans. Generic serifs (Times, Georgia) are banned too. Use a serif only for card titles, never inside diagrams' node labels or charts.
- **Mono only for real technical content:** keys, URLs, field types, numbers in columns. Never use it as a "techy" costume.
- Tabular figures wherever a number counts or changes, so it doesn't jitter.
- Body text is never pure `#000`. Every palette uses an off-black or an off-white.

## Spacing and safe areas

- **Base unit 8px** for stage overlays. Diagram geometry sits on **4px**.
- **Title-safe area:** keep text inside 96px left/right and 64px top. The bottom **120px** belongs to captions; nothing important goes there (a card's last row, a diagram's legend, a zoom target). This follows the same logic as's rule that the legend strip is reserved.
- **Cards:** 110px top/bottom and 130px side padding (the current stage values). Leave 48px between a title and the content, and 24px between rows. Put more space above a heading than below it.
- **Macro-whitespace**: content should fill at most about 60% of a card's area. If a card feels full, it has two ideas, so split it.
- **App window:** 1536×960 centred on the canvas, with a radius of 14–16px and one soft, offset shadow (`0 30px 80px rgba(0,0,0,.35)`). No hard 1px grey border; at most a `rgba(255,255,255,.08)` hairline. The "double bezel" (a 6–8px outer shell at `rgba(255,255,255,.05)` with a radius 8px larger than the window) is optional polish for the `editorial` and `midnight` palettes.

## Colour rules

1. **One accent, used sparingly**. `accent` marks 1–2 things per frame: the focal diagram node, the click ring, the "after" chip. If four things are accented, nothing is.
2. **Before is muted, after is accent.** "Today" material gets a slate chip (`#5b6b7f`-ish), diagram nodes at 55% opacity and `card-soft` strokes. The new design gets `accent`. Never the reverse, and never red for "before" (red means error).
3. **`alert` is for the problem number only** (the "× 20 to 50" pain figure). It is not a second accent.
4. **`annot` is the annotation colour**: highlight boxes, arrows and callouts drawn over the app. Pick a hue distinct from `accent` that clears 3:1 against a white UI, because most apps are light. `annot-ink` is the text colour on an `annot` fill.
5. **Contrast (WCAG 2.x)**: body-size text needs at least 4.5:1, text 24px and up (or 18.7px bold) needs 3:1, and essential marks (strokes, arrows, rings) need 3:1 against what is next to them. Blend translucent fills before measuring them. `check_contrast.py` runs exactly these checks.
6. **No rainbow.** If a brand ships 8 colours, keep 3 (ground, ink, accent) and turn the rest into muted variants.
7. **Light grounds are warm off-white**, not `#fff` (`#f4f1ea`, `#fdfbf7`, `#f4f4f0`). Dark grounds are off-black, not `#000`.
8. **Avoid AI purple and blue glow unless it is the client's brand**. If the brand is purple, keep the purple and execute it with intent.

## Highlights, boxes and callouts

- **Box:** a 3px `annot` stroke with radius equal to the target's radius plus 4px, offset 6–8px outside the element. Draw it on over 400ms with `--ease-out`, hold it while the voice talks about the element, and fade it out over 250ms.
- **Spotlight:** dim everything except the target to 40% (an `rgba(0,0,0,.55)` scrim on dark palettes, `rgba(255,255,255,.6)` on light ones) with a 12px feathered edge. Use it at most once per scene.
- **At most 2 highlights on screen at once**.
- **Callout label:** 22px 600 `annot-ink` on an `annot` fill, padding 8×14, radius 8. Connect it to the box with an orthogonal leader line, never a diagonal.
- **No glow, no pulse loops, no thick coloured left borders**.

## Anti-slop rules (what makes AI visuals look cheap)

From,,,,:

- Purple-to-blue gradients, mesh blobs, neon glows and gradient text. Get emphasis from size and weight instead.
- Three identical cards in a row, or the "big number, small label, three supporting stats" template used as decoration. A stat card must carry the scene's real evidence.
- Eyebrow labels above every title. **Banned on title cards**. The only exception is a diagram's type tag, a small mono caps label, which keeps.
- Section numbers (01/02/03) when the order means nothing.
- Emoji or unicode symbols in place of icons. Use a real icon set with one stroke weight (Phosphor or Radix), or none.
- Fake-perfect numbers (`99.99%`, `50%`) and placeholder names (Acme, John Doe, Lorem). Use real numbers from the app, or believable ones like `47.2%`. Captions show digits; the narration spells them out.
- AI copy words on cards: elevate, seamless, unleash, next-gen, game-changer, delve. See `script-writing.md`.
- Harsh black drop shadows, generic 1px grey borders, and blur used as decoration.
- `linear` or default `ease-in-out` motion, bounce, elastic, shake and particles.
- More than one accent, or the accent on more than two things.
- Any wide shot of unreadable UI lasting more than about 1s. Zoom in, or cut.

## Charts and stat tiles (from dataviz)

- **Pick the form before the colour**. One current value is a **stat tile**. A few headline numbers make a **KPI row** of at most 4 tiles. The single number a scene proves is the **hero figure**: at least 48px (128px on a card), in the sans, exactly one per view.
- **Stat tile contract**: `label` in sentence case, `value` auto-compacted (1,284 / 12.9K / $4.2M), optional `delta` (signed, against a named period, coloured by direction × whether up is good), and an optional 12-point sparkline in the muted hue with the current point in `accent`.
- **Bars start at a baseline and have linear widths.** Never scale bars by square root or log to fit a label; move the label instead. Use 4px rounded data ends and a 2px gap between bars. `assets/diagram-templates/funnel-kpi.svg` follows this.
- **One axis.** Never use a dual y-axis; use two charts.
- **Categorical colours in a fixed order**, at most 3 series on a demo card (the all-pairs-safe count). A 4th series folds into "Other". Sequential data uses one hue from light to dark; diverging data uses two hues with a grey midpoint.
- **Text uses text colours**, never the series colour. Label series directly; add a legend only for 2 or more series that can't be labelled directly.
- **Status colours** (good, warning, critical) are reserved and always come with an icon or a word.
- **Validate any new categorical set** with dataviz's `scripts/validate_palette.js` on the card colour as the surface. Don't eyeball it.
- In a video there is no hover, so the axis and direct labels have to carry the data. Reveal bars in data order, not all at once.

## Diagrams (from diagram-design)

- **At most 9 nodes, 12 edges, 2 accent nodes and 2 callouts.** Above that, split into an overview plus a detail card. On a video card, aim for **at most 7 nodes**, the "simplified" detail level: the viewer gets about 8 seconds.
- **Node shapes:** a rounded rect (radius 8) for a step, a pill (radius = height/2) for start and end, a diamond for a decision, a dashed rect (`6 4`) for an external or optional thing. Treatments: focal = `accent` at 18% fill with an `accent` stroke of 2.5; normal = `card-ink` at 5% fill with a `card-soft` stroke of 1.5; before = 55% opacity.
- **Edges are orthogonal only**, with rounded elbows of r=8 and no diagonals. They leave and enter perpendicular to the box edge. Parallel routes stay at least 12px apart, and an edge never passes behind a box it doesn't connect. Draw arrows before boxes.
- **Edge labels:** mono caps, at most 14 characters, on an opaque mask with a 6–10px gap from the stroke. Beside vertical segments, never on the line. If the relationship is obvious, drop the label (and often the line).
- **Legend:** only when shape or colour encodes something the labels don't say. Put it in a reserved bottom strip, which on video means above the caption zone.
- **Accessible SVG:** `role="img"`, `<title id="<slug>-title">` and `<desc id="<slug>-desc">`.
- **Ids for animation:** nodes `#n-<id>`, edges `#e-<from>-<to>`, the headline number `#delta`. Every element gets `data-step="N"`, and edge paths get `pathLength="1"`, so a draw-on is just `stroke-dasharray:1; stroke-dashoffset:1→0`.
- **Theme-aware SVG:** write colours as `var(--card-ink, <fallback>)` inside the SVG's `<style>`. Inlined, the SVG follows the storyboard theme; loaded as an image, it shows the midnight fallbacks. The templates in `assets/diagram-templates/` work this way.
- **Static first:** a diagram must make sense with no animation. Motion only shows order.

## Motion tokens

```css
--ease-out:    cubic-bezier(0.16, 1, 0.3, 1);   /* entrances, reveals, highlights */
--ease-camera: cubic-bezier(0.65, 0, 0.35, 1);  /* camera and cursor: accelerate and settle */
```

Durations are in `craft.md`, "Motion values". Animate transform and opacity only.
