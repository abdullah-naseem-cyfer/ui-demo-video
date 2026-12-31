// Several devices in one film (target.devices). Runs last, on the outer stage only: every device is its own stage in a transparent,
// canvas-sized frame, loaded for the whole film, so a hidden device keeps its state. demo.py sends each app action to its device with
// D.on(name).js(...); everything here is what the devices share: who is on screen and where, captions, layers and the recorder's probes.
if (C.devices) (() => {
  const GAP = 50, TOPS = CAP_TOP ? 140 : 64, H = (NOCAP || CAP_TOP ? 1040 : 926) - TOPS;  // canvas px between devices; the band they share, clear of the captions
  const all = Object.fromEntries(C.devices.map(n => {
    const f = document.createElement('iframe'); f.className = 'device'; f.src = location.pathname + '?device=' + encodeURIComponent(n); $('space').insertBefore(f, $('frame')); return [n, f];
  }));
  let cur = [];
  const w = n => all[n].contentWindow, now = () => cur.map(w), every = fn => C.devices.forEach(n => fn(w(n).D)), isPhone = n => w(n).DEMO.frame === 'phone';
  D.on = n => w(n).D;
  const ready = () => C.devices.every(n => { try { return w(n).D && w(n).SPACE && w(n).D.ready(); } catch (_) { return false; } });
  D.ready = () => { if (!ready()) return false; if (!cur.length) D.devices(C.devices.slice(0, 1)); return true; };

  D.devices = names => {
    if (!names || names.join() === cur.join()) return names ? 'ok' : cur;
    now().forEach(x => x.D.beside.off()); capColumn(null); cur = names; D.layout(); D.layer('app');
    return 'ok';
  };
  // One device: centred. Several, left to right: phones at full height, the others share the width that is left.
  D.layout = () => {
    const chips = (l, r) => { $('chip').style.left = l + 'px'; $('tag').style.right = 1920 - r + 'px'; };  // over the window, whose top never rises
    if (cur.length === 1) { const d = w(cur[0]).D.slot({x: 192, y: TOPS, w: 1536, h: H, room: NOCAP ? 1500 : 0}); return isPhone(cur[0]) ? chips(192, 1728) : chips(960 - d / 2, 960 + d / 2); }
    const wide = {}, put = (n, x, width) => (wide[n] = w(n).D.slot({x, y: TOPS, w: width, h: H}));  // no room to grow: a phone would cover its neighbour's text
    let left = 1800 - GAP * (cur.length - 1);
    for (const n of cur.filter(isPhone)) left -= put(n, 0, left);
    const rest = cur.filter(n => !isPhone(n)); for (const n of rest) put(n, 0, left / rest.length);
    let x = (1920 - GAP * (cur.length - 1) - cur.reduce((a, n) => a + wide[n], 0)) / 2;
    const edge = {};
    for (const n of cur) { const width = wide[n]; put(n, x, width); edge[n] = [x, x + width]; x += width + GAP; }
    if (rest.length) chips(edge[rest[0]][0], edge[rest[rest.length - 1]][1]);
  };

  const _layer = D.layer;
  D.layer = v => {
    const r = _layer(v), app = v === 'app'; if (!app) now().forEach(x => x.D.layer('app'));  // ends a lift
    $('frame').style.display = app ? 'none' : ''; $('shell').style.display = 'none';
    for (const n of C.devices) all[n].style.visibility = app && cur.includes(n) ? 'visible' : 'hidden';
    return r;
  };
  D.cursor = on => { if (!on) every(d => d.cursor(false)); };  // a card or a tilt hides every pointer
  D.camera = (...a) => { every(d => d.camera(...a)); return 'ok'; };
  const _wipe = D.wipe; D.wipe = () => { every(d => d.wipe()); return _wipe(); };
  window.capHits = hit => now().some(x => x.capHits(hit));

  D.sample = deep => {
    const out = LOG.splice(0), app = !document.body.classList.contains('offapp'), texts = new Set(); let orphan = false;
    for (const x of now()) for (const e of x.D.sample(deep && app)) { if (e.type === 'clip') e.texts.forEach(t => texts.add(t)); else if (e.type === 'orphan') orphan = true; else out.push(e); }
    if (orphan) out.push({type: 'orphan'}); if (deep) out.push({type: 'clip', texts: [...texts]});
    return out;
  };
  D.framing = () => now().map(x => x.D.framing()).find(Boolean) || null;

  (function loop() {  // a lifted element is in front of everything, and the other device recedes with its page
    if (cur.length > 1) for (const n of cur) {
      const p = Math.max(0, ...cur.filter(m => m !== n).map(m => w(m).SPACE.liftP)), z = w(n).SPACE.liftP > 0 ? 1 : 0, f = p ? `blur(${(6 * p).toFixed(2)}px) brightness(${(1 - .45 * p).toFixed(3)})` : '';
      if (all[n].style.zIndex !== String(z)) all[n].style.zIndex = z; if (all[n].style.filter !== f) all[n].style.filter = f;
    }
    requestAnimationFrame(loop);
  })();
})();
