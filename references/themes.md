# Themes, brand and cards

The look of a video comes from the storyboard's `theme` object and the cards you put in scenes. Pick a preset, add a logo, and use one card layout per idea.

## Contents
- Presets
- Overrides and CSS variables
- Canvas background
- Brand: logo and lower third
- Card layouts
- Reveals and count-up
- Design rules

## Presets

```json
"theme": {"preset": "paper"}
"theme": {"preset": "brand", "accent": "#7c3aed", "brand_dark": "#1e1033"}
```

| Preset | Use it for | Palette | Type | Default background |
|---|---|---|---|---|
| `midnight` (default) | Product tours, SaaS, anything technical | Deep navy, teal accent, sky-blue highlights | Hanken Grotesk | radial gradient |
| `paper` | Executive, editorial, consulting, "calm" clients | Warm off-white, ink text, rust accent | Fraunces headings, Inter body | soft light gradient |
| `graphite` | Developer tools, dark-mode apps, neutral brands | Charcoal, indigo accent, lime annotations | Inter | static mesh |
| `ocean` | Fintech, health, data products | Deep teal/blue, cyan highlights | Hanken + Inter | slow aurora |
| `forest` | Sustainability, people/HR, "growth" stories | Deep green, lime highlights | Fraunces headings, Hanken body | static mesh |
| `sunrise` | Consumer, marketing, launches, warm brands | Coral to plum, peach highlights | Fraunces headings, Hanken body | slow aurora |
| `mono` | Design-led brands, Swiss minimal, print-like | White, black type, one red accent | Inter | solid white |
| `brand` | Match a client's brand from one colour | Derived from `accent` (+ `brand_dark`) | Hanken Grotesk | slow aurora in brand colours |

Every preset passes WCAG AA (4.5:1) for card text, secondary text, highlights, captions, white chip text on `accent`, and `annot-ink` on `annot`. `brand` enforces this automatically: it darkens `accent` until white text reads on it and lightens highlights until they read on the card.

## Overrides and CSS variables

Any key next to `preset` overrides it: `{"preset": "paper", "accent": "#0f766e"}`. Every string key becomes a CSS variable on the stage:

| Variable | Meaning |
|---|---|
| `bg1` `bg2` `bg3` | Canvas gradient stops |
| `accent` | Click ring, chips, card glow, compare/agenda highlight. Keep white text readable on it |
| `card` `card-ink` `card-soft` `card-hi` `alert` | Card surface, text, secondary text, highlight, warning |
| `annot` `annot-ink` | Highlight/annotation colour (boxes, circles, arrows, markers drawn over the app) and text on it |
| `font` `font-display` | Body and heading font stacks (Inter, Fraunces, Hanken Grotesk are loaded) |
| `cap-bg` `cap-ink` | Caption pill background and text |
| `frame-shadow` | Shadow around the app window |
| `glow` | Strength of the accent glow on cards, e.g. `"20%"` (`"0%"` for flat) |

## Canvas background

The canvas is the area behind the app window. Each preset has a default; override with `background`:

```json
"theme": {"preset": "midnight", "background": {"type": "animated-gradient", "colors": ["#0e7490", "#4338ca", "#0f172a"]}}
"theme": {"preset": "graphite", "background": {"type": "video", "src": "media/bg-loop.mp4", "blur": 12, "dim": 0.45}}
"theme": {"preset": "paper", "background": {"type": "image", "src": "media/texture.jpg", "dim": 0.1}}
```

| `type` | Result |
|---|---|
| `gradient` | Radial gradient from `bg1` → `bg2` → `bg3` |
| `mesh` | Three soft colour fields (`colors`, default `bg1`, `accent`, `bg3`) over `bg3`; static |
| `animated-gradient` | The mesh drifting very slowly (38–54 s loops); reads as alive, never distracts |
| `solid` | `colors[0]` or `bg2` |
| `image` | Cover-fit image from `media/` |
| `video` | Muted looping cover-fit video from `media/` |

`blur` (px) softens an image or video; `dim` (0–1) lays black over it so the app frame and captions stand out. Busy footage: `blur` 10–20, `dim` 0.4–0.6.

## Brand: logo and lower third

```json
"theme": {"preset": "brand", "accent": "#7c3aed", "logo": "media/logo.svg", "logo_position": "bottom-right", "logo_height": 32}
```

The logo sits in the canvas margin outside the app window (`bottom-right` default; also `bottom-left`, `top-right`, `top-left`). Use a light logo on dark presets and a dark one on `paper`/`mono`; SVG or transparent PNG.

Lower third (name strip over the app, bottom-left), as an action:

```json
["Jordan", {"lower": "Jordan Lee", "role": "Head of Talent"}],
["thanks", {"lower": null}]
```

