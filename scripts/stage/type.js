// Kinetic type plug-in: full-canvas display type on the theme's card field, heavy weight, no pill.
//   {"type": {"layout": "stack", "words": ["5 orders.", "20 clicks.", "Every *morning*."], "at": [0, 700, 1400]}}
//   {"type": {"layout": "swap", "words": ["20", "4"], "at": [0, 1600], "after": "clicks", "kicker": "For five orders"}}
//   {"type": null}
// stack: one line per entry rises from a mask at its `at` (ms after the cue). swap: one slot whose word is replaced in place;
// numbers count between values. *word* takes the highlight colour. Options: size (px), align "center" | "left", bg: false
// (type over whatever is behind). {"kinetic": {...}} is the same verb, for storyboards whose "type" means typing into a field.
// Timing runs on performance.now in requestAnimationFrame, so each word lands on the frame of its cue (stepped clock).
(() => {
  const kt = document.createElement('div'); kt.id = 'kt'; document.body.appendChild(kt);
  const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
  const md = s => esc(s).replace(/\*([^*]+)\*/g, '<em>$1</em>');
  const num = s => /^\s*-?\d[\d,]*(\.\d+)?\s*$/.test(String(s)) ? parseFloat(String(s).replace(/,/g, '')) : null;
  let K = null;  // {t0, at[], fired, layout, slot}

  function show(o) {
    if (!o) { kt.classList.remove('on'); K = null; return 'ok'; }
    const words = (o.words || []).map(String), at = words.map((_, i) => +((o.at || [])[i] ?? i * 700));
    const layout = o.layout === 'swap' ? 'swap' : 'stack';
    const size = o.size || (layout === 'swap' ? 200 : Math.max(84, Math.min(150, Math.floor(820 / Math.max(1, words.length) / 1.1))));
    kt.className = 'on' + (o.bg === false ? ' clear' : '') + (o.align === 'left' || (layout === 'stack' && o.align !== 'center') ? ' left' : '');
    const kick = o.kicker ? `<div class="kick">${esc(o.kicker)}</div>` : '';
    if (layout === 'stack') kt.innerHTML = `<div class="kb" style="font-size:${size}px">${kick}${words.map(w => `<div class="ln"><span>${md(w)}</span></div>`).join('')}</div>`;
    else kt.innerHTML = `<div class="kb" style="font-size:${size}px;align-items:center">${kick}<div class="sw">${o.before ? `<span class="rest">${md(o.before)}</span>` : ''}<span class="slot"><span></span></span>${o.after ? `<span class="rest">${md(o.after)}</span>` : ''}</div></div>`;
    K = {t0: performance.now(), at, words, fired: -1, layout, count: o.count !== false, countMs: o.count_ms || 650, anim: null};
    if (layout === 'swap') { const sl = kt.querySelector('.slot'); sl.style.minWidth = Math.max(...words.map(w => w.length)) * .62 + 'em'; sl.style.textAlign = o.after && !o.before ? 'right' : o.before && !o.after ? 'left' : 'center'; }
    tick(performance.now());
    return 'ok';
  }
  function swapTo(i, now) {
    const sl = kt.querySelector('.slot'), old = sl.firstElementChild, w = K.words[i];
    const a = i > 0 ? num(K.words[i - 1]) : null, b = num(w);
    if (i === 0 || !old.textContent) { old.innerHTML = md(w); old.animate([{transform: 'translateY(62%)', opacity: 0, filter: 'blur(3px)'}, {transform: 'none', opacity: 1, filter: 'none'}], {duration: 420, easing: 'cubic-bezier(.16,1,.3,1)', fill: 'both'}); return; }
    if (K.count && a != null && b != null) { K.anim = {a, b, t0: now, el: old, final: w}; old.animate([{transform: 'scale(1)'}, {transform: 'scale(1.06)', offset: .2}, {transform: 'scale(1)'}], {duration: K.countMs + 200, easing: 'cubic-bezier(.16,1,.3,1)'}); return; }
    const nw = document.createElement('span'); nw.innerHTML = md(w); nw.style.position = 'absolute'; nw.style.left = '0'; nw.style.right = '0';
    sl.appendChild(nw);
    old.animate([{transform: 'none', opacity: 1, filter: 'none'}, {transform: 'translateY(-70%)', opacity: 0, filter: 'blur(3px)'}], {duration: 160, easing: 'cubic-bezier(.7,0,.84,0)', fill: 'forwards'}).onfinish = () => { old.remove(); nw.style.position = ''; };
    nw.animate([{transform: 'translateY(62%)', opacity: 0, filter: 'blur(3px)'}, {transform: 'none', opacity: 1, filter: 'none'}], {duration: 260, delay: 80, easing: 'cubic-bezier(.16,1,.3,1)', fill: 'both'});
  }
  function tick(now) {
    if (!K) return;
    const el = now - K.t0, sec = el / 1000;
    // The field is never still: a slow push on the type and a drifting glow (rAF-driven, so every frame differs).
    const kb = kt.firstElementChild; if (kb) kb.style.transform = `translateY(${(-1.6 * sec).toFixed(2)}px) scale(${(1 + .008 * sec).toFixed(5)})`;
    kt.style.backgroundPosition = `${(70 + 30 * Math.cos(sec * .45)).toFixed(2)}% ${(35 - 35 * Math.cos(sec * .33)).toFixed(2)}%`;
    while (K.fired + 1 < K.at.length && el >= K.at[K.fired + 1]) {
      const i = ++K.fired;
      if (K.layout === 'stack') kt.querySelectorAll('.ln')[i].classList.add('on'); else swapTo(i, now);
    }
    if (K.anim) {
      const {a, b, t0, el: e, final} = K.anim, k = Math.min(1, (now - t0) / K.countMs), ease = 1 - Math.pow(1 - k, 3);
      const v = Math.round(a + (b - a) * ease); e.textContent = k >= 1 ? final : String(v);
      if (k >= 1) K.anim = null;
    }
  }
  (function loop(now) { tick(now); requestAnimationFrame(loop); })(performance.now());

  const _type = D.type;
  D.type = (q, text, ms, o) => (q === null || (q && typeof q === 'object' && !Array.isArray(q))) ? show(q && q.type !== undefined && !q.words ? q.type : q) : _type(q, text, ms, o);
  D.kinetic = o => show(o);
  const _layer = D.layer;
  D.layer = w => { show(null); return _layer(w); };
})();
