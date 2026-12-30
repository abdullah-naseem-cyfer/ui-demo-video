// Space plug-in: the stage as a 3D set. Background parallax and dither grain, a slow float of the whole window,
// the house-angle tilt, pulse washes on state changes, and a guard that keeps chip, tag, lower third and caption apart.
// Every motion here is driven by requestAnimationFrame / performance.now or WAAPI, so a stepped (virtual) clock renders it exactly.
//   {"tilt": true}  {"tilt": "establish"}  {"tilt": {"rx": 5, "ry": -12, "rz": 1, "scale": 1.32}, "ms": 1200}  {"tilt": null}
//   {"pulse": "css:.pill"}  {"pulse": "css:tbody", "watch": true}  {"pulse": null}
(() => {
  const SP = document.getElementById('space'), BG = () => document.getElementById('bgx');
  // Grain lives on the background (and card surfaces, via motion.css) only: it dithers gradient banding, never the UI.
  const grain = document.createElement('div'); grain.id = 'grain';
  (BG() || document.body).appendChild(grain);

  const HOUSE = {rx: 6, ry: -13, rz: 1.2, scale: 1.16, ty: 10, tx: -30};
  const T = {k: 0, v: 0, goal: 0, w: 5.5 / 1.2, pose: {...HOUSE}, push: 0, t0: 0};
  window.SPACE = T;
  T.liftP = 0;  // lift.js writes 0..1: the page behind recedes a touch

  D.tilt = (on, o = {}) => {
    if (on && typeof on === 'object' && !Array.isArray(on) && on.tilt !== undefined) { o = on; on = on.tilt; }  // D.tilt({tilt, ms})
    const ms = o.ms ?? 1200;
    if (!on) { T.goal = 0; T.w = 5.5 / Math.max(ms, 60) * 1000; return 'ok'; }
    const p = typeof on === 'object' ? on : {};
    T.pose = {rx: p.rx ?? HOUSE.rx, ry: p.ry ?? HOUSE.ry, rz: p.rz ?? HOUSE.rz, scale: p.scale ?? HOUSE.scale, ty: p.ty ?? HOUSE.ty, tx: p.tx ?? HOUSE.tx};
    T.goal = 1; T.w = 5.5 / Math.max(ms, 60) * 1000; T.t0 = performance.now();
    T.push = on === 'establish' || p.establish ? (o.push ?? .01) : (o.push ?? 0);  // slow push-in per second while held
    if (on === 'establish' || p.establish || ms === 0) { T.k = 1; T.v = 0; }       // establishing shot: open already tilted
    D.cursor(false); return 'ok';
  };

  let last = performance.now();
  (function loop(now) {
    const dt = Math.min(.05, (now - last) / 1000); last = now;
    [T.k, T.v] = spring(T.k, T.v, T.goal, T.w, dt);
    if (Math.abs(T.k - T.goal) < 1e-4 && Math.abs(T.v) < 1e-4) { T.k = T.goal; T.v = 0; }
    const k = T.k, card = document.body.classList.contains('cardmode'), t = now / 1000;
    document.body.classList.toggle('tilted', T.goal > 0 || k > .02);
    // Window float: the whole device frame breathes a few px (cards only scale, so no edge ever shows).
    const fl = cam.drift > 0 ? 1 : 0, wx = card ? 0 : fl * 9 * Math.sin(t * .52), wy = card ? 0 : fl * 6 * Math.sin(t * .37 + 1);
    // Full-screen cards always breathe (slow push, max ~2.8%): big type stays readable and a held card never looks frozen.
    const creep = (card ? .014 * (1 - Math.cos(t * .4)) : 0) + T.liftP * .03;
    const P = T.pose, ps = 1 + (P.scale - 1 + Math.min(.08, T.push * (now - T.t0) / 1000)) * k;
    let tr = `translate(${(wx + P.tx * k).toFixed(2)}px,${(wy + P.ty * k).toFixed(2)}px)`;
    if (k > 1e-3) tr += ` rotateX(${(P.rx * k).toFixed(3)}deg) rotateY(${(P.ry * k).toFixed(3)}deg) rotateZ(${(P.rz * k).toFixed(3)}deg) scale(${(ps + creep).toFixed(5)})`;
    else if (creep) tr += ` scale(${(1 + creep).toFixed(5)})`;
    if (SP._tr !== tr) { SP.style.transform = tr; SP._tr = tr; }
    SP.style.setProperty('--depth', k.toFixed(3));
    // Parallax: the app plane moves by (window float + camera drift); the background follows at 0.3x, its colour blobs at 0.6x.
    const fx = wx + (cam.drx || 0) * .25, fy = wy + (cam.dry || 0) * .25, bg = BG();
    if (bg) { bg.style.translate = `${(fx * .3).toFixed(2)}px ${(fy * .3).toFixed(2)}px`; bg.style.scale = '1.04';
      for (const b of bg.children) if (b.tagName === 'I') b.style.translate = `${(fx * .6).toFixed(2)}px ${(fy * .6).toFixed(2)}px`; }
    guard();
    requestAnimationFrame(loop);
  })(performance.now());

  // ---- never stack: chip (top left) and tag (top right) share the top margin; the lower third and caption share the bottom ----
  const ov = (a, b) => a.right > b.left && a.left < b.right && a.bottom > b.top && a.top < b.bottom;
  function guard() {
    const on = id => { const e = document.getElementById(id); return e && (e.classList.contains('on')) && getComputedStyle(e).display !== 'none' ? e : null; };
    const chip = on('chip'), tag = document.getElementById('tag'), lo = document.getElementById('lower'), cap = on('cap');
    let ty = 0;
    if (chip && tag && tag.classList.contains('on')) { tag.style.translate = ''; const a = chip.getBoundingClientRect(), b = tag.getBoundingClientRect(); if (ov({...a.toJSON(), right: a.right + 16}, b)) ty = a.height + 12; }
    if (tag) { const v = ty ? `0 ${ty}px` : ''; if (tag.style.translate !== v) tag.style.translate = v; }
    if (lo) { let ly = 0; if (cap && lo.classList.contains('on')) { lo.style.translate = ''; const a = lo.getBoundingClientRect(), b = cap.getBoundingClientRect(); if (ov(a, {left: b.left - 16, right: b.right + 16, top: b.top - 16, bottom: b.bottom})) ly = a.bottom - b.top + 16; }
      const v = ly ? `0 ${-ly}px` : ''; if (lo.style.translate !== v) lo.style.translate = v; }
  }

  // ---- pulse: a 600 ms accent wash on an element that just changed (all matches for css: targets, 60 ms apart) ----
  const all = q => { if (typeof q === 'string' && q.startsWith('css:')) { const d = doc(); return d ? [...d.querySelectorAll(q.slice(4))].filter(vis) : []; } const e = findEl(q); return e ? [e] : []; };
  function wash(e, o = {}, delay = 0) {
    const host = window.LIFT && LIFT.cloneFor(e);  // a lifted element pulses on its lifted copy
    const r = host ? null : e.getBoundingClientRect(), cs = getComputedStyle(e), d = document.createElement('div');
    d.className = 'pulse';
    Object.assign(d.style, host ? {left: '0', top: '0', width: '100%', height: '100%'} : {left: r.left - 3 + 'px', top: r.top - 3 + 'px', width: r.width + 6 + 'px', height: r.height + 6 + 'px'});
    d.style.borderRadius = `calc(${cs.borderRadius || '0px'} + 3px)`;
    (host || Z).appendChild(d);
    const ms = o.ms || 600;
    d.animate([{opacity: 0, transform: 'scale(.98)'}, {opacity: 1, transform: 'scale(1.02)', offset: .25}, {opacity: 0, transform: 'scale(1)'}],
      {duration: ms, delay, easing: 'cubic-bezier(.16,1,.3,1)', fill: 'both'}).onfinish = () => d.remove();
  }
  const watchers = [];
  function watch(region, o) {
    const sig = el => el.className + '|' + [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent.trim()).join(' ');
    const path = (el, root) => { const p = []; for (; el && el !== root; el = el.parentElement) p.push([...el.parentElement.children].indexOf(el)); return p.join('.'); };
    const snap = root => { const m = new Map(); for (const el of root.querySelectorAll('*')) m.set(path(el, root), [sig(el), el]); return m; };
    let before = snap(region), queued = false;
    const mo = new MutationObserver(() => {
      if (queued) return; queued = true;
      requestAnimationFrame(() => { queued = false; const now = snap(region); let i = 0;
        for (const [k, [s, el]] of now) { const b = before.get(k); if (b && b[0] !== s && vis(el) && el.getBoundingClientRect().height < 120) wash(el, o, 40 * i++); }
        before = now; });
    });
    mo.observe(region, {subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ['class']});
    watchers.push(mo);
  }
  D.pulse = (q, o = {}) => {
    if (!q) { watchers.splice(0).forEach(w => w.disconnect()); return 'ok'; }
    return withEl(q, () => { if (o.watch) { watch(findEl(q), o); return 'ok'; } all(q).forEach((e, i) => wash(e, o, i * (o.stagger ?? 60))); return 'ok'; });
  };

  // A new layer (card, image, clip) ends any tilt instantly: a hard cut never shows a half-flattened frame.
  const _layer = D.layer;
  D.layer = w => { if (w !== 'app') { T.goal = 0; T.k = 0; T.v = 0; } return _layer(w); };
})();
