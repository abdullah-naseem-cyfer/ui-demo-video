# Slides and style presets

How to build the title, section and summary "slide" segments of a video, and how to choose the look before recording.
The ideas come from [frontend-slides](https://github.com/zarazhangrui/frontend-slides) (MIT), adapted for video: a
viewer can't pause on a slide, the narrator sets the pace, and the slide must cut cleanly into app footage.

## Contents
- When a video needs slides
- The style preview step
- Style presets
- Slide types
- Layout and type
- Motion
- Custom slides with `html_file`
- Checklist

## When a video needs slides

A slide is a full-window card with no app behind it. Use one only where the app can't make the point:

| Slide | Use it | Length |
|---|---|---|
| Title | Once, after the hook (first only for a formal review) | 2–2.5 s |
| Section | Between chapters, in a video over about 90 s | 1.5–2.5 s |
| Statement | One number or one sentence the viewer must remember | 3–4 s |
| Compare | Before and after, when both can't be on screen in the app | 5–8 s |
| Summary / end | Once, last | 4–6 s |

Keep slides under 20% of the running time. A demo that is mostly slides is a deck with a voice. Under 60 s, use a
title and an end card and nothing else.

## The style preview step

Do this before recording any video for a new client or brand. Skip it when the user names a preset, when a
`theme` is already saved for this client, or for a re-cut of an existing video.

1. **Shortlist three looks** from the brief, without asking the user to describe a style:
   - **Safe**: the preset that best fits the client's brand and the app's colours.
   - **Bold**: a preset with a clearly different scheme and type (dark if the safe one is light).
   - **Wildcard**: a look designed for this brief. Start from the client's brand colour (the `brand` preset in
     `themes.md`) or from the subject itself. Give it one signature motif.

   The three must differ in scheme, type and motif. Two navy sans-serif options are one option.
2. **Build one real title slide per look.** Use the video's actual title, subtitle, kicker and logo. Copy the
   storyboard to `preview-a.json`, `preview-b.json` and `preview-c.json`, keep only the title scene, and set `theme`
   to each look.
3. **Render stills, not video.** `python scripts/demo.py check preview-a.json` writes an end-state PNG per scene into
   the work folder's `check/`. It needs no voice and no API key. If the video has a diagram, add that scene too, so
   the user sees the look on both.
4. **Check each still before showing it.** No option letter, preset name, file name or brief note may appear on the
   slide. Those go in your message. Text must fit, and the logo must read on the background.
5. **Show the three stills and ask once**: "A (name), B (name), C (name), or mix?" Give each a one-line reason. For
   "mix", ask which parts.
6. **Save the choice** as the storyboard's `theme` and delete the preview files. Reuse the same theme for every later
   video for that client.

If the user can't be asked (an unattended run), pick the safe look and say so in the hand-over.

## Style presets

`assets/style-presets/*.json` holds six looks. Each is a complete `theme` object: paste it into the storyboard. They
use the same keys as `assets/palettes/*.json` and pass the same contrast check
(`python -I assets/palettes/check_contrast.py assets/style-presets/<name>.json`). The ten palettes are also valid
choices for a preview; these six add looks the palettes lack.

| Preset | Scheme | Type (display / body) | Signature motif | Use for | Not for |
|---|---|---|---|---|---|
| `bold-signal` | dark | Archivo Black / Space Grotesk | One orange block behind the title; big section numerals | Launches, sales demos | Calm or regulated clients |
| `electric-studio` | light on black | Manrope | White panel and blue panel split by an accent bar | B2B, fintech, pitches | Playful consumer apps |
| `creative-voltage` | dark | Syne / Space Mono | Electric blue half, dark half, neon lime badge | Creative and dev tools, social cuts | Boards, healthcare |
| `dark-botanical` | dark | Cormorant / IBM Plex Sans | Two or three blurred warm circles in a corner; thin vertical rule | Premium, wellness, client reviews | Dense data stories |
| `notebook-tabs` | light on charcoal | Bodoni Moda / DM Sans | Cream page with coloured chapter tabs on the right edge | Training, onboarding, long tours | 30-second cuts |
| `signal-navy` | dark | Source Serif 4 / DM Sans | Faint 80px hairline grid; gold used only for rules and numbers | Board, investor, consulting | Anything meant to feel fast |

Each file has a `slide` object: `scheme`, `motif`, `title_align`, `section_numeral` and `motion`. It is guidance for
whoever builds the slide. The stage does not read it yet; it only applies the colour and font keys. Draw the motif in
an `html_file` slide (below) until `cards.css` supports motifs.