## Card layouts

All layouts take optional `kicker` (small uppercase label), `title`, `subtitle`. Text accepts `<br>` and `<b>` (bold words in titles take the highlight colour). `"show_all": true` skips reveals.

**title** (default; the original keys still work: `steps`, `stats`, `big`, `image`, `html_file`, `html`)
```json
{"card": {"kicker": "Acme · Product tour", "title": "Recruiting,<br>without the <b>busywork</b>", "subtitle": "A three minute walkthrough"}}
```

**section** divider between chapters
```json
{"card": {"layout": "section", "kicker": "Part 2", "title": "The pipeline, rebuilt", "subtitle": "Every candidate, one screen"}}
```

**compare** before/after; reveal `left` then `right` (right is emphasised; `"emphasis": "left"` swaps that)
```json
{"card": {"layout": "compare", "title": "Logging a call",
  "left":  {"label": "Today", "title": "Six screens", "points": ["Open the contact", "Find the tab"], "image": "media/old.png"},
  "right": {"label": "New",   "title": "One panel",   "points": ["Log from the row", "Status updates itself"]}}}
```
Cues: `["Today", {"reveal": "left"}], ["Now", {"reveal": "right"}]`

**stats** grid of up to 4; numbers count up on reveal. `[value, label, optional note]`. `"6 → 2"` (or `6 -> 2`) shows the old value and counts down to the new one. Prefixes/suffixes/decimals/commas are kept: `"$1.2M"`, `"48%"`, `"12.5h"`, `"1,204"`.
```json
{"card": {"layout": "stats", "kicker": "Results", "title": "What changed",
  "stats": [["309", "screens audited", "across 14 modules"], ["6 → 2", "clicks per call"], ["12.5h", "saved per recruiter"]]}}
```
Cues: `{"reveal": "stat:0"}` …

**checklist** items show unchecked and tick on reveal (`step:N`)
```json
{"card": {"layout": "checklist", "title": "Bulk actions, done right", "items": ["Change status for 23 people", "Add to a saved list", "Enrich in one click"]}}
```

**agenda** numbered; `current` highlights one item, earlier ones are struck through. `{"reveal": "step:N"}` moves the highlight.
```json
{"card": {"layout": "agenda", "title": "Today's tour", "items": ["The list", "The panel", "Bulk actions", "Reports"], "current": 0}}
```

**timeline** horizontal steps (3–5 read best); reveal `step:N` fills the dot and line
```json
{"card": {"layout": "timeline", "kicker": "Roadmap", "title": "From kickoff to launch",
  "steps": [{"label": "Week 1", "title": "Kickoff", "text": "Goals and access"}, {"label": "Week 3", "title": "Design"}, "Build", "Launch"]}}
```

**quote** testimonial
```json
{"card": {"layout": "quote", "quote": "We used to lose an afternoon to updates.", "name": "Jordan Lee", "role": "Head of Talent", "avatar": "media/jordan.jpg"}}
```

**big** one huge number; reveal `big` (counts up)
```json
{"card": {"layout": "big", "kicker": "The result", "value": "4×", "label": "faster from first call to shortlist"}}
```

## Reveals and count-up

| Reveal | Targets |
|---|---|
| `step:N` | title `steps`, checklist items, agenda highlight, timeline steps |
| `stat:N` | stats in `stats` layout or title `stats` |
| `big` | title `big`, big layout value |
| `left`, `right` | compare columns |

Hidden parts (steps, stats, big, compare columns) fade and rise in; checklist and timeline items sit dimmed until revealed. Non-revealed parts (kicker, title, subtitle) enter with a staggered rise when the card appears. Numbers already visible (`show_all`) count up on entrance.

## Design rules

- **One idea per card.** If you need "and", make two cards.
- **Words:** title ≤ 8 words, subtitle ≤ 14, list items ≤ 7 words, at most 5 items, at most 4 stats. The narration carries the detail; the card carries the point.
- **Type scale** (in the 1536×960 window): section 104, title 76, compare title 60, quote 58, list 36, body 30, labels 19 uppercase. Don't shrink type to fit more text; cut the text.
- **Reveal in time with the voice.** Cue each `step`/`stat` to the phrase that names it; never reveal everything at once unless `show_all`.
- **Colour has a job.** `card-hi` for the thing to remember, `alert` only for problems, `annot` only for pointing at the app. One highlighted word per title at most (`<b>`).
- **Stay in one preset per video.** Change chips and cards, not palettes.
- **Contrast:** when overriding colours, keep text ≥ 4.5:1 against its background (white on `accent`, `card-ink`/`card-soft` on `card`, `annot-ink` on `annot`).
