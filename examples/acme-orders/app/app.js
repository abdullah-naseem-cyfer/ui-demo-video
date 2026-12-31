// Acme Orders demo app. Routes: #/old (today's list), #/old/edit/<id> (today's edit page), #/new (redesign). Fake data only.
const ORDERS = [
  [1048, 'Priya Natarajan', 'Northwind Studio', 'Dec 29', 412.50, 'ready', ['Desk lamp ×2', 'Cable kit']],
  [1047, 'Marcus Feld', 'Feld & Daughters', 'Dec 29', 89.00, 'ready', ['Notebook set']],
  [1046, 'Aiko Tanaka', 'Bluebird Cafe', 'Dec 29', 1240.00, 'ready', ['Espresso grinder', 'Filters ×6']],
  [1045, 'Daniel Osei', 'Osei Architects', 'Dec 28', 318.75, 'unpaid', ['Drafting chair']],
  [1044, 'Lena Kowalski', 'Harbor Books', 'Dec 28', 56.20, 'ready', ['Bookends']],
  [1043, 'Tom Becker', 'Becker Bikes', 'Dec 28', 734.00, 'paid', ['Wall rack ×3']],
  [1042, 'Sofia Alvarez', 'Casa Verde', 'Dec 28', 199.99, 'ready', ['Planter, large']],
  [1041, 'Owen Price', 'Price Plumbing', 'Dec 27', 450.00, 'shipped', ['Tool bag', 'Gloves ×4']],
  [1040, 'Hana Mori', 'Mori Florals', 'Dec 27', 128.40, 'shipped', ['Vase set']],
  [1039, 'Ethan Brooks', 'Brooks Legal', 'Dec 27', 980.00, 'paid', ['Filing cabinet']],
].map(([id, name, company, date, total, status, items]) => ({id, name, company, date, total, status, items}));
const LABEL = {ready: 'Ready to ship', paid: 'Paid', shipped: 'Shipped', unpaid: 'Unpaid'};
const COLORS = ['#6366f1', '#0ea5e9', '#f59e0b', '#10b981', '#ec4899', '#8b5cf6'];
const $ = s => document.querySelector(s);
const money = n => '$' + n.toLocaleString('en-US', {minimumFractionDigits: 2});
const initials = n => n.split(' ').map(w => w[0]).join('');
let filter = 'all', selected = new Set();

