# Research: archify, frontend-slides and diagram-design

What three skills do well, and what `ui-demo-video` should take from each. Read on 2026-12-29 from shallow clones of
each default branch. Links point at the upstream files.

| Skill | Repo | Commit read | Licence | What we may take |
|---|---|---|---|---|
| archify | [tt-a1i/archify](https://github.com/tt-a1i/archify) | `4e9bcf3` | Apache-2.0 (older commits MIT, see [NOTICE](https://github.com/tt-a1i/archify/blob/main/NOTICE)) | Code and tokens, with attribution and a note of changes. Brand marks are a separate matter (below). |
| frontend-slides | [zarazhangrui/frontend-slides](https://github.com/zarazhangrui/frontend-slides) | default branch | MIT | Code, presets and CSS, with the copyright notice. |
| diagram-design | [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design) | `917cb1c` | MIT | Code, tokens and icons, with the copyright notice. |

The bold template pack inside frontend-slides comes from
[zarazhangrui/beautiful-html-templates](https://github.com/zarazhangrui/beautiful-html-templates), also MIT.

**Brand logos are not covered by any of these licences.** archify's
[THIRD_PARTY_NOTICES.md](https://github.com/tt-a1i/archify/blob/main/THIRD_PARTY_NOTICES.md) says so directly: its 107
marks come mostly from Simple Icons 16.28.0 (CC0 for the collection, not for each logo), and some carry their own
terms (Vue is CC-BY-NC-SA, Jenkins and Rust are share-alike). Trademark rules apply on top. So we copy the *approach*
and source marks from Simple Icons ourselves, with the same per-mark record. We did not copy any path data.

---

## 1. archify

**What it is.** A skill that turns a JSON description into a standalone interactive HTML diagram. Ten types:
architecture, workflow, sequence, dataflow, lifecycle, ERD, class, tree, timeline, waterfall. A CLI validates, lays
out, renders and browser-checks every diagram before it is delivered. It also has a "Story" mode that turns a diagram
into a guided walkthrough and a 1080p video, which is the part closest to what we do.

### Standout techniques

1. **Semantic type decides colour; icon and brand are separate.** A node has a `type` from a fixed list of seven
   (`frontend`, `backend`, `database`, `cloud`, `security`, `messagebus`, `external`). The type sets the colour. An
   optional `icon` (49 names: `queue`, `cache`, `gateway`, `bot`, `mail`…) changes only the glyph. An optional `brand`
   adds a logo badge at the top-right on a neutral plate, and the semantic icon stays visible.
   [common.schema.json](https://github.com/tt-a1i/archify/blob/main/archify/schemas/common.schema.json),
   [DESIGN.md](https://github.com/tt-a1i/archify/blob/main/DESIGN.md) ("The Semantic Color Rule": every saturated
   colour maps to a meaning, never decoration).
2. **Grid placement, not coordinates.** The author gives each component an integer `row` and `col`. The renderer
   works out sizes, gaps, ports and routes. Pixel controls exist but are a repair tool.
   [authoring-contract.md § Architecture](https://github.com/tt-a1i/archify/blob/main/archify/references/authoring-contract.md),
   [web-app-grid example](https://github.com/tt-a1i/archify/blob/main/archify/examples/web-app-grid.architecture.json).
3. **Boundaries are real containers.** `boundaries: [{kind, label, wraps: [ids]}]` draws a padded box round its
   members. Validation fails if a non-member sits inside the box. Group only real ownership, trust or deployment
   boundaries.
4. **Edges carry an id, a label and a variant.** `{"id": "commit", "from": "api", "to": "orders", "label": "Save
   order", "variant": "emphasis"}`. Variants: `default`, `emphasis`, `security`, `dashed`. The primary path is
   emphasised; async hops are dashed. A label needs a clear gap wider than itself plus 8px, or it is moved, never
   dropped.
5. **Truthful legend.** The legend lists only the types that are on the canvas, and its wording can be relabelled for
   non-technical subjects.
6. **Eight visual presets over one semantic model.** `classic`, `signal-flow`, `blueprint`, `editorial`, `sketch`,
   `pastel`, `playbook`, `notebook`. Colour mode and preset are independent, and the seven roles stay recognisable in
   all of them. Flat at rest: a shadow or glow must mean focus or layering.
7. **Story choreography.** A JSON spec lists `views` (diagrams) and `steps`. Each step has declarative ops: `enter`,
   `connect`, `fade`, `relabel`, `focus`, `trace` (a token follows named edges; `parallel` shows branches together),
   `metrics` (`before -> after`), and `detail` (a pinned code panel). A step's `transition.shared` morphs a component
   that exists in two diagrams from one to the other.
   [story-authoring.md](https://github.com/tt-a1i/archify/blob/main/archify/references/story-authoring.md),
   [story-choreography.schema.json](https://github.com/tt-a1i/archify/blob/main/archify/schemas/story-choreography.schema.json).
8. **Three text areas with separate jobs.** Top: the chapter's point, stable while steps unfold. Bottom: the caption
   for the current action. Side: the explanation of a node's responsibility.
9. **Finalize gate.** One command runs validate, deliver, strict check and a real-browser check, and stops at the
   first failure with a diagnostic the agent can act on. A non-zero exit is never success.
   [SKILL.md](https://github.com/tt-a1i/archify/blob/main/archify/SKILL.md).
10. **Brand catalogue with a lookup.** `brands "Claude" --json` returns a canonical id. No match and no URL from the
    user means no brand: the agent must not guess a similar logo.
    [brand-marks.md](https://github.com/tt-a1i/archify/blob/main/archify/references/brand-marks.md).

### Adopt

- The seven roles and their hues, as `assets/style-presets/diagram-roles.json` (written in this branch).
- `icon` and `brand` on a node, and `row`/`col` placement, in the diagram spec.
- Edge `variant` and a `legend` that builds itself from the roles in use.
- `trace` naming for `dflow`, plus a `parallel` option.
- The shared-node morph between two diagrams (their `transition.shared`), which is a match cut.
- The rule that a diagram must be complete and readable as a still.

### Avoid

- The size. archify is about 2,400 files with its own router, validators and viewer. We want about 300 more lines in
  `diagram.js`, not a second product.
- Ten diagram types. Our videos need flow, architecture and compare. Send the rest to `diagram-design` as SVG.
- Interactive viewer features (search, passport, direct edit). A video has no reader controls.
- Copying `generated-brand-marks.mjs`. Build our own small set from Simple Icons with a licence note per mark.

---

## 2. frontend-slides

**What it is.** A skill that writes a single self-contained HTML slide deck, with no build step. Its main idea is that
people cannot describe the look they want but can pick it when shown, so it renders three title slides and lets the
user choose.

### Standout techniques

1. **Fixed 1920×1080 stage, scaled as a whole.** Slides never reflow. Visibility switches with `visibility` and
   `opacity`, never `display`.
   [viewport-base.css](https://github.com/zarazhangrui/frontend-slides/blob/main/viewport-base.css). Our stage already
   works this way, which is why their designs transfer directly.
2. **Show, don't ask.** Three previews every time, with a fixed mix: one safe preset, one bold template, one wildcard
   designed for this brief. The three must differ clearly.
   [SKILL.md § Phase 2](https://github.com/zarazhangrui/frontend-slides/blob/main/SKILL.md).
3. **Preview authenticity.** Each preview is a real first slide using the user's real title. No "Option A", no preset
   name, no file name and no brief notes on the slide. Names go in the chat message only.
4. **A preset is four things.** Vibe, layout rule, type pairing, and two to four "signature elements" (an accent
   block, edge tabs, a hairline grid, blurred orbs). The signature element is what stops it looking generic.
   [STYLE_PRESETS.md](https://github.com/zarazhangrui/frontend-slides/blob/main/STYLE_PRESETS.md).
5. **Named bans.** Inter, Roboto, Arial and system fonts as display; `#6366f1` indigo; purple gradient on white;
   everything centred; identical card grids; shadows with no purpose; glass for its own sake.
6. **Feeling picks the motion.** A table maps a feeling to timing: dramatic is 1–1.5 s fades with scale 0.9→1,
   professional is 200–300 ms, calm is slow and small, editorial is staggered text.
   [animation-patterns.md](https://github.com/zarazhangrui/frontend-slides/blob/main/animation-patterns.md).
7. **Density mode.** Speaker-led (one idea, big type, 1–3 bullets) or reading-first (4–8 bullets). Too much content
   means another slide, never smaller type.
8. **Progressive disclosure.** A 39 KB index describes 34 templates by mood, tone, formality, density and scheme. The
   agent reads a 5 KB preview card only for shortlisted templates, and the 45 KB design file only for the one chosen.
   [selection-index.json](https://github.com/zarazhangrui/frontend-slides/blob/main/bold-template-pack/selection-index.json).
9. **Ask everything once.** Purpose, length, content and density go in one structured question, not four turns.
10. **Verify with screenshots.** Overflow and overlapping panels are checked in rendered screenshots, because
    `scrollHeight` misses panels that cover each other.

### Adopt

- The three-still style preview before recording. This is the best idea in all three repos for us.
- Presets with a signature element, as `assets/style-presets/*.json` (six written in this branch).
- The feeling-to-motion table, tuned for video.
- Speaker-led density as our only mode: narration carries the detail.
- A mood and formality field on each palette so the agent can shortlist without reading them all.

### Avoid

- Keyboard, wheel, touch, inline editing, PDF export and Vercel deploy. None applies to a recorded video.
- Particles, custom cursor trails, 3D tilt and parallax. They fight the app footage and bloat the encode.
- The 34 full design files. They are 30–55 KB each and written for long decks. We need a title, a section and an end
  card, so six presets and a wildcard are enough.
- Fontshare-only fonts (Clash Display, Satoshi). `demo.py` loads fonts from Google Fonts only.
- A new look per video for the same client. Pick once, save it, reuse it.

---

## 3. diagram-design

**What it is.** An editorial diagram skill: 54 diagram types as self-contained HTML and SVG, with a strict style guide
(4px grid, hairline strokes, one or two accent nodes, no shadows), import from Mermaid, draw.io, Excalidraw and
PlantUML, and export to SVG, PNG and PDF.

### Upstream against the installed copy

The installed copy at `~/.claude/skills/diagram-design` is close to upstream: both say version 2.6, and only 24 files
differ.

| Area | What is new upstream |
|---|---|
| Diagram types | A **DDD context map** variant of Architecture, with relationship chips at line ends, three examples and a verifier. [type-architecture.md § Context map](https://github.com/cathrynlavery/diagram-design/blob/main/skills/diagram-design/references/type-architecture.md), [semantic-patterns.md § 12](https://github.com/cathrynlavery/diagram-design/blob/main/skills/diagram-design/references/semantic-patterns.md) |
| Style | Default paper is now the cool `#f5f5f5`; the rule changed from "warm-neutral" to "not pure white". The eyebrow keeps the type alone when there is no context. |
| Export | `export_svg.py` refuses a source with over 100 unclosed tags or blocks, and refuses to overwrite its own source. PNG and PDF export block every network request except the page, stylesheets, fonts and `data:` URIs, and print a `warning: blocked` line for each. |
| Checks | `self_check.py` and the geometry check now say what to fix, in px, naming boxes by their labels. |
| Animation, icons | No change. Both were already in the installed copy. |

Worth updating the installed copy for the safer export. Nothing in the diff changes how we bridge to it.

### What our animated diagrams should take

1. **Static-first motion.** The complete diagram is in the source; motion only reveals it. One clock: `160ms` fast,
   `480ms` step, `720ms` hold, total ≤ 8 s, ease `cubic-bezier(.2,.8,.2,1)`. At most two items enter per step, and at
   most eight steps. No springs, bounce, shake, glow or particles. Don't animate layout coordinates or routes.
   [animation.md](https://github.com/cathrynlavery/diagram-design/blob/main/skills/diagram-design/references/animation.md)
2. **Motion primitives with limits.** Path draw (≤ 2 paths, one active), staggered reveal (translate ≤ 8px), queue
   counter, typing, rule evaluation, flow token (one token, loop ≥ 3 s), containment, audit append.
3. **Node treatments by role.** `focal` (accent tint and accent stroke, one or two per diagram), `backend`, `store`,
   `external`, `input`, `optional` (dashed `4,3`), `security` (accent, dashed `4,4`). Strokes 0.8, 1 and 1.2; radii 4,
   6 and 8; every coordinate divisible by 4.
   [style-guide.md](https://github.com/cathrynlavery/diagram-design/blob/main/skills/diagram-design/references/style-guide.md)
4. **Two icon styles, never mixed.** Generic icons are 24×24, stroked 1.5px, `currentColor` (Tabler, MIT). Brand
   silhouettes are filled.
   [primitive-icons.md](https://github.com/cathrynlavery/diagram-design/blob/main/skills/diagram-design/references/primitive-icons.md)
5. **Stable hooks in the SVG.** `data-node-id`, `data-kind`, `data-motion-item` and `data-step="N"`. Our external-SVG
   bridge asks for kebab-case `id`s; it should also read `data-step` so a diagram-design SVG arrives with its reveal
   order already set.
6. **Checks that name the fix.** "The arrow from 'Web' to 'DB' runs through 'API'; move it 24px." Our
   `demo.py check` reports unknown ids; it should also report overlapping nodes and clipped labels.

### Avoid

- Its hairline scale as is. 1px strokes and 8px chip text are right for a README and too thin for video at 50% size.
  Keep the ratios and multiply by about 2 (see `references/design-system.md`, Diagrams).
- Its "no glow" rule for `dhighlight` and `dflow`. In a narrated video one glow on the spoken node is the pointing
  device. Keep it to one at a time.

---

## Top things to adopt

Effort: S is under half a day, M is one to two days, L is more.

| # | Adopt | From | Effort | Touches |
|---|---|---|---|---|
| 1 | **Style preview step**: three real title stills, user picks, choice saved | frontend-slides | S | `SKILL.md`, `references/slides-and-style-presets.md` (done); optional `demo.py preview` later |
| 2 | **Style presets with a signature motif** per look | frontend-slides | S done for tokens, M for motifs | `assets/style-presets/*.json` (done), `scripts/stage/cards.css`, `scripts/cards.py` |
| 3 | **Role-coloured nodes with icons**: `type` sets colour, `icon` sets glyph | archify, diagram-design | M | `scripts/stage/diagram.js`, `diagram.css`, `references/diagrams.md`, `assets/style-presets/diagram-roles.json` (done) |
| 4 | **Tech logos as a badge** from a small local Simple Icons set, with lookup and no guessing | archify | M | `scripts/stage/diagram.js`, new `assets/brand-marks/`, a `THIRD_PARTY_NOTICES.md` |
| 5 | **Grid placement and real groups**: `row`/`col`, `wraps`, auto legend | archify | M | `scripts/stage/diagram.js`, `assets/diagram-templates/*.json` |
| 6 | **Edge variants and trace**: `emphasis`, `dashed`, `security`; `dflow` gains `parallel` | archify | S | `scripts/stage/diagram.js`, `diagram.css` |
| 7 | **One motion clock and static-first rule** for diagrams and cards | diagram-design | S | `scripts/stage/diagram.css`, `cards.css`, `references/design-system.md` (Motion tokens) |
| 8 | **Shared-node morph** between a diagram and the next diagram or the app | archify | L | `scripts/stage/diagram.js`, `effects.js` |
| 9 | **Read `data-step` from external SVGs** so diagram-design output arrives choreographed | diagram-design | S | `scripts/stage/diagram.js`, `references/skill-bridges.md` |
| 10 | **Checks that name the fix** for overlap and clipped labels | archify, diagram-design | M | `scripts/demo.py` (`cmd_check`), `scripts/selftest.py` |

Do 1, 2 and 7 first: they change how every video looks for almost no code. Then 3, 5 and 6 together as diagram v2.
