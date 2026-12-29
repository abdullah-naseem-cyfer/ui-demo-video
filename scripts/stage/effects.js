// Effects plug-in: spotlight, highlight, callout, privacy blur, and hand-drawn annotations (box, circle, arrow, underline).
// Everything lives in #fx inside #zoom, in app coordinates, and is re-placed every frame from the live element,
// so it follows scrolling, re-layout and the camera.
(() => {
  const NS = 'http://www.w3.org/2000/svg', Zm = document.getElementById('zoom');
  const fx = document.createElement('div'); fx.id = 'fx';
  Object.assign(fx.style, {width: VW + 'px', height: VH + 'px'});
  Zm.insertBefore(fx, document.getElementById('ring'));
  const items = new Set();  // {qs: [target...], els: [], node, place(rects, dt), kind}
  const svg = (tag, attrs = {}) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); return e; };
  const html = (cls, inner = '') => { const d = document.createElement('div'); d.className = cls; d.innerHTML = inner; return d; };

  const rectOf = (it, i) => {
    let e = it.els[i];
    if (!e || !e.isConnected || !vis(e)) { e = D.find(it.qs[i]); if (e) it.els[i] = e; }
    return e && e.isConnected ? e.getBoundingClientRect() : null;
  };
  let last = performance.now();
  (function loop(now) {
    const dt = now - last; last = now;
    for (const it of items) {
      const rs = it.qs.map((_, i) => rectOf(it, i));
      if (rs.some(r => !r)) { it.node.style.visibility = 'hidden'; continue; }
      it.node.style.visibility = ''; it.place(rs, dt);
    }
    requestAnimationFrame(loop);
  })(last);

  function add(kind, qs, node, place, ms) {
    return Promise.all(qs.map(q => D.withEl(q, e => e))).then(els => {
      const miss = els.findIndex(e => typeof e === 'string'); if (miss >= 0) return els[miss];
      const it = {kind, qs, els, node, place}; node._it = it; items.add(it); fx.appendChild(node);
      it.place(els.map(e => e.getBoundingClientRect()), 0);
      requestAnimationFrame(() => requestAnimationFrame(() => node.classList.add('in')));
      if (ms) setTimeout(() => drop(it), ms);
      return 'ok';
    });
  }
  function drop(it) { items.delete(it); it.node.classList.remove('in'); it.node.classList.add('out'); setTimeout(() => it.node.remove(), 450); }
  const clear = kinds => { for (const it of [...items]) if (kinds.includes(it.kind)) drop(it); return 'ok'; };
  const box = (n, r, pad) => Object.assign(n.style, {left: r.left - pad + 'px', top: r.top - pad + 'px', width: r.width + 2 * pad + 'px', height: r.height + 2 * pad + 'px'});
  const ANN = ['box', 'circle', 'arrow', 'underline', 'highlight', 'callout'];

  // Spotlight: dim everything but a rounded cutout; glides to the next target instead of jumping.
  let spot = null;  // {pad, node}
  D.spotlight = (q, o = {}) => {
    if (!q) { if (spot) { spot.node._it ? drop(spot.node._it) : spot.node.remove(); spot = null; } return 'ok'; }
    const pad = o.pad ?? 12;
    if (spot && spot.node._it) return D.withEl(q, e => { Object.assign(spot.node._it, {qs: [q], els: [e]}); spot.pad = pad; return 'ok'; });
    const n = html('fx-spot'), st = {pad, node: n}, cur = {}; spot = st;
    n.style.borderRadius = (o.radius ?? 12) + 'px'; if (o.dim != null) n.style.setProperty('--dim', o.dim);
    return add('spotlight', [q], n, ([r], dt) => {
      const p = st.pad, t = {x: r.left - p, y: r.top - p, w: r.width + 2 * p, h: r.height + 2 * p}, k = !dt || cur.x == null ? 1 : 1 - Math.exp(-dt / 110);
      for (const key in t) cur[key] = k === 1 ? t[key] : cur[key] + (t[key] - cur[key]) * k;
      Object.assign(n.style, {left: cur.x + 'px', top: cur.y + 'px', width: cur.w + 'px', height: cur.h + 'px'});
    }).then(r => { if (r !== 'ok' && spot === st) spot = null; return r; });
  };

  // Highlight: a glowing rounded outline that pops in and pulses; goes away after ms (0 = keep).
  D.highlight = (q, o = {}) => {
    if (!q) return clear(['highlight']);
    const n = html('fx-hl'), pad = o.pad ?? 6;
    return add('highlight', [q], n, ([r]) => box(n, r, pad), o.ms ?? 2500);
  };

  // Callout: a bubble with an arrow pointing at the element; flips to the other side when it would leave the view.
  D.callout = (q, o = {}) => {
    if (!q) return clear(['callout']);
    if (!o.keep) clear(['callout']);
    const n = html('fx-callout', `<div class="fx-cb">${o.text || ''}</div>`), gap = 14;
    const order = {right: ['right', 'left', 'bottom', 'top'], left: ['left', 'right', 'bottom', 'top'], top: ['top', 'bottom', 'right', 'left'], bottom: ['bottom', 'top', 'right', 'left']}[o.side || 'right'];
    const place = ([r]) => {
      const w = n.offsetWidth, h = n.offsetHeight, v = D.view(), m = 8;
      const pos = {right: [r.right + gap, r.top + r.height / 2 - h / 2], left: [r.left - gap - w, r.top + r.height / 2 - h / 2],
                   top: [r.left + r.width / 2 - w / 2, r.top - gap - h], bottom: [r.left + r.width / 2 - w / 2, r.bottom + gap]};
      const fits = s => { const [x, y] = pos[s]; return x >= v.x0 + m && y >= v.y0 + m && x + w <= v.x1 - m && y + h <= v.y1 - m; };
      const side = order.find(fits) || order[0];
      let [x, y] = pos[side];
      if (side === 'right' || side === 'left') y = Math.min(Math.max(y, v.y0 + m), v.y1 - m - h);
      else x = Math.min(Math.max(x, v.x0 + m), v.x1 - m - w);
      n.dataset.side = side;
      const ax = side === 'top' || side === 'bottom' ? r.left + r.width / 2 - x : null, ay = side === 'left' || side === 'right' ? r.top + r.height / 2 - y : null;
      n.style.setProperty('--ax', (ax ?? 0) + 'px'); n.style.setProperty('--ay', (ay ?? 0) + 'px');
      n.style.left = x + 'px'; n.style.top = y + 'px';
    };
    return add('callout', [q], n, place, o.ms || 0);
  };

  // Privacy blur: CSS selectors are blurred by a stylesheet in the app (survives re-renders and navigation); other targets by marking the element.
  const blurs = new Map();
  const injectBlur = () => {
    const d = doc(); if (!d || !d.head) return;
    let st = d.getElementById('demo-blur'); if (!st) { st = d.createElement('style'); st.id = 'demo-blur'; d.head.appendChild(st); }
    st.textContent = [...blurs].map(([sel, px]) => `${sel}{filter:blur(${px}px)!important}`).join('\n') + `\n[data-demo-blur]{filter:blur(var(--demo-blur,6px))!important}`;
  };
  F.addEventListener('load', () => setTimeout(injectBlur, 30));
  D.blur = (q, o = {}) => {
    const px = o.px ?? 6;
    if (q.startsWith('css:')) { blurs.set(q.slice(4), px); injectBlur(); return 'ok'; }
    return D.withEl(q, e => { injectBlur(); e.dataset.demoBlur = '1'; e.style.setProperty('--demo-blur', px + 'px'); return 'ok'; });
  };
  D.unblur = (q) => {
    const d = doc();
    if (q === true || q === 'all' || q == null) { blurs.clear(); d && d.querySelectorAll('[data-demo-blur]').forEach(e => delete e.dataset.demoBlur); }
    else if (q.startsWith('css:')) blurs.delete(q.slice(4));
    else { const e = D.find(q); if (e) delete e.dataset.demoBlur; }
    injectBlur(); return 'ok';
  };

  // ---- annotations: strokes that draw on, in the theme accent ----
  const drawSvg = (cls) => { const s = svg('svg', {class: 'fx-ann ' + cls}); s.style.overflow = 'visible'; return s; };
  const label = (n, text) => { if (text) n.appendChild(Object.assign(html('fx-label'), {textContent: text})); };

  D.box = (q, o = {}) => {
    if (!q) return clear(['box']);
    const style = o.style || 'solid', pad = o.pad ?? 8, n = html('fx-box fx-' + style);
    const s = drawSvg(''), rc = svg('rect', {x: 0, y: 0, rx: o.radius ?? 10, pathLength: 1}); s.appendChild(rc); n.appendChild(s); label(n, o.label);
    let lw = 0, lh = 0;
    return add('box', [q], n, ([r]) => {
      box(n, r, pad); const w = r.width + 2 * pad, h = r.height + 2 * pad;
      if (w !== lw || h !== lh) { lw = w; lh = h; s.setAttribute('width', w); s.setAttribute('height', h); rc.setAttribute('width', Math.max(w, 1)); rc.setAttribute('height', Math.max(h, 1)); }
    }, o.ms || 0);
  };

  // Hand-drawn ellipse: one loop that overshoots its start, like a pen circle on a printout.
  const loopPath = (() => {
    const pts = []; for (let i = 0; i <= 64; i++) { const a = -2.2 + i / 64 * (Math.PI * 2 + .45), rr = 1 + .045 * Math.sin(i / 64 * Math.PI * 3) - i / 64 * .05; pts.push([50 + 50 * rr * Math.cos(a), 50 + 50 * rr * Math.sin(a)]); }
    return 'M' + pts.map(p => p.map(v => v.toFixed(2)).join(' ')).join(' L');
  })();
  D.circle = (q, o = {}) => {
    if (!q) return clear(['circle']);
    const n = html('fx-circle'), s = drawSvg(''); s.setAttribute('viewBox', '0 0 100 100'); s.setAttribute('preserveAspectRatio', 'none');
    s.appendChild(svg('path', {d: loopPath, pathLength: 1, 'vector-effect': 'non-scaling-stroke'})); n.appendChild(s); label(n, o.label);
    return add('circle', [q], n, ([r]) => {
      const px = Math.max(16, r.width * .18), py = Math.max(12, r.height * .35);
      Object.assign(n.style, {left: r.left - px + 'px', top: r.top - py + 'px', width: r.width + 2 * px + 'px', height: r.height + 2 * py + 'px'});
    }, o.ms || 0);
  };

  D.underline = (q, o = {}) => {
    if (!q) return clear(['underline']);
    const n = html('fx-underline'), s = drawSvg(''), path = svg('path', {pathLength: 1}); s.appendChild(path); n.appendChild(s);
    let lw = 0;
    return add('underline', [q], n, ([r]) => {
      const w = r.width + 8; Object.assign(n.style, {left: r.left - 4 + 'px', top: r.bottom + 1 + 'px', width: w + 'px', height: '12px'});
      if (w !== lw) { lw = w; path.setAttribute('d', `M2 7 C ${w * .2} 3, ${w * .4} 9, ${w * .6} 6 S ${w * .9} 4, ${w - 2} 6`); }
    }, o.ms || 0);
  };

  // Arrow: ["from", "to"] between two targets, or "to" with from: left|right|top|bottom (starts 160px away). Curved, head lands on the edge.
  const edge = (r, from, pad = 6) => {
    const cx = r.left + r.width / 2, cy = r.top + r.height / 2, dx = from.x - cx, dy = from.y - cy;
    const hw = r.width / 2 + pad, hh = r.height / 2 + pad, t = 1 / Math.max(Math.abs(dx) / hw, Math.abs(dy) / hh, 1e-6);
    return {x: cx + dx * Math.min(t, 1), y: cy + dy * Math.min(t, 1)};
  };
  D.arrow = (q, o = {}) => {
    if (!q) return clear(['arrow']);
    const qs = Array.isArray(q) ? q : [q], n = html('fx-arrow'), s = drawSvg('');
    Object.assign(n.style, {left: 0, top: 0, width: VW + 'px', height: VH + 'px'});
    Object.assign(s.style, {position: 'absolute', left: 0, top: 0}); s.setAttribute('width', VW); s.setAttribute('height', VH);
    const path = svg('path', {pathLength: 1}), head = svg('path', {class: 'fx-head'}); s.append(path, head); n.appendChild(s); label(n, o.label);
    const dist = o.distance ?? 160, dir = {left: [-1, 0], right: [1, 0], top: [0, -1], bottom: [0, 1]}[o.from || 'left'] || [-1, 0];
    return add('arrow', qs, n, (rs) => {
      const to = rs[rs.length - 1], c = r => ({x: r.left + r.width / 2, y: r.top + r.height / 2});
      let a = rs.length > 1 ? edge(rs[0], c(to)) : {x: c(to).x + dir[0] * (to.width / 2 + dist), y: c(to).y + dir[1] * (to.height / 2 + dist)};
      const b = edge(to, a, 8), mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2, len = Math.hypot(b.x - a.x, b.y - a.y) || 1;
      const bend = (o.bend ?? .18) * len, qx = mx - (b.y - a.y) / len * bend, qy = my + (b.x - a.x) / len * bend;
      path.setAttribute('d', `M${a.x} ${a.y} Q${qx} ${qy} ${b.x} ${b.y}`);
      const ang = Math.atan2(b.y - qy, b.x - qx), L = 14;
      head.setAttribute('d', `M${b.x - L * Math.cos(ang - .45)} ${b.y - L * Math.sin(ang - .45)} L${b.x} ${b.y} L${b.x - L * Math.cos(ang + .45)} ${b.y - L * Math.sin(ang + .45)}`);
      const lb = n.querySelector('.fx-label'); if (lb) { const ux = (a.x - qx) / (Math.hypot(a.x - qx, a.y - qy) || 1), uy = (a.y - qy) / (Math.hypot(a.x - qx, a.y - qy) || 1); Object.assign(lb.style, {left: a.x + ux * 20 + 'px', top: a.y + uy * 16 + 'px'}); }
    }, o.ms || 0);
  };

  D.annotate = (q) => (q ? 'err:annotate only takes null (clears annotations)' : clear(ANN));
})();

// Under "camera": "auto", pointing at something should bring it into view (a box on a bar the camera has zoomed away from helps nobody).
['box', 'highlight', 'callout', 'spotlight', 'circle', 'underline'].forEach(v => {
  const orig = D[v]; if (typeof orig !== 'function') return;
  D[v] = (q, o = {}) => { if (q && typeof q === 'string' && D.camFocus) { const el = D.find(q); if (el) D.camFocus(el); } return orig(q, o); };
});
