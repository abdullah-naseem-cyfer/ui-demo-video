# Skill bridges: when to call another skill, and what to hand back

The demo workflow owns the story, the voice and the recording. Other installed skills do some jobs better: complex diagrams, charts, brand extraction, and polishing the app before it is filmed. This file covers when to hand off, the prompt to use, and the exact file that has to come back. A bridge is optional. If the skill isn't installed, use the fallback listed for it.

Every visual that comes back must follow `design-system.md`: the storyboard theme's colours, one accent, the size limits, and stable ids.

| Need | Skill | What comes back | Fallback |
|---|---|---|---|
| A diagram with more than ~5 nodes, or any type the templates don't cover | `diagram-design` | `media/<name>.svg` with ids | `assets/diagram-templates/*` |
| A chart (trend, comparison, distribution) | `dataviz` | `media/<name>.svg`, or a stat card in the storyboard | stats on a card |
| Client brand colours and fonts | `brandkit` / `high-end-visual-design` / `diagram-design` onboarding | `media/theme.json` (a palette) | the closest palette in `assets/palettes/` |
| The demo app looks rough before recording | `impeccable` / `design-taste-frontend` / `redesign-existing-projects` | a polished app (code changes) | record as is; hide what you can with `target.hide` |

## 1. Diagrams → `diagram-design`

**When:** the scene explains structure or flow (architecture, a process with a decision, a state machine, a swimlane or a timeline) and the 4 templates don't fit. Also use it to import an existing Mermaid, draw.io, Excalidraw or PlantUML file into the client's style.

**Before you hand off**, settle three things: the diagram type, at most 7 nodes (the simplified level, see design-system.md), and which 1–2 nodes are focal (the ones the narration lands on).

**Prompt template:**
```
Use the diagram-design skill. Make a <type> diagram: "<title>".
Nodes (max 7): <id: label>, …   Edges: <a→b [LABEL ≤14 chars]>, …   Focal: <id(s)>.
Size preset: slide-16x9. Detail: simplified. Audience: <executive|mixed>. Motion: none.
Skin: map these tokens: paper=<theme.card> ink=<theme.card-ink> muted/soft=<theme.card-soft>
accent=<theme.accent> link=<theme.annot>; title font <theme.font-display>, node font <theme.font>.
(Unattended: don't stop at the style-guide gate. Apply these tokens for this file only.)
Give every node id="n-<id>" and every connector group id="e-<from>-<to>", each with data-step in
narration order. Then export: python <dd>/scripts/export_svg.py <file>.html <storyboard>/media/<name>.svg
```

**Hand-back check:** open the SVG. Do `#n-*` and `#e-*` ids exist? Are there no diagonal connectors (`python <dd>/scripts/verify_geometry.py <file>.html`)? Is the text readable at 50% size? If export dropped the ids, add them by hand to the SVG: wrap each node in `<g id="n-…">`.

**In the storyboard:**
```json
["three services", {"card": {"title": "How it fits together", "image": "media/arch.svg"}}]
```
(or `{"diagram": "media/arch.svg"}` if your stage version supports it). To reveal parts in step with the voice, use the ids: draw edges with `stroke-dashoffset` from 1 to 0 and fade nodes in by `data-step`. Each reveal is cued to the phrase that names that part.

## 2. Charts → `dataviz`

**When:** a scene's evidence is a trend, a comparison over more than 4 values, or a distribution. A single number or 2–4 headline numbers do **not** need a chart: use card `stats`, or the `big` figure (dataviz: "sometimes the answer is not a chart").

**Prompt template:**
```
Use the dataviz skill. Static SVG chart for a 1600×900 video card (no hover layer, no table view;
direct labels carry the data). Data: <rows>. Job: <magnitude|change over time|composition>.
Surface <theme.card>, text <theme.card-ink> / <theme.card-soft>, focal series <theme.accent>, others muted.
Max 3 series. Linear axis from zero for bars. No dual axis. Validate any categorical colours with
scripts/validate_palette.js --surface <theme.card>. Give each bar or series id="s-<key>" and data-step.
Type: <theme.font>, axis 18px, labels 22px, hero value ≥ 96px. Save to <storyboard>/media/<name>.svg
```

**Hand-back check:** values match the source; there is one accent; labels don't collide (render it and look); nothing sits in the bottom 120px caption zone.

## 3. Client brand → palette JSON (`brandkit`, `high-end-visual-design`, `diagram-design` onboarding)

**When:** the video goes to a client who has a brand (a logo, a website, a style guide), so the cards should look like theirs, not ours.

**Rules:** the client's site is an external URL. Ask before fetching it (diagram-design onboarding requires an explicit confirmation). Keep at most 3 brand colours: ground, ink and accent. The rest become muted variants [dd, bk]. Pick a fallback font from the open list in design-system.md that matches the brand's style if the brand font isn't open.

**Prompt template:**
```
From <logo file | URL (user confirmed) | brand PDF>, extract the brand's dominant colours and type.
Return ONLY a JSON object with keys:
name, mood, bg1, bg2, bg3 (background gradient, light→dark or dark→darker), card, card-ink, card-soft,
card-hi, accent, alert, annot, annot-ink, font, font-display.
Rules: one accent (the brand's signature colour); grounds are off-white/off-black, never #fff/#000;
annot is a hue distinct from accent that is ≥3:1 on white; fonts must be open Google Fonts families
(name the closest open match if the brand font is proprietary). No gradients beyond bg1→bg3.
```
Save it as `<storyboard>/media/theme.json`, then run:
```
python -I <skill>/assets/palettes/check_contrast.py <storyboard>/media/theme.json
```
If a check fails, darken or lighten **that token only**, never the accent's hue, until it passes. Then paste the object into the storyboard `theme`. To keep diagrams on-brand too, pass the same tokens in the diagram-design prompt (bridge 1).

## 4. Polish the demo app before recording (`impeccable`, `design-taste-frontend`)

**When:** you own the demo build (a prototype or a staging branch), and the walkthrough shows rough edges: default fonts, misaligned spacing, empty states, lorem text, unstyled focus rings, placeholder names. A video magnifies these, because zooms make every pixel bigger.

**Limits:** polishing is a **refinement**. It keeps the product's identity, copy and behaviour [imp: "refinement preserves"]. Never change what the client is being asked to approve. Change only what the camera will see. Get the user's approval before you edit their app code.

**Prompt template:**
```
Use impeccable polish (or design-taste-frontend in audit-first mode) on <routes/components shown in the demo>.
Refinement only: keep layout, copy, features and brand. Fix: spacing rhythm, type hierarchy, focus/hover
states, empty/loading states, realistic sample data (no Acme/John Doe/99.99%), contrast ≥4.5:1.
Don't add new UI. List every change. These screens will be recorded at 1440×900 and zoomed up to 2×.
```

Afterwards, run `demo.py check` again, because polishing can rename buttons and break targets.

## 5. Others worth knowing

- **`video`** (marketing video skill): use it for AI B-roll, avatars, or a Remotion/Hyperframes build when the brief goes beyond a UI walkthrough. Its *edit anatomy* method is good for copying a reference video's rhythm: cut timing, caption style, punch-ins.
- **`minimalist-ui` / `industrial-brutalist-ui`**: go here for the full aesthetic behind the `editorial` / `swiss` / `terminal` palettes when building a custom `html_file` card.
- **`image`**: for a hero or end-card image. Never use it for fake UI screenshots: the video has to show the real app.
