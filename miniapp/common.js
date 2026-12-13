/* Mini App va admin panel uchun umumiy funksiyalar. */
const tg = window.Telegram && window.Telegram.WebApp;
if (tg) { tg.ready(); tg.expand(); }
const $ = s => document.querySelector(s);
const esc = v => String(v == null ? '' : v).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const num = n => Number(n || 0).toLocaleString('ru-RU');
const date = s => s ? new Date(s).toLocaleString('ru-RU', { dateStyle: 'short', timeStyle: 'short' }) : '';
const uuid = () => Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 12);

async function api(path, method, body) {
  let res;
  try {
    res = await fetch(path, { method: method || 'GET', body: body ? JSON.stringify(body) : undefined,
      headers: { 'Authorization': 'tma ' + ((tg && tg.initData) || ''), 'Content-Type': 'application/json' } });
  } catch (e) { throw new Error(tr_('Internet aloqasini tekshiring.')); }
  const data = await res.json().catch(() => ({ error: tr_('Server xatosi.') }));
  if (!res.ok) { const err = new Error(data.error || tr_('Xatolik')); err.data = data; throw err; }
  return data;
}
const tr_ = k => (typeof T === 'function' ? T(k) : k);   // admin panel tarjimasiz
let toastTimer;
function toast(msg) {
  const t = $('#toast'); t.textContent = msg; t.style.display = 'block';
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { t.style.display = 'none'; }, 3500);
}
const ask = msg => new Promise(ok => (tg && tg.showConfirm && tg.isVersionAtLeast('6.2')) ? tg.showConfirm(msg, ok) : ok(window.confirm(msg)));
const avatar = u => u.photo_url ? `<img class="ava" src="${esc(u.photo_url)}" alt="">` : `<div class="ava">${esc((u.first_name || '?').slice(0, 1))}</div>`;
