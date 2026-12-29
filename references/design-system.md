# Design system for demo videos

Rules for everything the stage draws on top of the app (cards, captions, chips, tags, highlight boxes, diagrams, charts) on a 1920×1080 canvas. They come from the installed design skills and are adapted for video. Video is harder on design than a web page: the viewer can't scroll back, reads at the narrator's pace, and often watches on a laptop at 50% size. Each rule names its source in brackets:
[dd] diagram-design, [dv] dataviz, [hevd] high-end-visual-design, [dtf] design-taste-frontend, [min] minimalist-ui, [ibu] industrial-brutalist-ui, [imp] impeccable, [vid] video, [bk] brandkit, [st] stitch-design-taste / gpt-taste.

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
| `editorial` | Agencies, premium brands, long explainers [hevd, min] | Geist / Newsreader |
| `swiss` | Bold grids, big numbers [ibu] | Archivo / Archivo Black |
| `terminal` | APIs, CLIs, developer audiences [ibu, dd] | IBM Plex Sans / IBM Plex Mono |

Choose by the client's brand first, then by the app. If the app is light, a dark palette frames it best: the window stands out against a dark ground. A light palette suits a dark app, or a client whose brand is light. When the client has a brand, derive a palette from it (see `skill-bridges.md`, brand bridge) and run the checker on it.

Every font listed is open (SIL OFL) and on Google Fonts. A font only renders if the stage loads it. Today the stage loads only Hanken Grotesk, so any other `font` falls back to `system-ui` until the stage loads the family named in the theme.

## Type scale (1920×1080)

Sizes are CSS px on the 1920 canvas. Halve them to picture a laptop at 50% size; nothing should drop below about 15px there [vid: body ≥ 20px at 1080p].

| Role | Size / line-height | Weight | Colour | Limits |
|---|---|---|---|---|
| Card title | 88px / 1.05, tracking −0.02em | display 400 (serif) or 600 (sans) | `card-ink` | ≤ 2 lines, ≤ 42 characters [st: H1 never past 2–3 lines] |
| Card subtitle | 34px / 1.3 | 400 | `card-soft` | 1 line |
| Step row | 44px / 1.25; number in `card-hi` | 400 | `card-ink` | ≤ 6 rows per card |
| Stat numeral | 112–128px / 1 | 300 or 600 | `card-hi` | ≤ 4 per card; **proportional figures** [dv] |
| Stat label | 26px | 400 | `card-soft` | sentence case, no trailing colon [dv] |
| Big / alert figure | 128–144px | 300 | `alert` | one per card [dv: exactly one hero figure per view] |
| Caption | 30–32px / 1.3 on `rgba(7,20,36,.82)` | 400 | `#fff` | 1 line, ≤ 64 characters (72 is the hard cap) |
| Chip (top left) | 20px | 600 | `#fff` on `accent` or the chip colour | 1–2 words |
| Tag (top right) | 26px / 1.2 | 600 | dark on white | one number per scene |
| Diagram (1600 viewBox) | title 48 · node 26/600 · sublabel 18 mono · edge label 15 mono caps | — | see Diagrams | edge label ≤ 14 characters [dd] |

- **Pairings** (all open): Geist + Geist Mono (product, dev) [st, dd]; Hanken Grotesk alone (neutral default); Geist + Instrument Serif, or Newsreader for titles (editorial) [dd, min]; Hanken Grotesk + Fraunces (warm) [st]; Archivo + Archivo Black (Swiss) [ibu]; IBM Plex Sans + Plex Mono (terminal) [ibu]. At most two families plus one mono [dd: ≤ 3 families].
- **Banned as a default:** Inter, Roboto, Arial, Open Sans [hevd, dtf, st, min]. Generic serifs (Times, Georgia) are banned too [st]. Use a serif only for card titles, never inside diagrams' node labels or charts [dd, st].
- **Mono only for real technical content:** keys, URLs, field types, numbers in columns. Never use it as a "techy" costume [dd, imp].
- Use `tabular-nums` only where numbers line up in a column (step numbers). Stand-alone big numbers use proportional figures, because tabular figures make `121` look loose [dv]. *Note: `stage.html` sets tabular-nums on stat numerals; that should switch.*
- Body text is never pure `#000` [min, dtf]. Every palette uses an off-black or an off-white.

## Spacing and safe areas

- **Base unit 8px** for stage overlays. Diagram geometry sits on **4px** [dd].
- **Title-safe area:** keep text inside 96px left/right and 64px top. The bottom **120px** belongs to captions; nothing important goes there (a card's last row, a diagram's legend, a zoom target). This follows the same logic as [dd]'s rule that the legend strip is reserved.
- **Cards:** 110px top/bottom and 130px side padding (the current stage values). Leave 48px between a title and the content, and 24px between rows. Put more space above a heading than below it [imp].
- **Macro-whitespace** [hevd, min]: content should fill at most about 60% of a card's area. If a card feels full, it has two ideas, so split it.
- **App window:** 1536×960 centred on the canvas, with a radius of 14–16px and one soft, offset shadow (`0 30px 80px rgba(0,0,0,.35)`). No hard 1px grey border; at most a `rgba(255,255,255,.08)` hairline [hevd]. The "double bezel" (a 6–8px outer shell at `rgba(255,255,255,.05)` with a radius 8px larger than the window) is optional polish for the `editorial` and `midnight` palettes [hevd].

