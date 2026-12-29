# Animated diagrams (v2: illustrated explainers)

`scripts/stage/diagram.js` adds diagram verbs to the stage; `scripts/stage/icons.js` holds the icon set. Use the verbs in `setup` and `cues` like any other action. A diagram fills the card layer and takes every colour from the storyboard `theme` (`--card`, `--card-ink`, `--card-soft`, `--card-hi`, `--accent`, `--alert`), so it matches the cards in every preset, light or dark.

## Contents
- Rules first
- Sources
- The spec
- Node kinds
- Layouts
- Edges and groups
- Icons and brand logos
- Verbs
- Recipes (6 steps → 2, integration hub, architecture, split)
- Templates
- External SVGs

## Rules first

- **One idea per visual.** If the narration needs two sentences of "and also", it's two diagrams.
- **Seven elements or fewer** on screen. Split a bigger picture, or `dfocus` into part of it.
- **Labels are 1 to 3 words**, verb first for steps ("Select rows"). Detail goes in `sub` or the voice.
- **Icons carry meaning**, never decoration. If you can't say why it's a truck, drop the icon.
- **One accent.** `"tone": "accent"` on the one or two nodes the scene is about. Everything else stays neutral.
- **Before is muted, never red.** Retire old steps with `dstrike` (fade to 35%, desaturate, slide 8px left).
- **One motion per cue.** A reveal, a packet, a badge or a count. Tie it to the spoken noun.
- **The last frame is a complete still.** Every diagram must read without the motion.

## Sources

| Source | Example |
|---|---|
| JSON spec, inline | `{"diagram": {"layout": "hub", "nodes": [...]}}` |
| JSON spec, file | `{"diagram": "media/flow.json"}` |
| External SVG | `{"diagram": "media/arch.svg"}` (verbs target element ids) |

## The spec

```json
{"title": "One inbox for every channel", "subtitle": "optional", "layout": "hub",
 "nodes": [{"id": "inbox", "label": "Shared inbox", "icon": "inbox", "tone": "accent"},
           {"id": "mail", "label": "Email", "icon": "mail"}],
 "edges": [["mail", "inbox", "label"]], "groups": [{"label": "AWS", "brand": "aws", "nodes": ["api", "db"]}],
 "edgeStyle": "solid", "arrows": true, "nodeShape": "tile", "numbered": false}
```

Common node fields: `id`, `label`, `sub`, `icon`, `brand`, `kind`, `tone` (`accent` | `hi` | `muted` | `mono` for logos), `big: true` or `size: 1.3`, `num`. Spec `nodeShape: "circle"` makes icon and logo tiles round.

## Node kinds

| kind | Looks like | Key fields |
|---|---|---|
| `icon` (default when `icon` is set) | rounded icon tile, label beneath | `icon` |
| `logo` (default when `brand` is set) | white app-icon tile with the brand mark in its colour | `brand`, `tone: "mono"` |
| `avatar` | circle with initials, a photo or an icon | `initials`, `photo: "media/x.jpg"`, `icon` |
| `device` | laptop / phone / monitor / tablet frame | `device`, `icon` on screen, or `ui: true` for a tiny UI sketch |
| `doc` | page with folded corner and text lines | `icon` adds an accent badge (e.g. `check`) |
| `metric` | stat card: label, big number, delta | `value`, `delta` (`"-78% vs March"`), `good`, `icon` |
| `chip` | pill with icon and text | `icon` |
| `group` | soft container around other nodes | `nodes: [ids]`, `icon` or `brand` for the corner mark |
| `item`, `feature`, `bar`, `band`, `unit` | used by compare, grid, stack, funnel, tally | set automatically |
| `step`, `decision`, `start`/`end`, `note` | v1 flowchart boxes (still supported; `flow` with no icons uses them) | |

