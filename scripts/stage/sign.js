// Sign plug-in: a finger (or the mouse) writes a signature into a signature field, with the pointer events the app would get.
//   {"sign": "css:#sig", "ms": 1600}     ms is the writing time; "move" (450) is the travel to where the pen comes down
// demo.py mirrors the timing (sign_travel): the pen touches down on the cue word.
(() => {
  // Two strokes in a 3.2 : 1 box: a name that starts tall and runs out, then a quick line under it. [from, to] is each stroke's share of ms.
  const HAND = [
    {at: [0, .78], p: [[0, .62], [.06, .2], [.13, .02], [.17, .12], [.13, .55], [.08, .92], [.04, .86], [.1, .62], [.2, .46], [.26, .5], [.25, .66], [.21, .66], [.23, .5], [.3, .46], [.32, .64], [.36, .5], [.4, .47], [.41, .65],
      [.46, .5], [.53, .08], [.51, .02], [.48, .2], [.5, .62], [.56, .6], [.6, .47], [.63, .5], [.62, .64], [.68, .52], [.73, .48], [.74, .64], [.82, .5], [1, .4]]},
    {at: [.86, 1], p: [[.14, .93], [.5, .81], [.94, .74]]}];
  const spline = (p, u) => {  // Catmull-Rom through the points, u in 0..1: slow where they are dense, as a hand is in tight turns
    const k = Math.min(p.length - 2, Math.floor(u * (p.length - 1))), t = u * (p.length - 1) - k, [a, b, c, d] = [p[Math.max(0, k - 1)], p[k], p[k + 1], p[Math.min(p.length - 1, k + 2)]];
    return [0, 1].map(i => .5 * (2 * b[i] + (c[i] - a[i]) * t + (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]) * t * t + (3 * b[i] - a[i] - 3 * c[i] + d[i]) * t * t * t));
  };
  const ID = 71;

  D.sign = (q, o = {}) => D.withEl(q, async e => {
    const ms = Math.max(200, o.ms ?? 1600), go = o.move ?? 450, W = win(), finger = curStyle === 'touch';
    const spot = ([x, y]) => { const r = e.getBoundingClientRect(), w = Math.min(r.width * .74, r.height * .62 * 3.2), h = w / 3.2; return {x: r.left + (r.width - w) / 2 + x * w, y: r.top + (r.height - h) / 2 + y * h}; };
    const s = spot(HAND[0].p[0]); autoFocus(e, go); autoIdle(go + ms); D.moveXY(s.x, s.y, go);
    await new Promise(r => setTimeout(r, go + 60));
    const p0 = spot(HAND[0].p[0]), hit = e.isConnected && doc().elementFromPoint(p0.x, p0.y);
    if (!hit || !(e.contains(hit) || hit.contains(e))) return `err:sign ${q} is covered or off screen`;
    const t = e.contains(hit) ? hit : e; if (finger) tapFocus(t);  // a text field typed in before lets go
    const send = (type, p, down) => {
      const base = {bubbles: true, cancelable: true, composed: true, view: W, clientX: p.x, clientY: p.y, screenX: p.x, screenY: p.y, button: type === 'move' ? -1 : 0, buttons: down ? 1 : 0};
      const ptr = {...base, pointerId: ID, isPrimary: true, pointerType: finger ? 'touch' : 'mouse', width: finger ? 24 : 1, height: finger ? 24 : 1, pressure: down ? .5 : 0};
      const ev = new W.PointerEvent('pointer' + type, ptr); ev.getCoalescedEvents = () => [ev];  // the browser fills this for real input only, and drops it altogether on http
      const go = t.dispatchEvent(ev);
      if (!finger && (go || type !== 'down')) t.dispatchEvent(new W.MouseEvent('mouse' + type, {...base, button: 0}));
    };
    // The browser knows no pointer with this id, so an app that captures it would throw: capture is a no-op here (every event goes to t anyway).
    const P = W.Element.prototype, own = {};
    for (const [k, v] of [['setPointerCapture'], ['releasePointerCapture'], ['hasPointerCapture', true]]) { const f = own[k] = P[k]; P[k] = function (id) { return id === ID ? v : f.call(this, id); }; }
    const c = $('cursor'), t0 = performance.now(), step = 4;  // a point every 4 ms, whatever the frame rate
    let done = 0, down = false, broke = null; const oops = x => { broke = broke || x.message; }; W.addEventListener('error', oops);
    const upTo = age => {
      for (; done <= Math.min(age, ms); done += step) {
        const u = done / ms, k = HAND.find(h => u >= h.at[0] && u <= h.at[1]);
        const at = k || HAND.find(h => u < h.at[0]), pt = spot(spline(at.p, k ? (u - k.at[0]) / (k.at[1] - k.at[0]) : 0));
        if (k) { if (down) send('move', pt, true); else { send('down', pt, true); c.classList.add('press'); down = true; } }
        else if (down) { send('up', cursorXY, false); c.classList.remove('press'); down = false; }  // pen up between strokes
        if (k) cursorMoveTo(pt.x, pt.y, 0); else cursorXY = {x: cursorXY.x + (pt.x - cursorXY.x) * .12, y: cursorXY.y + (pt.y - cursorXY.y) * .12};
      }
    };
    try { await new Promise((res, rej) => (function tick() { try { const age = performance.now() - t0; upTo(age); age >= ms ? res() : requestAnimationFrame(tick); } catch (x) { rej(x); } })()); }
    finally { if (down) send('up', cursorXY, false); c.classList.remove('press'); Object.assign(P, own); W.removeEventListener('error', oops); }
    return broke ? `err:sign: the app failed on a pointer event: ${broke}` : 'ok';
  });
})();