`demo.py` loads the named fonts from Google Fonts, so recording needs a network connection the first time. A font name
that contains a digit must be quoted inside the value, as in `"'Source Serif 4', serif"`. Unquoted, the browser drops
the whole font rule and the title falls back to body size (seen while testing `signal-navy`).

**What makes a look generic, and is banned:** Inter, Roboto, Arial or a system font as the display face; indigo
`#6366f1`; a purple gradient on white; everything centred; rows of identical rounded cards; a shadow or glass effect
with no job; emoji as icons. One preset per video. One accent. One motif.

## Slide types

All of these are existing card layouts (`themes.md`). This is how to use them as slides.

**Title** (`layout: title`). Kicker, title, subtitle. Title of eight words or fewer, with at most one `<b>` word in
the highlight colour. Enter in the order motif, kicker, title, subtitle. The voice starts with the slide, not after
it.

**Section** (`layout: section`). A numeral and two or three words: "2 · Bulk update". Same position every time. In
`notebook-tabs` the active tab changes instead of a numeral.

**Statement** (`layout: big` or `quote`). One number with a label, or one sentence. Nothing else on the slide. Count
the number up as the narrator says it.

**Compare** (`layout: compare`). Left is the old way and is muted; right is the new way and is emphasised. Reveal
left, then right, each on the spoken word.

**Summary** (`layout: checklist` or `stats`, three items at most), then the **end card**: one ask as a verb and an
object, logo, contact. The ask stays readable for 1.5 s or more. The voice ends 1–1.5 s before the picture.

## Layout and type

The slide lives in the 1536×960 window. Sizes follow `design-system.md`.

- **Margins:** 96px on every side. Nothing but the motif touches the edge.
- **Alignment:** pick left or centred from the preset's `title_align` and keep it for every slide. Left-aligned,
  bottom-left titles read as designed; centred reads as a default. Use centred only where the preset says so.
- **Scale contrast:** the title is at least 2.5 times the subtitle. Section 104px, title 76–88px, subtitle 34px,
  kicker 19–20px uppercase with 0.12em tracking.
- **One idea per slide.** If it needs "and", make two. If the text doesn't fit, cut words; never shrink type.
- **Density:** speaker-led only. One to three short lines. The narration carries the detail.
- **Logo:** small, in a corner, never the subject of the title slide.

## Motion

Pick the motion from the preset's `motion` value and use it for every slide in the video.

| `motion` | Entrance | Stagger | Exit into the app |
|---|---|---|---|
| `snap` | 240 ms, rise 24px, no fade-in delay | 60 ms | Hard cut or 200 ms push |
| `crisp` | 320 ms, rise 16px | 80 ms | 300 ms push in the video's direction |
| `calm` | 480 ms, rise 12px | 120 ms | 400 ms cross-fade |
| `slow` | 800 ms, fade with scale 0.96 → 1 | 160 ms | 600 ms cross-fade |

- Ease out for every entrance: `cubic-bezier(.2,.8,.2,1)`. No bounce and no spring.
- The motif enters first and then stays still. Only text and numbers move after that.
- At most two things enter at once. Reveal list items on the spoken noun.
- The slide must be complete and readable as a still at its last frame: that frame may be the thumbnail.
- A section slide enters with one sound and leaves with none.
- Carry one element across the cut where possible: the accent block becomes the app window's edge, or the section
  title becomes the first chip. One carrier per cut.

## Custom slides with `html_file`

For a motif or a layout the card layouts can't draw, write the slide as an HTML fragment and load it:

```json
{"card": {"html_file": "media/title-slide.html"}}
```

Rules for the fragment:

- Lay it out at a fixed 1536×960 in px. No `vw`, `vh`, `clamp()` or media queries: the stage scales it.
- Use the theme variables (`var(--card)`, `var(--card-ink)`, `var(--card-hi)`, `var(--accent)`, `var(--font)`,
  `var(--font-display)`) so the slide follows the chosen preset.
- CSS only: `transform` and `opacity` animations, with `animation-fill-mode: both`. No scripts, canvas particles,
  cursor effects or hover states.
- Draw motifs with CSS shapes and gradients or inline SVG. No stock illustrations.
- The path stays inside the storyboard's `media/` folder.

A whole "slide segment" of several slides is just several scenes, each with one card and its own narration. That is
all a slide deck inside a video needs; don't import a deck runtime.

## Checklist

- [ ] Three stills shown and one chosen, or a saved theme reused
- [ ] No internal labels on any slide
- [ ] One preset, one accent, one motif, one alignment
- [ ] Every slide passes the contrast check and reads at 50% size
- [ ] Slides are under 20% of the running time
- [ ] Each reveal lands on its spoken word
- [ ] The last frame of every slide works as a still
