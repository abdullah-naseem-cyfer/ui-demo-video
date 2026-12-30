// Virtual-time shim for frame-stepped capture (HyperFrames / timesnap approach). Installed with add_init_script in
// every frame before any page script runs. Passthrough until __vt.arm(); after that the page's clock only moves when
// __vt.advance(ms) is called: Date, performance.now, setTimeout/Interval, requestAnimationFrame, every CSS animation
// and transition, WAAPI (pseudo-elements and ::view-transition-* included) and <video> playback are stepped.
// Not stepped: workers, WebSockets, MessageChannel, cross-origin iframes (use --realtime for those apps).
(() => {
  if (window.__vt) return;
  const W = window, rST = W.setTimeout.bind(W), rSI = W.setInterval.bind(W), rCT = W.clearTimeout.bind(W), rCI = W.clearInterval.bind(W);
  const rRAF = W.requestAnimationFrame.bind(W), rCAF = W.cancelAnimationFrame.bind(W), rPN = performance.now.bind(performance), RD = Date;
  const MP = W.HTMLMediaElement && HTMLMediaElement.prototype, rPlay = MP && MP.play, rPause = MP && MP.pause;
  let armed = false, base = 0, dbase = 0, now = 0, id = 1e9, timers = new Map(), rafs = new Map();
  const seen = new WeakMap(), playing = new Set();  // animation -> virtual start time; videos the page wants playing
  const vnow = () => armed ? dbase + now : RD.now();
  performance.now = () => armed ? base + now : rPN();
  function VDate(...a) { if (!new.target) return new RD(vnow()).toString(); return a.length ? new RD(...a) : new RD(vnow()); }
  VDate.prototype = RD.prototype; VDate.now = vnow; VDate.parse = RD.parse; VDate.UTC = RD.UTC; W.Date = VDate;
  W.setTimeout = (fn, ms = 0, ...a) => { if (!armed) return rST(fn, ms, ...a); const i = id++; timers.set(i, {t: now + Math.max(0, +ms || 0), fn, a}); return i; };
  W.setInterval = (fn, ms = 0, ...a) => { if (!armed) return rSI(fn, ms, ...a); const i = id++, iv = Math.max(1, +ms || 0); timers.set(i, {t: now + iv, fn, a, iv}); return i; };
  W.clearTimeout = i => { timers.delete(i); rCT(i); }; W.clearInterval = i => { timers.delete(i); rCI(i); };
  W.requestAnimationFrame = fn => { if (!armed) return rRAF(fn); const i = id++; rafs.set(i, fn); return i; };
  W.cancelAnimationFrame = i => { rafs.delete(i); rCAF(i); };
  if (MP) {  // armed: play() only marks the element; advance() moves currentTime and waits for the decoded frame
    MP.play = function () { if (!armed) return rPlay.call(this); playing.add(this); rPause.call(this); return Promise.resolve(); };
    MP.pause = function () { playing.delete(this); return rPause.call(this); };
  }
  const run = (fn, a) => { try { typeof fn === 'function' ? fn(...a) : (0, eval)(fn); } catch (e) { console.error(e); } };
  function hold() {  // pause first, then seek: a pending pause keeps the seek time
    for (const an of document.getAnimations()) {
      if (!seen.has(an)) seen.set(an, now);
      if (an.playState === 'finished') continue;
      const r = an.playbackRate || 1, t = (now - seen.get(an)) * r, end = an.effect ? an.effect.getComputedTiming().endTime : 0;
      if (Number.isFinite(end) && t >= end) { an.finish(); continue; }  // fires transitionend / animationend
      an.pause(); an.currentTime = t;
    }
  }
  function videos(ms) {
    const wait = [];
    for (const v of playing) {
      if (!v.isConnected) { playing.delete(v); continue; }
      let t = v.currentTime + ms / 1000 * (v.playbackRate || 1);
      if (v.duration && t >= v.duration) { if (v.loop) t %= v.duration; else { t = v.duration; playing.delete(v); v.dispatchEvent(new Event('ended')); } }
      wait.push(new Promise(res => { const done = () => { v.removeEventListener('seeked', done); res(); }; v.addEventListener('seeked', done); rST(done, 500); }));
      v.currentTime = t;
    }
    return wait;
  }
  W.__vt = {
    get armed() { return armed; },
    get now() { return now; },
    arm() {
      if (armed) return;
      base = rPN(); dbase = RD.now(); now = 0; armed = true;
      for (const v of document.querySelectorAll('video')) if (!v.paused) { playing.add(v); rPause.call(v); }
      hold(); this.kids(f => f.arm());
    },
    kids(cb) { for (const f of document.querySelectorAll('iframe')) { try { const v = f.contentWindow.__vt; if (v) cb(v); } catch (e) {} } },
    hold() { hold(); this.kids(f => { if (!f.armed) f.arm(); f.hold(); }); },  // freeze animations created by this frame's cues at t=0
    advance(ms) {
      const end = now + ms;
      for (;;) {  // fire due timers in time order, each at its own virtual time
        let bi = null, bt = null; for (const [i, t] of timers) if (t.t <= end && (!bt || t.t < bt.t)) { bi = i; bt = t; }
        if (!bt) break;
        now = Math.max(now, bt.t); if (bt.iv) bt.t += bt.iv; else timers.delete(bi); run(bt.fn, bt.a);
      }
      now = end;
      const r = rafs; rafs = new Map(); for (const fn of r.values()) run(fn, [base + now]);
      hold();
      const wait = videos(ms);
      this.kids(f => { if (!f.armed) f.arm(); else { const w = f.advance(ms); if (w && w.then) wait.push(w); } });  // a frame navigated by `go` arms here
      return wait.length ? Promise.all(wait).then(() => now) : now;
    },
  };
})();
