// Lift plug-in: the hero shot. The target rises out of the page: a live copy (computed styles inlined, the app's own fonts)
// is placed exactly over the original, then springs forward to centre frame at >= 45% of the frame width with a growing
// soft shadow, while the page behind blurs, dims and recedes. The copy re-renders when the app changes, so a status
// flip under the lift is seen on the lifted rows (and pulses there). {"lift": null} lands it back on the original.
//   {"lift": "css:tbody tr.sel", "scale": 2.2, "ms": 550}   css: targets lift every visible match as one group
//   {"lift": "css:#bulk", "width": 0.5, "y": 0.5}            width: fraction of frame width; y: vertical centre (0..1)
//   {"lift": null, "ms": 450}
(() => {
  const L = {on: false, p: 0, v: 0, goal: 0, w: 10, q: null, o: {}, box: null, root: null, map: new Map(), mo: null};
  window.LIFT = {cloneFor: e => { for (let n = e; n; n = n.parentElement) { const c = L.map.get(n); if (c) return c; } return null; }};
  const root = document.createElement('div'); root.id = 'lift'; document.body.appendChild(root);
  const shadow = document.createElement('div'); shadow.className = 'lsh';

  const resolve = q => { const d = doc(); if (!d) return []; if (q.startsWith('css:')) return [...d.querySelectorAll(q.slice(4))].filter(vis); const e = findEl(q); return e ? [e] : []; };
  // App rect -> canvas rect, read from the live iframe box (includes camera, drift and window float; flat stage only).
  const canvasRect = r => { const f = F.getBoundingClientRect(), k = f.width / VW; return {left: f.left + r.left * k, top: f.top + r.top * k, width: r.width * k, height: r.height * k}; };

  // Copy the app's @font-face rules and font stylesheets into the stage once, so the copy renders in the real fonts.
  let fontsDone = false;
  function copyFonts() {
    if (fontsDone) return; fontsDone = true;
    const d = doc(), st = document.createElement('style'); let css = '';
    for (const sh of d.styleSheets) {
      let rules; try { rules = sh.cssRules; } catch (_) { if (sh.href) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = sh.href; document.head.appendChild(l); } continue; }
      for (const r of rules) if (r.type === CSSRule.FONT_FACE_RULE) css += r.cssText.replace(/url\((['"]?)([^'")]+)\1\)/g, (m, q, u) => `url("${new URL(u, sh.href || d.baseURI).href}")`) + '\n';
    }
    st.textContent = css; document.head.appendChild(st);
  }
  const bgOf = e => { for (let n = e; n; n = n.parentElement) { const c = getComputedStyle(n).backgroundColor; if (c && c !== 'transparent' && !/rgba\(.*,\s*0\)$/.test(c)) return c; } return '#fff'; };
  // Deep copy with every computed property inlined (no transitions or animations, so the copy never animates on its own).
  function deep(src) {
    const out = src.cloneNode(true), a = [src, ...src.querySelectorAll('*')], b = [out, ...out.querySelectorAll('*')];
    a.forEach((s, i) => {
      const cs = win().getComputedStyle(s), t = b[i]; let txt = '';
      for (let j = 0; j < cs.length; j++) { const p = cs[j]; if (!/^(transition|animation)/.test(p)) txt += `${p}:${cs.getPropertyValue(p)};`; }
      t.removeAttribute('class'); t.removeAttribute('id'); t.style.cssText = txt + 'transition:none;animation:none;';
      if (s.tagName === 'INPUT') { t.checked = s.checked; t.value = s.value; } else if (s.tagName === 'SELECT' || s.tagName === 'TEXTAREA') t.value = s.value;
      if (s.tagName === 'TD' || s.tagName === 'TH') { const r = s.getBoundingClientRect(); t.style.width = r.width + 'px'; t.style.minWidth = r.width + 'px'; t.style.maxWidth = r.width + 'px'; t.style.height = r.height + 'px'; t.style.boxSizing = 'border-box'; }
    });
    // The copy is display-only: drop anything that could run code once it lives in the stage document.
    out.querySelectorAll('script,iframe,object,embed,frame,frameset,link,meta,base,form').forEach(e => e.remove());
    [out, ...out.querySelectorAll('*')].forEach(e => [...e.attributes].forEach(at => {
      const n = at.name.toLowerCase(), v = at.value.trim().toLowerCase();
      if (n.startsWith('on') || n === 'srcdoc' || n === 'formaction' || ((n === 'href' || n === 'src' || n === 'xlink:href' || n === 'action') && /^(javascript|data:text\/html|vbscript):/.test(v))) e.removeAttribute(at.name);
    }));
    if (src.tagName === 'TR') Object.assign(out.style, {display: 'table', tableLayout: 'fixed', borderCollapse: 'collapse'});
    Object.assign(out.style, {position: 'absolute', left: '0', top: '0', margin: '0', transform: 'none', opacity: '1', visibility: 'visible', translate: 'none'});
    return out;
  }
  // (Re)build the copy: positions are relative to the group's union box, sized in app px; the root scales them.
  let prevText = [];
  function build(flash) {
    let els = resolve(L.q);
    // The app re-rendered and the selector no longer matches the same set (a selection cleared): follow the lifted rows by data-id.
    if (L.ids && L.ids.every(Boolean) && (els.length !== L.ids.length || els.some((e, i) => e.dataset.id !== L.ids[i]))) {
      const d = doc(), f = L.ids.map(id => d.querySelector(`[data-id="${CSS.escape(id)}"]`)); if (f.every(Boolean)) els = f;
    }
    if (!els.length) return false;
    if (!L.ids) L.ids = els.map(e => e.dataset && e.dataset.id);
    const rs = els.map(e => e.getBoundingClientRect());
    const u = {left: Math.min(...rs.map(r => r.left)), top: Math.min(...rs.map(r => r.top))};
    u.width = Math.max(...rs.map(r => r.right)) - u.left; u.height = Math.max(...rs.map(r => r.bottom)) - u.top;
    if (!L.box) L.box = u;  // the first union fixes the lifted size and landing spot
    root.textContent = ''; root.appendChild(shadow); const inner = root.appendChild(document.createElement('div')); inner.className = 'lin'; L.map.clear();
    const texts = [];
    els.forEach((e, i) => {
      const r = rs[i], wrap = document.createElement('div'); wrap.className = 'lc';
      const br = getComputedStyle(e).borderRadius;
      Object.assign(wrap.style, {left: r.left - u.left + 'px', top: r.top - u.top + 'px', width: r.width + 'px', height: r.height + 'px', background: bgOf(e), borderRadius: br});
      // A privacy blur on an ancestor (target.blur, the blur effect) must follow the copy, or the lift would reveal it.
      const fs = []; try { for (let a = e.parentElement; a; a = a.parentElement) { const f = win().getComputedStyle(a).filter; if (f && f.includes('blur(')) fs.push(f); } } catch (_) {}
      if (fs.length) wrap.style.filter = fs.join(' ');
      wrap.appendChild(deep(e)); inner.appendChild(wrap); L.map.set(e, wrap); texts.push(e.innerText);
      if (flash && prevText[i] != null && prevText[i] !== e.innerText) D.pulse && wrap.animate([{boxShadow: 'inset 0 0 0 999px color-mix(in srgb,var(--accent) 0%,transparent)'}, {boxShadow: 'inset 0 0 0 999px color-mix(in srgb,var(--accent) 18%,transparent)', offset: .3}, {boxShadow: 'inset 0 0 0 999px color-mix(in srgb,var(--accent) 0%,transparent)'}], {duration: 700, delay: i * 60, easing: 'ease-out'});
    });
    prevText = texts;
    Object.assign(root.style, {width: u.width + 'px', height: u.height + 'px'});
    // A group (rows) reads as one floating card: rounded corners on the union, never on each row.
    const rad = Math.max(parseFloat(getComputedStyle(els[0]).borderRadius) || 0, els.length > 1 ? 10 : 0) + 'px';
    shadow.style.borderRadius = inner.style.borderRadius = rad;
    return true;
  }

  D.lift = (q, o = {}) => {
    if (q && typeof q === 'object') { o = q; q = q.lift ?? q.target; }
    const ms = o.ms ?? (q ? 550 : 450);
    if (!q) { if (!L.on) return 'ok'; L.goal = 0; L.w = 5.5 / Math.max(ms, 60) * 1000; return 'ok'; }
    return withEl(q.startsWith('css:') ? q : q, () => {
      copyFonts(); L.q = q; L.o = o; L.box = null; L.ids = null; prevText = [];
      if (!build(false)) return 'nf:' + q;
      L.from = canvasRect(L.box);
      const fw = 1920 * (o.width ?? 0), want = Math.max(fw || 0, Math.min(L.from.width * (o.scale ?? 2.2), 1920 * .86));
      let s = Math.max(want, 1920 * .45) / L.from.width;
      s = Math.min(s, 1920 * .9 / L.from.width, 1080 * .8 / L.from.height, o.max ?? 6);
      L.s = s; L.to = {cx: 960, cy: 1080 * (o.y ?? .5)};
      L.on = true; L.goal = 1; L.w = 5.5 / Math.max(ms, 60) * 1000; L.p = 0; L.v = 0;
      document.body.classList.add('lifted');
      if (!L.mo) { L.mo = new MutationObserver(() => { if (L.on && !L.queued) { L.queued = true; requestAnimationFrame(() => { L.queued = false; build(true); }); } }); }
      L.mo.disconnect(); L.mo.observe(doc().documentElement, {subtree: true, childList: true, characterData: true, attributes: true});
      return 'ok';
    });
  };

  let last = performance.now();
  (function loop(now) {
    const dt = Math.min(.05, (now - last) / 1000); last = now;
    if (L.on) {
      [L.p, L.v] = spring(L.p, L.v, L.goal, L.w, dt);
      if (L.goal === 0 && L.p < .01) {  // landed: drop the copy, the page is sharp again
        L.on = false; L.p = 0; root.textContent = ''; L.map.clear(); L.mo && L.mo.disconnect();
        document.body.classList.remove('lifted'); $('space').style.filter = ''; SPACE.liftP = 0;
      } else {
        const p = L.goal === 0 ? Math.pow(Math.max(0, L.p), 1.6) : Math.max(0, L.p), A = L.goal === 0 && L.box ? canvasRect(L.box) : L.from;  // land on where the original is now
        const s = 1 + (L.s - 1) * p, w = A.width * s, h = A.height * s;
        const x = A.left + (L.to.cx - w / 2 - A.left) * p, y = A.top + (L.to.cy - h / 2 - A.top) * p, k = A.width / L.box.width;
        // The original may be clipped by the frame or a scroll box; the copy is not. Dissolve it over the first/last stretch
        // of travel so the hand-off to the (by then sharp) original is invisible.
        root.style.opacity = Math.min(1, p / (L.goal === 0 ? .06 : .12)).toFixed(3);
        root.style.transform = `translate(${x.toFixed(2)}px,${y.toFixed(2)}px) scale(${(k * s).toFixed(5)})`;
        // Shadow grows with height off the page: two layers, contact + ambient, counter-scaled so it reads the same at any lift size.
        const z = p / (k * s);
        shadow.style.boxShadow = `0 ${(4 + 18 * p) * z * 3}px ${(10 + 50 * p) * z * 3}px rgba(4,8,20,${(.18 + .3 * p).toFixed(3)}),0 ${2 * z}px ${6 * z}px rgba(4,8,20,.18)`;
        $('space').style.filter = `blur(${(6 * p).toFixed(2)}px) brightness(${(1 - .45 * p).toFixed(3)})`;
        SPACE.liftP = p;
      }
    }
    requestAnimationFrame(loop);
  })(performance.now());

  const _layer = D.layer;
  D.layer = w => { if (L.on) { L.on = false; root.textContent = ''; L.map.clear(); L.mo && L.mo.disconnect(); document.body.classList.remove('lifted'); $('space').style.filter = ''; SPACE.liftP = 0; } return _layer(w); };
})();