## Colour rules

1. **One accent, used sparingly** [dd focal rule, bk, ibu]. `accent` marks 1–2 things per frame: the focal diagram node, the click ring, the "after" chip. If four things are accented, nothing is.
2. **Before is muted, after is accent.** "Today" material gets a slate chip (`#5b6b7f`-ish), diagram nodes at 55% opacity and `card-soft` strokes. The new design gets `accent`. Never the reverse, and never red for "before" (red means error) [dd node treatments, dv status rule].
3. **`alert` is for the problem number only** (the "× 20 to 50" pain figure). It is not a second accent [dd: one accent].
4. **`annot` is the annotation colour**: highlight boxes, arrows and callouts drawn over the app. Pick a hue distinct from `accent` that clears 3:1 against a white UI, because most apps are light. `annot-ink` is the text colour on an `annot` fill.
5. **Contrast (WCAG 2.x)** [dd contrast contract, imp]: body-size text needs at least 4.5:1, text 24px and up (or 18.7px bold) needs 3:1, and essential marks (strokes, arrows, rings) need 3:1 against what is next to them. Blend translucent fills before measuring them. `check_contrast.py` runs exactly these checks.
6. **No rainbow.** If a brand ships 8 colours, keep 3 (ground, ink, accent) and turn the rest into muted variants [dd, bk].
7. **Light grounds are warm off-white**, not `#fff` (`#f4f1ea`, `#fdfbf7`, `#f4f4f0`) [dd, min, ibu]. Dark grounds are off-black, not `#000` [dtf, ibu].
8. **Avoid AI purple and blue glow unless it is the client's brand** [dtf "Lila rule", bk]. If the brand is purple, keep the purple and execute it with intent.

## Highlights, boxes and callouts

- **Box:** a 3px `annot` stroke with radius equal to the target's radius plus 4px, offset 6–8px outside the element. Draw it on over 400ms with `--ease-out`, hold it while the voice talks about the element, and fade it out over 250ms.
- **Spotlight:** dim everything except the target to 40% (an `rgba(0,0,0,.55)` scrim on dark palettes, `rgba(255,255,255,.6)` on light ones) with a 12px feathered edge. Use it at most once per scene.
- **At most 2 highlights on screen at once** [dd: ≤ 2 annotation callouts, ≤ 2 simultaneous motion items].
- **Callout label:** 22px 600 `annot-ink` on an `annot` fill, padding 8×14, radius 8. Connect it to the box with an orthogonal leader line, never a diagonal [dd connector rule 1].
- **No glow, no pulse loops, no thick coloured left borders** [dtf 9.A, imp craft floor].

## Anti-slop rules (what makes AI visuals look cheap)

From [dtf §9], [hevd §2], [imp craft floor], [bk anti-generic], [min §2]:

- Purple-to-blue gradients, mesh blobs, neon glows and gradient text. Get emphasis from size and weight instead [imp].
- Three identical cards in a row, or the "big number, small label, three supporting stats" template used as decoration. A stat card must carry the scene's real evidence [imp, dtf].
- Eyebrow labels above every title. **Banned on title cards** [imp]. The only exception is a diagram's type tag, a small mono caps label, which [dd] keeps.
- Section numbers (01/02/03) when the order means nothing [imp].
- Emoji or unicode symbols in place of icons. Use a real icon set with one stroke weight (Phosphor or Radix), or none [min, imp].
- Fake-perfect numbers (`99.99%`, `50%`) and placeholder names (Acme, John Doe, Lorem). Use real numbers from the app, or believable ones like `47.2%` [dtf 9.D, min]. Captions show digits; the narration spells them out.
- AI copy words on cards: elevate, seamless, unleash, next-gen, game-changer, delve [min]. See `script-writing.md`.
- Harsh black drop shadows, generic 1px grey borders, and blur used as decoration [hevd, min, imp].
- `linear` or default `ease-in-out` motion, bounce, elastic, shake and particles [hevd, dd, imp].
- More than one accent, or the accent on more than two things [dd].
- Any wide shot of unreadable UI lasting more than about 1s. Zoom in, or cut [vid].

## Charts and stat tiles (from dataviz)

