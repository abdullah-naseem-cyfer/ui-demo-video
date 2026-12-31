// Shots plug-in: the default camera. It moves only when the storyboard asks for a shot, in one eased move, and it never
// rests on a crop that slices text on the left, right or top edge.
//   {"shot": "wide"}   {"shot": "medium", "on": "css:.form"}   {"shot": "close", "on": ["has:Total", "Save"], "ms": 1100}
//   "cut": true jumps. medium frames the target up to 1.6x, close up to 2.4x; under 1.25x the camera stays wide.
(() => {
  const MAX = {medium: 1.6, close: 2.4}, PAD = {medium: VW / 30, close: VW / 50}, MIN = 1.25, GAP = VW / 240;  // app px
  const opaque = c => !/^transparent$|^rgba\(.*, 0(\.\d+)?\)$/.test(c);

  // Everything readable on screen: {l, t, r, b, text} per line of text, and per field, button, picture and pill ({atom: true}).
  function boxes() {
    const d = doc(), W = win(), out = []; if (!d || !d.body) return out;
    const clips = new Map(), full = {l: 0, t: 0, r: VW, b: VH};
    const cut = (a, b) => ({l: Math.max(a.l, b.l), t: Math.max(a.t, b.t), r: Math.min(a.r, b.r), b: Math.min(a.b, b.b)});
    const box = r => ({l: r.left, t: r.top, r: r.right, b: r.bottom});
    const clip = e => {  // the part of the viewport e's content can show in (scroll boxes, hidden overflow)
      if (!e || e === d.body || e === d.documentElement) return full;
      if (!clips.has(e)) { const cs = W.getComputedStyle(e), up = cs.position === 'fixed' ? full : clip(e.parentElement); clips.set(e, cs.overflow === 'visible' ? up : cut(up, box(e.getBoundingClientRect()))); }
      return clips.get(e);
    };
    const shown = e => e.checkVisibility({checkOpacity: true, checkVisibilityCSS: true});
    const covered = (e, b) => {  // something opaque sits on top of it (a dialog, a side panel)
      if (W.getComputedStyle(e).pointerEvents === 'none') return false;  // hit testing cannot see it: assume visible
      for (const x of d.elementsFromPoint((b.l + b.r) / 2, (b.t + b.b) / 2)) { if (x.contains(e) || e.contains(x)) return false; if (opaque(W.getComputedStyle(x).backgroundColor)) return true; }
      return false;
    };
    const add = (e, r, text, atom) => { const b = cut(box(r), clip(e)); if (b.r - b.l > 2 && b.b - b.t > 2 && !covered(e, b)) out.push({...b, text: text.replace(/\s+/g, ' ').trim().slice(0, 60), atom}); };
    const rg = d.createRange(), tw = d.createTreeWalker(d.body, NodeFilter.SHOW_TEXT);
    for (let n; (n = tw.nextNode());) {
      const e = n.parentElement; if (!n.data.trim() || !e || !shown(e)) continue;
      rg.selectNodeContents(n); for (const r of rg.getClientRects()) add(e, r, n.data);
      const q = e.getBoundingClientRect(), cs = W.getComputedStyle(e); if (q.height < 60 && q.width < VW / 4 && parseFloat(cs.borderRadius) && !/, 0\)$/.test(cs.backgroundColor)) add(e, q, '', true);
    }
    const pen = boxes.pen || (boxes.pen = document.createElement('canvas').getContext('2d'));
    for (const e of d.querySelectorAll('input,select,textarea,button,img,svg,[role=button]')) {
      if (!shown(e)) continue;
      const r = e.getBoundingClientRect(), v = e.tagName === 'SELECT' ? (e.selectedOptions[0] || {}).text : /^(checkbox|radio|range|color|file)$/.test(e.type) ? '' : /^(INPUT|TEXTAREA)$/.test(e.tagName) ? e.value || e.placeholder : '';
      add(e, r, '', true);
      if (v) { const cs = W.getComputedStyle(e), x = r.left + parseFloat(cs.paddingLeft); pen.font = cs.font; add(e, {left: x, top: r.top, right: Math.min(r.right, x + pen.measureText(v).width), bottom: r.bottom}, v); }
    }
    return out;
  }
  // Does the view edge cut through b? The app's own edges cut nothing, and neither does the bottom one (lists run on below).
  const slices = (b, x0, y0, x1, y1) => {
    const v = b.t < y1 && b.b > y0, h = b.l < x1 && b.r > x0;
    return v && x0 > .5 && b.l < x0 && b.r > x0 || v && x1 < VW - .5 && b.l < x1 && b.r > x1 || h && y0 > .5 && b.t < y0 && b.b > y0;
  };

  // Measure the page as it will be once its running transitions are over (a panel sliding in, a dialog fading up).
  function atRest(fn) {
    const an = doc().getAnimations().filter(a => a.currentTime !== null && a.effect && Number.isFinite(a.effect.getComputedTiming().endTime)), was = an.map(a => a.currentTime);
    an.forEach(a => { a.currentTime = Math.max(a.currentTime, a.effect.getComputedTiming().endTime - .01); });
    try { return fn(); } finally { an.forEach((a, i) => { a.currentTime = was[i]; }); }
  }

  const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v)), WIDE = {x: VW / 2, y: VH / 2, s: 1};
  // The tightest framing of rect u that slices nothing, else null (stay wide).
  function frame(u, size) {
    if (PUSH()) return closer(u, size);
    const p = PAD[size], L = Math.max(0, u.l - p), T = Math.max(0, u.t - p), R = Math.min(VW, u.r + p), B = Math.min(VH, u.b + p);
    const band = CAP_SAFE / BASE, all = boxes().map(b => ({...b, l: b.l - GAP, t: b.t - GAP, r: b.r + GAP, b: b.b + GAP})), text = all.filter(b => !b.atom), step = VW / 360;
    const low = s => B > VH - band / s;  // so near the bottom that no shot can lift it over the caption: the caption moves to the top instead
    let top = Math.min(MAX[size], VW / (R - L), VH / (B - T)); if (!low(top)) top = Math.min(top, (VH - band) / (B - T));
    for (const [set, min] of [[all, Math.max(MIN, top * .85)], [text, MIN]]) for (let s = top; s >= min; s *= .97) {  // whole buttons, fields and pills if that costs little zoom, whole text always
      const w = VW / s, h = VH / s, safe = low(s) ? 0 : band / s;
      const xl = Math.max(0, R - w), xh = Math.min(L, VW - w), yh = Math.min(T, VH - h), yl = Math.min(yh, Math.max(0, B - h + safe));
      const x0 = clamp((L + R - w) / 2, xl, xh), y0 = clamp((T + B - h + safe) / 2, yl, yh);
      const around = (c, lo, hi) => { const o = [c]; for (let d = step; c - d >= lo || c + d <= hi; d += step) { if (c - d >= lo) o.push(c - d); if (c + d <= hi) o.push(c + d); } return o.concat(lo, hi); };
      const xs = around(x0, xl, xh), ys = around(y0, yl, yh);
      let best = null, cost = Infinity;
      for (const y of ys) { if (Math.abs(y - y0) >= cost) continue;
        for (const x of xs) { const c = Math.abs(x - x0) + Math.abs(y - y0); if (c < cost && !set.some(b => slices(b, x, y, x + w, y + h))) { cost = c; best = {x: x + w / 2, y: y + h / 2, s}; } } }
      if (best) return best;
    }
    return null;
  }

  // A phone in a slot: the whole phone comes closer, as near as its slot has room for. Only the top edge of the canvas can cut its text.
  function closer(u, size) {
    const p = PAD[size], T = Math.max(0, u.t - p), B = Math.min(VH, u.b + p), text = boxes().filter(b => !b.atom).map(b => ({...b, t: b.t - GAP})), mid = FY + FH / 2;
    for (let s = Math.min({medium: 1.35, close: 1.8}[size], MAXS, 1000 / ((B - T) * BASE)); s >= MIN; s *= .97) {
      const S = BASE * s, h = 1080 / S, off = mid / S;  // off: app px from the canvas top to the camera's centre line
      for (let d = 0; d < h; d += VW / 180) for (const dy of [d, -d]) {
        const [x, y] = clampC(0, (T + B - h) / 2 + dy + off, s), y0 = y - off;
        if (y0 <= T && y0 + h >= B && !text.some(b => slices(b, 0, y0, VW, y0 + h))) return {x, y, s};
      }
    }
    return null;
  }

  D.shot = (size, o = {}) => {
    if (size !== 'wide' && !MAX[size]) return 'err:shot is "wide", "medium" or "close"';
    const qs = size === 'wide' ? [] : [].concat(o.on ?? []); if (size !== 'wide' && !qs.length) return `err:shot ${size} needs "on"`;
    return Promise.all(qs.map(q => D.withEl(q, e => e))).then(els => {
      const miss = els.find(e => typeof e === 'string'); if (miss) return miss;
      const union = () => { const rs = els.map(e => e.getBoundingClientRect()); return {l: Math.max(0, Math.min(...rs.map(r => r.left))), t: Math.max(0, Math.min(...rs.map(r => r.top))), r: Math.min(VW, Math.max(...rs.map(r => r.right))), b: Math.min(VH, Math.max(...rs.map(r => r.bottom)))}; };
      let to = null;
      if (size !== 'wide') {
        const f = atRest(() => { const u = union(); return u.r <= u.l || u.b <= u.t ? 'nf' : frame(u, size); });
        if (f === 'nf') return `nf:${qs.join(', ')} is off screen, scroll it "into" view first`;
        to = f;
      }
      clearTimeout(cam.idle); cam.manual = !!to;  // a zoomed shot holds until the next one, also under the auto camera
      cam.focus = to && {get isConnected() { return els.every(e => e.isConnected); }, getBoundingClientRect() { const u = union(); return new DOMRect(u.l, u.t, u.r - u.l, u.b - u.t); }};  // captions dodge it
      camShot(to || WIDE, o.cut ? 0 : o.ms ?? 1100, to ? size : 'wide');
      return size === 'wide' || to ? 'ok' : `ok:shot ${size} on ${qs.join(', ')} stays wide: ${PUSH() && MAXS < MIN ? 'a phone has room to come closer when it is alone and "beside" a text' : `no clean crop of at least ${MIN}x`}`;
    });
  };

  // Called by the recorder before every frame: drop dead annotations, hand over what happened since the last frame, and
  // (deep, about twice a second) look for text the resting camera cuts off and annotations without a target.
  D.sample = deep => {
    D.sweep(); const out = LOG.splice(0);
    if (deep && D.orphan()) out.push({type: 'orphan'});
    if (deep) {
      const b = document.body.classList, still = !cam.moving && !cam.tw && !cam.dip && F.style.visibility !== 'hidden' && !['cardmode', 'tilted', 'lifted'].some(c => b.contains(c));
      const v = D.view();
      out.push({type: 'clip', texts: still && cam.se > 1.01 ? [...new Set(boxes().filter(x => !x.atom && slices({l: x.l + 1, r: x.r - 1, t: x.t + 2, b: x.b - 2}, v.x0, v.y0, v.x1, v.y1)).map(x => x.text))] : []});
    }
    return out;
  };
  D.framing = () => (cam.size ? {type: 'shot', size: cam.size, s: +cam.s.toFixed(3)} : null);  // the shot a scene opens on
})();
