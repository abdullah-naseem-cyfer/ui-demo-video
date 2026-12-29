// Virtual-time shim (HyperFrames / timesnap style). Passthrough until __vt.arm(); then the page's clock only moves
// when __vt.advance(ms) is called: timers, rAF, Date, performance.now and every CSS/WAAPI animation are stepped.
(() => {
  if (window.__vt) return;
  const W = window, rST = W.setTimeout.bind(W), rSI = W.setInterval.bind(W), rCT = W.clearTimeout.bind(W), rCI = W.clearInterval.bind(W);
  const rRAF = W.requestAnimationFrame.bind(W), rCAF = W.cancelAnimationFrame.bind(W), rPN = performance.now.bind(performance), RD = Date;
  let armed = false, base = 0, dbase = 0, now = 0, id = 1e9, timers = new Map(), rafs = new Map();
  const seen = new WeakMap();  // animation -> virtual start time
  performance.now = () => armed ? base + now : rPN();
  W.Date = class extends RD { constructor(...a) { a.length ? super(...a) : super(armed ? dbase + now : RD.now()); } static now() { return armed ? dbase + now : RD.now(); } };
  W.setTimeout = (fn, ms = 0, ...a) => { if (!armed) return rST(fn, ms, ...a); const i = id++; timers.set(i, {t: now + Math.max(0, +ms || 0), fn, a}); return i; };
  W.setInterval = (fn, ms = 0, ...a) => { if (!armed) return rSI(fn, ms, ...a); const i = id++, iv = Math.max(1, +ms || 0); timers.set(i, {t: now + iv, fn, a, iv}); return i; };
  W.clearTimeout = i => { timers.delete(i); rCT(i); }; W.clearInterval = i => { timers.delete(i); rCI(i); };
  W.requestAnimationFrame = fn => { if (!armed) return rRAF(fn); const i = id++; rafs.set(i, fn); return i; };
  W.cancelAnimationFrame = i => { rafs.delete(i); rCAF(i); };
  const run = (fn, a) => { try { typeof fn === 'function' ? fn(...a) : (0, eval)(fn); } catch (e) { console.error(e); } };
  function holdAnimations() {  // pause first, then seek: a pending pause keeps the seek time
    for (const an of document.getAnimations()) {
      if (!seen.has(an)) seen.set(an, now);
      const t = now - seen.get(an), end = an.effect ? an.effect.getComputedTiming().endTime : 0;
      if (an.playState === 'finished') continue;
      if (Number.isFinite(end) && t >= end) { an.finish(); continue; }  // fires transitionend / animationend
      an.pause(); an.currentTime = t;
    }
  }
  W.__vt = {
    arm() { if (armed) return; base = rPN(); dbase = RD.now(); now = 0; armed = true; holdAnimations(); this.kids(f => f.arm()); },
    kids(cb) { for (const f of document.querySelectorAll('iframe')) { try { const v = f.contentWindow.__vt; if (v) cb(v); } catch (e) {} } },
    advance(ms) {
      const end = now + ms;
      for (;;) {  // fire due timers in time order, each at its own virtual time
        let bi = null, bt = null; for (const [i, t] of timers) if (t.t <= end && (!bt || t.t < bt.t)) { bi = i; bt = t; }
        if (!bt) break;
        now = Math.max(now, bt.t); if (bt.iv) bt.t += bt.iv; else timers.delete(bi); run(bt.fn, bt.a);
      }
      now = end;
      const r = rafs; rafs = new Map(); for (const fn of r.values()) run(fn, [base + now]);
      holdAnimations(); this.kids(f => f.advance(ms));
      return now;
    },
    get now() { return now; },
  };
})();
