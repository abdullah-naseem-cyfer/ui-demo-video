"""Regenerates the diagram templates here (diagram-design conventions on a 1600x900 video canvas).

    python -I build_templates.py <out-dir>

Edit labels/numbers below and re-run, or copy a template SVG and edit it by hand.
Ids: nodes are #n-<id>, edges #e-<from>-<to>, headline number #delta; every
node/edge carries data-step="N" (reveal order) and edge paths have pathLength="1"
for a draw-on (stroke-dasharray:1; stroke-dashoffset 1 -> 0).
"""
import json, sys, pathlib
OUT = pathlib.Path(sys.argv[1])
W, H = 1600, 900

STYLE = """
  <style>
    /* Theme-aware: inline the SVG and these pick up the storyboard theme vars; as an img the fallbacks (midnight) apply. */
    .t-title{font:400 48px var(--font-display,'Instrument Serif'),Georgia,serif;fill:var(--card-ink,#f5f7fa)}
    .t-eyebrow{font:500 16px 'Geist Mono',ui-monospace,monospace;letter-spacing:.18em;fill:var(--card-soft,#b4c8dd)}
    .t-name{font:600 26px var(--font,'Geist'),system-ui,sans-serif;fill:var(--card-ink,#f5f7fa)}
    .t-sub{font:400 18px 'Geist Mono',ui-monospace,monospace;fill:var(--card-soft,#b4c8dd)}
    .t-edge{font:500 15px 'Geist Mono',ui-monospace,monospace;letter-spacing:.06em;fill:var(--card-soft,#b4c8dd)}
    .t-big{font:600 64px var(--font,'Geist'),system-ui,sans-serif;fill:var(--card-hi,#8fd3ff)}
    .box{fill:var(--card-ink,#f5f7fa);fill-opacity:.05;stroke:var(--card-soft,#b4c8dd);stroke-width:1.5}
    .is-focal .box{fill:var(--accent,#0e7c86);fill-opacity:.18;stroke:var(--accent,#0e7c86);stroke-width:2.5}
    .is-muted{opacity:.55}
    .is-note .box{stroke-dasharray:6 4;fill-opacity:.02}
    .mask{fill:var(--card,#0a2540)}
    .edge{fill:none;stroke:var(--card-soft,#b4c8dd);stroke-width:2}
    .edge.is-focal{stroke:var(--accent,#0e7c86);stroke-width:3}
    .mk{fill:var(--card-soft,#b4c8dd)} .mk-a{fill:var(--accent,#0e7c86)}
    .bar{fill:var(--card-ink,#f5f7fa);fill-opacity:.10} .bar.is-focal{fill:var(--accent,#0e7c86);fill-opacity:1}
  </style>
  <defs>
    <marker id="arrow" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto"><polygon class="mk" points="0 0, 10 4, 0 8"/></marker>
    <marker id="arrow-accent" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto"><polygon class="mk-a" points="0 0, 10 4, 0 8"/></marker>
  </defs>"""