```json
{"id": "sys", "label": "Acme Orders", "kind": "device", "device": "laptop", "ui": true}
{"id": "mail", "label": "Shipping email", "kind": "doc", "icon": "check"}
{"id": "ot", "kind": "metric", "label": "Shipped on time", "value": "81.0%", "delta": "+17.4 pts", "icon": "truck"}
{"id": "c", "label": "Customer", "kind": "avatar", "initials": "MR"}
```

## Layouts

| layout | Use it for | Notes |
|---|---|---|
| `flow` (default) | a process with branches | layered, LR or `"direction": "TB"`; edges `[from, to, label]`; no edges = chain |
| `journey` / `track` | a short linear path | progress rail fills as nodes reveal; `"direction": "TB"` puts it vertical with labels to the right (good in `split`) |
| `loop` | anything that repeats | ring of nodes, arc arrows, centre `badge` ("× 5") + `badgeSub`; `dspin` sends a comet round |
| `hub` | one thing serving many | first node (or `center`) in the middle; `"flow": "in"` points spokes inward; `arrows: true` |
| `integrations` | your app + the tools it connects | hub with accent centre, gradient connectors (source colour → target colour), pulsing endpoints |
| `compare` | before vs after | `before: {label, nodes}` and `after: {label, nodes, mode: "manual"}`; shared top baseline; pair with `dstrike`, `dmerge` |
| `stack` | layers | top first; `sub` sits on the right; `taper: true` narrows downwards |
| `funnel` | conversion | each node's `value` inside the band, label + icon on the left; one hue, light to dark |
| `orbit` | many things around one record | items orbit slowly (`speed` deg/s, default 4; 0 = still) and stay upright |
| `grid` | feature lists | feature cards; `cols` optional |
| `tally` | a count that adds up | `units`, `per`, `icon`, `label`; `dtally` fills dots and counts the big number |
| `scene` | free illustration | `"at": [col, row]` on a 12 × 8 grid (fractions fine); edges auto-route |

```json
{"layout": "loop", "badge": "× 5", "badgeSub": "per morning", "nodeShape": "circle",
 "nodes": [{"id": "open", "label": "Open order", "icon": "folder-open"}, {"id": "status", "label": "Change status", "icon": "refresh-cw"},
           {"id": "save", "label": "Save", "icon": "save"}, {"id": "back", "label": "Back to list", "icon": "corner-up-left"}]}
{"layout": "tally", "units": 5, "per": 4, "icon": "box", "label": "clicks every morning"}
{"layout": "scene", "nodes": [{"id": "store", "icon": "store", "label": "Store", "at": [1.5, 3.5]},
  {"id": "cust", "kind": "device", "device": "phone", "icon": "bell", "label": "Customer", "at": [10.5, 3.5]}], "edges": [["store", "cust"]]}
```

**Split** (diagram in the left ~30%, live app ~70% on the right): add `"split": true` to the `diagram` action. Then `dlink` draws connectors from nodes to real UI elements; `{"dlink": null}` restores the full app.

## Edges and groups

- An edge is `[from, to]`, `[from, to, "label"]` or `{"from", "to", "label", "icon", "style", "both", "arrow", "ends"}`. Its id is `from>to`.
- Labels render as mono caps pills (≤ 14 characters). `icon` puts an icon in the pill.
- `style` per edge, or `edgeStyle` for all: `solid` (default), `gradient` (source → target colour; brand colours for logos), `flow` (animated dotted stream on top of the line), `dashed` (optional or async), `emphasis` (accent, thicker), `security` (amber).
- `both: true` is bidirectional. `ends: true` adds endpoint dots that pulse twice when the edge draws.
- Groups: `{"label": "AWS", "brand": "aws", "nodes": [...]}` or a node with `"kind": "group"`. A soft container with a corner logo or icon; it appears with its first member.

## Icons and brand logos

