// Select plug-in: a native <select> popup never shows up in a screenshot, so the stage draws one. Two real, visible clicks:
// one opens the list, one picks the option.
//   {"select": ["css:#status", "Shipped"], "ms": 450}     option by label or value; ms is the cursor's travel for each click
// The list lives in the app frame's top layer (closed shadow root), so it has the app's fonts, scales with the camera and
// sits above dialogs. Timing is mirrored by select_clicks() in demo.py.
(() => {
  const OPEN = 350, ROWS = 8;  // ms the open list is held before the cursor sets off; rows shown before it scrolls
  const wait = ms => new Promise(r => setTimeout(r, ms));
  let shut = null;

  function open(e, at) {
    const d = doc(), cs = win().getComputedStyle(e), r = e.getBoundingClientRect(), H = Math.round(r.height), n = e.options.length;
    let bg = '#fff'; for (let p = e; p; p = p.parentElement) { const c = win().getComputedStyle(p).backgroundColor; if (!/^rgba\(.*, 0(\.\d+)?\)$|^transparent$/.test(c)) { bg = c; break; } }
    const high = Math.min(n, ROWS) * H + 10, up = r.bottom + 4 + high > VH && r.top - 4 - high > 0;
    const host = d.createElement('div'); host.popover = 'manual';
    host.style.cssText = `all:initial;position:fixed;margin:0;inset:auto;border:0;padding:0;background:none;overflow:visible;left:${r.left}px;top:${up ? r.top - 4 - high : r.bottom + 4}px`;
    const box = d.createElement('div');
    box.style.cssText = `box-sizing:border-box;min-width:${r.width}px;max-height:${high}px;overflow:hidden;padding:5px;border-radius:8px;background:${bg};color:${cs.color};box-shadow:0 0 0 1px rgba(15,23,42,.14),0 12px 32px -6px rgba(15,23,42,.32);font:${cs.font};letter-spacing:${cs.letterSpacing}`;
    const rows = [...e.options].map(o => {
      const w = d.createElement('div'); w.textContent = o.text;
      w.style.cssText = `position:relative;box-sizing:border-box;height:${H}px;line-height:${H}px;padding:0 32px 0 ${Math.max(6, (parseFloat(cs.paddingLeft) || 10) - 5)}px;border-radius:5px;white-space:nowrap;opacity:${o.disabled ? .45 : 1}`;
      if (o.selected) { const t = d.createElement('span'); t.textContent = '✓'; t.style.cssText = 'position:absolute;right:10px;top:0'; w.appendChild(t); }
      box.appendChild(w); return w;
    });
    host.attachShadow({mode: 'closed'}).appendChild(box); d.documentElement.appendChild(host); host.showPopover();
    box.scrollTop = Math.max(0, (at + 1) * H - high + 10 + H);
    box.animate([{opacity: 0, transform: `translateY(${up ? 4 : -4}px)`}, {opacity: 1, transform: 'none'}], {duration: 140, easing: 'ease-out'});
    let live = true;
    (function hover() {  // the row under the cursor lights up
      if (!live) return;
      for (const w of rows) { const q = w.getBoundingClientRect(), on = cursorXY.x >= q.left && cursorXY.x <= q.right && cursorXY.y >= q.top && cursorXY.y < q.bottom; w.style.background = on ? 'color-mix(in srgb,currentColor 10%,transparent)' : ''; }
      requestAnimationFrame(hover);
    })();
    shut = () => { live = false; host.remove(); shut = null; };
    const q = rows[at].getBoundingClientRect();
    return {x: q.left + Math.min(q.width / 2, 70), y: q.top + q.height / 2};
  }

  D.select = (a, o = {}) => {
    if (!Array.isArray(a) || a.length !== 2) return 'err:select takes ["target", "option"]';
    const [q, want] = a.map(String), ms = o.ms ?? 450, w = want.trim().toLowerCase();
    return D.withEl(q, async e => {
      if (e.tagName !== 'SELECT') return `err:select needs a <select>, ${q} is <${e.tagName.toLowerCase()}>`;
      const pick = s => { const os = [...s.options].filter(x => !x.disabled); return os.find(x => x.text.trim().toLowerCase() === w) || os.find(x => x.value.toLowerCase() === w); };
      if (!pick(e)) return `nf:option ${want} in ${q}`;
      if (shut) shut();
      D.move(q, ms, {intent: 'click'}); await wait(ms + 60);
      const r = D.click(q); if (r !== 'ok') return r;
      let s = findEl(q); if (!s || !pick(s)) return `nf:${q} went away when clicked`;  // a click may re-render it
      const p = open(s, pick(s).index); await wait(OPEN);
      D.moveXY(p.x, p.y, ms); await wait(ms + 60);
      s = s.isConnected ? s : findEl(q); if (shut) shut();
      const opt = s && pick(s); if (!opt) return `nf:${q} went away while open`;
      clickFx(p); s.selectedIndex = opt.index;
      for (const t of ['input', 'change']) s.dispatchEvent(new (win().Event)(t, {bubbles: true}));
      return 'ok';
    });
  };
})();