def svg(slug, title, desc, body, eyebrow):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="{slug}-title {slug}-desc">
  <title id="{slug}-title">{title}</title>
  <desc id="{slug}-desc">{desc}</desc>{STYLE}
  <text id="title" class="t-eyebrow" x="80" y="88">{eyebrow}</text>
  <text class="t-title" x="80" y="148">{title}</text>
{body}
</svg>
"""


def node(id_, x, y, w, h, label, sub="", kind="step", step=0, cls=""):
    rx = h // 2 if kind in ("start", "end") else 8
    shape = (f'<rect class="box" x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}"/>' if kind != "decision" else
             f'<polygon class="box" points="{x + w // 2},{y} {x + w},{y + h // 2} {x + w // 2},{y + h} {x},{y + h // 2}"/>')
    ty = y + h // 2 + (9 if not sub else -4)
    t = f'<text class="t-name" x="{x + w // 2}" y="{ty}" text-anchor="middle">{label}</text>'
    if sub:
        t += f'<text class="t-sub" x="{x + w // 2}" y="{ty + 30}" text-anchor="middle">{sub}</text>'
    return f'  <g id="n-{id_}" class="node k-{kind} {cls}" data-step="{step}">{shape}{t}</g>'


def path(pts, r=8):
    d = f"M{pts[0][0]},{pts[0][1]}"
    for i in range(1, len(pts) - 1):
        (x0, y0), (x1, y1), (x2, y2) = pts[i - 1], pts[i], pts[i + 1]
        sx = (x1 > x0) - (x1 < x0); sy = (y1 > y0) - (y1 < y0)
        ex = (x2 > x1) - (x2 < x1); ey = (y2 > y1) - (y2 < y1)
        d += f" L{x1 - sx * r},{y1 - sy * r} Q{x1},{y1} {x1 + ex * r},{y1 + ey * r}"
    return d + f" L{pts[-1][0]},{pts[-1][1]}"


def edge(a, b, pts, step=0, focal=False, label="", lx=0, ly=0):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        assert x0 == x1 or y0 == y1, f"diagonal edge {a}->{b}"
    c = "edge is-focal" if focal else "edge"
    m = "arrow-accent" if focal else "arrow"
    s = f'  <g id="e-{a}-{b}" class="edge-g" data-step="{step}"><path class="{c}" d="{path(pts)}" pathLength="1" marker-end="url(#{m})"/>'
    if label:
        w = len(label) * 11 + 16
        s += f'<rect class="mask" x="{lx - w // 2}" y="{ly - 18}" width="{w}" height="24"/><text class="t-edge" x="{lx}" y="{ly}" text-anchor="middle">{label}</text>'
    return s + "</g>"


def write(slug, spec, svgtext):
    (OUT / f"{slug}.json").write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    (OUT / f"{slug}.svg").write_text(svgtext, encoding="utf-8")


# 1. before/after: 6 steps today -> 2 steps new
old = ["Open contact", "Activity tab", "New activity", "Fill 9 fields", "Save", "Update status"]
bw, gap, y1 = 208, 48, 300
x0 = (W - (6 * bw + 5 * gap)) // 2
b = ['  <text class="t-eyebrow" x="80" y="268">TODAY · 6 STEPS</text>']
for i, l in enumerate(old):
    b.append(node(f"old{i + 1}", x0 + i * (bw + gap), y1, bw, 88, l, step=1, cls="is-muted"))
    if i:
        xa = x0 + i * (bw + gap) - gap
        b.append(edge(f"old{i}", f"old{i + 1}", [(xa, y1 + 44), (xa + gap - 4, y1 + 44)], step=1))
b.append('  <text class="t-eyebrow" x="80" y="548">NEW · 2 STEPS</text>')
nw, ng, y2 = 360, 96, 580
nx = (W - (2 * nw + ng)) // 2
b.append(node("new1", nx, y2, nw, 120, "Log call", "one inline panel", step=2, cls="is-focal"))
b.append(node("new2", nx + nw + ng, y2, nw, 120, "Done", "status set for you", kind="end", step=3, cls="is-focal"))
b.append(edge("new1", "new2", [(nx + nw, y2 + 60), (nx + nw + ng - 4, y2 + 60)], step=3, focal=True))
b.append(f'  <text id="delta" class="t-big" x="{W - 80}" y="{y2 + 84}" text-anchor="end" data-step="4">6 → 2</text>')
write("before-after-flow", {
    "title": "Logging a call: 6 steps → 2", "direction": "LR",
    "nodes": [{"id": f"old{i + 1}", "label": l, "kind": "step", "group": "before"} for i, l in enumerate(old)] +
             [{"id": "new1", "label": "Log call", "kind": "step", "group": "after"}, {"id": "new2", "label": "Done", "kind": "end", "group": "after"}],
    "edges": [[f"old{i}", f"old{i + 1}"] for i in range(1, 6)] + [["new1", "new2"]],
    "reveal": ["step:1 = all old*", "step:2 = new1", "step:3 = new2 + edge", "step:4 = #delta"]},
    svg("before-after-flow", "Logging a call: 6 steps → 2", "Today's six-step call logging flow compared with the new two-step flow.", "\n".join(b), "BEFORE / AFTER"))

# 2. user journey: start -> 4 stages (one focal) -> end, with a decision loop
st = [("start", "Sign up", "start", 200), ("connect", "Connect data", "step", 240), ("invite", "Invite team", "step", 240),
      ("report", "First report", "step", 240), ("share", "Share", "end", 200)]
gap = 56; tot = sum(s[3] for s in st) + gap * 4; x = (W - tot) // 2; y = 380
b, xs = [], {}
for i, (id_, l, k, w) in enumerate(st):
    sub = {"connect": "~2 min", "invite": "optional", "report": "aha moment"}.get(id_, "")
    b.append(node(id_, x, y, w, 104, l, sub, kind=k, step=i + 1, cls="is-focal" if id_ == "report" else ""))
    xs[id_] = (x, w); x += w + gap
ids = [s[0] for s in st]
for i in range(1, len(ids)):
    xa = xs[ids[i - 1]][0] + xs[ids[i - 1]][1]
    b.append(edge(ids[i - 1], ids[i], [(xa, y + 52), (xa + gap - 4, y + 52)], step=i + 1, focal=ids[i] == "report"))
# skip-invite path underneath (orthogonal, labelled)
ix, iw = xs["invite"]; cx, cw = xs["connect"]; rx_, rw = xs["report"]
sx, ex = cx + cw // 2, rx_ + rw // 2
b.append(edge("connect", "report", [(sx, y + 104), (sx, y + 196), (ex, y + 196), (ex, y + 108)], step=4, label="SKIP INVITE", lx=ix + iw // 2, ly=y + 186 - 10 - 8))
write("user-journey", {
    "title": "From sign-up to first shared report", "direction": "LR",
    "nodes": [{"id": i, "label": l, "kind": k} for i, l, k, _ in st],
    "edges": [[ids[i - 1], ids[i]] for i in range(1, len(ids))] + [["connect", "report"]]},
    svg("user-journey", "From sign-up to first shared report", "Five-stage onboarding journey with an optional invite step.", "\n".join(b), "USER JOURNEY"))

# 3. simple architecture: Browser -> Web app -> API -> {Database, Queue -> Worker}; API -> Payments (external)
b = []
L = {"browser": (80, 420, 220, 104, "Browser", "client"), "web": (360, 420, 240, 104, "Web app", "Next.js"),
     "api": (660, 420, 240, 104, "API", "REST · auth"), "db": (1000, 260, 240, 104, "Database", "Postgres"),
     "queue": (1000, 580, 240, 104, "Queue", "jobs"), "worker": (1300, 580, 220, 104, "Worker", "async"),
     "pay": (1300, 260, 220, 104, "Payments", "external")}
for i, (k, (x, y, w, h, l, s)) in enumerate(L.items()):
    b.append(node(k, x, y, w, h, l, s, kind="note" if k == "pay" else "step", step=i + 1, cls=("is-focal" if k == "api" else "") + (" is-note" if k == "pay" else "")))
b.append(edge("browser", "web", [(300, 472), (356, 472)], 2))
b.append(edge("web", "api", [(600, 472), (656, 472)], 3, focal=True))
b.append(edge("api", "db", [(900, 452), (950, 452), (950, 312), (996, 312)], 4, label="SQL", lx=917, ly=390))
b.append(edge("api", "queue", [(900, 492), (950, 492), (950, 632), (996, 632)], 5, label="ENQUEUE", lx=895, ly=570))
b.append(edge("queue", "worker", [(1240, 632), (1296, 632)], 6))
b.append(edge("db", "pay", [(1240, 312), (1296, 312)], 7, label="", lx=0, ly=0).replace('class="edge"', 'class="edge" stroke-dasharray="6 4"'))
write("architecture", {
    "title": "How the pieces fit", "direction": "LR",
    "nodes": [{"id": k, "label": v[4], "kind": "note" if k == "pay" else "step"} for k, v in L.items()],
    "edges": [["browser", "web"], ["web", "api"], ["api", "db"], ["api", "queue"], ["queue", "worker"], ["db", "pay"]]},
    svg("architecture", "How the pieces fit", "A browser talks to a web app and API, which writes to a database and a job queue.", "\n".join(b), "ARCHITECTURE"))

# 4. funnel + KPI: 4 stages, centred bars, conversion %, focal on the improved stage
stages = [("visits", "Visited pricing", 12480), ("trial", "Started trial", 3118), ("active", "Active day 7", 1497), ("paid", "Became paying", 412)]
b, top, bh, gap, maxw, bx = [], 240, 96, 32, 720, 600
for i, (id_, l, v) in enumerate(stages):
    w = max(8, round(maxw * v / stages[0][2] / 4) * 4)  # linear, baseline-anchored bars (dataviz: honest magnitude)
    y = top + i * (bh + gap)
    f = " is-focal" if id_ == "active" else ""
    conv = "" if not i else f"{v / stages[i - 1][2] * 100:.1f}% →"
    b.append(f'  <g id="n-{id_}" class="node k-step{f}" data-step="{i + 1}">'
             f'<text class="t-sub" x="{bx - 32}" y="{y + 40}" text-anchor="end">{l}</text>'
             f'<text class="t-name" x="{bx - 32}" y="{y + 74}" text-anchor="end">{v:,}</text>'
             f'<rect class="bar{f}" x="{bx}" y="{y + 16}" width="{w}" height="{bh - 32}" rx="4"/>'
             f'<text class="t-sub" x="{bx + w + 20}" y="{y + 56}">{conv}</text></g>')
b.append(f'  <text id="delta" class="t-big" x="{W - 80}" y="{top + 2 * (bh + gap) + 70}" text-anchor="end" data-step="5">+14.6 pts</text>')
write("funnel-kpi", {
    "title": "Where trials turn into customers", "direction": "TB",
    "nodes": [{"id": i, "label": f"{l} ({v:,})", "kind": "step"} for i, l, v in stages],
    "edges": [[stages[i - 1][0], stages[i][0]] for i in range(1, 4)],
    "note": "linear bar widths from a shared baseline; conversion shown as % of the previous stage"},
    svg("funnel-kpi", "Where trials turn into customers", "Four-stage funnel from pricing visits to paying customers.", "\n".join(b), "FUNNEL"))
print("ok")
