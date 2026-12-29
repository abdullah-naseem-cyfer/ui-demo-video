# Animated diagrams

`scripts/stage/diagram.js` adds diagram verbs to the stage. You can use them in `setup` and in `cues` like any other action. A diagram fills the card layer in the framed window and takes its colours from the storyboard `theme`: `--card`, `--card-ink`, `--card-soft`, `--card-hi` (highlights and packets), `--accent` (start and end pills), `--alert` (strikes). Its text uses `--font`.

There are three sources:

| Source | Example | Notes |
|---|---|---|
| JSON spec, inline | `{"diagram": {"nodes": [...], "edges": [...]}}` | Laid out automatically. No other tool is needed. |
| JSON spec, as a file | `{"diagram": "media/flow.json"}` | Same as inline. Keeps the storyboard short. |
| External SVG | `{"diagram": "media/arch.svg"}` | The verbs target the SVG's element `id`s. |

Paths are relative to the storyboard folder.

## The spec

```json
{
  "title": "How enrichment runs",
  "subtitle": "optional second line",
  "direction": "LR",
  "numbered": false,
  "nodes": [
    {"id": "pick", "label": "Pick contacts", "kind": "start"},
    {"id": "goal", "label": "Choose a goal", "sub": "13 goals"},
    {"id": "paid", "label": "Paid lookup?", "kind": "decision"},
    {"id": "run",  "label": "Run enrichment"},
    {"id": "tip",  "label": "Costs shown first", "kind": "note"}
  ],
  "edges": [["pick", "goal"], ["goal", "paid"], ["paid", "run", "no"]],
  "groups": [{"label": "In the dialog", "nodes": ["goal", "paid"]}]
}
```

- `direction` is `LR` (the default) or `TB`. Compare panes default to `TB`.
- Node `kind` is `step` (the default), `decision` (a diamond), `start`, `end` or `start-end` (a pill in the accent colour), or `note` (dashed, italic).
- A node can have a `sub`, a small second line. A label over about 20 characters wraps onto two lines.
- An edge is `[from, to]` or `[from, to, "label"]`. Its id is `from>to`.
- Leave out `edges` and the nodes are chained in the order listed.
- `numbered: true` puts 1, 2, 3 on the step nodes.
- `groups` draws a dashed lane around its nodes. The lane appears with its first node.
- A node's `rank` (0, 1, 2…) forces its column, or its row in `TB`.

Layout: nodes are ranked by longest path. An edge that skips a column arcs over the top. An edge that loops back runs underneath. Every node gets the same scale, capped so that small diagrams don't look blown up.

## Verbs

| Verb | JSON | What it does |
|---|---|---|
| diagram | `{"diagram": spec, "mode": "build"}` | Shows the diagram. `mode`: `build` (the default: nodes rise in one by one, and each edge draws once both its ends are shown), `draw` (outlines draw on, then the fills and text fade in), `static` (everything is shown at once), `manual` (nothing is shown until `dreveal`). Optional `"title"` and `"subtitle"` override the spec's own. |
| dreveal | `{"dreveal": "goal"}` or `{"dreveal": ["goal", "paid"]}` | Reveals nodes. Edges draw on by themselves once both ends are visible. An edge id (`"goal>paid"`) or an SVG id also works. |
| dhighlight | `{"dhighlight": "paid"}`, `{"dhighlight": ["run", "done"]}`, `{"dhighlight": null}` | Glows and pulses the target and dims everything else. An edge between two highlighted nodes stays lit. `null` clears it. Add `"pulse": false` to keep the glow without the pulse. |
| dflow | `{"dflow": ["paid", "confirm", "run"]}`, `{"dflow": "a2d"}`, `{"dflow": null}` | A glowing packet travels the chain of edges and loops until cleared. The edges it passes light up. A single string names an SVG `<path>` id. Options: `"speed"` (units/s, default 520), `"ms"` (one trip), `"pause"`, `"size"`. You can run several flows at once. `null` stops them all. |
| dstrike | `{"dstrike": "copy"}`, `{"dstrike": null}` | Draws a red line through a step and fades it. This is the "6 steps → 2" move. `null` removes every strike. |
| dlabel | `{"dlabel": ["bulk", "2 clicks"]}`, `{"dlabel": ["bulk", "-4 steps"], "tone": "alert"}`, `{"dlabel": ["bulk", null]}` | Pops a badge onto the node's top-right corner. `null` removes it. |
| dlink | `{"dlink": ["pl", "Pipeline"]}`, `{"dlink": null}`, `{"dlink": null, "back": "card"}` | Splits the screen. The diagram moves to a left panel and the live app shrinks to the right. A glowing connector runs from the node to the real UI element, with a box around the element and a packet travelling the line. It tracks the element on every frame, so `zoom`, `scroll` and `click` keep working while it is shown. The second value is any normal stage target (`"Save"`, `"css:#id"`, `"has:…"`, `"label:…"`). Call `dlink` again to point at the next element. `null` restores the full-size app. `"back": "card"` also brings the diagram back full screen. |
| dzoom | `{"dzoom": "select"}`, `{"dzoom": "select", "go": "#pipe", "ms": 1200}` | Zoom-through: the camera flies into the node, the diagram fades out, and the live app is left on screen (the layer becomes `app`). `go` (a `#hash` only) navigates the app first, so the step turns into its real screen. `scale` caps the fly-in (default 6). |

