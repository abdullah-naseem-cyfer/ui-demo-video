// Effects plug-in: spotlight, highlight, callout, privacy blur, and annotations (box, circle, arrow, underline).
// Everything lives in #fx inside #zoom, in app coordinates, and is re-placed every frame from the live element,
// so it follows scrolling, re-layout and the camera, and is removed the moment its target is gone. Strokes are vector and drawn on by the rAF clock (crisp at scale 2).
// One emphasis at a time: a new annotation fades out the previous ones unless it has "keep": true.
(() => {
  const NS = 'http://www.w3.org/2000/svg', Zm = document.getElementById('zoom');
  const fx = document.createElement('div'); fx.id = 'fx';
  Object.assign(fx.style, {width: VW + 'px', height: VH + 'px'});
  Zm.insertBefore(fx, document.getElementById('ring'));
  const items = new Set();  // {qs: [target...], els: [], node, place(rects, age), kind, t0}
  const svg = (tag, attrs = {}) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); return e; };
  const html = (cls, inner = '') => { const d = document.createElement('div'); d.className = cls; d.innerHTML = inner; return d; };
  const easeOut = k => 1 - Math.pow(1 - Math.min(1, Math.max(0, k)), 4);           // ~ --ease-out
  const easeIO = k => { k = Math.min(1, Math.max(0, k)); return k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2; };
  const DRAW = 450;  // stroke draw-on, ms

  const here = () => { try { const l = win().location; return l.pathname + l.hash; } catch (_) { return ''; } };
  // The target's rect, or null once it is gone: another page, removed, hidden or faded out.
  const rectOf = (it, i) => {
    let e = it.els[i];
    if (it.at !== here() || e.ownerDocument !== doc()) return null;
    if (!e.isConnected) {  // a re-render swapped the node: the same query in the same place is the same thing to a viewer
      const n = D.find(it.qs[i]), o = it.rs && it.rs[i], r = n && n.getBoundingClientRect();
      if (!r || !o || r.left >= o.right || r.right <= o.left || r.top >= o.bottom || r.bottom <= o.top) return null;
      e = it.els[i] = n;
    }
    if (!vis(e)) return null;
    if (e.checkVisibility({checkOpacity: true})) it.seen = true; else if (it.seen) return null;  // may still be fading in, or be a transparent input under a styled one
    return e.getBoundingClientRect();
  };
  const rects = it => { const rs = it.qs.map((_, i) => rectOf(it, i)); return rs.every(Boolean) ? (it.rs = rs) : null; };
  function kill(it) { items.delete(it); if (spot && spot.node === it.node) spot = null; it.node.remove(); }
  // No fade: the picture under the annotation has already changed. The recorder also runs this before every frame (D.sample).
  D.sweep = () => { for (const it of [...items]) if (!rects(it)) kill(it); };
  D.orphan = () => [...fx.children].some(n => (!n._it || !rects(n._it)) && +getComputedStyle(n).opacity > 0);
  // A "continue" scene starts here: the previous scene's caption and annotations go at once, everything else stays.
  D.wipe = () => {
    for (const it of [...items]) kill(it);
    const c = $('cap'); c.style.transition = 'none'; D.cap(''); c.classList.remove('top'); CAPS.top = false; void c.offsetWidth; c.style.transition = '';
    return 'ok';
  };
  (function loop(now) {
    const px = (1 / (BASE * (cam.se || 1))).toFixed(4);  // strokes are 3px on screen at any zoom
    if (fx._px !== px) { fx.style.setProperty('--px', px); fx._px = px; }
    for (const it of items) {
      const rs = rects(it); if (rs) it.place(rs, now - it.t0); else kill(it);
    }
    requestAnimationFrame(loop);
  })(performance.now());

  // What annotations point at right now (app px): the caption keeps clear of it.
  window.FX_TARGETS = () => [...items].filter(it => !it.out && it.els.every(e => e.isConnected)).flatMap(it => it.els.map(e => e.getBoundingClientRect()));
  const EMPH = ['box', 'circle', 'arrow', 'underline', 'highlight', 'callout', 'spotlight'];
  function add(kind, qs, node, place, o = {}) {
    return Promise.all(qs.map(q => D.withEl(q, e => e))).then(els => {
      const miss = els.findIndex(e => typeof e === 'string'); if (miss >= 0) return els[miss];
      if (!o.keep) for (const x of [...items]) if (EMPH.includes(x.kind)) drop(x, true);
      const it = {kind, qs, els, node, place, t0: performance.now(), at: here()}; node._it = it; items.add(it); fx.appendChild(node);
      it.place(els.map(e => e.getBoundingClientRect()), 0);
      requestAnimationFrame(() => requestAnimationFrame(() => node.classList.add('in')));
      if (o.ms) setTimeout(() => drop(it), o.ms);
      return 'ok';
    });
  }
  // An annotation stays up at least MIN_DWELL ms, so a circle is never a flicker the viewer has to rewind for.
  // Only replacement by a new annotation (add) drops it sooner; a clear or a timer waits out the dwell.
  const MIN_DWELL = +((window.DEMO || {}).min_dwell_ms ?? 1200);
  function drop(it, now) {
    if (!items.has(it) || it.out) return;
    const left = MIN_DWELL - (performance.now() - it.t0);
    if (!now && left > 0) { setTimeout(() => drop(it, true), left); return; }
    it.out = true; if (spot && spot.node === it.node) spot = null;  // still tracked while it fades
    it.node.classList.remove('in'); it.node.classList.add('out'); setTimeout(() => kill(it), 320);
  }
  const clear = kinds => { for (const it of [...items]) if (kinds.includes(it.kind)) drop(it); return 'ok'; };
  const place = (n, r, pad) => Object.assign(n.style, {left: r.left - pad + 'px', top: r.top - pad + 'px', width: r.width + 2 * pad + 'px', height: r.height + 2 * pad + 'px'});
  const radiusOf = e => { try { return parseFloat(win().getComputedStyle(e).borderTopLeftRadius) || 0; } catch (_) { return 0; } };
  // Text collision: does an app point land on text (a direct text node, a field, an image)? Used so strokes never cross labels
  // and callouts never sit on readable content.
  const isText = (x, y, not) => {
    const d = doc(); if (!d || x < 0 || y < 0 || x > VW || y > VH) return null;
    const e = d.elementFromPoint(x, y); if (!e || (not && (not.contains(e) || e.contains(not)))) return null;
    if (/^(INPUT|SELECT|TEXTAREA|IMG|SVG|BUTTON)$/i.test(e.tagName) || [...e.childNodes].some(c => c.nodeType === 3 && c.textContent.trim())) return e;
    return null;
  };
  // Padding per side, shrunk where a neighbour's text is closer than the padding would allow (half the gap, at least 2px).
  const padsFor = (el, r, pad, padX = pad) => {
    const out = {l: padX, r: padX, t: pad, b: pad}, f = [.1, .3, .5, .7, .9];
    const side = (k, pts) => { for (const [x, y] of pts) { const e = isText(x, y, el); if (!e) continue; const q = e.getBoundingClientRect();
      const gap = {t: r.top - q.bottom, b: q.top - r.bottom, l: r.left - q.right, r: q.left - r.right}[k]; out[k] = Math.max(2, Math.min(out[k], gap / 2 - 1.5)); } };
    for (const o of [.5, 1]) {
      side('t', f.map(u => [r.left + r.width * u, r.top - pad * o])); side('b', f.map(u => [r.left + r.width * u, r.bottom + pad * o]));
      side('l', f.map(u => [r.left - padX * o, r.top + r.height * u])); side('r', f.map(u => [r.right + padX * o, r.top + r.height * u]));
    }
    return out;
  };
  const placeP = (n, r, p) => Object.assign(n.style, {left: r.left - p.l + 'px', top: r.top - p.t + 'px', width: r.width + p.l + p.r + 'px', height: r.height + p.t + p.b + 'px'});
  const label = (n, text, cls = '') => { if (text) n.appendChild(Object.assign(html('fx-label ' + cls), {textContent: text})); };
  // Rounded rectangle as one path starting on the top edge, clockwise (so a dash draws it on in one confident sweep).
  const rrect = (w, h, r, i = 1.5) => {
    r = Math.max(0, Math.min(r, (h - 2 * i) / 2, (w - 2 * i) / 2)); const L = i, T = i, R = w - i, B = h - i, x0 = L + r + (R - L - 2 * r) * .18;
    return `M${x0} ${T}H${R - r}A${r} ${r} 0 0 1 ${R} ${T + r}V${B - r}A${r} ${r} 0 0 1 ${R - r} ${B}H${L + r}A${r} ${r} 0 0 1 ${L} ${B - r}V${T + r}A${r} ${r} 0 0 1 ${L + r} ${T}H${x0 + .01}`;
  };
  // Draw a stroked path on by progress k (0..1): dasharray in real length, so it stays exact as the box resizes.
  const drawOn = (path, k) => {
    const L = path.getTotalLength(); path.style.visibility = k <= 0 ? 'hidden' : '';
    path.style.strokeDasharray = k >= 1 ? 'none' : `${(L * k).toFixed(2)} ${(L + 10).toFixed(2)}`;
  };
  const sizeSvg = (s, w, h) => { if (s._w !== w || s._h !== h) { s._w = w; s._h = h; s.setAttribute('width', w); s.setAttribute('height', h); s.setAttribute('viewBox', `0 0 ${w} ${h}`); return true; } return false; };

  // Spotlight: dim everything but a feathered rounded cutout; a second spotlight glides to the new target instead of jumping.
  let spot = null;  // {pad, node}
  D.spotlight = (q, o = {}) => {
    if (!q) { if (spot) { spot.node._it ? drop(spot.node._it) : spot.node.remove(); spot = null; } return 'ok'; }
    const pad = o.pad ?? 12;
    if (spot && spot.node._it) return D.withEl(q, e => { Object.assign(spot.node._it, {qs: [q], els: [e], at: here(), seen: false}); spot.pad = pad; return 'ok'; });
    const n = html('fx-spot'), st = {pad, node: n}, cur = {};
    n.style.borderRadius = (o.radius ?? 14) + 'px'; if (o.dim != null) n.style.setProperty('--dim', o.dim);
    let last = 0;
    const res = add('spotlight', [q], n, ([r], age) => {
      const dt = age - last; last = age;
      const p = st.pad, t = {x: r.left - p, y: r.top - p, w: r.width + 2 * p, h: r.height + 2 * p}, k = !age || cur.x == null ? 1 : 1 - Math.exp(-Math.max(dt, 0) / 120);
      for (const key in t) cur[key] = k === 1 ? t[key] : cur[key] + (t[key] - cur[key]) * k;
      Object.assign(n.style, {left: cur.x + 'px', top: cur.y + 'px', width: cur.w + 'px', height: cur.h + 'px'});
    }, o);
    spot = st;
    return res.then(v => { if (v !== 'ok' && spot === st) spot = null; return v; });
  };

  // Highlight: a crisp outline that settles in, then two soft pulses expanding outward; goes away after ms (0 = keep).
  D.highlight = (q, o = {}) => {
    if (!q) return clear(['highlight']);
    const n = html('fx-hl'), pad = o.pad ?? 6; let rad = null;
    let P = null;
    return add('highlight', [q], n, ([r]) => {
      if (!P) P = padsFor(n._it.els[0], r, pad); placeP(n, r, P);
      if (rad == null) { rad = Math.max(8, radiusOf(n._it.els[0]) + pad); n.style.borderRadius = rad + 'px'; }
    }, {...o, ms: o.ms ?? 2500});
  };

  // Callout: a bubble with a small pointer at the element; flips side when it would leave the view.
  D.callout = (q, o = {}) => {
    if (!q) return clear(['callout']);
    const n = html('fx-callout', `<div class="fx-cb">${o.text || ''}</div>`), gap = 16;
    const order = {right: ['right', 'left', 'bottom', 'top'], left: ['left', 'right', 'bottom', 'top'], top: ['top', 'bottom', 'right', 'left'], bottom: ['bottom', 'top', 'right', 'left']}[o.side || 'right'];
    const pl = ([r]) => {
      const w = n.offsetWidth, h = n.offsetHeight, v = D.view(), m = 10;
      const pos = {right: [r.right + gap, r.top + r.height / 2 - h / 2], left: [r.left - gap - w, r.top + r.height / 2 - h / 2],
                   top: [r.left + r.width / 2 - w / 2, r.top - gap - h], bottom: [r.left + r.width / 2 - w / 2, r.bottom + gap]};
      // The cross axis is clamped into view below, so only the free axis has to fit.
      const fits = s => { const [x, y] = pos[s]; return s === 'left' || s === 'right' ? x >= v.x0 + m && x + w <= v.x1 - m && h <= v.y1 - v.y0 - 2 * m : y >= v.y0 + m && y + h <= v.y1 - m && w <= v.x1 - v.x0 - 2 * m; };
      // Text under the bubble costs 1, text in the target's own row costs 3 (that row is what the voice is talking about).
      const tgt = n._it && n._it.els[0], row = tgt && tgt.closest && tgt.closest('tr,li,[role=row]');
      const cover = s => { const [x, y] = pos[s]; let c = 0; for (const u of [.1, .35, .65, .9]) for (const v of [.25, .75]) { const e = isText(x + w * u, y + h * v, tgt); if (e) c += row && row.contains(e) ? 3 : 1; } return c; };
      let side = n._side;
      if (!side || !fits(side)) { const ok = order.filter(fits); side = ok.length ? ok.reduce((a, b) => cover(b) < cover(a) ? b : a) : order[0]; n._side = side; }
      let [x, y] = pos[side];
      if (side === 'right' || side === 'left') y = Math.min(Math.max(y, v.y0 + m), v.y1 - m - h);
      else x = Math.min(Math.max(x, v.x0 + m), v.x1 - m - w);
      n.dataset.side = side;
      const ax = side === 'top' || side === 'bottom' ? Math.min(Math.max(r.left + r.width / 2 - x, 22), w - 22) : 0;
      const ay = side === 'left' || side === 'right' ? Math.min(Math.max(r.top + r.height / 2 - y, 20), h - 20) : 0;
      n.style.setProperty('--ax', ax + 'px'); n.style.setProperty('--ay', ay + 'px');
      n.style.transformOrigin = {right: `0 ${ay}px`, left: `100% ${ay}px`, top: `${ax}px 100%`, bottom: `${ax}px 0`}[side];
      n.style.left = x + 'px'; n.style.top = y + 'px';
    };
    return add('callout', [q], n, pl, o);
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

  // ---- annotations ----
  const ann = (cls) => { const s = svg('svg', {class: 'fx-ann ' + cls}); s.style.overflow = 'visible'; return s; };

  // Box: solid (draws on), dashed (fades in), marker (translucent highlighter fill that sweeps left to right).
  D.box = (q, o = {}) => {
    if (!q) return clear(['box']);
    const style = o.style || 'solid', pad = o.pad ?? (style === 'marker' ? 4 : 8), n = html('fx-box fx-' + style);
    const s = ann(''), path = svg('path'); s.appendChild(path); n.appendChild(s); label(n, o.label);
    let rad = o.radius, P = null;
    return add('box', [q], n, ([r], age) => {
      if (!P || !age) P = padsFor(n._it.els[0], r, pad); placeP(n, r, P); const w = r.width + P.l + P.r, h = r.height + P.t + P.b;
      if (rad == null) rad = Math.max(8, radiusOf(n._it.els[0]) + (style === 'marker' ? 2 : 4));
      if (style === 'marker') {
        n.style.borderRadius = rad + 'px';
        if (n._dark == null) {  // multiply vanishes on a dark element: screen it instead
          let e = n._it.els[0], c = ''; try { while (e && (c = win().getComputedStyle(e).backgroundColor).match(/rgba\(.*,\s*0\)|transparent/)) e = e.parentElement; } catch (_) {}
          const m = (c || '').match(/\d+(\.\d+)?/g) || [255, 255, 255], lum = (.2126 * m[0] + .7152 * m[1] + .0722 * m[2]) / 255;
          n._dark = lum < .45; n.classList.toggle('fx-dark', n._dark);
        }
        return;
      }
      if (sizeSvg(s, w, h)) path.setAttribute('d', rrect(w, h, rad));
      if (style === 'solid') drawOn(path, easeOut(age / DRAW));
    }, o);
  };

  // Circle: a clean pill/rounded ring drawn on in one sweep, with a soft halo. "style": "sketch" is a hand-drawn loop instead.
  D.circle = (q, o = {}) => {
    if (!q) return clear(['circle']);
    if (o.style === 'sketch') return sketch(q, o);
    const pad = o.pad ?? 8, n = html('fx-circle'), s = ann(''), halo = svg('path', {class: 'fx-halo'}), path = svg('path');
    s.append(halo, path); n.appendChild(s); label(n, o.label);
    let P = null;
    return add('circle', [q], n, ([r], age) => {
      if (!P || !age) P = padsFor(n._it.els[0], r, pad, pad + 4); placeP(n, r, P); const w = r.width + P.l + P.r, h = r.height + P.t + P.b;
      if (sizeSvg(s, w, h)) { const d = rrect(w, h, h <= 84 ? h / 2 : 20); path.setAttribute('d', d); halo.setAttribute('d', d); }
      const k = easeOut(age / 380); drawOn(path, k); drawOn(halo, k);
    }, o);
  };

  // Sketch loop: one smooth closed loop that spirals ~7% inward so the overshoot runs alongside its start (never crosses it),
  // filled as a calligraphic stroke (thin at both ends, thicker on the down-strokes), drawn on by the rAF clock.
  function sketch(q, o) {
    const n = html('fx-circle fx-sketch'), s = ann(''), path = svg('path'); s.appendChild(path); n.appendChild(s); label(n, o.label);
    const W = o.width ?? 4.4, sweep = Math.PI * 2 + .45, a0 = -Math.PI * .62, nib = -Math.PI / 4;
    return add('circle', [q], n, ([r], age) => {
      const px = Math.max(16, Math.min(40, r.width * .06)), py = Math.max(12, r.height * .32), w = r.width + 2 * px, h = r.height + 2 * py;
      Object.assign(n.style, {left: r.left - px + 'px', top: r.top - py + 'px', width: w + 'px', height: h + 'px'});
      sizeSvg(s, w, h);
      const k = easeIO(age / 620); if (k <= 0) { path.setAttribute('d', ''); return; }
      // Superellipse: round for square targets, squarer for wide ones, so the loop hugs a field instead of cutting its corners.
      const ne = Math.min(4.5, 2 + (w / h - 1) * .5), tilt = Math.min(.05, (h / 2) * .12 / (w / 2)) * -1;
      const cx = w / 2, cy = h / 2, rx = w / 2 - 4, ry = h / 2 - 4, N = Math.max(8, Math.round(160 * k)), P = [];
      for (let i = 0; i <= N; i++) {
        const u = i / N * k, a = a0 - u * sweep, sc = 1.02 - .07 * u + .012 * Math.sin(u * Math.PI * 2 + .8);
        const ca = Math.cos(a), sa = Math.sin(a), ex = rx * sc * Math.sign(ca) * Math.pow(Math.abs(ca), 2 / ne), ey = ry * sc * Math.sign(sa) * Math.pow(Math.abs(sa), 2 / ne);
        P.push({x: cx + ex * Math.cos(tilt) - ey * Math.sin(tilt), y: cy + ex * Math.sin(tilt) + ey * Math.cos(tilt), u});
      }
      const Lp = [], Rp = [];
      for (let i = 0; i < P.length; i++) {
        const A = P[Math.max(0, i - 1)], B = P[Math.min(P.length - 1, i + 1)], dx = B.x - A.x, dy = B.y - A.y, d = Math.hypot(dx, dy) || 1;
        const u = P[i].u, taper = Math.pow(Math.min(1, u / .07), .6) * Math.pow(Math.min(1, (1 - u) / .2), .7);
        const ww = W * (.55 + .45 * Math.abs(Math.sin(Math.atan2(dy, dx) - nib))) * Math.max(taper, .12) / 2;
        Lp.push([P[i].x - dy / d * ww, P[i].y + dx / d * ww]); Rp.push([P[i].x + dy / d * ww, P[i].y - dx / d * ww]);
      }
      const pts = Lp.concat(Rp.reverse());
      path.setAttribute('d', 'M' + pts.map(p => p[0].toFixed(2) + ' ' + p[1].toFixed(2)).join('L') + 'Z');
    }, o);
  }

  // Underline: a marker swipe under the text, left to right.
  D.underline = (q, o = {}) => {
    if (!q) return clear(['underline']);
    const n = html('fx-underline'), s = ann(''), path = svg('path'); s.appendChild(path); n.appendChild(s);
    return add('underline', [q], n, ([r], age) => {
      const w = r.width + 10, P = padsFor(q && n._it ? n._it.els[0] : null, r, 12), th = Math.max(5, Math.min(12, r.height * .3, P.b * 1.4));
      Object.assign(n.style, {left: r.left - 5 + 'px', top: r.bottom - th * .55 + 'px', width: w + 'px', height: th + 6 + 'px'});
      if (sizeSvg(s, w, th + 6)) { path.setAttribute('d', `M${th / 2} ${th / 2 + 4} Q${w * .5} ${th / 2 + 1}, ${w - th / 2} ${th / 2 + 2}`); path.style.strokeWidth = th; }
      drawOn(path, easeOut(age / 520));
    }, o);
  };

  // Arrow: ["from", "to"] between two targets, or "to" with from: left|right|top|bottom (starts 160px away).
  // A smooth curve that draws on, then a filled arrowhead lands on the target edge.
  const edge = (r, from, pad = 6) => {
    const cx = r.left + r.width / 2, cy = r.top + r.height / 2, dx = from.x - cx, dy = from.y - cy;
    const hw = r.width / 2 + pad, hh = r.height / 2 + pad, t = 1 / Math.max(Math.abs(dx) / hw, Math.abs(dy) / hh, 1e-6);
    return {x: cx + dx * Math.min(t, 1), y: cy + dy * Math.min(t, 1)};
  };
  D.arrow = (q, o = {}) => {
    if (!q) return clear(['arrow']);
    const qs = Array.isArray(q) ? q : [q], n = html('fx-arrow'), s = ann('');
    Object.assign(n.style, {left: 0, top: 0, width: VW + 'px', height: VH + 'px'});
    Object.assign(s.style, {position: 'absolute', left: 0, top: 0}); s.setAttribute('width', VW); s.setAttribute('height', VH);
    const path = svg('path'), head = svg('path', {class: 'fx-head'}); s.append(path, head); n.appendChild(s); label(n, o.label);
    const dist = o.distance ?? 160, dir = {left: [-1, 0], right: [1, 0], top: [0, -1], bottom: [0, 1]}[o.from || 'left'] || [-1, 0];
    return add('arrow', qs, n, (rs, age) => {
      const to = rs[rs.length - 1], c = r => ({x: r.left + r.width / 2, y: r.top + r.height / 2});
      const a = rs.length > 1 ? edge(rs[0], c(to)) : {x: c(to).x + dir[0] * (to.width / 2 + dist), y: c(to).y + dir[1] * (to.height / 2 + dist)};
      const b = edge(to, a, 10), mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2, len = Math.hypot(b.x - a.x, b.y - a.y) || 1;
      const bend = (o.bend ?? .2) * len, qx = mx - (b.y - a.y) / len * bend, qy = my + (b.x - a.x) / len * bend;
      const ang = Math.atan2(b.y - qy, b.x - qx), H = 17, ca = Math.cos(ang), sa = Math.sin(ang);
      const e = {x: b.x - ca * H * .7, y: b.y - sa * H * .7};  // line ends inside the head
      path.setAttribute('d', `M${a.x} ${a.y} Q${qx} ${qy} ${e.x} ${e.y}`);
      drawOn(path, easeIO(age / 520));
      const hk = easeOut((age - 380) / 220), Hs = H * Math.max(hk, .001), W = Hs * .62;
      const pt = (f, g) => `${(b.x - ca * f - sa * g).toFixed(2)} ${(b.y - sa * f + ca * g).toFixed(2)}`;
      head.setAttribute('d', `M${pt(0, 0)}L${pt(Hs, W)}Q${pt(Hs * .72, 0)} ${pt(Hs, -W)}Z`);
      head.style.opacity = hk > 0 ? 1 : 0;
      const lb = n.querySelector('.fx-label');
      if (lb) { const ux = (a.x - qx) / (Math.hypot(a.x - qx, a.y - qy) || 1), uy = (a.y - qy) / (Math.hypot(a.x - qx, a.y - qy) || 1); Object.assign(lb.style, {left: a.x + ux * 22 + 'px', top: a.y + uy * 18 + 'px'}); }
    }, o);
  };

  D.annotate = (q) => (q ? 'err:annotate only takes null (clears annotations)' : clear(EMPH.filter(k => k !== 'spotlight')));
})();

// Under "camera": "auto", pointing at something should bring it into view (a box on a bar the camera has zoomed away from helps nobody).
['box', 'highlight', 'callout', 'spotlight', 'circle', 'underline'].forEach(v => {
  const orig = D[v]; if (typeof orig !== 'function') return;
  D[v] = (q, o = {}) => { if (q && typeof q === 'string' && D.camFocus) { const r = D.withEl(q, el => D.camFocus(el)); if (r && r.then) r.catch(() => {}); } return orig(q, o); };
});