function route() {
  const h = location.hash || '#/new';
  document.body.className = h.startsWith('#/old') ? 'old' : 'new';
  closePanel(); selected.clear(); renderBulk();
  const m = h.match(/^#\/old\/edit\/(\d+)/);
  if (m) return renderOldEdit(+m[1]);
  return h.startsWith('#/old') ? renderOld() : renderNew();
}

// ---------- today's design: one order at a time ----------
function renderOld() {
  $('#main').innerHTML = `
    <div class="head"><div><h1>Orders</h1><p>All orders</p></div><button class="btn">Export CSV</button></div>
    <div class="card"><table>
      <thead><tr><th>Order #</th><th>Customer</th><th>Company</th><th>Date</th><th>Total</th><th>Status</th><th></th></tr></thead>
      <tbody>${ORDERS.map(o => `<tr data-id="${o.id}"><td>${o.id}</td><td>${o.name}</td><td>${o.company}</td><td>${o.date}</td>
        <td class="num">${money(o.total)}</td><td class="status-txt">${LABEL[o.status]}</td>
        <td><button class="edit" aria-label="Edit order ${o.id}" onclick="location.hash='#/old/edit/${o.id}'">Edit</button></td></tr>`).join('')}</tbody>
    </table></div>`;
}

function renderOldEdit(id) {
  const o = ORDERS.find(x => x.id === id);
  $('#main').innerHTML = `
    <div class="head"><div><a class="crumb" href="#/old">‹ Back to orders</a><h1>Edit order ${o.id}</h1><p>${o.name}, ${o.company}</p></div></div>
    <div class="card form">
      <label>Customer<input value="${o.name}"></label>
      <label>Shipping address<input value="14 Market Street, Portland, OR 97204"></label>
      <label>Status<select aria-label="Status" id="old-status">${Object.entries(LABEL).map(([k, v]) => `<option value="${k}" ${k === o.status ? 'selected' : ''}>${v}</option>`).join('')}</select></label>
      <label>Internal note<input placeholder="Optional"></label>
      <div class="row"><button class="btn primary" onclick="saveOld(${o.id})">Save changes</button><button class="btn" onclick="location.hash='#/old'">Cancel</button></div>
    </div>`;
}

function saveOld(id) {
  ORDERS.find(x => x.id === id).status = $('#old-status').value;
  toast('Order saved');
  location.hash = '#/old';
}

// ---------- new design: filter, select, act once ----------
function renderNew() {
  const counts = {all: ORDERS.length};
  ORDERS.forEach(o => counts[o.status] = (counts[o.status] || 0) + 1);
  const rows = ORDERS.filter(o => filter === 'all' || o.status === filter);
  const f = (k, l) => `<button class="filter ${filter === k ? 'on' : ''}" role="tab" onclick="setFilter('${k}')">${l}<b>${counts[k] || 0}</b></button>`;
  $('#main').innerHTML = `
    <div class="head"><div><h1>Orders</h1><p>${counts.ready || 0} waiting to ship today</p></div><button class="btn primary">New order</button></div>
    <div class="toolbar"><input class="search" placeholder="Search orders or customers">
      <div class="filters" role="tablist">${f('all', 'All')}${f('ready', 'Ready to ship')}${f('unpaid', 'Unpaid')}${f('shipped', 'Shipped')}</div></div>
    <div class="card"><table>
      <thead><tr><th style="width:44px"><input type="checkbox" class="cb" aria-label="Select all" ${rows.length && rows.every(o => selected.has(o.id)) ? 'checked' : ''} onclick="selectAll(this.checked)"></th>
        <th>Order</th><th>Customer</th><th>Date</th><th style="text-align:right">Total</th><th>Status</th></tr></thead>
      <tbody>${rows.map(o => `<tr data-id="${o.id}" class="${selected.has(o.id) ? 'sel' : ''}" onclick="openPanel(${o.id})">
        <td onclick="event.stopPropagation()"><input type="checkbox" class="cb" aria-label="Select order ${o.id}" ${selected.has(o.id) ? 'checked' : ''} onchange="toggle(${o.id},this.checked)"></td>
        <td class="num"><b>#${o.id}</b></td>
        <td><div class="cust"><span class="ini" style="background:${COLORS[ORDERS.indexOf(o) % COLORS.length]}">${initials(o.name)}</span><div>${o.name}<small>${o.company}</small></div></div></td>
        <td class="muted">${o.date}</td><td class="num" style="text-align:right">${money(o.total)}</td>
        <td><span class="pill s-${o.status}">${LABEL[o.status]}</span></td></tr>`).join('')}</tbody>
    </table></div>`;
}

function setFilter(k) { filter = k; selected.clear(); renderNew(); renderBulk(); }
function toggle(id, on) { on ? selected.add(id) : selected.delete(id); renderNew(); renderBulk(); }
function selectAll(on) { selected = new Set(on ? ORDERS.filter(o => filter === 'all' || o.status === filter).map(o => o.id) : []); renderNew(); renderBulk(); }

function renderBulk() {
  const b = $('#bulk'), n = selected.size;
  b.classList.toggle('on', n > 0 && document.body.className === 'new');
  if (!n) return;
  b.innerHTML = `<span class="count">${n} selected</span>
    <button class="go" onclick="askShip()">Mark shipped</button><button>Print labels</button><button>Export</button>
    <button class="x" aria-label="Clear selection" onclick="selectAll(false)">×</button>`;
}

function askShip() {
  const n = selected.size, w = $('#modal-wrap');
  w.innerHTML = `<div class="modal" role="dialog" aria-label="Confirm shipping">
    <h2>Mark ${n} orders as shipped?</h2><p>Tracking numbers are added from the carrier pickup scan.</p>
    <label><input type="checkbox" class="cb" checked> Email each customer a shipping confirmation</label>
    <div class="row"><button class="btn" onclick="closeModal()">Cancel</button><button class="btn primary" onclick="ship()">Mark ${n} shipped</button></div></div>`;
  w.classList.add('on');
}
function closeModal() { $('#modal-wrap').classList.remove('on'); }

let shippedIds = [];
function ship() {
  const n = selected.size; shippedIds = [...selected];
  ORDERS.forEach(o => selected.has(o.id) && (o.status = 'shipped'));
  closeModal(); selected.clear(); filter = 'all'; renderNew(); renderBulk();
  toast(`${n} orders marked shipped. Customers notified.`, true);
}

function undoShip() {
  ORDERS.forEach(o => shippedIds.includes(o.id) && (o.status = 'ready'));
  renderNew(); toast(`${shippedIds.length} orders back to Ready to ship.`);
}

function openPanel(id) {
  const o = ORDERS.find(x => x.id === id), p = $('#panel');
  p.innerHTML = `<button class="close" aria-label="Close panel" onclick="closePanel()">×</button>
    <div class="muted">Order #${o.id} · ${o.date}</div><h2>${o.name}</h2><div class="muted">${o.company}</div>
    <p><span class="pill s-${o.status}">${LABEL[o.status]}</span></p>
    <section><h3>Items</h3><div class="items">${o.items.map(i => `<div><span>${i}</span></div>`).join('')}
      <div><b>Total</b><b class="num">${money(o.total)}</b></div></div></section>
    <section><h3>Ship to</h3>14 Market Street<br>Portland, OR 97204</section>
    <section><h3>Activity</h3><ul class="tl"><li>Payment captured, ${o.date} 9:12 AM</li><li>Order placed, ${o.date} 9:10 AM</li></ul></section>`;
  p.classList.add('on'); p.setAttribute('aria-hidden', 'false');
}
function closePanel() { const p = $('#panel'); p.classList.remove('on'); p.setAttribute('aria-hidden', 'true'); }

let toastTimer;
function toast(msg, undo) {
  const t = $('#toast');
  t.innerHTML = `<span>${msg}</span>${undo ? '<button onclick="undoShip()">Undo</button>' : ''}`;
  t.classList.add('on'); clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.remove("on"), undo ? 6500 : 2500);
}

addEventListener('hashchange', route);
route();
document.body.dataset.loaded = '1';
