// Beside plug-in: a lone phone left or right of centre, with a short text next to it in the film's own type.
//   {"beside": {"label": "On site", "title": "Sign on the *phone*", "lines": ["One", "Two"]}, "side": "right"}   side: where the text goes
//   {"reveal": "line:0"} brings a line in ("show_all": true shows them from the start)   {"beside": null} takes it away
// Set it in setup: moving the phone is a cut. A new text on the same side can come mid-scene.
(() => {
  const COL = 760, X = {right: 1040, left: 120}, PHONE_X = {right: 580, left: 1340};  // text column and phone centre, canvas px
  const el = document.createElement('div'); el.id = 'beside'; $('space').append(el);  // over the phone's shadow; the phone itself never reaches it
  const md = s => String(s).replace(/\*([^*]+)\*/g, '<em>$1</em>');
  let side = null;
  D.beside = (b, o = {}) => {
    if (!b) { if (!side) return 'ok'; side = null; el.innerHTML = ''; UP.capColumn(null); C.device ? UP.D.layout() : D.slot(null); return 'ok'; }
    const to = o.side || 'right', lines = b.lines || [];
    if (!PHONE || C.device && UP.D.devices().length > 1) return 'err:beside needs a phone on its own';
    if (!X[to]) return 'err:beside "side" is "left" or "right"';
    if (lines.length > 3) return 'err:beside takes at most 3 lines';
    const on = o.show_all || b.show_all;
    el.innerHTML = `<div>${b.label ? `<div class="kick">${b.label}</div>` : ''}${b.title ? `<h1>${md(b.title)}</h1>` : ''}${lines.map((l, i) => `<p id="l${i}" class="${on ? 'on' : ''}">${md(l)}</p>`).join('')}</div>`;
    el.style.left = X[to] + 'px'; el.style.width = COL + 'px';
    if (side !== to) { side = to; const gap = Math.abs(PHONE_X[to] - (to === 'right' ? X.right : X.left + COL)); D.slot({x: PHONE_X[to] - 400, y: 64, w: 800, h: 976, room: 2 * (gap - 40)}); UP.capColumn(X[to], COL); }
    return el.firstChild.offsetHeight > el.clientHeight || el.firstChild.scrollWidth > COL ? 'err:beside text is too long for its column' : 'ok';
  };
  D.beside.off = () => { side = null; el.innerHTML = ''; };
  const _reveal = D.reveal;
  D.reveal = sel => { if (!/^#l\d/.test(sel)) return _reveal(sel); const e = el.querySelector(sel); if (!e) return 'nf:' + sel; e.classList.add('on'); return 'ok'; };
})();