Line icons (24px grid, 1.75 stroke, Lucide-style, ISC): user, users, team, building, store, cart, box (package), truck, mail (email), message (chat), phone, bell, calendar, clock, search, filter, check, check-circle, check-square, x (cross), alert (warning), shield, lock, key, card (credit-card), receipt, document (invoice, file, doc), folder, folder-open, chart-bar (chart), chart-line, chart-pie, trending-up, trending-down, database, server, cloud, globe, link, settings (cog), sliders, sparkle (ai, sparkles), zap, rocket, target, flag, star, heart, thumbs-up, eye, cursor (mouse-pointer), click, mouse, keyboard, monitor, laptop, smartphone, tablet, play, upload, download, refresh (refresh-cw, rotate-cw), repeat, save, corner-up-left, mail-check, layers, grid, list, tag, map-pin, gift, dollar (money), percent, wallet, inbox, send, code (api), bot, arrow-right, plus, home.

Use them anywhere: node `icon`, `dflow` packets (`"icon": "mail"`), edge-label `icon`, `dlabel` `icon`, `dbadge` symbols, group `icon`. In HTML (cards, captions) `window.DICON("truck", 28)` returns an inline `<svg>`.

**Brand logos** come from Simple Icons and are not bundled. Name them `"brand": "stripe"` or `"icon": "brand:linkedin"`, then cache them once per storyboard folder:

```
python -I scripts/icons.py <storyboard.json>          # every brand the storyboard and media/*.json name
python -I scripts/icons.py <storyboard.json> aws gcp  # or named slugs
```

It writes `.demo-work/icons/<slug>.json` (path + official colour) and `NOTICES.txt` (source and licence per mark), and skips any mark whose own licence is non-commercial or share-alike. Without a cache the stage tries the Simple Icons CDN, then draws a monogram tile. Aliases: `aws`, `azure`, `gcp`, `postgres`, `k8s`, `teams`, `outlook`, `gcal`. Logos sit on a white tile in their brand colour; `"tone": "mono"` draws them in the theme ink instead.

**Logos are trademarks.** Use them only to show a real integration or real infrastructure, never to imply endorsement.

## Verbs

| Verb | JSON | What it does |
|---|---|---|
| diagram | `{"diagram": spec, "mode": "build"}` | `build` (nodes pop in, scale .92 → 1 plus fade, 85ms stagger; edges draw once both ends are in), `static`, `manual` (nothing until `dreveal`), `draw` (v1 outline draw). `"split": true`, `"stagger": 120`, `"title"`, `"subtitle"` |
| dreveal | `{"dreveal": ["a", "b"]}` | reveal nodes; edges and journey progress follow |
| dhighlight | `{"dhighlight": "a"}`, `null` | crisp accent ring + one pulse; everything else dims to 28% |
| dpulse | `{"dpulse": "a", "times": 2}` | ring pulse without dimming |
| dflow | `{"dflow": ["store", "sys", "cust"], "icon": "mail"}`, `null` | a packet travels the edges, looping; `icon` makes it an icon disc; `delay`, `speed`, `ms`, `once: true` |
| dstrike | `{"dstrike": "copy"}`, `{"dstrike": "copy", "line": true}`, `null` | retire a step: 35% opacity, grayscale, 8px left; optional thin neutral line |
| dmerge | `{"dmerge": ["copy", "search", "status"], "to": "bulk"}` | the listed nodes fly into the target (use `to`; an `into` key would be taken by the core `into` verb) and fade; the target pops in and pulses |
| dlabel | `{"dlabel": ["bulk", "2 clicks"], "tone": "accent", "icon": "zap"}` | text pill on the node corner (after the label for compare rows); `tone`: `accent`, `alert`, `muted` |
| dbadge | `{"dbadge": ["slack", "check"]}` | symbol badge: `check`, `x`, `alert`, `lock`, `sparkle`, `shield`, `clock`, `zap`, `star` |
| dsuccess | `{"dsuccess": "bulk"}`, `{"dsuccess": null}` | small green check with a ray burst (on a node, or centred) |
| dcount | `{"dcount": ["ot", "98.4%"]}`, `{"dcount": ["time", "4"], "from": 18}` | animate a metric value, 700ms ease-out, keeps prefix/suffix/decimals |
| dtally | `{"dtally": 20}` | tally layout: fill 20 dots and count the big number to 20 |
| dspin | `{"dspin": 1}` | loop layout: comet arrow goes round once per turn |
| dswap | `{"dswap": ["steps", {"label": "2 steps", "icon": "zap", "tone": "accent"}]}` | cross-fade a node's content |
| dfocus | `{"dfocus": ["api", "db"], "scale": 1.8}`, `null` | camera zooms into part of the diagram (title fades), then back |
| dprogress | `{"dprogress": "s3"}` | set the journey rail by hand |
| dlink | `{"dlink": ["sel", "css:#bulk"]}`, `null`, `{"dlink": null, "back": "card"}` | connector from a node to a live UI element (split screen) |
| dzoom | `{"dzoom": "bulk", "go": "#/new"}` | fly into a node and land in the live app |

