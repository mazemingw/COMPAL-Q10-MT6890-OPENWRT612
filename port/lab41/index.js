'use strict';
'require view';
'require dom';
'require poll';
'require fs';
'require network';

// Preserve LuCI's plugin order, titles, local visibility preferences and
// oneshot semantics. Only network consumers wait for the network snapshot.
const networkCards = /^(30_network|40_dhcp|50_dsl|60_wifi)\.js$/;
let networkRequest, networkAt = 0;
function refreshNetwork() {
 if (!networkRequest && Date.now() - networkAt < 1000) return Promise.resolve();
 if (!networkRequest) {
  networkAt = Date.now();
  networkRequest = Promise.resolve().then(() => network.flushCache())
   .catch(() => null).finally(() => { networkRequest = null; });
 }
 return networkRequest;
}

function visibility(card) {
 card.body.style.display = card.hidden ? 'none' : '';
 card.button.textContent = card.hidden ? _('Show') : _('Hide');
 card.button.className = card.hidden ? 'label notice' : 'label';
 card.button.setAttribute('data-style', card.hidden ? 'active' : 'inactive');
 card.button.setAttribute('aria-expanded', String(!card.hidden));
}

function refresh(card, networkReady) {
 if (card.hidden || card.pending) return;
 card.pending = true;
 const timer = setTimeout(() => {
  card.note.textContent = card.loaded ? '更新较慢，暂显上次数据' : '正在等待读数…';
 }, 1800);
 // A timeout changes only this card. Never start a second request while
 // the first one is still in flight, or let late data reopen a hidden card.
 Promise.resolve().then(async () => {
  const plugin = card.plugin;
  if (networkReady) await networkReady;
  if (card.hidden) return;
  const data = typeof plugin.load === 'function' ? await plugin.load() : null;
  if (card.hidden) return;
  const content = typeof plugin.render === 'function' ? await plugin.render(data) : plugin.content;
  if (card.hidden) return;
  if (typeof plugin.oneshot === 'function') {
   plugin.oneshot(data);
   plugin.oneshot = null;
  }
  if (content == null) {
   card.section.style.display = 'none';
   return;
  }
  dom.content(card.body, content);
  card.section.style.display = '';
  card.loaded = true;
  card.note.textContent = '';
 }).catch(() => {
  if (!card.hidden) card.note.textContent = card.loaded ?
   '更新失败，暂显上次数据' : '读取失败，下次刷新重试';
 }).finally(() => {
  clearTimeout(timer);
  card.pending = false;
  if (card.hidden) card.note.textContent = '';
 });
}

function mount(card) {
 if (card.loading || card.plugin) return;
 card.loading = true;
 Promise.resolve().then(() => L.require('view.status.include.' + card.name.slice(0,-3)))
 .then(plugin => {
  const title = plugin.title != null ? plugin.title :
   String(plugin).replace(/^\[ViewStatusInclude\d+_(.+)Class\]$/, (m,n) =>
    n.replace(/(^|_)(.)/g, (m,s,c) => (s ? ' ' : '') + c.toUpperCase()));
  plugin.id = title;
  try { card.hidden = localStorage.getItem(title) === 'hide'; } catch (_) {}
  plugin.hide = card.hidden;
  card.button = E('button', {type:'button', 'data-indicator':'poll-status', 'data-clickable':'true',
   style:'min-width:4em;cursor:pointer',click:() => {
    card.hidden = plugin.hide = !card.hidden;
    try {
     if (card.hidden) localStorage.setItem(title,'hide');
     else localStorage.removeItem(title);
    } catch (_) {}
    visibility(card);
    card.note.textContent = card.hidden ? '' : _('Collecting data...');
    if (!card.hidden) refresh(card, card.network ? refreshNetwork() : null);
   }});
  card.note = E('small', {role:'status', style:'font-weight:normal'});
  card.body = E('div');
  card.section.appendChild(E('div',{'class':'cbi-title'},[
   E('h3',{style:'display:flex;justify-content:space-between;align-items:center;gap:0.5em;flex-wrap:wrap'},
    [title || '-', card.note, card.button])]));
  card.section.appendChild(card.body);
  card.plugin = plugin;
  visibility(card);
  if (card.hidden) { card.section.style.display = ''; return; }
  if (/^(10_system|15_q10_radio|16_q10_battery|29_ports)\.js$/.test(card.name)) {
   card.section.style.display = '';
   card.note.textContent = _('Collecting data...');
  }
  refresh(card, card.network ? refreshNetwork() : null);
 }).catch(() => { card.plugin = null; })
 .finally(() => { card.loading = false; });
}

return view.extend({
 load() {
  return L.resolveDefault(fs.list('/www' + L.resource('view/status/include')), [])
   .then(entries => entries.filter(e => e.type === 'file' && /^[\w-]+\.js$/.test(e.name))
    .map(e => e.name).sort());
 },
 render(names) {
  const root = E([]);
  const cards = names.map(name => {
   const section = E('div',{'class':'cbi-section',style:'display:none'});
   root.appendChild(section);
   return {name,section,network:networkCards.test(name)};
  });
  function update() {
   if (document.hidden) return;
   let ready;
   for (const card of cards) {
    if (!card.plugin) { mount(card);continue; }
    if (card.pending || card.hidden) continue;
    if (card.network && !ready) ready = refreshNetwork();
    refresh(card, card.network ? ready : null);
   }
  }
  update();
  poll.add(update);
  const legacy = document.querySelector('div.includes');
  if (legacy) legacy.style.display = '';
  return root;
 },
 handleSaveApply:null,handleSave:null,handleReset:null
});