In compare diagrams, ids can be prefixed `left:` or `right:` to pick one side, for example `{"dreveal": "right:bulk"}`. A plain id acts on every side that has it, so give the two sides different ids.

Every verb returns `nf:diagram <id>` when an id is unknown, so `demo.py check` lists bad ids.

## Before and after compare

```json
{"diagram": {
  "title": "Adding a candidate to a project",
  "compare": [
    {"numbered": true, "nodes": [{"id": "open", "label": "Open contact"}, {"id": "copy", "label": "Copy the name"}, "..."]},
    {"numbered": true, "nodes": [{"id": "select", "label": "Select rows"}, {"id": "bulk", "label": "Add to project"}]}
  ],
  "labels": ["Today · 6 steps", "New design · 2 steps"]
}, "modes": ["static", "manual"]}
```

Both sides use the same scale, so a step on the left is the same size as a step on the right. `modes` sets a mode per side. The usual choice: the old flow `static`, the new flow `manual`, revealed as the narrator speaks.

## Worked scene: "6 steps → 2"

The spec is `assets/diagrams/six-to-two.json`. Copy it into the storyboard's `media/` folder.

```json
{
  "id": "compare",
  "title": "Two steps instead of six",
  "say": "Today it takes six steps. You copy the name, search again, and set the status by hand. In the new design: select rows, then add to project. Two steps.",
  "setup": [{"diagram": "media/six-to-two.json", "modes": ["static", "manual"]}],
  "cues": [
    ["copy the name",  {"dstrike": "copy"}],
    ["search again",   {"dstrike": "search"}],
    ["set the status", {"dstrike": "status"}],
    ["select rows",    {"dreveal": "select"}],
    ["add to project", {"dreveal": "bulk"}],
    ["Two steps",      [{"dlabel": ["bulk", "2 clicks"]}, {"dflow": ["select", "bulk"]}]]
  ]
}
```

## Worked scene: from the diagram into the real UI

```json
{
  "id": "where",
  "say": "It all starts on the Pipeline tab. Select a few rows, and the bulk bar appears. Let's open it.",
  "setup": [{"diagram": {"title": "Where it lives", "nodes": [
      {"id": "open", "label": "Open project", "kind": "start"},
      {"id": "tab",  "label": "Pipeline tab"},
      {"id": "bulk", "label": "Bulk actions"}]}, "mode": "draw"}],
  "cues": [
    ["Pipeline tab",       {"dlink": ["tab", "Pipeline"]}],
    ["Select a few rows",  {"dlink": ["bulk", "css:thead input[type=checkbox]"]}],
    ["Let's open it",      [{"dlink": null, "back": "card"}, {"dzoom": "bulk", "after": 700}]]
  ]
}
```

For edge labels and packets: write the label as the third item of an edge, `["paid", "confirm", "yes"]`. The label pill fades in after its edge draws. `{"dflow": ["paid", "confirm", "run"]}` sends a packet along both edges in one smooth trip.

## External SVGs, for example from the `diagram-design` skill

1. Ask the `diagram-design` skill for an SVG and say: *"export as standalone SVG with a transparent background; give every box, arrow and label group a stable, short, kebab-case `id` (e.g. `web`, `api`, `web-to-api`); put each box and its text in one `<g id>`; draw arrows as `<path>` elements."*
2. Save it as `media/arch.svg`.
3. Show it with `{"diagram": "media/arch.svg", "mode": "manual"}`. Every top-level element with an id starts hidden. Then reveal: `{"dreveal": ["web", "web-to-api", "api"]}`. A revealed group fades in and its strokes draw on.
4. `draw` mode draws every stroke in document order. `build` reveals the top-level id'd elements one by one. `static` shows it as it is.
5. `dhighlight`, `dstrike` and `dlabel` work on any id. `dflow` takes a `<path>` id: `{"dflow": "web-to-api"}`.

Make the SVG's own colours suit the card's background (dark by default), or set the storyboard `theme` to match the SVG.

## Design rules

- Keep **seven nodes or fewer** on screen. Split a bigger flow across two scenes, or use `dzoom` to go deeper.
- Labels: **two to four words**, verb first ("Open contact", not "The user opens the contact record"). Put detail in `sub` or in the narration.
- Give each idea one visual move: a strike, a reveal, a highlight or a packet. Don't stack three on one cue.
- Use `decision` only for a real branch, and label both edges.
- Time cues to the noun that is spoken ("set the status") so the motion lands with the word.
- Use `build` when the narrator walks through it, `draw` for a cinematic opener, `static` and `manual` for compare and reveal scenes.
- Don't leave a `dflow` looping into the next scene. A new `diagram` clears flows by itself. On the app layer, use `{"dflow": null}`.

## Notes

- **Bug in `demo.py` (still present):** an action with a `"wait"` key is turned into a no-op before the generic plug-in branch runs. So `{"diagram": ..., "wait": 1200}` does nothing. Put `wait` on a separate `{"wait": 1200}` step until that is fixed.
- `dlink` scales the app frame to 68% with a CSS transform on `#frame`. `D.zoom` and the cursor still line up because both live inside the frame.