Unknown ids return `nf:diagram <id>`, so `demo.py check` lists them. In v1 two-pane compares (`"compare": [specA, specB]`) prefix ids with `left:` / `right:`.

## Recipes

**6 steps → 2** (the money shot):

```json
{"setup": [{"diagram": {"layout": "compare", "title": "Six steps become two",
   "before": {"label": "Today · 6 steps", "nodes": [{"id": "open", "label": "Open contact", "icon": "user"}, {"id": "copy", "label": "Copy the name", "icon": "document"}, "..."]},
   "after": {"label": "New · 2 steps", "mode": "manual", "nodes": [{"id": "select", "label": "Select rows", "icon": "check-square", "tone": "accent"}, {"id": "bulk", "label": "Add to project", "icon": "zap", "tone": "accent"}]}}}],
 "cues": [["copy the name", {"dstrike": "copy"}], ["search again", {"dstrike": "search"}],
          ["select rows", {"dreveal": "select"}], ["add to project", {"dreveal": "bulk"}], ["Two steps", {"dlabel": ["bulk", "2 clicks"], "tone": "accent"}]]}
```

Or collapse instead of strike: `["fold into one", {"dmerge": ["copy", "search", "status"], "to": "bulk"}]`. For a cold open, `tally` ("twenty clicks", `dtally`) then `loop` ("five times round", `dspin`) then `compare` tells the whole story without a flowchart.

**Integration hub**: `assets/diagram-templates/integration-hub.json`, then one packet per spoken tool: `{"dflow": ["shopify", "app"], "icon": "cart"}`, `{"dflow": ["app", "slack"], "icon": "bell"}` and `{"dbadge": ["slack", "check"]}`.

**Architecture with real cloud logos**: `architecture.json` (`scene` layout, an AWS group with corner logo, `edgeStyle: "flow"`, a bidirectional edge to OpenAI).

**Notification flow**: `notification-flow.json`; `{"dflow": ["store", "sys", "mail", "cust"], "icon": "mail"}` carries one envelope the whole way.

## Templates

`assets/diagram-templates/*.json`: `before-after-flow`, `user-journey`, `hub`, `integration-hub`, `funnel-kpi`, `architecture`, `notification-flow`, `feature-grid`, `loop`, `tally`, `metrics`, `stack`, `orbit`. Copy one into `media/` and edit the labels. The older `.svg` templates are static examples for the external-SVG path.

## External SVGs (e.g. from the diagram-design skill)

Ask for a standalone SVG with stable kebab-case ids on every box group and arrow `<path>`, and `data-step="N"` for reveal order. Show it with `{"diagram": "media/arch.svg", "mode": "build"}`: top-level id'd elements reveal in `data-step` order and their strokes draw on. `dreveal`, `dhighlight`, `dstrike`, `dlabel`, `dbadge` and `dflow` (`{"dflow": "web-to-api"}`) work on ids. Write colours as `var(--card-ink, #fallback)` so the SVG follows the theme.

## Notes

- `demo.py` turns an action with a `"wait"` key into a no-op before plug-in verbs run. Put `{"wait": 1200}` in its own step.
- `split` and `dlink` scale `#frame` / `#shell` to 80% with a CSS transform; the camera and cursor still line up because they live inside the frame.
