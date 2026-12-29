/* Animated diagrams on the stage. Verbs: diagram, dreveal, dhighlight, dflow, dstrike, dlabel, dlink, dzoom.
   A diagram is a JSON spec (auto-laid-out here), a .json file with a spec, or an external .svg whose element ids the verbs target. */
(() => {
const NS = 'http://www.w3.org/2000/svg', $ = id => document.getElementById(id);
const E = (tag, attrs = {}, parent) => { const e = document.createElementNS(NS, tag); for (const k in attrs) if (attrs[k] != null) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; };
const media = s => /^(https?:|data:|\/)/.test(s) ? s : '/__demo__/media/' + s.replace(/\\/g, '/').split('/').map(encodeURIComponent).join('/');
const warn = m => console.warn('DEMO err:' + m);
const list = a => Array.isArray(a) ? a : [a];
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const raf2 = fn => requestAnimationFrame(() => requestAnimationFrame(fn));
let G = null;           // the diagram on screen: {root, panes:[{svg, side, ext, nodes, edges}], pending}
let ctx;
const tw = (s, size, weight) => { ctx = ctx || document.createElement('canvas').getContext('2d'); ctx.font = `${weight} ${size}px ${getComputedStyle(document.body).fontFamily}`; return ctx.measureText(s).width; };
function wrap(s, max = 20) {
  if (s.length <= max) return [s];
  let best = -1; const mid = s.length / 2;
  for (let i = 0; i < s.length; i++) if (s[i] === ' ' && (best < 0 || Math.abs(i - mid) < Math.abs(best - mid))) best = i;
  return best < 0 ? [s] : [s.slice(0, best), s.slice(best + 1)];
}
// Give a stroke a draw-on: it starts hidden and draws when it (or its parent) gets class "on".
function prep(el) { const L = el.getTotalLength ? el.getTotalLength() : 0; el.style.setProperty('--L', (L + 2).toFixed(1) + 'px'); el.classList.add('dd'); }

// ---------- layout: layered (longest path), barycentre ordering within a layer ----------
function layout(spec, dirDefault) {
  const dir = (spec.direction || dirDefault || 'LR').toUpperCase() === 'TB' ? 'TB' : 'LR';
  let si = 0;
  const nodes = (spec.nodes || []).map(n => typeof n === 'string' ? {id: n, label: n} : {...n});
  const by = Object.fromEntries(nodes.map(n => [n.id, n]));
  let raw = spec.edges || nodes.slice(1).map((n, i) => [nodes[i].id, n.id]);  // no edges: a chain in node order
  const edges = raw.map(e => Array.isArray(e) ? {from: e[0], to: e[1], label: e[2]} : {...e})
    .filter(e => (by[e.from] && by[e.to]) || (warn(`diagram edge ${e.from}>${e.to}: unknown node`), false));
  for (const n of nodes) {
    n.kind = n.kind || 'step'; if (/^(start-end|start|end|startend)$/.test(n.kind)) n.kind = 'startend';
    n.lines = wrap(String(n.label ?? n.id));
    if (spec.numbered && n.kind === 'step') n.num = ++si;
    const w = Math.max(...n.lines.map(l => tw(l, 24, 600)), n.sub ? tw(n.sub, 17, 400) : 0);
    const h = n.lines.length * 30 + (n.sub ? 26 : 0);
    if (n.kind === 'decision') { n.W = w * 1.45 + 96; n.H = Math.max(124, h * 1.9 + 30); }
    else if (n.kind === 'startend') { n.W = w + 76; n.H = Math.max(70, h + 36); }
    else if (n.kind === 'note') { n.W = w + 48; n.H = h + 32; }
    else { n.W = Math.max(190, w + 60 + (n.num ? 46 : 0)); n.H = Math.max(86, h + 44); }
  }
  // back edges (cycles) via DFS, then rank = longest path over forward edges
  const out = {}, inc = {}, st = {}, rank = {};
  nodes.forEach(n => { out[n.id] = []; inc[n.id] = []; });
  edges.forEach(e => out[e.from].push(e));
  const visit = id => { st[id] = 1; for (const e of out[id]) { if (st[e.to] === 1) e.back = true; else if (!st[e.to]) visit(e.to); } st[id] = 2; };
  nodes.forEach(n => st[n.id] || visit(n.id));
  edges.forEach(e => !e.back && e.from !== e.to && inc[e.to].push(e.from));
  const rk = id => rank[id] ?? (rank[id] = by[id].rank ?? (inc[id].length ? Math.max(...inc[id].map(u => rk(u) + 1)) : 0));
  const layers = [];
  nodes.forEach((n, i) => { n.i = i; (layers[rk(n.id)] ||= []).push(n); });
  const L = layers.filter(Boolean);
  L.forEach((ly, li) => {
    if (li) ly.sort((a, b) => { const bc = n => { const p = inc[n.id].map(u => by[u].pos).filter(x => x != null); return p.length ? p.reduce((s, x) => s + x, 0) / p.length : n.i; }; return bc(a) - bc(b) || a.i - b.i; });
    ly.forEach((n, k) => { n.pos = k; n.layer = li; });
  });
  // coordinates
  const LR = dir === 'LR', GAP_L = LR ? 104 : 54, GAP_N = 48;
  let off = 0;
  for (const ly of L) {
    const thick = Math.max(...ly.map(n => LR ? n.W : n.H));
    const span = ly.reduce((s, n) => s + (LR ? n.H : n.W), 0) + GAP_N * (ly.length - 1);
    let p = -span / 2;
    for (const n of ly) {
      const len = LR ? n.H : n.W;
      if (LR) { n.cx = off + thick / 2; n.cy = p + len / 2; } else { n.cy = off + thick / 2; n.cx = p + len / 2; }
      p += len + GAP_N;
    }
    off += thick + GAP_L;
  }
  let x0 = Math.min(...nodes.map(n => n.cx - n.W / 2)), x1 = Math.max(...nodes.map(n => n.cx + n.W / 2));
  let y0 = Math.min(...nodes.map(n => n.cy - n.H / 2)), y1 = Math.max(...nodes.map(n => n.cy + n.H / 2));
  // edges
  const AH = 12;
  for (const e of edges) {
    const a = by[e.from], b = by[e.to]; let p1, tip, d, c1, c2;
    if (e.back || a.layer === b.layer) {
      const sameLayer = a.layer === b.layer && !e.back;
      if (sameLayer) {   // within one column/row: straight short hop
        const after = LR ? b.cy > a.cy : b.cx > a.cx, s = after ? 1 : -1;
        if (LR) { p1 = [a.cx, a.cy + s * a.H / 2]; tip = [b.cx, b.cy - s * b.H / 2]; d = [0, s]; }
        else { p1 = [a.cx + s * a.W / 2, a.cy]; tip = [b.cx - s * b.W / 2, b.cy]; d = [s, 0]; }
      } else {           // loop back around the outside
        if (LR) { p1 = [a.cx, a.cy + a.H / 2]; tip = [b.cx, b.cy + b.H / 2]; d = [0, -1]; const dip = y1 + 70; y1 = Math.max(y1, dip); c1 = [p1[0], dip]; c2 = [tip[0], dip]; }
        else { p1 = [a.cx + a.W / 2, a.cy]; tip = [b.cx + b.W / 2, b.cy]; d = [-1, 0]; const dip = x1 + 80; x1 = Math.max(x1, dip); c1 = [dip, p1[1]]; c2 = [dip, tip[1]]; }
      }
    } else if (b.layer - a.layer > 1) {   // skips a layer: arc over the top (LR) or round the left (TB) so it never crosses a node
      if (LR) { p1 = [a.cx, a.cy - a.H / 2]; tip = [b.cx, b.cy - b.H / 2]; d = [0, 1]; const dip = Math.min(a.cy - a.H / 2, b.cy - b.H / 2) - 90; y0 = Math.min(y0, dip + 20); c1 = [p1[0], dip]; c2 = [tip[0], dip]; }
      else { p1 = [a.cx - a.W / 2, a.cy]; tip = [b.cx - b.W / 2, b.cy]; d = [1, 0]; const dip = Math.min(a.cx - a.W / 2, b.cx - b.W / 2) - 100; x0 = Math.min(x0, dip + 20); c1 = [dip, p1[1]]; c2 = [dip, tip[1]]; }
    } else if (LR) { p1 = [a.cx + a.W / 2, a.cy]; tip = [b.cx - b.W / 2, b.cy]; d = [1, 0]; }
    else { p1 = [a.cx, a.cy + a.H / 2]; tip = [b.cx, b.cy - b.H / 2]; d = [0, 1]; }
    const p2 = [tip[0] - d[0] * AH, tip[1] - d[1] * AH];
    if (!c1) {
      const k = Math.max(24, Math.abs(LR && !(a.layer === b.layer) ? p2[0] - p1[0] : p2[1] - p1[1] || p2[0] - p1[0]) * 0.5);
      const d1 = a.layer === b.layer ? d : (LR ? [1, 0] : [0, 1]);
      c1 = [p1[0] + d1[0] * k, p1[1] + d1[1] * k]; c2 = [p2[0] - d[0] * k, p2[1] - d[1] * k];
    }
    e.d = `M${p1}C${c1} ${c2} ${p2}`;
    const q = [-d[1], d[0]];
    e.ah = `M${tip}L${tip[0] - d[0] * AH + q[0] * 7},${tip[1] - d[1] * AH + q[1] * 7}L${tip[0] - d[0] * AH - q[0] * 7},${tip[1] - d[1] * AH - q[1] * 7}Z`;
  }
  const groups = (spec.groups || []).map(g => {
    const m = (g.nodes || []).map(id => by[id]).filter(Boolean);
    if (!m.length) return null;
    const r = {label: g.label, nodes: m.map(n => n.id), x: Math.min(...m.map(n => n.cx - n.W / 2)) - 26, y: Math.min(...m.map(n => n.cy - n.H / 2)) - 52,
      x2: Math.max(...m.map(n => n.cx + n.W / 2)) + 26, y2: Math.max(...m.map(n => n.cy + n.H / 2)) + 26};
    x0 = Math.min(x0, r.x); y0 = Math.min(y0, r.y); x1 = Math.max(x1, r.x2); y1 = Math.max(y1, r.y2);
    return r;
  }).filter(Boolean);
  const M = 40;  // room for badges, glows and pulses
  return {dir, nodes, edges, groups, vb: [x0 - M, y0 - M, x1 - x0 + 2 * M, y1 - y0 + 2 * M]};
}

// ---------- render one laid-out spec into an <svg> ----------
function render(lay, host, scale) {
  const [vx, vy, vw, vh] = lay.vb;
  const svg = E('svg', {viewBox: `${vx} ${vy} ${vw} ${vh}`, width: vw * scale, height: vh * scale}, host);
  const gl = E('g', {}, svg), el = E('g', {}, svg), nl = E('g', {}, svg);
  for (const g of lay.groups) {
    const gg = E('g', {class: 'dgp', 'data-members': g.nodes.join(' ')}, gl);
    E('rect', {x: g.x, y: g.y, width: g.x2 - g.x, height: g.y2 - g.y, rx: 20}, gg);
    if (g.label) E('text', {x: g.x + 20, y: g.y + 30}, gg).textContent = g.label;
  }
  for (const e of lay.edges) {
    const g = E('g', {class: 'de', 'data-id': `${e.from}>${e.to}`, 'data-from': e.from, 'data-to': e.to}, el);
    prep(E('path', {class: 'ln', d: e.d}, g)); E('path', {class: 'ah', d: e.ah}, g);
    if (e.label) {
      const ln = g.firstChild, mid = ln.getPointAtLength(ln.getTotalLength() / 2), w = tw(e.label, 17, 600) + 24;
      const lg = E('g', {class: 'el', transform: `translate(${mid.x},${mid.y})`}, g);
      E('rect', {x: -w / 2, y: -15, width: w, height: 30, rx: 15}, lg);
      E('text', {x: 0, y: 6, 'text-anchor': 'middle'}, lg).textContent = e.label;
    }
  }
  for (const n of lay.nodes) {
    const g = E('g', {class: `dn k-${n.kind}`, 'data-id': n.id, 'data-w': n.W, 'data-h': n.H, transform: `translate(${n.cx},${n.cy})`}, nl);
    const inn = E('g', {class: 'in'}, g), W = n.W, H = n.H;
    if (n.kind === 'decision') E('polygon', {class: 'shape', points: `0,${-H / 2} ${W / 2},0 0,${H / 2} ${-W / 2},0`}, inn);
    else E('rect', {class: 'shape', x: -W / 2, y: -H / 2, width: W, height: H, rx: n.kind === 'startend' ? H / 2 : 18}, inn);
    let tx = 0;
    if (n.num) { tx = 22; E('circle', {class: 'num', cx: -W / 2 + 34, cy: 0, r: 16}, inn); E('text', {class: 'numt', x: -W / 2 + 34, y: 5.5, 'text-anchor': 'middle'}, inn).textContent = n.num; }
    const t0 = -((n.lines.length - 1) * 30 + (n.sub ? 26 : 0)) / 2 + 8;
    n.lines.forEach((l, i) => { E('text', {class: 'lbl', x: tx, y: t0 + i * 30, 'text-anchor': 'middle'}, inn).textContent = l; });
    if (n.sub) E('text', {class: 'sub', x: tx, y: t0 + (n.lines.length - 1) * 30 + 26, 'text-anchor': 'middle'}, inn).textContent = n.sub;
  }
  return svg;
}

// ---------- reveal logic ----------
function sync(p) {   // edges appear once both ends are shown; groups once any member is
  p.svg.querySelectorAll('.de:not(.dv)').forEach(e => {
    const on = id => p.svg.querySelector(`.dn.dv[data-id="${CSS.escape(id)}"]`);
    if (on(e.dataset.from) && on(e.dataset.to)) setTimeout(() => e.classList.add('dv'), p.instant ? 0 : 140);
  });
  p.svg.querySelectorAll('.dgp:not(.dv)').forEach(g => { if (g.dataset.members.split(' ').some(id => p.svg.querySelector(`.dn.dv[data-id="${CSS.escape(id)}"]`))) g.classList.add('dv'); });
}
function showNode(p, n) { n.classList.add('dv'); sync(p); }
function drawEls(root, stagger = 45, total = 2600) {   // draw every stroke under root in document order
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
function applyMode(p, mode) {
  if (p.ext) {
    const tops = [...p.svg.querySelectorAll('[id]')].filter(e => !e.closest('defs') && !e.parentElement.closest('[id]:not(svg)'));
    tops.forEach(e => e.classList.add('dt'));
    if (mode === 'draw') drawEls(p.svg);
    else if (mode === 'manual' || mode === 'build') { tops.forEach(e => e.classList.add('dx')); if (mode === 'build') tops.forEach((e, i) => setTimeout(() => { e.classList.add('dv'); drawEls(e); }, 250 + i * 320)); }
    return;
  }
  const nodes = [...p.svg.querySelectorAll('.dn')].sort((a, b) => p.order.indexOf(a.dataset.id) - p.order.indexOf(b.dataset.id));
  if (mode === 'draw') { p.svg.classList.add('m-draw'); nodes.forEach(n => prep(n.querySelector('.shape'))); }
  if (mode === 'static') { p.instant = true; p.svg.classList.add('instant'); nodes.forEach(n => showNode(p, n)); p.svg.querySelectorAll('.de').forEach(e => e.classList.add('dv')); raf2(() => { p.svg.classList.remove('instant'); p.instant = false; }); }
  else if (mode === 'build' || mode === 'draw') nodes.forEach((n, i) => setTimeout(() => showNode(p, n), 200 + i * (mode === 'draw' ? 430 : 300)));
}

// ---------- D.diagram ----------
function head(t, s) { return t || s ? `<div class="dg-head">${t ? `<h2>${esc(t)}</h2>` : ''}${s ? `<p>${esc(s)}</p>` : ''}</div>` : ''; }
function fit(lay, area, max = 1.3) { const [, , w, h] = lay.vb; return Math.min(area.clientWidth / w, area.clientHeight / h, max); }
function mountSpecs(root, specs, modes, labels, dirDefault) {
  const areas = [...root.querySelectorAll('.dg-area')];
  const lays = specs.map(s => layout(s, dirDefault));
  const scale = Math.min(...lays.map((l, i) => fit(l, areas[i])));   // same scale on both sides: honest compare
  return lays.map((lay, i) => {
    const svg = render(lay, areas[i], scale);
    const p = {svg, side: areas.length > 1 ? (i ? 'right' : 'left') : null, ext: false,
      order: lay.nodes.slice().sort((a, b) => a.layer - b.layer || a.pos - b.pos).map(n => n.id)};
    applyMode(p, modes[i]);
    return p;
  });
}

// The device chrome (#shell) and the page (#frame) are siblings, so scale both about one canvas point (the frame's right-centre).
function splitFrame(on) {
  const f = $('frame'), sh = $('shell'), r = f.getBoundingClientRect();
  const ox = r.right + (f.classList.contains('dg-split') ? 0 : 0), oy = r.top + r.height / 2;
  [f, sh].forEach(el => {
    if (!el) return;
    if (!on) { el.classList.remove('dg-split'); el.style.transformOrigin = ''; return; }
    const b = el.getBoundingClientRect();
    el.style.transformOrigin = `${ox - b.left}px ${oy - b.top}px`; el.classList.add('dg-split');
  });
}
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
  try { G.panes = mountSpecs(root, specs, modes, labels, cmp ? 'TB' : 'LR'); } catch (e) { return 'err:diagram ' + e.message; }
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
// geometry of a target in its own coordinates: [container, cx, cy, w, h]
function box(t) {
  if (t.el.classList.contains('dn')) return [t.el, 0, 0, +t.el.dataset.w, +t.el.dataset.h];
  const b = t.el.getBBox(), c = t.el.tagName === 'g' ? t.el : t.el.parentNode;
  return [c, b.x + b.width / 2, b.y + b.height / 2, b.width, b.height];
}

D.dreveal = (ids, o = {}) => when(() => each(ids, ({p, el}) => {
  if (el.classList.contains('dn')) showNode(p, el);
  else if (p.ext) { el.classList.add('dv'); drawEls(el); }
  else el.classList.add('dv');
}));

D.dhighlight = (ids, o = {}) => when(() => {
  G.root.querySelectorAll('.hl').forEach(e => e.classList.remove('hl'));
  G.root.querySelectorAll('.pulse').forEach(e => e.remove());
  G.root.classList.remove('hasHl');
  if (ids == null || ids === false) return 'ok';
  G.root.classList.add('hasHl');
  const r = each(ids, ({el}) => {
    el.classList.add('hl');
    const s = el.classList.contains('dn') && el.querySelector('.shape');
    if (s && o.pulse !== false) { const c = s.cloneNode(); c.removeAttribute('style'); c.setAttribute('class', 'pulse'); s.parentNode.insertBefore(c, s); }
  });
  G.root.querySelectorAll('.de').forEach(e => { const sv = e.ownerSVGElement; const h = id => sv.querySelector(`.dn.hl[data-id="${CSS.escape(id)}"]`); if (h(e.dataset.from) && h(e.dataset.to)) e.classList.add('hl'); });
  return r;
});

D.dstrike = (ids, o = {}) => when(() => {
  if (ids == null || ids === false) { G.root.querySelectorAll('.strike').forEach(e => e.remove()); G.root.querySelectorAll('.struck').forEach(e => e.classList.remove('struck')); return 'ok'; }
  return each(ids, t => {
    const [c, cx, cy, w] = box(t);
    const ln = E('line', {class: 'strike', x1: cx - w / 2 - 14, y1: cy + 3, x2: cx + w / 2 + 14, y2: cy - 3}, c);
    prep(ln); t.el.classList.add('struck'); raf2(() => ln.classList.add('dv'));
  });
});

D.dlabel = (arg, o = {}) => when(() => {
  const [id, text] = Array.isArray(arg) ? arg : [arg, o.text];
  return each(id, t => {
    const [c, cx, cy, w, h] = box(t);
    c.querySelectorAll(':scope > .dbadge').forEach(b => b.remove());
    if (text == null || text === '') return;
    const bw = tw(String(text), 18, 700) + 30, g = E('g', {class: 'dbadge' + (o.tone === 'alert' ? ' alert' : ''), transform: `translate(${cx + w / 2 - 12},${cy - h / 2})`}, c);
    const bi = E('g', {class: 'bi'}, g);
    E('rect', {x: -bw / 2, y: -17, width: bw, height: 34, rx: 17}, bi);
    E('text', {x: 0, y: 6.5, 'text-anchor': 'middle'}, bi).textContent = text;
  });
});

// ---------- flows: a glowing packet travelling along edges, looping until cleared ----------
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
  const dot = E('g', {class: 'dflow'}, svg); E('circle', {class: 'halo', r: o.size ? o.size * 2.2 : 17}, dot); E('circle', {class: 'dot', r: o.size || 8}, dot);
  const f = {dot, edges: segs.map(s => s.edge).filter(Boolean)}; f.edges.forEach(e => e.classList.add('flowing')); flows.push(f);
  const dur = (o.ms || Math.max(900, total / (o.speed || 520) * 1000)), pause = o.pause ?? 350, t0 = performance.now();
  const ease = x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
  const tick = now => {
    if (f.stop || !svg.isConnected) return;
    const k = ((now - t0) % (dur + pause)) / dur, s = ease(Math.min(1, k)) * total;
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
    if (!link) return 'ok';
    link.stop = true; link.svg.remove(); splitFrame(false);
    link.root.classList.remove('hasHl'); link.root.querySelectorAll('.hl').forEach(e => e.classList.remove('hl'));
    const panel = $('dgpanel');
    if (panel) { panel.classList.remove('dv'); setTimeout(() => panel.remove(), 600); }
    if (G && link.root === G.root && !o.keep) {
      if (o.back === 'card') { panel && panel.contains(G.root) && $('card').appendChild(G.root); D.layer('card'); }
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
  let panel = $('dgpanel');
  if (!panel) { panel = document.createElement('div'); panel.id = 'dgpanel'; document.body.appendChild(panel); }
  if (!panel.contains(G.root)) { panel.appendChild(G.root); raf2(() => panel.classList.add('dv')); }
  D.layer('app'); splitFrame(true);
  if (o.into !== false) el.scrollIntoView({block: 'center'});
  const svg = E('svg', {id: 'dglink'}, document.body);
  const cn = E('path', {class: 'cn'}, svg), bx = E('rect', {class: 'box', rx: 10}, svg), e1 = E('circle', {class: 'end', r: 6}, svg), e2 = E('circle', {class: 'end', r: 6}, svg);
  const pk = E('circle', {class: 'end', r: 7}, svg);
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
    const L = cn.getTotalLength(), age = now - t0, draw = Math.min(1, Math.max(0, (age - 600) / 700));
    cn.style.strokeDasharray = `${L} ${L}`; cn.style.strokeDashoffset = L * (1 - (1 - Math.pow(1 - draw, 3)));
    e2.style.opacity = draw >= 1 ? 1 : 0; e1.style.opacity = draw > 0 ? 1 : 0;
    const ph = ((age - 1400) % 1800) / 1400;
    if (age > 1400 && ph <= 1) { const p = cn.getPointAtLength(L * ph); pk.setAttribute('cx', p.x); pk.setAttribute('cy', p.y); pk.style.opacity = 1; } else pk.style.opacity = 0;
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick); setTimeout(() => svg.classList.add('dv'), 600);
  G.root.querySelectorAll('.hl').forEach(e => e.classList.remove('hl')); t.el.classList.add('hl'); G.root.classList.add('hasHl');
  return 'ok';
};

// ---------- dzoom: fly into a node, then cross-fade into the live app ----------
D.dzoom = (id, o = {}) => when(() => {
  const t = targets(String(id))[0];
  if (!t) return 'nf:diagram ' + id;
  const card = $('card'), cb = card.getBoundingClientRect(), nb = t.el.getBoundingClientRect(), root = G.root;
  const s = Math.min(o.scale || 6, cb.width * 0.95 / nb.width);
  const nx = nb.left + nb.width / 2 - cb.left, ny = nb.top + nb.height / 2 - cb.top, ms = o.ms || 1100;
  if (o.go && o.go.startsWith('#')) $('app').contentWindow.location.hash = o.go;
  root.style.transition = `transform ${ms}ms cubic-bezier(.55,0,.75,.2), opacity ${ms * .45}ms ease ${ms * .55}ms`;
  root.style.transform = `translate(${cb.width / 2 - nx * s}px,${cb.height / 2 - ny * s}px) scale(${s})`;
  root.style.opacity = 0;
  setTimeout(() => {   // app shows beneath the card as the card fades
    const f = $('app'); f.style.visibility = 'visible';
    card.style.transition = `opacity ${ms * .4}ms ease`; card.style.background = 'transparent';
  }, ms * .55);
  setTimeout(() => { D.layer('app'); card.style.transition = card.style.background = ''; }, ms + 60);
  return 'ok';
});
})();