- **Pick the form before the colour** [dv]. One current value is a **stat tile**. A few headline numbers make a **KPI row** of at most 4 tiles. The single number a scene proves is the **hero figure**: at least 48px (128px on a card), in the sans, exactly one per view.
- **Stat tile contract** [dv]: `label` in sentence case, `value` auto-compacted (1,284 / 12.9K / $4.2M), optional `delta` (signed, against a named period, coloured by direction × whether up is good), and an optional 12-point sparkline in the muted hue with the current point in `accent`.
- **Bars start at a baseline and have linear widths.** Never scale bars by square root or log to fit a label; move the label instead. Use 4px rounded data ends and a 2px gap between bars [dv]. `assets/diagram-templates/funnel-kpi.svg` follows this.
- **One axis.** Never use a dual y-axis; use two charts [dv #1 mistake].
- **Categorical colours in a fixed order**, at most 3 series on a demo card (the all-pairs-safe count). A 4th series folds into "Other" [dv]. Sequential data uses one hue from light to dark; diverging data uses two hues with a grey midpoint.
- **Text uses text colours**, never the series colour. Label series directly; add a legend only for 2 or more series that can't be labelled directly [dv].
- **Status colours** (good, warning, critical) are reserved and always come with an icon or a word [dv].
- **Validate any new categorical set** with dataviz's `scripts/validate_palette.js` on the card colour as the surface. Don't eyeball it [dv].
- In a video there is no hover, so the axis and direct labels have to carry the data. Reveal bars in data order, not all at once.

## Diagrams (from diagram-design)

- **At most 9 nodes, 12 edges, 2 accent nodes and 2 callouts.** Above that, split into an overview plus a detail card [dd §7]. On a video card, aim for **at most 7 nodes**, the "simplified" detail level: the viewer gets about 8 seconds.
- **Node shapes:** a rounded rect (radius 8) for a step, a pill (radius = height/2) for start and end, a diamond for a decision, a dashed rect (`6 4`) for an external or optional thing. Treatments [dd style guide]: focal = `accent` at 18% fill with an `accent` stroke of 2.5; normal = `card-ink` at 5% fill with a `card-soft` stroke of 1.5; before = 55% opacity.
- **Edges are orthogonal only**, with rounded elbows of r=8 and no diagonals. They leave and enter perpendicular to the box edge. Parallel routes stay at least 12px apart, and an edge never passes behind a box it doesn't connect [dd §6 rules 1, 3, 5]. Draw arrows before boxes.
- **Edge labels:** mono caps, at most 14 characters, on an opaque mask with a 6–10px gap from the stroke. Beside vertical segments, never on the line [dd rule 2]. If the relationship is obvious, drop the label (and often the line) [dd: "the highest-quality move is usually deletion"].
- **Legend:** only when shape or colour encodes something the labels don't say. Put it in a reserved bottom strip, which on video means above the caption zone [dd].
- **Accessible SVG:** `role="img"`, `<title id="<slug>-title">` and `<desc id="<slug>-desc">` [dd §12].
- **Ids for animation:** nodes `#n-<id>`, edges `#e-<from>-<to>`, the headline number `#delta`. Every element gets `data-step="N"`, and edge paths get `pathLength="1"`, so a draw-on is just `stroke-dasharray:1; stroke-dashoffset:1→0`.
- **Theme-aware SVG:** write colours as `var(--card-ink, <fallback>)` inside the SVG's `<style>`. Inlined, the SVG follows the storyboard theme; loaded as an image, it shows the midnight fallbacks. The templates in `assets/diagram-templates/` work this way.
- **Static first:** a diagram must make sense with no animation. Motion only shows order [dd animation].

## Motion tokens

```css
--ease-out:    cubic-bezier(0.16, 1, 0.3, 1);   /* entrances, reveals, highlight draw-on [imp, min] */
--ease-camera: cubic-bezier(0.65, 0, 0.35, 1);  /* zoom, pan, cursor glides: accelerate and settle */
--ease-drawer: cubic-bezier(0.32, 0.72, 0, 1);  /* card slide or scale transitions [hevd] */
--ease-dd:     cubic-bezier(0.2, 0.8, 0.2, 1);  /* diagram reveal steps [dd] */
--t-fast: 160ms;  --t-step: 480ms;  --t-hold: 720ms;   /* [dd] one clock */
```

| Motion | Duration | Notes |
|---|---|---|
| Feedback (click ring, key cap) | 100–200ms | [imp] |
| State change (chip, tag, caption swap) | 200–350ms | |
| Highlight box draw-on | 400ms; exit 250ms | Exits run at about 60–70% of the entrance time [imp] |
| Card element reveal (step, stat, node) | 480ms, rise of 8–12px or less | Opacity and transform only [dd, hevd, min] |
| Edge draw-on | 480ms each; at most 2 at once | [dd: ≤ 2 simultaneous] |
| Cursor glide | 400–650ms, up to 800ms across the screen | `polish.md` |
| Zoom / unzoom | 700–900ms | `--ease-camera` |
| Scene-to-scene transition | 400–600ms crossfade or a scale of 0.98 → 1 | One style for the whole video [imp: one authored moment] |
| Card hold | at least 3s | `polish.md` |

- Tie every reveal to a word in the narration, never to a timer. A caption should settle at least 0.4s before the click it describes [vid].
- Animate only transform and opacity. Never animate layout, the viewBox, connector routes or semantic text [hevd, dd].
- No bounce, elastic, shake, glow, particles, parallax or indefinite blinking [dd, imp, hevd].
- Have one "authored" motion moment per video, such as the diagram drawing itself or the before/after wipe. Don't give every element the same entrance [imp].
