/* Animated diagrams on the stage (v2: illustrated explainers).
   Verbs: diagram, dreveal, dhighlight, dflow, dstrike, dlabel, dbadge, dlink, dzoom, dpulse, dcount, dswap, dfocus, dmerge, dsuccess, dprogress, dspin, dtally.
   A diagram is a JSON spec (auto-laid-out: flow, hub, integrations, journey/track, loop, compare, stack, funnel, orbit, grid, tally, scene),
   a .json file with a spec, or an external .svg whose element ids the verbs target. Icons come from icons.js (window.DICONS).
   Styling follows the diagram-design skill (hairline muted edges, mono caps edge labels, stroked generic icons, filled brand marks), scaled for 1080p video. */
(() => {
const NS = 'http://www.w3.org/2000/svg', $ = id => document.getElementById(id);
const E = (tag, attrs = {}, parent) => { const e = document.createElementNS(NS, tag); for (const k in attrs) if (attrs[k] != null) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; };
const media = s => /^(https?:|data:|\/)/.test(s) ? s : '/__demo__/media/' + s.replace(/\\/g, '/').split('/').map(encodeURIComponent).join('/');
const warn = m => console.warn('DEMO err:' + m);
const list = a => Array.isArray(a) ? a : [a];
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const raf2 = fn => requestAnimationFrame(() => requestAnimationFrame(fn));
const easeIO = x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2, easeOut = x => 1 - Math.pow(1 - x, 4);
let G = null;           // the diagram on screen: {root, panes:[{svg, side, ext, lay}], pending}
let ctx, uid = 0;
const tw = (s, size, weight) => { ctx = ctx || document.createElement('canvas').getContext('2d'); ctx.font = `${weight} ${size}px ${getComputedStyle(document.body).fontFamily}`; return ctx.measureText(s).width; };
function wrap(s, max = 20) {
  if (s.length <= max) return [s];
  let best = -1; const mid = s.length / 2;
  for (let i = 0; i < s.length; i++) if (s[i] === ' ' && (best < 0 || Math.abs(i - mid) < Math.abs(best - mid))) best = i;
  return best < 0 ? [s] : [s.slice(0, best), s.slice(best + 1)];
}
function prep(el) { const L = el.getTotalLength ? el.getTotalLength() : 0; el.style.setProperty('--L', (L + 2).toFixed(1) + 'px'); el.classList.add('dd'); }
const T = (parent, cls, x, y, s, anchor = 'middle') => { const t = E('text', {class: cls, x, y, 'text-anchor': anchor}, parent); t.textContent = s; return t; };
function tween(ms, fn, ease = easeIO) { const t0 = performance.now(); return new Promise(res => { const f = now => { const k = Math.min(1, (now - t0) / ms); fn(ease(k)); k < 1 ? requestAnimationFrame(f) : res(); }; requestAnimationFrame(f); }); }
function isLight() {   // light themes get softer shadows and a bordered logo tile
  const c = getComputedStyle(document.documentElement).getPropertyValue('--card').trim() || '#14213a';
  const cv = document.createElement('canvas').getContext('2d'); cv.fillStyle = c; const h = cv.fillStyle;
  if (!/^#/.test(h)) return false;
  const n = parseInt(h.slice(1), 16);
  return (0.299 * (n >> 16) + 0.587 * (n >> 8 & 255) + 0.114 * (n & 255)) / 255 > .6;
}

// ---------- icons and brand logos ----------
const BALIAS = {gcp: 'googlecloud', 'google-cloud': 'googlecloud', postgres: 'postgresql', k8s: 'kubernetes', gcal: 'googlecalendar', 'google-calendar': 'googlecalendar',
  teams: 'microsoftteams', outlook: 'microsoftoutlook', azure: 'microsoftazure', aws: 'amazonwebservices'};
const bslug = s => BALIAS[String(s).toLowerCase()] || String(s).toLowerCase().replace(/[^a-z0-9]/g, '');
const brands = {};
function brandData(s) {   // the cache scripts/icons.py writes, then the Simple Icons CDN, else null (a monogram is drawn)
  return brands[s] = brands[s] || fetch(media('.demo-work/icons/' + s + '.json')).then(r => r.ok ? r.json() : Promise.reject())
    .catch(() => fetch(`https://cdn.jsdelivr.net/npm/simple-icons@latest/icons/${s}.svg`).then(r => r.ok ? r.text() : Promise.reject()).then(t => ({path: (/\sd="([^"]+)"/.exec(t) || [])[1], hex: null})))
    .then(d => d && d.path ? d : null).catch(() => null);
}
// Draw icon `name` centred at x,y, `size` px. "brand:<slug>" draws a logo (async). Returns the <g>.
function icon(parent, name, size, x, y, o = {}) {
  name = String(name || '');
  if (name.startsWith('brand:')) {
    const s = bslug(name.slice(6)), g = E('g', {class: 'brand' + (o.mono ? ' mono' : ''), 'data-brand': s, transform: `translate(${x - size / 2},${y - size / 2}) scale(${size / 24})`}, parent);
    brandData(s).then(d => {
      if (d) { const p = E('path', {d: d.path}, g); if (!o.mono && d.hex) { p.style.fill = d.hex; g.dataset.hex = d.hex; } }
      else { E('rect', {x: 1, y: 1, width: 22, height: 22, rx: 6, class: 'mono-bg'}, g); T(g, 'mono-t', 12, 16, s.slice(0, 2).toUpperCase()); }
    });
    return g;
  }
  const g = E('g', {class: 'ic', transform: `translate(${x - size / 2},${y - size / 2}) scale(${size / 24})`, 'stroke-width': size >= 36 ? 1.5 : 1.75}, parent);
  const svg = (window.DICONS || {})[name];
  if (svg) g.innerHTML = svg; else { if (name) warn('unknown icon ' + name); T(g, 'ic-t', 12, 17, (o.fallback || name || '?').slice(0, 1).toUpperCase()); }
  return g;
}

// ---------- node measurement: anchor box (aw×ah, centred on the node origin) + full extent bb ----------
const BELOW = new Set(['icon', 'logo', 'avatar', 'doc', 'device', 'unit']);
function normalise(n, layoutName) {
  n = typeof n === 'string' ? {id: n, label: n} : {...n};
  if (n.brand && !n.icon) n.icon = 'brand:' + n.brand;
  const def = {compare: 'item', grid: 'feature', stack: 'bar', funnel: 'band', tally: 'unit'}[layoutName];
  n.kind = n.kind || def || (n.icon ? (String(n.icon).startsWith('brand:') ? 'logo' : 'icon') : layoutName === 'flow' ? 'step' : 'icon');
  if (/^(start-end|start|end|startend)$/.test(n.kind)) n.kind = 'startend';
  return n;
}
function measure(n) {
  const k = n.kind, label = String(n.label ?? n.id);
  n.lines = label === '' ? [] : wrap(label, BELOW.has(k) ? 16 : k === 'feature' ? 22 : 24);
  const lw = n.lines.length ? Math.max(...n.lines.map(l => tw(l, 24, 600))) : 0, sw = n.sub ? tw(n.sub, 18, 400) : 0;
  const box = (aw, ah, r) => { n.aw = aw; n.ah = ah; n.r = r; n.bb = [-aw / 2, -ah / 2, aw / 2, ah / 2]; };
  if (BELOW.has(k)) {
    const big = n.size || (n.big ? 1.25 : 1);
    let [aw, ah, r] = k === 'avatar' ? [96, 96, 48] : k === 'doc' ? [92, 118, 10] : n.round ? [92, 92, 46] : [104, 104, 28];
    if (k === 'device') [aw, ah, r] = ({phone: [86, 156], monitor: [196, 150], tablet: [140, 180]}[n.device] || [220, 140]).concat(12);
    aw *= big; ah *= big; box(aw, ah, r * big);
    if (k === 'unit') { n.lines = []; n.bb[3] = ah / 2 + 52; return n; }
    const lh = n.lines.length * 30 + (n.sub ? 26 : 0), w = Math.max(aw, lw, sw);
    n.ly = ah / 2 + 38; n.bb = [-w / 2, -ah / 2, w / 2, ah / 2 + (lh ? lh + 14 : 0)];
  } else if (k === 'metric') { box(Math.max(250, tw(String(n.value ?? ''), 64, 600) + 64, tw(label, 20, 500) + (n.icon ? 104 : 64)), n.delta ? 178 : 150, 24); }
  else if (k === 'chip') { box(tw(label, 22, 600) + (n.icon ? 40 : 0) + 52, 58, 29); }
  else if (k === 'item') { n.aw = n.ah = 64; n.r = 18; n.bb = [-32, -32, 32 + 22 + Math.max(lw, sw), 32]; }
  else if (k === 'feature') { box(Math.max(340, lw + 60, sw + 60), 214, 24); }
  else if (k === 'bar') { box(n._w || 820, 92, 22); }
  else if (k === 'band') { box(n._wt || 900, 96, 14); const xr = -(n._W0 || 900) / 2 - 40; n.bb = [xr - lw - 84, -48, n.aw / 2, 48]; n._xr = xr; n._lw = lw; }
  else {   // legacy flowchart shapes
    const w = Math.max(lw, sw), h = n.lines.length * 30 + (n.sub ? 26 : 0), ic = n.icon ? 44 : 0;
    if (k === 'decision') box(w * 1.45 + 96, Math.max(124, h * 1.9 + 30), 0);
    else if (k === 'startend') { const H = Math.max(70, h + 36); box(w + 76 + ic, H, H / 2); }
    else if (k === 'note') box(w + 48, h + 32, 12);
    else box(Math.max(190, w + 64 + ic + (n.num ? 46 : 0)), Math.max(86, h + 44), 18);
  }
  return n;
}
const port = (n, s) => s === 'r' ? [n.cx + n.aw / 2, n.cy] : s === 'l' ? [n.cx - n.aw / 2, n.cy] : s === 't' ? [n.cx, n.cy + n.bb[1]] : [n.cx, n.cy + n.bb[3]];
const ext = n => [n.cx + n.bb[0], n.cy + n.bb[1], n.cx + n.bb[2], n.cy + n.bb[3]];

// ---------- edges ----------
function chev(tip, d) { const q = [-d[1], d[0]]; return `M${tip[0] - d[0] * 11 + q[0] * 6.5},${tip[1] - d[1] * 11 + q[1] * 6.5}L${tip}L${tip[0] - d[0] * 11 - q[0] * 6.5},${tip[1] - d[1] * 11 - q[1] * 6.5}`; }
const unit = (a, b) => { const dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy) || 1; return [dx / L, dy / L]; };
function curve(p1, tip, axis, gap = 10) {   // a cubic leaving and entering perpendicular to the boxes
  const h = axis === 'h', s = Math.sign(h ? tip[0] - p1[0] : tip[1] - p1[1]) || 1;
  const a = h ? [p1[0] + s * gap, p1[1]] : [p1[0], p1[1] + s * gap], b = h ? [tip[0] - s * gap, tip[1]] : [tip[0], tip[1] - s * gap];
  const k = Math.max(28, Math.abs(h ? b[0] - a[0] : b[1] - a[1]) * .5);
  const c1 = h ? [a[0] + s * k, a[1]] : [a[0], a[1] + s * k], c2 = h ? [b[0] - s * k, b[1]] : [b[0], b[1] - s * k];
  return {d: `M${a}C${c1} ${c2} ${b}`, a, b, d0: h ? [-s, 0] : [0, -s], d1: h ? [s, 0] : [0, s]};
}
function clip(n, toward, pad = 14) {   // where a ray from the node's anchor centre toward a point leaves its padded extent
  const [x0, y0, x1, y1] = ext(n), c = [n.cx, n.cy], d = unit(c, toward);
  let t = Infinity;
  if (d[0] > 1e-6) t = Math.min(t, (x1 + pad - c[0]) / d[0]); if (d[0] < -1e-6) t = Math.min(t, (x0 - pad - c[0]) / d[0]);
  if (d[1] > 1e-6) t = Math.min(t, (y1 + pad - c[1]) / d[1]); if (d[1] < -1e-6) t = Math.min(t, (y0 - pad - c[1]) / d[1]);
  if (BELOW.has(n.kind)) t = Math.min(t, Math.max(n.aw, n.ah) / 2 + pad + (d[1] > .3 ? n.bb[3] - n.ah / 2 : 0));
  return [c[0] + d[0] * t, c[1] + d[1] * t];
}
function route(e, a, b, how) {
  let r;
  if (how === 'straight') { const p = clip(a, [b.cx, b.cy]), q = clip(b, [a.cx, a.cy]), u = unit(p, q); r = {d: `M${p}L${q}`, a: p, b: q, d0: [-u[0], -u[1]], d1: u}; }
  else {
    const dx = b.cx - a.cx, dy = b.cy - a.cy, axis = how || (Math.abs(dx) > Math.abs(dy) * .8 ? 'h' : 'v');
    r = axis === 'h' ? curve(port(a, dx >= 0 ? 'r' : 'l'), port(b, dx >= 0 ? 'l' : 'r'), 'h') : curve(port(a, dy >= 0 ? 'b' : 't'), port(b, dy >= 0 ? 't' : 'b'), 'v');
  }
  Object.assign(e, r);
}

// ---------- layouts: each sets n.cx/n.cy and edge paths ----------
function edgesOf(spec, nodes, by, chain) {
  const raw = spec.edges || (chain ? nodes.slice(1).map((n, i) => [nodes[i].id, n.id]) : []);
  return raw.map(e => Array.isArray(e) ? {from: e[0], to: e[1], label: e[2]} : {...e})
    .filter(e => (by[e.from] && by[e.to]) || (warn(`diagram edge ${e.from}>${e.to}: unknown node`), false));
}
const L = {};
L.flow = (spec, nodes, by) => {
  const LR = (spec.direction || 'LR').toUpperCase() !== 'TB';
  const edges = edgesOf(spec, nodes, by, true);
  const out = {}, inc = {}, st = {}, rank = {};
  nodes.forEach(n => { out[n.id] = []; inc[n.id] = []; });
  edges.forEach(e => out[e.from].push(e));
  const visit = id => { st[id] = 1; for (const e of out[id]) { if (st[e.to] === 1) e.back = true; else if (!st[e.to]) visit(e.to); } st[id] = 2; };
  nodes.forEach(n => st[n.id] || visit(n.id));
  edges.forEach(e => !e.back && e.from !== e.to && inc[e.to].push(e.from));
  const rk = id => rank[id] ?? (rank[id] = by[id].rank ?? (inc[id].length ? Math.max(...inc[id].map(u => rk(u) + 1)) : 0));
  const layers = [];
  nodes.forEach((n, i) => { n.i = i; (layers[rk(n.id)] ||= []).push(n); });
  const LY = layers.filter(Boolean);
  LY.forEach((ly, li) => {
    if (li) ly.sort((a, b) => { const bc = n => { const p = inc[n.id].map(u => by[u].pos).filter(x => x != null); return p.length ? p.reduce((s, x) => s + x, 0) / p.length : n.i; }; return bc(a) - bc(b) || a.i - b.i; });
    ly.forEach((n, k) => { n.pos = k; n.layer = li; });
  });
  // a uniform cross-axis box, so tiles line up even when one label wraps
  const mT = Math.min(...nodes.map(n => n.bb[1])), mB = Math.max(...nodes.map(n => n.bb[3])), mL = Math.min(...nodes.map(n => n.bb[0])), mR = Math.max(...nodes.map(n => n.bb[2]));
  const GAP_L = LR ? 120 : 64, GAP_N = 52, len = LR ? mB - mT : mR - mL; let off = 0;
  for (const ly of LY) {
    const thick = Math.max(...ly.map(n => LR ? n.bb[2] - n.bb[0] : n.bb[3] - n.bb[1]));
    let p = -(ly.length * len + GAP_N * (ly.length - 1)) / 2;
    for (const n of ly) {
      if (LR) { n.cx = off + thick / 2 - (n.bb[0] + n.bb[2]) / 2; n.cy = p - mT; } else { n.cy = off - n.bb[1] + (thick - (n.bb[3] - n.bb[1])) / 2; n.cx = p - mL; }
      p += len + GAP_N;
    }
    off += thick + GAP_L;
  }
  const X = nodes.map(ext), y0 = Math.min(...X.map(x => x[1])), y1 = Math.max(...X.map(x => x[3])), x0 = Math.min(...X.map(x => x[0])), x1 = Math.max(...X.map(x => x[2]));
  for (const e of edges) {
    const a = by[e.from], b = by[e.to];
    if (e.back) {
      if (LR) { const p = port(a, 'b'), q = port(b, 'b'), dip = y1 + 60; Object.assign(e, {d: `M${p[0]},${p[1] + 8}C${p[0]},${dip} ${q[0]},${dip} ${q[0]},${q[1] + 8}`, a: [p[0], p[1] + 8], b: [q[0], q[1] + 8], d0: [0, -1], d1: [0, -1]}); }
      else { const p = port(a, 'r'), q = port(b, 'r'), dip = x1 + 70; Object.assign(e, {d: `M${p[0] + 8},${p[1]}C${dip},${p[1]} ${dip},${q[1]} ${q[0] + 8},${q[1]}`, a: [p[0] + 8, p[1]], b: [q[0] + 8, q[1]], d0: [-1, 0], d1: [-1, 0]}); }
    } else if (a.layer === b.layer) route(e, a, b, LR ? 'v' : 'h');
    else if (b.layer - a.layer > 1) {
      if (LR) { const p = port(a, 't'), q = port(b, 't'), dip = y0 - 70; Object.assign(e, {d: `M${p[0]},${p[1] - 8}C${p[0]},${dip} ${q[0]},${dip} ${q[0]},${q[1] - 8}`, a: [p[0], p[1] - 8], b: [q[0], q[1] - 8], d0: [0, -1], d1: [0, 1]}); }
      else { const p = port(a, 'l'), q = port(b, 'l'), dip = x0 - 80; Object.assign(e, {d: `M${p[0] - 8},${p[1]}C${dip},${p[1]} ${dip},${q[1]} ${q[0] - 8},${q[1]}`, a: [p[0] - 8, p[1]], b: [q[0] - 8, q[1]], d0: [1, 0], d1: [1, 0]}); }
    } else route(e, a, b, LR ? 'h' : 'v');
  }
  return {edges, order: nodes.slice().sort((a, b) => a.layer - b.layer || a.pos - b.pos).map(n => n.id)};
};
L.hub = (spec, nodes, by) => {
  const c = by[spec.center] || nodes[0], rim = nodes.filter(n => n !== c), N = rim.length;
  c.cx = c.cy = 0;
  const rx = spec.rx || Math.max(470, 160 + N * 40), ry = spec.ry || 290, a0 = -90 + (N % 2 === 0 ? 180 / N : 0);
  rim.forEach((n, i) => { const a = (a0 + i * 360 / N) * Math.PI / 180; n.cx = Math.cos(a) * rx; n.cy = Math.sin(a) * ry; });
  const edges = spec.edges ? edgesOf(spec, nodes, by) : rim.map(n => spec.flow === 'in' ? {from: n.id, to: c.id} : {from: c.id, to: n.id});
  edges.forEach(e => route(e, by[e.from], by[e.to], 'straight'));
  return {edges, order: [c.id, ...rim.map(n => n.id)], arrows: !!spec.arrows};
};
L.integrations = (spec, nodes, by) => {
  const c = by[spec.center] || nodes[0]; if (!c.size && !c.big) { c.big = true; measure(c); }
  if (!c.tone) c.tone = 'accent';
  return {...L.hub(spec, nodes, by), edgeStyle: spec.edgeStyle || 'gradient', ends: spec.ends ?? true};
};
L.journey = (spec, nodes, by) => {
  const TB = (spec.direction || '').toUpperCase() === 'TB';
  const gap = TB ? Math.max(170, ...nodes.map(n => n.ah + 60)) : Math.max(250, ...nodes.map(n => n.bb[2] - n.bb[0] + 70));
  nodes.forEach((n, i) => { const o = (i - (nodes.length - 1) / 2) * gap; n.cx = TB ? 0 : o; n.cy = TB ? o : 0;
    if (TB && n.lines.length) {   // vertical rail: labels sit to the right so the rail never runs through them
      const lw = Math.max(...n.lines.map(l => tw(l, 24, 600)), n.sub ? tw(n.sub, 18, 400) : 0);
      n.out = {x: n.aw / 2 + 24, y: 8 - (n.lines.length - 1) * 15 - (n.sub ? 13 : 0), anchor: 'start'}; n.bb = [-n.aw / 2, -n.ah / 2, n.aw / 2 + 24 + lw, n.ah / 2]; } });
  return {edges: edgesOf(spec, nodes, by), order: nodes.map(n => n.id), track: TB ? 'v' : 'h'};
};
L.track = L.journey;
L.loop = (spec, nodes, by) => {   // a repeating cycle: nodes on a ring, arcs between them, a centre badge ("× 5")
  const N = nodes.length, R = spec.radius || Math.max(220, 70 + N * 45);
  nodes.forEach((n, i) => {
    n._a = (-90 + i * 360 / N) * Math.PI / 180; n.cx = Math.cos(n._a) * R; n.cy = Math.sin(n._a) * R;
    const ux = Math.cos(n._a), uy = Math.sin(n._a), d = n.aw / 2 + 22, lw = Math.max(0, ...n.lines.map(l => tw(l, 24, 600)), n.sub ? tw(n.sub, 18, 400) : 0);
    const side = Math.abs(ux) > .35, anchor = ux > .35 ? 'start' : ux < -.35 ? 'end' : 'middle';
    const lx = ux * d, ly = side ? uy * d + 8 - (n.lines.length - 1) * 15 : uy > 0 ? n.ah / 2 + 36 : -n.ah / 2 - 18 - (n.lines.length - 1) * 30 - (n.sub ? 26 : 0);
    n.out = {x: lx, y: ly, anchor};
    const x0 = anchor === 'start' ? lx : anchor === 'end' ? lx - lw : lx - lw / 2;
    n.bb = [Math.min(-n.aw / 2, x0), Math.min(-n.ah / 2, ly - 24), Math.max(n.aw / 2, x0 + lw), Math.max(n.ah / 2, ly + (n.lines.length - 1) * 30 + (n.sub ? 26 : 0) + 8)];
  });
  const edges = spec.edges ? edgesOf(spec, nodes, by) : nodes.map((n, i) => ({from: n.id, to: nodes[(i + 1) % N].id}));
  edges.forEach(e => {
    const a = by[e.from], b = by[e.to], da = (a.aw / 2 + 16) / R, db = (b.aw / 2 + 16) / R;
    let a1 = a._a + da, a2 = b._a - db; if (a2 < a1) a2 += Math.PI * 2;
    const p = [Math.cos(a1) * R, Math.sin(a1) * R], q = [Math.cos(a2) * R, Math.sin(a2) * R];
    Object.assign(e, {d: `M${p}A${R} ${R} 0 0 1 ${q}`, a: p, b: q, d0: [Math.sin(a1), -Math.cos(a1)], d1: [-Math.sin(a2), Math.cos(a2)]});
  });
  return {edges, order: nodes.map(n => n.id), deco: [{badge: spec.badge, sub: spec.badgeSub}], spin: R};
};
L.compare = (spec, nodes, by) => {
  const cols = [spec.before || {}, spec.after || {}], edges = [], deco = [];
  const H = Math.max(...cols.map(c => ((c.nodes || []).length - 1) * 100));
  cols.forEach((col, ci) => {
    const ns = (col.nodes || []).map(x => by[typeof x === 'string' ? x : x.id]).filter(Boolean);
    const x = ci ? 150 : -560;
    ns.forEach((n, i) => { n.cx = x; n.cy = -H / 2 + i * 100; n.side = ci ? 'after' : 'before'; });   // both sides share a top baseline
    if (col.connect !== false) ns.slice(1).forEach((n, i) => { const e = {from: ns[i].id, to: n.id, plain: true}; route(e, ns[i], n, 'v'); edges.push(e); });
    deco.push({chip: col.label || (ci ? 'New' : 'Today'), x: x - 32, y: -H / 2 - 96, after: !!ci});
  });
  deco.push({divider: true, x: 0, y0: -H / 2 - 110, y1: H / 2 + 40});
  return {edges, order: nodes.map(n => n.id), deco, arrows: false};
};
L.stack = (spec, nodes) => {
  const w = Math.max(820, ...nodes.map(n => tw(String(n.label ?? n.id), 26, 600) + (n.sub ? tw(n.sub, 18, 400) : 0) + 220));
  nodes.forEach((n, i) => { n._w = w - (spec.taper ? i * 40 : 0); measure(n); n.cx = 0; n.cy = (i - (nodes.length - 1) / 2) * 108; });
  return {edges: [], order: nodes.map(n => n.id)};
};
L.funnel = (spec, nodes) => {
  const N = nodes.length, W0 = spec.width || 980, step = (W0 - W0 * .4) / Math.max(1, N);
  nodes.forEach((n, i) => { n._wt = W0 - i * step; n._wb = W0 - (i + 1) * step + 8; n._W0 = W0; n._i = i; n._N = N; measure(n); n.cx = 0; n.cy = (i - (N - 1) / 2) * 106; });
  return {edges: [], order: nodes.map(n => n.id)};
};
L.orbit = (spec, nodes, by) => {
  const c = by[spec.center] || nodes[0], rim = nodes.filter(n => n !== c), R = spec.radius || 310;
  c.cx = c.cy = 0; if (!c.tone) c.tone = 'accent';
  rim.forEach((n, i) => { n._a = -90 + i * 360 / rim.length; n.cx = Math.cos(n._a * Math.PI / 180) * R; n.cy = Math.sin(n._a * Math.PI / 180) * R; });
  return {edges: edgesOf(spec, nodes, by), order: [c.id, ...rim.map(n => n.id)], orbit: {R, rim, speed: spec.speed ?? 4}, extra: [-R - 120, -R - 80, R + 120, R + 130]};
};
L.grid = (spec, nodes) => {
  const N = nodes.length, cols = spec.cols || (N <= 3 ? N : N === 4 ? 2 : N <= 6 ? 3 : 4), W = Math.max(...nodes.map(n => n.aw)), H = 214, g = 28;
  nodes.forEach((n, i) => { n.aw = W; n.bb = [-W / 2, -H / 2, W / 2, H / 2]; const r = Math.floor(i / cols), k = i % cols, inRow = Math.min(cols, N - r * cols);
    n.cx = (k - (inRow - 1) / 2) * (W + g); n.cy = (r - (Math.ceil(N / cols) - 1) / 2) * (H + g); });
  return {edges: [], order: nodes.map(n => n.id)};
};
L.tally = (spec, nodes) => {   // unit icons, each with `per` dots that fill as the count rises; a big counter underneath
  nodes.forEach((n, i) => { n.cx = (i - (nodes.length - 1) / 2) * 150; n.cy = 0; n.per = spec.per || 4; });
  return {edges: [], order: nodes.map(n => n.id), deco: [{counter: true, label: spec.label || '', y: 120}], extra: [-200, 120, 200, 320]};
};
L.scene = (spec, nodes, by) => {
  nodes.forEach((n, i) => { const [c, r] = n.at || [i * 2 + 1, 4]; n.cx = c * 140; n.cy = r * 110; });
  const edges = edgesOf(spec, nodes, by);
  edges.forEach(e => route(e, by[e.from], by[e.to], e.route));
  return {edges, order: nodes.map(n => n.id), extra: spec.frame ? [0, 0, 1680, 880] : null};
};

function layout(spec) {
  const name = spec.layout || 'flow';
  if (!L[name]) throw new Error('unknown layout ' + name + ' (use ' + Object.keys(L).join(', ') + ')');
  let raw = spec.nodes || [];
  if (name === 'compare') raw = [...(spec.before?.nodes || []), ...(spec.after?.nodes || [])];
  if (name === 'tally' && !spec.nodes) raw = Array.from({length: spec.units || 5}, (_, i) => ({id: 'u' + (i + 1), icon: spec.icon || 'box'}));
  const groups0 = [...(spec.groups || [])];
  let si = 0;
  const nodes = raw.map(n => normalise(n, name)).filter(n => n.kind !== 'group' || (groups0.push(n), false));
  if (spec.nodeShape === 'circle') nodes.forEach(n => { if (n.round == null && (n.kind === 'icon' || n.kind === 'logo')) n.round = true; });
  if (spec.numbered) nodes.forEach(n => { if (n.kind !== 'note') n.num = ++si; });
  nodes.forEach(measure);
  const by = Object.fromEntries(nodes.map(n => [n.id, n]));
  const r = L[name](spec, nodes, by);
  const groups = groups0.map(g => {
    const m = (g.nodes || g.children || []).map(id => by[id]).filter(Boolean);
    if (!m.length) return null;
    const X = m.map(ext);
    return {label: g.label, icon: g.icon || (g.brand ? 'brand:' + g.brand : null), nodes: m.map(n => n.id), x: Math.min(...X.map(x => x[0])) - 34, y: Math.min(...X.map(x => x[1])) - 66,
      x2: Math.max(...X.map(x => x[2])) + 34, y2: Math.max(...X.map(x => x[3])) + 30};
  }).filter(Boolean);
  const bx = [...nodes.map(ext), ...groups.map(g => [g.x, g.y, g.x2, g.y2])];
  (r.deco || []).forEach(d => d.chip ? bx.push([d.x, d.y - 24, d.x + 300, d.y + 24]) : d.divider && bx.push([d.x, d.y0, d.x, d.y1]));
  if (r.extra) bx.push(r.extra);
  r.edges.forEach(e => { const m = /C([-\d.]+),([-\d.]+) ([-\d.]+),([-\d.]+)/.exec(e.d); if (m) bx.push([Math.min(+m[1], +m[3]), Math.min(+m[2], +m[4]), Math.max(+m[1], +m[3]), Math.max(+m[2], +m[4])]); });
  const x0 = Math.min(...bx.map(b => b[0])), y0 = Math.min(...bx.map(b => b[1])), x1 = Math.max(...bx.map(b => b[2])), y1 = Math.max(...bx.map(b => b[3]));
  const M = 44;
  return {name, nodes, by, groups, ...r, arrows: r.arrows ?? spec.arrows ?? true, edgeStyle: spec.edgeStyle || r.edgeStyle || 'solid', ends: spec.ends ?? r.ends ?? false,
    vb: [x0 - M, y0 - M, x1 - x0 + 2 * M, y1 - y0 + 2 * M]};
}

// ---------- drawing ----------
function tile(g, n, cls = 'tile') {
  const w = n.aw, h = n.ah, r = n.r;
  if (n.kind === 'avatar' || n.round) { E('circle', {class: cls, r: w / 2}, g); E('circle', {class: 'sheen', r: w / 2 - 1}, g); return; }
  E('rect', {class: cls, x: -w / 2, y: -h / 2, width: w, height: h, rx: r}, g);
  E('rect', {class: 'sheen', x: -w / 2 + 1, y: -h / 2 + 1, width: w - 2, height: h - 2, rx: r - 1}, g);
}
function labelsBelow(g, n) {
  if (n.out) { n.lines.forEach((l, i) => T(g, 'lbl', n.out.x, n.out.y + i * 30, l, n.out.anchor)); if (n.sub) T(g, 'sub', n.out.x, n.out.y + (n.lines.length - 1) * 30 + 26, n.sub, n.out.anchor); return; }
  n.lines.forEach((l, i) => T(g, 'lbl', 0, n.ly + i * 30, l));
  if (n.sub) T(g, 'sub', 0, n.ly + (n.lines.length - 1) * 30 + 26, n.sub);
}
function initials(s) { const w = String(s).split(/\s+/).filter(Boolean); return ((w[0] || '?')[0] + (w[1] ? w[1][0] : '')).toUpperCase(); }
function drawNode(inn, n) {
  const k = n.kind, w = n.aw, h = n.ah, mono = n.tone === 'mono', sz = n.size || (n.big ? 1.25 : 1);
  if (k === 'icon') { tile(inn, n); icon(inn, n.icon, (n.round ? 42 : 46) * sz, 0, 0, {fallback: String(n.label ?? n.id)}); labelsBelow(inn, n); }
  else if (k === 'unit') { tile(inn, n); icon(inn, n.icon, 44, 0, 0); const per = n.per || 4; for (let i = 0; i < per; i++) E('circle', {class: 'tdot', cx: (i - (per - 1) / 2) * 22, cy: h / 2 + 30, r: 7}, inn); }
  else if (k === 'logo') { tile(inn, n, mono ? 'tile' : 'tile logo-tile'); icon(inn, n.icon, (n.round ? 44 : 52) * sz, 0, 0, {mono}); labelsBelow(inn, n); }
  else if (k === 'avatar') {
    tile(inn, n, 'tile av');
    if (n.photo) { const id = 'dgc' + (++uid); E('circle', {r: w / 2 - 3}, E('clipPath', {id}, inn)); E('image', {href: media(n.photo), x: -w / 2, y: -h / 2, width: w, height: h, 'clip-path': `url(#${id})`, preserveAspectRatio: 'xMidYMid slice'}, inn); }
    else if (n.icon) icon(inn, n.icon, 44, 0, 0); else T(inn, 'ini', 0, 10, n.initials || initials(n.label ?? n.id));
    labelsBelow(inn, n);
  } else if (k === 'doc') {
    E('path', {class: 'tile', d: `M${-w / 2 + 8},${-h / 2}H${w / 2 - 28}L${w / 2},${-h / 2 + 28}V${h / 2 - 8}a8 8 0 0 1-8 8H${-w / 2 + 8}a8 8 0 0 1-8-8V${-h / 2 + 8}a8 8 0 0 1 8-8Z`}, inn);
    E('path', {class: 'fold', d: `M${w / 2 - 28},${-h / 2}V${-h / 2 + 20}a8 8 0 0 0 8 8H${w / 2}`}, inn);
    [-18, -2, 14, 30].forEach((y, i) => E('line', {class: 'docl' + (i ? '' : ' hd'), x1: -w / 2 + 18, x2: i === 3 ? 4 : w / 2 - 18 - (i ? 0 : 20), y1: y, y2: y}, inn));
    if (n.icon) { const b = E('g', {class: 'dbdg', transform: `translate(${w / 2 - 6},${h / 2 - 6})`}, inn); E('circle', {r: 20}, b); icon(b, n.icon, 20, 0, 0); }
    labelsBelow(inn, n);
  } else if (k === 'device') {
    const d = n.device || 'laptop';
    let sx, sy, sw, sh;
    if (d === 'phone' || d === 'tablet') { E('rect', {class: 'tile dev', x: -w / 2, y: -h / 2, width: w, height: h, rx: d === 'phone' ? 18 : 16}, inn); [sx, sy, sw, sh] = [-w / 2 + 7, -h / 2 + 8, w - 14, h - 16]; }
    else if (d === 'monitor') { E('path', {class: 'dev-st', d: `M-18,${h / 2 - 32}L-26,${h / 2 - 6}H26L18,${h / 2 - 32}`}, inn); E('rect', {class: 'tile dev', x: -w / 2, y: -h / 2, width: w, height: h - 30, rx: 10}, inn); [sx, sy, sw, sh] = [-w / 2 + 8, -h / 2 + 8, w - 16, h - 46]; }
    else { E('rect', {class: 'tile dev', x: -w / 2 + 14, y: -h / 2, width: w - 28, height: h - 18, rx: 10}, inn); E('rect', {class: 'dev-base', x: -w / 2, y: h / 2 - 20, width: w, height: 12, rx: 6}, inn); [sx, sy, sw, sh] = [-w / 2 + 22, -h / 2 + 8, w - 44, h - 34]; }
    E('rect', {class: 'scr', x: sx, y: sy, width: sw, height: sh, rx: 5}, inn);
    if (d === 'phone') E('rect', {class: 'notch', x: -11, y: sy + 5, width: 22, height: 5, rx: 2.5}, inn);
    if (n.ui) {   // a tiny UI sketch: header, three lines, one accent button
      const pad = 10, x = sx + pad, ww = sw - 2 * pad, top = sy + (d === 'phone' ? 18 : 10);
      E('rect', {class: 'ui-h', x, y: top, width: ww, height: 9, rx: 3}, inn);
      [0, 1, 2].forEach(i => E('rect', {class: 'ui-l', x, y: top + 20 + i * 13, width: ww * [1, .82, .6][i], height: 6, rx: 3}, inn));
      E('rect', {class: 'ui-b', x, y: sy + sh - 22, width: Math.min(ww, 60), height: 13, rx: 6.5}, inn);
    } else if (n.icon) icon(inn, n.icon, 38, sx + sw / 2, sy + sh / 2);
    labelsBelow(inn, n);
  } else if (k === 'metric') {
    tile(inn, n);
    T(inn, 'm-l', -w / 2 + 30, -h / 2 + 44, String(n.label ?? n.id), 'start');
    if (n.icon) icon(inn, n.icon, 24, w / 2 - 38, -h / 2 + 38);
    T(inn, 'val', -w / 2 + 28, -h / 2 + 112, String(n.value ?? ''), 'start');
    if (n.delta) {
      const up = !String(n.delta).trim().startsWith('-'), good = n.good ?? up, g = E('g', {class: 'delta ' + (good ? 'good' : 'bad'), transform: `translate(${-w / 2 + 30},${h / 2 - 32})`}, inn);
      icon(g, up ? 'trending-up' : 'trending-down', 20, 10, 0); T(g, 'dt', 28, 6.5, String(n.delta), 'start');
    }
  } else if (k === 'chip') {
    tile(inn, n);
    if (n.icon) icon(inn, n.icon, 22, -w / 2 + 34, 0);
    T(inn, 'chip-t', n.icon ? 14 : 0, 8, n.lines.join(' '));
  } else if (k === 'item') {
    tile(inn, n); icon(inn, n.icon, 30, 0, 0, {fallback: String(n.label ?? n.id)});
    T(inn, 'lbl', 54, n.sub ? -3 : 8.5, n.lines.join(' '), 'start'); if (n.sub) T(inn, 'sub', 54, 23, n.sub, 'start');
  } else if (k === 'feature') {
    tile(inn, n);
    const t = E('g', {class: 'ft', transform: `translate(${-w / 2 + 58},${-h / 2 + 58})`}, inn); E('rect', {x: -30, y: -30, width: 60, height: 60, rx: 16}, t); icon(t, n.icon, 28, 0, 0, {fallback: String(n.label ?? n.id)});
    n.lines.forEach((l, i) => T(inn, 'f-l', -w / 2 + 28, h / 2 - (n.sub ? 64 : 36) - (n.lines.length - 1 - i) * 32, l, 'start'));
    if (n.sub) T(inn, 'sub', -w / 2 + 28, h / 2 - 30, n.sub, 'start');
  } else if (k === 'bar') {
    tile(inn, n);
    const t = E('g', {class: 'ft', transform: `translate(${-w / 2 + 52},0)`}, inn); E('rect', {x: -28, y: -28, width: 56, height: 56, rx: 15}, t); icon(t, n.icon, 26, 0, 0, {fallback: String(n.label ?? n.id)});
    T(inn, 'f-l', -w / 2 + 102, 9, n.lines.join(' '), 'start'); if (n.sub) T(inn, 'sub', w / 2 - 30, 7, n.sub, 'end');
  } else if (k === 'band') {
    const wt = n._wt, wb = n._wb, pct = 16 + Math.round(52 * n._i / Math.max(1, n._N - 1));
    const poly = E('polygon', {class: 'band', points: `${-wt / 2 + 6},${-h / 2 + 5} ${wt / 2 - 6},${-h / 2 + 5} ${wb / 2 - 6},${h / 2 - 5} ${-wb / 2 + 6},${h / 2 - 5}`}, inn);
    poly.style.setProperty('--bf', `color-mix(in srgb, var(--accent) ${pct}%, var(--card))`);
    if (n.value != null) T(inn, 'val band-v', 0, 12, String(n.value));
    T(inn, 'lbl', n._xr, n.sub ? -2 : 8, n.lines.join(' '), 'end'); if (n.sub) T(inn, 'sub', n._xr, 22, n.sub, 'end');
    const t = E('g', {class: 'ft', transform: `translate(${n._xr - n._lw - 46},0)`}, inn); E('rect', {x: -26, y: -26, width: 52, height: 52, rx: 14}, t); icon(t, n.icon || 'users', 24, 0, 0);
  } else {   // legacy flowchart shapes, optionally with an icon
    if (k === 'decision') E('polygon', {class: 'shape', points: `0,${-h / 2} ${w / 2},0 0,${h / 2} ${-w / 2},0`}, inn);
    else E('rect', {class: 'shape', x: -w / 2, y: -h / 2, width: w, height: h, rx: n.r}, inn);
    let tx = 0;
    if (n.num) { tx = 22; E('circle', {class: 'num', cx: -w / 2 + 34, cy: 0, r: 16}, inn); T(inn, 'numt', -w / 2 + 34, 5.5, n.num); }
    if (n.icon) { const lw0 = Math.max(...n.lines.map(l => tw(l, 24, 600))); icon(inn, n.icon, 26, tx - lw0 / 2 - 8, 0); tx += 18; }
    const t0 = -((n.lines.length - 1) * 30 + (n.sub ? 26 : 0)) / 2 + 8;
    n.lines.forEach((l, i) => T(inn, 'lbl', tx, t0 + i * 30, l));
    if (n.sub) T(inn, 'sub', tx, t0 + (n.lines.length - 1) * 30 + 26, n.sub);
  }
  if (n.num && !/^(step|startend|decision|note)$/.test(k)) { const b = E('g', {class: 'nbadge', transform: `translate(${-w / 2 + 6},${-h / 2 + 6})`}, inn); E('circle', {r: 15}, b); T(b, 'numt', 0, 5.5, n.num); }
  // highlight ring (shown by .hl), sized to the anchor
  if (n.kind === 'avatar' || n.round) E('circle', {class: 'ring', r: w / 2 + 8}, inn);
  else if (k === 'band') E('polygon', {class: 'ring', points: `${-n._wt / 2 - 4},${-h / 2 - 4} ${n._wt / 2 + 4},${-h / 2 - 4} ${n._wb / 2 + 4},${h / 2 + 4} ${-n._wb / 2 - 4},${h / 2 + 4}`}, inn);
  else if (k !== 'decision') E('rect', {class: 'ring', x: -w / 2 - 8, y: -h / 2 - 8, width: w + 16, height: h + 16, rx: (n.r || 0) + 8}, inn);
}
const colourOf = n => n.color || (n.tone === 'accent' ? 'var(--accent)' : n.tone === 'hi' ? 'var(--card-hi)' : n.tone === 'alert' ? 'var(--alert)' : 'color-mix(in srgb, var(--card-ink) 45%, transparent)');
function render(lay, host, scale) {
  const [vx, vy, vw, vh] = lay.vb;
  const svg = E('svg', {viewBox: `${vx} ${vy} ${vw} ${vh}`, width: vw * scale, height: vh * scale, class: `dgv l-${lay.name}${isLight() ? ' light' : ''}`}, host);
  const defs = E('defs', {}, svg), sid = 'dg' + (++uid);
  const cam = E('g', {class: 'cam'}, svg), gl = E('g', {}, cam), dl = E('g', {}, cam), el = E('g', {}, cam), nl = E('g', {}, cam); E('g', {class: 'fx'}, cam);
  for (const g of lay.groups) {
    const gg = E('g', {class: 'dgp', 'data-members': g.nodes.join(' ')}, gl);
    E('rect', {x: g.x, y: g.y, width: g.x2 - g.x, height: g.y2 - g.y, rx: 28}, gg);
    let tx = g.x + 26;
    if (g.icon) { icon(gg, g.icon, 24, g.x + 38, g.y + 34); tx += 34; }
    if (g.label) T(gg, 'gl', tx, g.y + 41, g.label, 'start');
  }
  for (const d of lay.deco || []) {
    if (d.divider) E('line', {class: 'divider', x1: d.x, x2: d.x, y1: d.y0, y2: d.y1}, dl);
    if (d.chip) { const c = E('g', {class: 'cchip' + (d.after ? ' after' : ''), transform: `translate(${d.x},${d.y})`}, dl), w = tw(d.chip, 22, 600) + 40; E('rect', {x: 0, y: -24, width: w, height: 48, rx: 24}, c); T(c, '', w / 2, 8, d.chip); }
    if (d.badge) { const c = E('g', {class: 'lbadge'}, dl); T(c, 'lb-t', 0, d.sub ? 14 : 22, d.badge); if (d.sub) T(c, 'lb-s', 0, 52, d.sub); }
    if (d.counter) { const c = E('g', {class: 'tcounter', transform: `translate(0,${d.y})`}, dl); T(c, 'tcount', 0, 110, '0'); const u = E('line', {class: 'tul', x1: -64, x2: 64, y1: 134, y2: 134}, c); prep(u); if (d.label) T(c, 'tlabel', 0, 176, d.label); }
  }
  if (lay.track) {
    const a = lay.nodes[0], b = lay.nodes[lay.nodes.length - 1], v = lay.track === 'v', len = (v ? b.cy - a.cy : b.cx - a.cx) + 1;
    E('line', {class: 'track', x1: a.cx, x2: b.cx, y1: a.cy, y2: b.cy}, dl);
    const pr = E('line', {class: 'track-p', x1: a.cx, x2: b.cx, y1: a.cy, y2: b.cy}, dl);
    pr.style.strokeDasharray = `${len}px ${len}px`; pr.style.strokeDashoffset = len + 'px';
  }
  if (lay.orbit) [1, .56].forEach((k, i) => E('circle', {class: 'oring' + (i ? ' in2' : ''), r: lay.orbit.R * k}, dl));
  if (lay.spin) {   // a comet arc that dspin sends once round the loop
    const R = lay.spin, a = -Math.PI / 2, b = a + Math.PI / 2.6, sp = E('g', {class: 'spin'}, dl);
    E('path', {class: 'spin-a', d: `M${Math.cos(a) * R},${Math.sin(a) * R}A${R} ${R} 0 0 1 ${Math.cos(b) * R},${Math.sin(b) * R}`}, sp);
    E('path', {class: 'spin-h', d: chev([Math.cos(b) * R, Math.sin(b) * R], [-Math.sin(b), Math.cos(b)])}, sp);
  }
  for (const e of lay.edges) {
    const style = e.style || (e.plain ? 'solid' : lay.edgeStyle), g = E('g', {class: `de s-${style}${e.plain ? ' plain' : ''}`, 'data-id': `${e.from}>${e.to}`, 'data-from': e.from, 'data-to': e.to}, el);
    const ln = E('path', {class: 'ln', d: e.d}, g); prep(ln);
    if (style === 'gradient') {
      const gid = sid + 'g' + (++uid), lg = E('linearGradient', {id: gid, gradientUnits: 'userSpaceOnUse', x1: e.a[0], y1: e.a[1], x2: e.b[0], y2: e.b[1]}, defs);
      [[0, e.from], [1, e.to]].forEach(([o, id]) => { const s = E('stop', {offset: o, 'data-node': id}, lg); s.style.stopColor = colourOf(lay.by[id]); });
      ln.style.stroke = `url(#${gid})`;
    }
    if (style === 'flow') E('path', {class: 'fd', d: e.d}, g);
    if (e.arrow ?? (e.plain ? false : lay.arrows)) E('path', {class: 'ah', d: chev(e.b, e.d1)}, g);
    if (e.both) E('path', {class: 'ah', d: chev(e.a, e.d0)}, g);
    if (e.ends ?? lay.ends) [e.a, e.b].forEach(p => { E('circle', {class: 'end-r', cx: p[0], cy: p[1], r: 5}, g); E('circle', {class: 'end', cx: p[0], cy: p[1], r: 4.5}, g); });
    if (e.label || e.icon) {
      const mid = ln.getPointAtLength(ln.getTotalLength() / 2), txt = e.label ? String(e.label).toUpperCase() : '', w = (txt ? tw(txt, 15, 600) * 1.12 + 26 : 8) + (e.icon ? 24 : 0);
      const lg = E('g', {class: 'el', transform: `translate(${mid.x},${mid.y})`}, g);
      E('rect', {x: -w / 2, y: -16, width: w, height: 32, rx: 16}, lg);
      if (e.icon) icon(lg, e.icon, 16, -w / 2 + (txt ? 22 : w / 2), 0);
      if (txt) T(lg, '', e.icon ? 12 : 0, 5.5, txt);
    }
  }
  for (const n of lay.nodes) {
    const g = E('g', {class: `dn k-${n.kind}${n.tone ? ' t-' + n.tone : ''}${n.side ? ' ' + n.side : ''}`, 'data-id': n.id, transform: `translate(${n.cx},${n.cy})`}, nl);
    const mv = E('g', {class: 'mv'}, g), inn = E('g', {class: 'in'}, mv);
    g._n = n; drawNode(inn, n);
    if (n.kind === 'logo' && n.tone !== 'mono' && lay.edgeStyle === 'gradient') g.querySelectorAll('.brand').forEach(b => brandData(b.dataset.brand).then(d => d && d.hex && svg.querySelectorAll(`stop[data-node="${CSS.escape(n.id)}"]`).forEach(s => s.style.stopColor = d.hex)));
  }
  if (lay.orbit) {   // slow, steady orbit; items stay upright
    const {R, rim, speed} = lay.orbit, t0 = performance.now();
    const tick = now => { if (!svg.isConnected) return; const da = (now - t0) / 1000 * speed;
      rim.forEach(n => { const a = (n._a + da) * Math.PI / 180; n.cx = Math.cos(a) * R; n.cy = Math.sin(a) * R; svg.querySelector(`.dn[data-id="${CSS.escape(n.id)}"]`).setAttribute('transform', `translate(${n.cx},${n.cy})`); });
      requestAnimationFrame(tick); };
    requestAnimationFrame(tick);
  }
  return svg;
}

// ---------- reveal logic ----------
function sync(p) {   // edges appear once both ends are shown; groups once any member is; journey progress follows
  p.svg.querySelectorAll('.de:not(.dv)').forEach(e => {
    const on = id => p.svg.querySelector(`.dn.dv[data-id="${CSS.escape(id)}"]`);
    if (on(e.dataset.from) && on(e.dataset.to)) setTimeout(() => { e.classList.add('dv'); if (e.classList.contains('s-flow')) setTimeout(() => e.classList.add('streaming'), 700); }, p.instant ? 0 : 160);
  });
  p.svg.querySelectorAll('.dgp:not(.dv)').forEach(g => { if (g.dataset.members.split(' ').some(id => p.svg.querySelector(`.dn.dv[data-id="${CSS.escape(id)}"]`))) g.classList.add('dv'); });
  if (p.lay && p.lay.track && !p.manualProgress) { const vis = p.lay.nodes.filter(n => p.svg.querySelector(`.dn.dv[data-id="${CSS.escape(n.id)}"]`)); if (vis.length) progress(p, vis[vis.length - 1].id); }
}
function progress(p, id) {
  const pr = p.svg.querySelector('.track-p'), n = p.lay.by[id]; if (!pr || !n) return;
  const a = p.lay.nodes[0], b = p.lay.nodes[p.lay.nodes.length - 1], v = p.lay.track === 'v', tot = (v ? b.cy - a.cy : b.cx - a.cx) + 1;
  pr.style.strokeDashoffset = (tot - (v ? n.cy - a.cy : n.cx - a.cx)) + 'px';
}
function showNode(p, n) { n.classList.add('dv'); sync(p); }
function drawEls(root, stagger = 45, total = 2600) {   // draw every stroke under root in document order (external SVGs)
  const els = [...root.querySelectorAll('path,line,polyline,polygon,rect,circle,ellipse')].filter(e => !e.closest('defs,marker,clipPath,mask,pattern,symbol'));
  const txt = [...root.querySelectorAll('text')];
  const step = Math.min(stagger, total / Math.max(1, els.length));
  els.forEach((e, i) => {
    const f = getComputedStyle(e).fill, fo = e.style.fillOpacity;
    prep(e); e.style.transitionDelay = i * step + 'ms';
    if (f && f !== 'none') { e.style.fillOpacity = 0; e.style.transition = `stroke-dashoffset .7s cubic-bezier(.65,0,.35,1) ${i * step}ms, fill-opacity .5s ${i * step + 350}ms`; }
    raf2(() => { e.classList.add('dv'); if (f && f !== 'none') e.style.fillOpacity = fo || ''; });
    setTimeout(() => { e.classList.remove('dd', 'dv'); e.style.removeProperty('--L'); e.style.transition = e.style.transitionDelay = ''; }, i * step + 1400);
  });
  txt.forEach((t, i) => { t.style.opacity = 0; t.style.transition = `opacity .5s ${300 + i * step * els.length / Math.max(1, txt.length)}ms`; raf2(() => { t.style.opacity = ''; }); });
}
function applyMode(p, mode, o = {}) {
  if (p.ext) {
    const step = e => +(e.dataset.step ?? 1e9);   // diagram-design output carries data-step: reveal in that order
    const tops = [...p.svg.querySelectorAll('[id]')].filter(e => !e.closest('defs') && !e.parentElement.closest('[id]:not(svg)')).sort((a, b) => step(a) - step(b));
    tops.forEach(e => e.classList.add('dt'));
    if (mode === 'draw') drawEls(p.svg);
    else if (mode === 'manual' || mode === 'build') { tops.forEach(e => e.classList.add('dx')); if (mode === 'build') tops.forEach((e, i) => setTimeout(() => { e.classList.add('dv'); drawEls(e); }, 250 + i * 320)); }
    return;
  }
  let nodes = [...p.svg.querySelectorAll('.dn')].sort((a, b) => p.order.indexOf(a.dataset.id) - p.order.indexOf(b.dataset.id));
  if (o.after === 'manual') nodes = nodes.filter(n => !n.classList.contains('after'));
  if (mode === 'static') { p.instant = true; p.svg.classList.add('instant'); nodes.forEach(n => showNode(p, n)); raf2(() => { p.svg.classList.remove('instant'); p.instant = false; }); }
  else if (mode === 'build' || mode === 'draw') {
    const legacyFlow = p.lay.name === 'flow' && p.lay.nodes.some(n => /^(step|startend|decision|note)$/.test(n.kind)), st = o.stagger || (legacyFlow ? (mode === 'draw' ? 430 : 280) : 85);
    if (mode === 'draw' && legacyFlow) { p.svg.classList.add('m-draw'); nodes.forEach(n => { const s = n.querySelector('.shape'); s && prep(s); }); }
    nodes.forEach((n, i) => setTimeout(() => showNode(p, n), 180 + i * st));
  }
}

// ---------- D.diagram ----------
function head(t, s) { return t || s ? `<div class="dg-head">${t ? `<h2>${esc(t)}</h2>` : ''}${s ? `<p>${esc(s)}</p>` : ''}</div>` : ''; }
function fit(lay, area, max = area.closest('#dgpanel') ? .85 : 1.25) { const [, , w, h] = lay.vb; return Math.min(area.clientWidth / w, area.clientHeight / h, max); }
function mountSpecs(root, specs, modes, o) {
  const areas = [...root.querySelectorAll('.dg-area')];
  const lays = specs.map(s => layout(s.layout || specs.length < 2 ? s : {direction: 'TB', ...s}));
  const scale = Math.min(...lays.map((l, i) => fit(l, areas[i])));   // same scale on both sides: honest compare
  return lays.map((lay, i) => {
    const svg = render(lay, areas[i], scale);
    const p = {svg, side: areas.length > 1 ? (i ? 'right' : 'left') : null, ext: false, lay, order: lay.order};
    applyMode(p, modes[i], {...o, after: specs[i].after?.mode || o.after});
    return p;
  });
}
function splitFrame(on) {   // #shell (device chrome) and #frame are siblings: scale both about the frame's right-centre
  const f = $('frame'), sh = $('shell'); if (!f) return;
  const r = f.getBoundingClientRect(), ox = r.right, oy = r.top + r.height / 2;
  [f, sh].forEach(el => {
    if (!el) return;
    if (!on) { el.classList.remove('dg-split'); el.style.transformOrigin = ''; return; }
    if (el.classList.contains('dg-split')) return;
    const b = el.getBoundingClientRect(); el.style.transformOrigin = `${ox - b.left}px ${oy - b.top}px`; el.classList.add('dg-split');
  });
}
function panel() { let p = $('dgpanel'); if (!p) { p = document.createElement('div'); p.id = 'dgpanel'; document.body.appendChild(p); } return p; }
D.diagram = function (spec, o = {}) {
  stopFlows(); D.dlink(null, {keep: true});
  const mode = o.mode || 'build';
  if (typeof spec === 'string') {
    const url = media(spec), isJson = /\.json(\?|$)/i.test(spec);
    if (/^(https?:|data:|\/\/)/i.test(spec)) { console.warn('DEMO err:diagram files must come from the storyboard folder'); return 'err:diagram source must be a local media path'; }
    D.card(`<div class="dg${isJson ? '' : ' ext'}">${head(o.title, o.subtitle)}<div class="dg-body"><div class="dg-pane"><div class="dg-area"></div></div></div></div>`);
    const root = $('card').querySelector('.dg');
    G = {root, panes: []};
    G.pending = fetch(url).then(r => { if (!r.ok) throw new Error(r.status + ' ' + spec); return r.text(); }).then(text => {
      if (G.root !== root) return;
      if (isJson) { const s = JSON.parse(text); root.remove(); G.pending = null; D.diagram(s, o); return; }
      const doc = new DOMParser().parseFromString(text, 'image/svg+xml'), src = doc.querySelector('svg');
      if (!src) throw new Error('no <svg> in ' + spec);
      // Imported SVGs are data, not code: drop scripts, embedded HTML, animation elements that can retarget links, event handlers and external links.
      src.querySelectorAll('script,foreignObject,iframe,object,embed,set,animate,animateMotion,animateTransform,handler,listener').forEach(e => e.remove());
      src.querySelectorAll('*').forEach(e => [...e.attributes].forEach(a => {
        const n = a.name.toLowerCase(), v = a.value.trim().toLowerCase();
        if (n.startsWith('on')) e.removeAttribute(a.name);
        else if ((n === 'href' || n === 'xlink:href') && !(v.startsWith('#') || /^data:image\/(png|jpe?g|gif|webp);/.test(v))) e.removeAttribute(a.name);
        else if (n === 'style' && /url\(\s*['"]?(?!#)/.test(v)) e.removeAttribute(a.name);
      }));
      const svg = document.importNode(src, true);
      if (!svg.getAttribute('viewBox') && svg.getAttribute('width')) svg.setAttribute('viewBox', `0 0 ${parseFloat(svg.getAttribute('width'))} ${parseFloat(svg.getAttribute('height'))}`);
      svg.removeAttribute('width'); svg.removeAttribute('height'); svg.classList.add('dg-ext-svg');
      root.querySelector('.dg-area').appendChild(svg);
      const p = {svg, side: null, ext: true}; G.panes = [p]; applyMode(p, mode); G.pending = null;
    }).catch(e => { warn('diagram ' + e.message); G.pending = null; });
    return 'ok';
  }
  if (!spec || typeof spec !== 'object') return 'err:diagram needs a spec object or a file path';
  const cmp = spec.compare;
  if (cmp && (!Array.isArray(cmp) || cmp.length !== 2)) return 'err:compare needs two specs';
  const specs = cmp || [spec], labels = spec.labels || ['Today', 'New design'];
  const modes = specs.map((s, i) => (o.modes || [])[i] || s.mode || mode);
  const panes = specs.map((s, i) => `<div class="dg-pane"${cmp ? ` data-side="${i ? 'right' : 'left'}"` : ''}>${cmp ? `<div class="dg-chip">${esc(labels[i] || '')}</div>` : ''}<div class="dg-area"></div></div>`).join('');
  D.card(`<div class="dg">${head(o.title || spec.title, o.subtitle || spec.subtitle)}<div class="dg-body">${panes}</div></div>`);
  const root = $('card').querySelector('.dg');
  G = {root, panes: []};
  if (o.split || spec.split) {   // diagram in the left ~30%, live app in the right ~70%
    const pn = panel(); pn.textContent = ''; pn.appendChild(root); D.layer('app'); splitFrame(true); raf2(() => pn.classList.add('dv'));
  }
  try { G.panes = mountSpecs(root, specs, modes, o); } catch (e) { return 'err:diagram ' + e.message; }
  return 'ok';
};

// ---------- targeting ----------
function live() { return G && G.root.isConnected; }
function when(fn) {
  if (!live()) return 'err:no diagram on screen';
  if (G.pending) { G.pending.then(() => { const r = fn(); if (r && r !== 'ok') warn(r); }); return 'ok'; }
  return fn() || 'ok';
}
function targets(id) {
  let side = null; const m = /^(left|right):(.*)$/.exec(id); if (m) { side = m[1]; id = m[2]; }
  const out = [];
  for (const p of G.panes) {
    if (side && p.side !== side) continue;
    if (p.ext) { const e = p.svg.querySelector('#' + CSS.escape(id)) || p.svg.querySelector(`[data-id="${CSS.escape(id)}"]`); if (e) out.push({p, el: e}); }
    else p.svg.querySelectorAll(`[data-id="${CSS.escape(id)}"]`).forEach(el => out.push({p, el}));
  }
  return out;
}
function each(ids, fn) {
  const miss = [];
  for (const id of list(ids)) { const t = targets(String(id)); if (!t.length) miss.push(id); t.forEach(x => fn(x, id)); }
  return miss.length ? 'nf:diagram ' + miss.join(',') : 'ok';
}
function box(t) {   // geometry of a target in its own coordinates: [container, cx, cy, w, h]
  if (t.el.classList.contains('dn')) { const n = t.el._n; return [t.el, 0, 0, n.aw, n.ah]; }
  const b = t.el.getBBox(), c = t.el.tagName === 'g' ? t.el : t.el.parentNode;
  return [c, b.x + b.width / 2, b.y + b.height / 2, b.width, b.height];
}

D.dreveal = (ids, o = {}) => when(() => each(ids, ({p, el}) => {
  if (el.classList.contains('dn')) showNode(p, el);
  else if (p.ext) { el.classList.add('dv'); drawEls(el); }
  else el.classList.add('dv');
}));

function ringPulse(el, times = 2) {
  const r = el.querySelector('.in > .ring'); if (!r) return;
  for (let i = 0; i < times; i++) setTimeout(() => { const c = r.cloneNode(); c.setAttribute('class', 'pulse'); r.parentNode.insertBefore(c, r); setTimeout(() => c.remove(), 1300); }, i * 650);
}
D.dhighlight = (ids, o = {}) => when(() => {
  G.root.querySelectorAll('.hl').forEach(e => e.classList.remove('hl'));
  G.root.classList.remove('hasHl');
  if (ids == null || ids === false) return 'ok';
  G.root.classList.add('hasHl');
  const r = each(ids, ({el}) => { el.classList.add('hl'); if (el.classList.contains('dn') && o.pulse !== false) ringPulse(el, 1); });
  G.root.querySelectorAll('.de').forEach(e => { const sv = e.ownerSVGElement; const h = id => sv.querySelector(`.dn.hl[data-id="${CSS.escape(id)}"]`); if (h(e.dataset.from) && h(e.dataset.to)) e.classList.add('hl'); });
  return r;
});
D.dpulse = (ids, o = {}) => when(() => each(ids, ({el}) => el.classList.contains('dn') && ringPulse(el, o.times || 2)));

// Retire old steps: fade to 35%, desaturate, slide 8px left. Never red ("before" is muted, not an error). "line": true adds a thin neutral line.
D.dstrike = (ids, o = {}) => when(() => {
  if (ids == null || ids === false) { G.root.querySelectorAll('.strike').forEach(e => e.remove()); G.root.querySelectorAll('.struck').forEach(e => e.classList.remove('struck')); return 'ok'; }
  return each(ids, t => {
    t.el.classList.add('struck');
    if (!t.p.ext) t.p.svg.querySelectorAll('.de').forEach(e => (e.dataset.from === t.el.dataset.id || e.dataset.to === t.el.dataset.id) && e.classList.add('struck'));
    if (!o.line) return;
    let [c, cx, cy, w] = box(t);
    if (t.el._n && t.el._n.kind === 'item') { cx = (t.el._n.bb[0] + t.el._n.bb[2]) / 2; w = t.el._n.bb[2] - t.el._n.bb[0]; }
    const ln = E('line', {class: 'strike', x1: cx - w / 2 - 10, y1: cy, x2: cx + w / 2 + 10, y2: cy}, t.el.querySelector('.mv') || c);
    prep(ln); raf2(() => ln.classList.add('dv'));
  });
});

// badges: text pills (dlabel) and symbol badges (dbadge)
const SYM = {check: 'good', 'check-circle': 'good', x: 'bad', cross: 'bad', alert: 'warn', warning: 'warn', lock: 'neutral', sparkle: 'accent', star: 'accent', clock: 'neutral', zap: 'accent', shield: 'good'};
function corner(t, bw = 0) { const [c, cx, cy, w, h] = box(t); const n = t.el._n, round = n && (n.kind === 'avatar' || n.round);
  if (n && n.kind === 'item' && bw) return [t.el.querySelector('.mv') || c, n.bb[2] + 18 + bw / 2, 0];   // list rows: badge after the label
  return [t.el.querySelector('.mv') || c, cx + (round ? w * .36 : w / 2 - 6), cy - (round ? h * .36 : h / 2 - 6)]; }
D.dlabel = (arg, o = {}) => when(() => {
  const [id, text] = Array.isArray(arg) ? arg : [arg, o.text];
  return each(id, t => {
    const bw = tw(String(text ?? ''), 18, 700) + 30 + (o.icon ? 22 : 0), [c, x, y] = corner(t, bw), row = t.el._n && t.el._n.kind === 'item';
    c.querySelectorAll(':scope > .dbadge.txt').forEach(b => b.remove());
    if (text == null || text === '') return;
    const g = E('g', {class: 'dbadge txt' + (o.tone ? ' b-' + o.tone : ''), transform: `translate(${row ? x : x - 6},${row ? y : y - 6})`}, c);
    const bi = E('g', {class: 'bi'}, g);
    E('rect', {x: -bw / 2, y: -17, width: bw, height: 34, rx: 17}, bi);
    if (o.icon) icon(bi, o.icon, 16, -bw / 2 + 20, 0);
    T(bi, '', o.icon ? 11 : 0, 6.5, text);
  });
});
D.dbadge = (arg, o = {}) => when(() => {
  const [id, sym] = Array.isArray(arg) ? arg : [arg, o.icon || 'check'];
  return each(id, t => {
    const [c, x, y] = corner(t);
    c.querySelectorAll(':scope > .dbadge.sym').forEach(b => b.remove());
    if (!sym) return;
    const g = E('g', {class: `dbadge sym b-${o.tone || SYM[sym] || 'accent'}`, transform: `translate(${x},${y})`}, c), bi = E('g', {class: 'bi'}, g);
    E('circle', {r: 19}, bi); icon(bi, sym, 20, 0, 0);
  });
});
D.dsuccess = (id, o = {}) => when(() => {
  const burst = (c, x, y, r) => {
    const g = E('g', {class: 'dsucc', transform: `translate(${x},${y})`}, c);
    for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4; E('line', {class: 'ray', x1: Math.cos(a) * (r + 6), y1: Math.sin(a) * (r + 6), x2: Math.cos(a) * (r + 16), y2: Math.sin(a) * (r + 16)}, g); }
    const bi = E('g', {class: 'bi'}, g); E('circle', {r}, bi); icon(bi, 'check', r * 1.05, 0, 0);
  };
  if (id == null) { const p = G.panes[0], [vx, vy, vw, vh] = p.svg.getAttribute('viewBox').split(' ').map(Number); burst(p.svg.querySelector('.fx') || p.svg, vx + vw / 2, vy + vh / 2, 46); return 'ok'; }
  return each(id, t => { const [c, x, y] = corner(t); c.querySelectorAll(':scope > .dbadge.sym, :scope > .dsucc').forEach(b => b.remove()); burst(c, x, y, 20); if (t.el.classList.contains('dn')) ringPulse(t.el, 1); });
});

// count-ups pass only through values between the two ends: {"dcount": ["mrr", "$48.2K"]}, {"dcount": ["clicks", 4], "from": 20}
function fmtLike(target) {
  const m = /^([^\d-]*)(-?[\d,]*\.?\d+)(.*)$/.exec(String(target)); if (!m) return null;
  const dec = (m[2].split('.')[1] || '').length, comma = m[2].includes(',');
  return {to: parseFloat(m[2].replace(/,/g, '')), f: v => m[1] + (comma ? v.toLocaleString('en-US', {minimumFractionDigits: dec, maximumFractionDigits: dec}) : v.toFixed(dec)) + m[3]};
}
function countText(t, to, o) {
  const F = fmtLike(to ?? t.textContent); if (!F) { t.textContent = to; return; }
  const from = o.from != null ? +o.from : (fmtLike(t.textContent) || {to: 0}).to;
  tween(o.ms || 700, k => { t.textContent = F.f(from + (F.to - from) * k); }, easeOut);
}
D.dcount = (arg, o = {}) => when(() => {
  const [id, to] = Array.isArray(arg) ? arg : [arg, o.to];
  return each(id, ({el}) => { const t = el.querySelector('.val'); if (t) countText(t, to, o); });
});
// tally: fill the first n unit dots and count the big number to n. {"dtally": 20}
D.dtally = (n, o = {}) => when(() => {
  const p = G.panes.find(p => p.lay && p.lay.name === 'tally'); if (!p) return 'err:dtally needs a tally layout';
  const dots = [...p.svg.querySelectorAll('.dn.dv .tdot')], ms = o.ms || 700, st = o.stagger ?? Math.min(70, ms / Math.max(1, n));
  dots.forEach((d, i) => setTimeout(() => d.classList.toggle('on', i < n), (i < n ? i : 0) * st));
  p.svg.querySelector('.tcounter').classList.add('dv');
  countText(p.svg.querySelector('.tcount'), String(n), {ms, from: o.from});
  setTimeout(() => p.svg.querySelector('.tul').classList.add('dv'), ms);
  return 'ok';
});
// loop: send the comet arrow round once per turn. {"dspin": 1}
D.dspin = (turns = 1, o = {}) => when(() => {
  const sp = G.root.querySelector('.spin'); if (!sp) return 'err:dspin needs a loop layout';
  const n = +turns || 1, ms = (o.ms || 1600) * n; sp.style.opacity = 1;
  tween(ms, k => sp.setAttribute('transform', `rotate(${k * 360 * n})`)).then(() => { sp.style.opacity = 0; });
  return 'ok';
});

// swap a node's content: {"dswap": ["steps", {"label": "2 steps", "icon": "zap"}]}
D.dswap = (arg, o = {}) => when(() => {
  const [id, props] = Array.isArray(arg) ? arg : [arg, o];
  return each(id, ({el}) => {
    const mv = el.querySelector('.mv'), n = el._n;
    mv.style.transition = 'opacity .2s ease, transform .2s ease'; mv.style.opacity = 0; mv.style.transform = 'scale(.9)';
    setTimeout(() => {
      Object.assign(n, typeof props === 'string' ? {label: props} : props);
      const aw = n.aw, ah = n.ah, out = n.out; measure(n); if (['icon', 'logo', 'item'].includes(n.kind)) { n.aw = aw; n.ah = ah; } n.out = out;
      const inn = el.querySelector('.in'); inn.textContent = ''; drawNode(inn, n);
      el.setAttribute('class', `dn dv k-${n.kind}${n.tone ? ' t-' + n.tone : ''}${n.side ? ' ' + n.side : ''}`);
      mv.style.transition = 'opacity .45s cubic-bezier(.16,1,.3,1), transform .55s cubic-bezier(.16,1,.3,1)'; mv.style.opacity = ''; mv.style.transform = '';
    }, 210);
  });
});

// camera move inside the diagram: {"dfocus": ["api", "db"], "scale": 1.8}, {"dfocus": null}
D.dfocus = (ids, o = {}) => when(() => {
  const ms = o.ms || 900;
  for (const p of G.panes) {
    if (p.ext) continue;
    const cam = p.svg.querySelector('.cam'), [vx, vy, vw, vh] = p.svg.getAttribute('viewBox').split(' ').map(Number);
    const cur = p.cam || {x: 0, y: 0, s: 1};
    let to = {x: 0, y: 0, s: 1};
    if (ids != null && ids !== false) {
      const ns = list(ids).map(id => p.lay.by[id]).filter(Boolean); if (!ns.length) continue;
      const X = ns.map(ext), x0 = Math.min(...X.map(x => x[0])), y0 = Math.min(...X.map(x => x[1])), x1 = Math.max(...X.map(x => x[2])), y1 = Math.max(...X.map(x => x[3]));
      const s = Math.min(o.scale || 1.8, vw * .8 / (x1 - x0), vh * .8 / (y1 - y0));
      to = {s, x: vx + vw / 2 - (x0 + x1) / 2 * s, y: vy + vh / 2 - (y0 + y1) / 2 * s};
    }
    p.cam = to; G.root.classList.toggle('focusing', to.s !== 1);
    tween(ms, k => cam.setAttribute('transform', `translate(${cur.x + (to.x - cur.x) * k},${cur.y + (to.y - cur.y) * k}) scale(${cur.s + (to.s - cur.s) * k})`));
  }
  return 'ok';
});

// before/after money shot: old steps fly into the new one. {"dmerge": ["copy", "search", "status"], "to": "bulk"}
// ("to", not "into": demo.py routes any action with an "into" key to its own D.into verb.)
D.dmerge = (ids, o = {}) => when(() => {
  const dest = o.to ?? o.into, into = targets(String(dest))[0];
  if (!into) return 'nf:diagram ' + dest;
  const b = into.el._n, from = list(ids).map(id => targets(String(id))[0]).filter(Boolean);
  if (from.length < list(ids).length) return 'nf:diagram ' + list(ids).join(',');
  const ms = o.ms || 800, st = o.stagger ?? 90;
  from.forEach(({el}, i) => {
    const n = el._n, mv = el.querySelector('.mv');
    into.p.svg.querySelectorAll('.de').forEach(e => (e.dataset.from === n.id || e.dataset.to === n.id) && e.classList.add('gone'));
    setTimeout(() => { mv.style.transition = `transform ${ms}ms cubic-bezier(.65,0,.35,1), opacity ${ms * .5}ms ease ${ms * .5}ms`; mv.style.transform = `translate(${b.cx - n.cx}px,${b.cy - n.cy}px) scale(.6)`; mv.style.opacity = 0; }, i * st);
  });
  setTimeout(() => { showNode(into.p, into.el); setTimeout(() => ringPulse(into.el, 1), 250); }, ms * .75 + (from.length - 1) * st);
  return 'ok';
});
D.dprogress = (id, o = {}) => when(() => { const p = G.panes.find(p => p.lay && p.lay.track); if (!p) return 'err:dprogress needs a journey or track layout'; if (!p.lay.by[id]) return 'nf:diagram ' + id; p.manualProgress = true; progress(p, id); return 'ok'; });

// ---------- flows: a packet (dot or icon) travelling along edges, looping until cleared ----------
let flows = [];
function stopFlows() { flows.forEach(f => { f.stop = true; f.dot.remove(); f.edges.forEach(e => e.classList.remove('flowing')); }); flows = []; }
D.dflow = (arg, o = {}) => when(() => {
  if (arg == null || arg === false) { stopFlows(); return 'ok'; }
  let segs = [];
  const ids = typeof arg === 'string' ? arg.split('>') : arg;
  if (ids.length === 1) {   // a path id in an external SVG
    const t = targets(ids[0])[0], el = t && (t.el.getTotalLength ? t.el : t.el.querySelector('path,line,polyline'));
    if (!el) return 'nf:diagram path ' + ids[0];
    segs.push({path: el, rev: false, edge: null});
  } else {
    for (let i = 0; i + 1 < ids.length; i++) {
      const fw = targets(`${ids[i]}>${ids[i + 1]}`)[0], bw = !fw && targets(`${ids[i + 1]}>${ids[i]}`)[0], t = fw || bw;
      if (!t) return `nf:diagram edge ${ids[i]}>${ids[i + 1]}`;
      segs.push({path: t.el.querySelector('.ln'), rev: !!bw, edge: t.el});
    }
  }
  segs.forEach(s => s.len = s.path.getTotalLength());
  const total = segs.reduce((a, s) => a + s.len, 0), svg = segs[0].path.ownerSVGElement;
  const dot = E('g', {class: 'dflow' + (o.icon ? ' pkt' : '')}, svg.querySelector('.fx') || svg);
  if (o.icon) { E('circle', {class: 'pk', r: o.size || 21}, dot); icon(dot, o.icon, (o.size || 21) * .95, 0, 0); }
  else { E('circle', {class: 'halo', r: o.size ? o.size * 2 : 14}, dot); E('circle', {class: 'dot', r: o.size || 6}, dot); }
  const f = {dot, edges: segs.map(s => s.edge).filter(Boolean)}; f.edges.forEach(e => e.classList.add('flowing')); flows.push(f);
  const dur = (o.ms || Math.max(1000, total / (o.speed || 480) * 1000)), pause = o.pause ?? 450, t0 = performance.now() + (o.delay || 0);
  dot.style.opacity = 0;
  const tick = now => {
    if (f.stop || !svg.isConnected) return;
    if (now < t0) { requestAnimationFrame(tick); return; }
    if (o.once && now - t0 > dur) { dot.remove(); return; }
    const k = ((now - t0) % (dur + pause)) / dur, s = easeIO(Math.min(1, k)) * total;
    let acc = 0, seg = segs[segs.length - 1], local = seg.len;
    for (const sg of segs) { if (s <= acc + sg.len) { seg = sg; local = s - acc; break; } acc += sg.len; }
    const pt = seg.path.getPointAtLength(seg.rev ? seg.len - local : local);
    dot.setAttribute('transform', `translate(${pt.x},${pt.y})`); dot.style.opacity = k > 1 ? 0 : Math.min(1, k * 8, (1 - k) * 8);
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
  return 'ok';
});

// ---------- dlink: diagram in a side panel, connector to the real UI element ----------
let link = null;
D.dlink = (arg, o = {}) => {
  if (arg == null || arg === false) {
    const pn = $('dgpanel');
    if (!link && !pn) return 'ok';
    if (link) { link.stop = true; link.svg.remove(); link.root.classList.remove('hasHl'); link.root.querySelectorAll('.hl').forEach(e => e.classList.remove('hl')); }
    splitFrame(false);
    if (pn) {
      if (G && !o.keep && o.back === 'card' && pn.contains(G.root)) { $('card').appendChild(G.root); D.layer('card'); }
      pn.classList.remove('dv'); pn.removeAttribute('id'); setTimeout(() => pn.remove(), 600);
    }
    link = null; return 'ok';
  }
  if (!live() && !(link && G)) return 'err:no diagram on screen';
  const [nodeId, q] = arg;
  const t = targets(String(nodeId))[0];
  if (!t) return 'nf:diagram ' + nodeId;
  const el = typeof findEl === 'function' ? findEl(q) : null;
  if (!el) return 'nf:' + q;
  if (link) { link.stop = true; link.svg.remove(); }
  const pn = panel();
  if (!pn.contains(G.root)) { pn.appendChild(G.root); raf2(() => pn.classList.add('dv')); }
  D.layer('app'); splitFrame(true);
  if (o.into !== false) el.scrollIntoView({block: 'center'});
  const svg = E('svg', {id: 'dglink'}, document.body);
  const cn = E('path', {class: 'cn'}, svg), bx = E('rect', {class: 'box', rx: 10}, svg), e1 = E('circle', {class: 'end', r: 6}, svg), e2 = E('circle', {class: 'end', r: 6}, svg);
  const pk = E('circle', {class: 'end', r: 6}, svg);
  link = {svg, root: G.root, stop: false};
  const me = link, iframe = $('app'), t0 = performance.now();
  const tick = now => {
    if (me.stop || !el.isConnected) return;
    const fr = iframe.getBoundingClientRect(), sx = fr.width / iframe.offsetWidth, sy = fr.height / iframe.offsetHeight, r = el.getBoundingClientRect();
    const x = fr.left + r.left * sx - 8, y = fr.top + r.top * sy - 8, w = r.width * sx + 16, h = r.height * sy + 16;
    const nb = t.el.getBoundingClientRect(), a = [nb.right + 4, nb.top + nb.height / 2], b = [x - 4, y + h / 2];
    const k = Math.max(60, (b[0] - a[0]) * .45);
    cn.setAttribute('d', `M${a}C${a[0] + k},${a[1]} ${b[0] - k},${b[1]} ${b}`);
    Object.entries({x, y, width: w, height: h}).forEach(([kk, v]) => bx.setAttribute(kk, v));
    e1.setAttribute('cx', a[0]); e1.setAttribute('cy', a[1]); e2.setAttribute('cx', b[0]); e2.setAttribute('cy', b[1]);
    const L = cn.getTotalLength(), age = now - t0, draw = Math.min(1, Math.max(0, (age - 300) / 500));
    cn.style.strokeDasharray = `${L} ${L}`; cn.style.strokeDashoffset = L * (1 - (1 - Math.pow(1 - draw, 3)));
    e2.style.opacity = draw >= 1 ? 1 : 0; e1.style.opacity = draw > 0 ? 1 : 0;
    const ph = ((age - 900) % 1800) / 1400;
    if (age > 900 && ph <= 1) { const p = cn.getPointAtLength(L * ph); pk.setAttribute('cx', p.x); pk.setAttribute('cy', p.y); pk.style.opacity = 1; } else pk.style.opacity = 0;
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick); setTimeout(() => svg.classList.add('dv'), 300);
  G.root.querySelectorAll('.hl').forEach(e => e.classList.remove('hl')); t.el.classList.add('hl'); G.root.classList.add('hasHl');
  return 'ok';
};

// ---------- dzoom: fly into a node, then cross-fade into the live app ----------
D.dzoom = (id, o = {}) => when(() => {
  const t = targets(String(id))[0];
  if (!t) return 'nf:diagram ' + id;
  const card = $('card'), cb = card.getBoundingClientRect(), nb = (t.el.querySelector('.ring') || t.el).getBoundingClientRect(), root = G.root;
  const s = Math.min(o.scale || 6, cb.width * 0.95 / nb.width);
  const nx = nb.left + nb.width / 2 - cb.left, ny = nb.top + nb.height / 2 - cb.top, ms = o.ms || 1100;
  if (o.go && o.go.startsWith('#')) $('app').contentWindow.location.hash = o.go;
  root.style.transition = `transform ${ms}ms cubic-bezier(.55,0,.75,.2), opacity ${ms * .45}ms ease ${ms * .55}ms`;
  root.style.transform = `translate(${cb.width / 2 - nx * s}px,${cb.height / 2 - ny * s}px) scale(${s})`;
  root.style.opacity = 0;
  setTimeout(() => { const f = $('app'); f.style.visibility = 'visible'; card.style.transition = `opacity ${ms * .4}ms ease`; card.style.background = 'transparent'; }, ms * .55);
  setTimeout(() => { D.layer('app'); card.style.transition = card.style.background = ''; }, ms + 60);
  return 'ok';
});
})();
