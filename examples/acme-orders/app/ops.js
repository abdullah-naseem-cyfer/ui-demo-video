// Jobs page for the "how it works" film: five shipped orders, three jobs each. The carrier has missed two tries; a countdown
// starts when the page first opens, then the third try books every label. A simulation: no server, timings are made up.
const SHIPPED = [1048, 1047, 1046, 1044, 1042];
const MAIL_S = {1048: 0.8, 1047: 0.9, 1046: 0.9, 1044: 1.1, 1042: 1.2}, STOCK_S = {1048: 0.3, 1047: 0.3, 1046: 0.4, 1044: 0.4, 1042: 0.5};
const RETRY_S = +(new URLSearchParams(location.search).get('retry') || 12);
let left = null, booked = new Set(), running = false;

const done = (text, time) => `<span class="job ok">${text}<small>${time}</small></span>`;
function carrierCell(id) {
  if (booked.has(id)) return done('Label booked', 'try 3');
  if (running) return '<span class="job run">Calling carrier</span>';
  return `<span class="job wait">Try 3 in 0:${String(left).padStart(2, '0')}<small>no reply yet</small></span>`;
}
function renderJobs() {
  const n = 10 + booked.size;
  if ($('.jobs')) {  // refresh in place, so rows and cells stay the same elements
    $('#sum').innerHTML = `<b>${n} of 15</b> done`; $('.track i').style.width = n / 15 * 100 + '%';
    return SHIPPED.forEach(id => { $('#c' + id).innerHTML = carrierCell(id); });
  }
  $('#main').innerHTML = `
    <div class="head"><div><h1>Jobs</h1><p>From one click on Mark shipped, 9:14 AM</p></div><div class="sum" id="sum"><b>${n} of 15</b> done</div></div>
    <div class="track"><i style="width:${n / 15 * 100}%"></i></div>
    <div class="card"><table class="jobs">
      <thead><tr><th>Order</th><th>Email customer</th><th>Update stock</th><th>Book carrier</th></tr></thead>
      <tbody>${SHIPPED.map(id => { const o = ORDERS.find(x => x.id === id); return `<tr data-id="${id}" onclick="openTrace(${id})">
        <td><b class="num">#${id}</b><small>${o.name}</small></td><td>${done('Sent', MAIL_S[id] + ' s')}</td><td>${done('Updated', STOCK_S[id] + ' s')}</td>
        <td id="c${id}">${carrierCell(id)}</td></tr>`; }).join('')}</tbody>
    </table></div>`;
}
function tick() {
  if (left > 1) { left--; renderJobs(); return setTimeout(tick, 1000); }
  running = true; renderJobs();
  SHIPPED.forEach((id, i) => setTimeout(() => { booked.add(id); renderJobs(); }, 700 + i * 260));
}
function openTrace(id) {
  const o = ORDERS.find(x => x.id === id), p = $('#panel');
  const steps = [['9:14:02', 'Mark shipped', 'Jordan Reyes'], ['+42 ms', 'Status and event saved', 'Reply sent to the browser'], [`+${STOCK_S[id]} s`, 'Stock updated', ''],
    [`+${MAIL_S[id]} s`, 'Email sent', o.name], ['+1.2 s', 'Carrier: no reply', 'Try 1', 'bad'], ['+31 s', 'Carrier: no reply', 'Try 2', 'bad'], ['+2 min 31 s', 'Label booked', `Try 3, key ${id}-label`, 'good']];
  p.innerHTML = `<button class="close" aria-label="Close panel" onclick="closePanel()">×</button><div class="muted">Order #${id}</div><h2>${o.name}</h2>
    <ol class="trace">${steps.map(([t, a, b, c]) => `<li class="${c || ''}"><time>${t}</time><div><b>${a}</b>${b ? `<small>${b}</small>` : ''}</div></li>`).join('')}</ol>`;
  p.classList.add('on'); p.setAttribute('aria-hidden', 'false');
}
// Runs after app.js's own hashchange handler, which has just drawn the orders list.
const plainToast = toast;
toast = (msg, undo) => plainToast(msg.replace('Customers notified.', 'Emails on the way.'), undo);  // here the emails are jobs, not sent yet
function opsRoute() {
  const jobs = location.hash === '#/jobs';
  document.querySelectorAll('.nav-i').forEach(a => a.classList.toggle('on', a.textContent === (jobs ? 'Jobs' : 'Orders')));
  if (!jobs) return;
  if (left === null) { left = RETRY_S; setTimeout(tick, 1000); }
  renderJobs();
}
addEventListener('hashchange', opsRoute);
opsRoute();
