// Themes, canvas background, logo watermark, lower third, and card behaviour (count-up, agenda highlight).
// Storyboard: "theme": {"preset": "paper", "accent": "#...", "background": {...}, "logo": "media/logo.svg"} -- keys after preset override it.
(() => {
  const R = document.documentElement, T0 = window.DEMO.theme;
  const T = typeof T0 === 'string' ? {preset: T0} : (T0 || {});
  const SANS = '"Hanken Grotesk"', INTER = '"Inter"', SERIF = '"Fraunces"';

  // Each preset: palette, type, frame/caption/annotation styling and a default canvas background.
  const P = {
    midnight: {bg1: '#16406b', bg2: '#0a2540', bg3: '#071a2f', accent: '#0e7c86', card: '#0a2540', 'card-ink': '#ffffff', 'card-soft': '#bcd4ea', 'card-hi': '#8fd3ff', alert: '#ff5c8a',
      annot: '#ffb020', 'annot-ink': '#1a1206', font: SANS, 'font-display': SANS, 'cap-bg': 'rgba(7,20,36,.84)', 'cap-ink': '#ffffff', glow: '22%',
      'frame-shadow': '0 40px 100px rgba(0,0,0,.5),0 0 0 1px rgba(255,255,255,.07)', background: {type: 'gradient'}},
    paper: {bg1: '#fbf9f4', bg2: '#f2eee5', bg3: '#e6dfd1', accent: '#b4441c', card: '#fbf9f4', 'card-ink': '#1d1b18', 'card-soft': '#5e584e', 'card-hi': '#a83c16', alert: '#9f1239',
      annot: '#b4441c', 'annot-ink': '#ffffff', font: INTER, 'font-display': SERIF, 'cap-bg': 'rgba(29,27,24,.88)', 'cap-ink': '#fbf9f4', glow: '7%',
      'frame-shadow': '0 30px 70px rgba(60,45,20,.18),0 2px 6px rgba(60,45,20,.08),0 0 0 1px rgba(40,30,10,.08)', background: {type: 'gradient'}},
    graphite: {bg1: '#2c2e33', bg2: '#18191c', bg3: '#0e0f11', accent: '#5b5bd6', card: '#131417', 'card-ink': '#f4f4f5', 'card-soft': '#a1a1aa', 'card-hi': '#c7d2fe', alert: '#fb7185',
      annot: '#a3e635', 'annot-ink': '#13200a', font: INTER, 'font-display': INTER, 'cap-bg': 'rgba(10,10,12,.86)', 'cap-ink': '#f4f4f5', glow: '16%',
      'frame-shadow': '0 40px 100px rgba(0,0,0,.6),0 0 0 1px rgba(255,255,255,.08)', background: {type: 'mesh'}},
    ocean: {bg1: '#0b5a7a', bg2: '#06324a', bg3: '#031c2c', accent: '#0369a1', card: '#04263a', 'card-ink': '#f0f9ff', 'card-soft': '#a5d8f0', 'card-hi': '#67e8f9', alert: '#fda4af',
      annot: '#fb923c', 'annot-ink': '#1f0d02', font: INTER, 'font-display': SANS, 'cap-bg': 'rgba(2,20,32,.84)', 'cap-ink': '#f0f9ff', glow: '26%',
      'frame-shadow': '0 40px 100px rgba(0,10,20,.55),0 0 0 1px rgba(255,255,255,.07)', background: {type: 'animated-gradient', colors: ['#0e7490', '#1d4ed8', '#0f766e']}},
    forest: {bg1: '#24493a', bg2: '#14301f', bg3: '#0b1d13', accent: '#15803d', card: '#10261a', 'card-ink': '#f2f7f2', 'card-soft': '#b7cfbf', 'card-hi': '#bef264', alert: '#fdba74',
      annot: '#facc15', 'annot-ink': '#1c1a05', font: SANS, 'font-display': SERIF, 'cap-bg': 'rgba(8,22,14,.86)', 'cap-ink': '#f2f7f2', glow: '20%',
      'frame-shadow': '0 40px 100px rgba(0,0,0,.5),0 0 0 1px rgba(255,255,255,.06)', background: {type: 'mesh', colors: ['#2f6b4f', '#4d7c0f', '#14532d']}},
    sunrise: {bg1: '#c2410c', bg2: '#7c2d12', bg3: '#3b0d1f', accent: '#c2410c', card: '#2a0f1a', 'card-ink': '#fff7ed', 'card-soft': '#fed7aa', 'card-hi': '#fdba74', alert: '#fde047',
      annot: '#2563eb', 'annot-ink': '#ffffff', font: SANS, 'font-display': SERIF, 'cap-bg': 'rgba(40,10,20,.86)', 'cap-ink': '#fff7ed', glow: '28%',
      'frame-shadow': '0 40px 100px rgba(40,5,10,.55),0 0 0 1px rgba(255,255,255,.08)', background: {type: 'animated-gradient', colors: ['#ea580c', '#be185d', '#7c2d12']}},
    mono: {bg1: '#ffffff', bg2: '#f4f4f4', bg3: '#e6e6e6', accent: '#e11d48', card: '#ffffff', 'card-ink': '#0a0a0a', 'card-soft': '#525252', 'card-hi': '#0a0a0a', alert: '#e11d48',
      annot: '#e11d48', 'annot-ink': '#ffffff', font: INTER, 'font-display': INTER, 'cap-bg': 'rgba(10,10,10,.9)', 'cap-ink': '#ffffff', glow: '0%',
      'frame-shadow': '0 24px 60px rgba(0,0,0,.14),0 0 0 1px rgba(0,0,0,.1)', background: {type: 'solid'}},
  };

  // brand: a full palette from accent (+ optional brand_dark).
  const hex = h => { h = h.replace('#', ''); if (h.length === 3) h = [...h].map(c => c + c).join(''); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); };
  const toHex = c => '#' + c.map(v => Math.round(Math.max(0, Math.min(255, v))).toString(16).padStart(2, '0')).join('');
  const mix = (a, b, t) => toHex(hex(a).map((v, i) => v + (hex(b)[i] - v) * t));
  const lum = h => { const [r, g, b] = hex(h).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }); return .2126 * r + .7152 * g + .0722 * b; };
  const contrast = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
  const lift = (c, bg, min = 4.5) => { let t = 0; while (contrast(mix(c, '#ffffff', t), bg) < min && t < 1) t += .05; return mix(c, '#ffffff', t); };
  function brand(accent, dark) {
    dark = dark || mix(accent, '#05070d', .82);
    let acc = accent; while (contrast(acc, '#ffffff') < 4.5 && lum(acc) > .01) acc = mix(acc, '#000000', .08); // white chip text stays readable
    return {bg1: mix(dark, accent, .35), bg2: dark, bg3: mix(dark, '#000000', .45), accent: acc, card: dark, 'card-ink': '#ffffff',
      'card-soft': lift(mix(dark, '#ffffff', .72), dark), 'card-hi': lift(accent, dark), alert: lift('#ff5c8a', dark),
      annot: accent, 'annot-ink': contrast(accent, '#ffffff') >= 4.5 ? '#ffffff' : '#111111', font: SANS, 'font-display': SANS,
      'cap-bg': `color-mix(in srgb, ${mix(dark, '#000000', .5)} 88%, transparent)`, 'cap-ink': '#ffffff', glow: '24%',
      'frame-shadow': '0 40px 100px rgba(0,0,0,.5),0 0 0 1px rgba(255,255,255,.07)',
      background: {type: 'animated-gradient', colors: [accent, mix(accent, dark, .5), dark]}};
  }

  const NOVAR = new Set(['preset', 'background', 'logo', 'logo_position', 'logo_height', 'brand_dark']);
  const base = T.preset === 'brand' ? brand(T.accent || '#2563eb', T.brand_dark) : (P[T.preset] || P.midnight);
  const theme = Object.assign({}, base, T);
  for (const [k, v] of Object.entries(theme)) if (!NOVAR.has(k) && typeof v === 'string') R.style.setProperty('--' + k, v);
  document.body.dataset.theme = T.preset || 'midnight';
  window.DEMO.themeResolved = theme;

  const fonts = document.createElement('link'); fonts.rel = 'stylesheet';
  fonts.href = 'https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Fraunces:opsz,wght@9..144,300;9..144,400;9..144,600&family=Hanken+Grotesk:wght@300;400;500;600;700&display=swap';
  document.head.appendChild(fonts);

  const src = s => /^(https?:|data:|\/)/.test(s) ? s : '/__demo__/media/' + encodeURI(s.replace(/\\/g, '/'));
  const el = (tag, id, html) => { const e = document.createElement(tag); if (id) e.id = id; if (html) e.innerHTML = html; return e; };

  // Canvas background (behind the app frame): gradient | animated-gradient | mesh | solid | image | video.
  const bgc = Object.assign({}, base.background, T.background || {});
  const cols = bgc.colors || [theme.bg1, theme.accent, theme.bg3];
  const bg = el('div', 'bgx'); bg.dataset.type = bgc.type || 'gradient';
  bg.style.setProperty('--c1', cols[0]); bg.style.setProperty('--c2', cols[1] || cols[0]); bg.style.setProperty('--c3', cols[2] || cols[0]);
  if (bgc.type === 'solid') bg.style.background = (bgc.colors && bgc.colors[0]) || theme.bg2;
  else if (bgc.type === 'image') bg.appendChild(el('img')).src = src(bgc.src);
  else if (bgc.type === 'video') { const v = bg.appendChild(el('video')); Object.assign(v, {muted: true, loop: true, autoplay: true, playsInline: true, src: src(bgc.src)}); v.play().catch(() => {}); }
  else if (bgc.type === 'mesh' || bgc.type === 'animated-gradient') for (let i = 1; i <= 3; i++) bg.appendChild(el('i')).className = 'b' + i;
  if (bgc.blur) bg.style.setProperty('--blur', bgc.blur + 'px');
  if (bgc.dim) bg.appendChild(el('div', null)).className = 'dim', bg.style.setProperty('--dim', bgc.dim);
  document.body.prepend(bg);

  // Logo watermark in the canvas margin, outside the app frame.
  if (T.logo) {
    const pos = T.logo_position || 'bottom-right', [v, hz] = pos.split('-'), gap = v === 'top' ? FY : 1080 - FY - FH;
    const lg = el('img', 'logo'); lg.src = src(T.logo); lg.alt = '';
    const h = T.logo_height || Math.max(18, Math.min(40, gap - 28));
    Object.assign(lg.style, {height: h + 'px', [v]: Math.max(8, (gap - h) / 2) + 'px', [hz]: Math.max(40, FX) + 'px'});
    document.body.appendChild(lg);
  }

  // Lower third: {"lower": "Jordan Lee", "role": "Head of Talent"} / {"lower": null}
  const lo = el('div', 'lower', '<i></i><div><b></b><span></span></div>');
  Object.assign(lo.style, {left: FX + 40 + 'px', bottom: 1080 - FY - FH + 40 + 'px'});
  document.body.appendChild(lo);
  D.lower = (name, o = {}) => {
    if (!name) { lo.classList.remove('on'); return 'ok'; }
    lo.querySelector('b').innerHTML = name; lo.querySelector('span').innerHTML = o.role || '';
    lo.classList.remove('on'); void lo.offsetWidth; lo.classList.add('on'); return 'ok';
  };

  // Count-up: [data-count] goes from data-from (default 0) to its own number, keeping prefix/suffix/decimals/commas.
  function countUp(e, delay = 0) {
    const m = e.dataset.count.match(/^(.*?)(-?\d[\d,]*\.?\d*)(.*)$/s); if (!m) return;
    const to = parseFloat(m[2].replace(/,/g, '')), from = parseFloat(e.dataset.from || 0), dec = (m[2].split('.')[1] || '').length;
    const fmt = v => m[1] + v.toLocaleString('en-US', {minimumFractionDigits: dec, maximumFractionDigits: dec, useGrouping: m[2].includes(',')}) + m[3];
    const ms = 1100; e.textContent = fmt(from);
    setTimeout(() => { const t0 = performance.now(); const step = now => { const p = Math.min(1, (now - t0) / ms), k = 1 - (1 - p) ** 3;
      e.textContent = p < 1 ? fmt(from + (to - from) * k) : e.dataset.count; if (p < 1) requestAnimationFrame(step); }; requestAnimationFrame(step); }, delay);
  }
  const card = $('card');
  const _card = D.card;
  D.card = html => { const r = _card(html); card.querySelectorAll('[data-count]').forEach(e => { if (!e.closest('.rv:not(.on)')) countUp(e, 450); }); return r; };
  const _rev = D.reveal;
  D.reveal = sel => {
    const r = _rev(sel); if (r !== 'ok') return r;
    const e = card.querySelector(sel); if (!e) return r;  // a line beside a phone (beside.js), not on the card
    if (e.classList.contains('ag')) { let before = true; for (const s of e.parentElement.children) { if (s === e) { before = false; s.classList.remove('done'); continue; } s.classList.remove('on'); s.classList.toggle('done', before); } }
    (e.matches('[data-count]') ? [e] : e.querySelectorAll('[data-count]')).forEach(x => countUp(x, 120));
    return r;
  };
})();
