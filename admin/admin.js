const TABS = [['dash', 'Statistika', 'stats'], ['users', 'Foydalanuvchilar', 'users'], ['orders', 'Buyurtmalar', 'orders'],
  ['topups', 'To\'lovlar', 'topup'], ['support', 'Support', 'support'], ['payment', 'To\'lov sozlamasi', 'super'],
  ['cast', 'Xabar', 'broadcast'], ['promo', 'Promokod', 'promo'], ['channels', 'Kanallar', 'channels'],
  ['games', 'Sozlamalar', 'games'], ['admins', 'Adminlar', 'super'], ['logs', 'Jurnal', 'logs'], ['backup', 'Backup', 'super']];
const STATUS = { pending: 'Yangi', processing: 'Kutilmoqda', done: 'Bajarildi', cancelled: 'Rad etildi' };
let me, tab, orderStatus = 'pending', topupStatus = 'review';
const view = () => $('#view');
const can = p => p === 'super' ? me.super : me.perms.includes(p);
const val = id => $('#' + id).value.trim();

async function act(fn, message) {
  try { const r = await fn(); if (message) toast(message); return r; } catch (e) { toast(e.message); return null; }
}
function on(selector, handler) {
  document.querySelectorAll(selector).forEach(el => {
    el.onclick = async () => { el.disabled = true; try { await handler(el); } catch (e) { toast(e.message); } el.disabled = false; };
  });
}
const chart = (title, data) => {
  const max = Math.max(1, ...data.map(d => d.value));
  return `<div class="card"><b>${title}</b><div class="bars">${data.map(d => `<div title="${esc(d.label)}: ${d.value}">${d.value || ''}<i style="height:${d.value / max * 80}%"></i>${esc(d.label)}</div>`).join('')}</div></div>`;
};

const pages = {
  async dash() {
    const d = await api('/api/admin/dashboard'), t = d.totals;
    const cards = [['Jami foydalanuvchilar', t.users], ['Bugungi', t.today_users], ['Jami achkolar', t.points], ['O\'yinlar', t.plays], ['Buyurtmalar', t.orders], ['Kutilayotgan', t.pending], ['Referallar', t.referrals], ['Tekshiruvdagi to\'lovlar', t.topups], ['Tushum (so\'m)', t.income]];
    view().innerHTML = `<div class="stats">${cards.map(c => `<div class="card"><b>${num(c[1])}</b>${c[0]}</div>`).join('')}</div>`
      + chart('Yangi foydalanuvchilar (14 kun)', d.users) + chart('O\'ynalgan o\'yinlar (14 kun)', d.plays) + chart('O\'yinlar bo\'yicha', d.games);
  },
  async users() {
    view().innerHTML = `<div class="card"><input id="q" placeholder="Telegram ID yoki @username"><button class="primary" id="find">Qidirish</button></div><div id="list"></div>`;
    const find = async () => {
      const rows = await api('/api/admin/users?q=' + encodeURIComponent(val('q')));
      $('#list').innerHTML = rows.map(u => `<div class="card row"><span class="grow"><b>${esc(u.first_name)}</b> ${u.username ? '@' + esc(u.username) : ''}<div class="muted">${u.id} · ${num(u.balance)} achko ${u.is_blocked ? '· ⛔' : ''}</div></span><button data-u="${u.id}">Profil</button></div>`).join('') || '<div class="card muted">Topilmadi.</div>';
      on('[data-u]', el => profile(el.dataset.u));
    };
    on('#find', find); await find();
  },
  async orders() {
    const rows = await api('/api/admin/orders?status=' + orderStatus);
    const next = { pending: ['processing', 'done', 'cancelled'], processing: ['done', 'cancelled'] };
    view().innerHTML = `<div class="chips">${Object.entries(STATUS).map(([k, v]) => `<button data-st="${k}" class="${k === orderStatus ? 'on' : ''}">${v}</button>`).join('')}</div>`
      + (rows.map(o => `<div class="card"><b>#${o.id} · ${o.kind === 'stars' ? o.stars + ' Stars' : '1 oylik Premium'}</b><div>@${esc(o.target_username)}</div>
        <div class="muted">ID ${o.user_id} · ${num(o.price)} achko · ${date(o.created_at)}</div><div class="chips">${(next[o.status] || []).map(s => `<button data-o="${o.id}" data-to="${s}">${STATUS[s]}</button>`).join('')}</div></div>`).join('') || '<div class="card muted">Bo\'sh.</div>');
    on('[data-st]', async el => { orderStatus = el.dataset.st; await pages.orders(); });
    on('[data-o]', async el => {
      if (!(await ask(`#${el.dataset.o} → ${STATUS[el.dataset.to]}?`))) return;
      const r = await act(() => api('/api/admin/orders/' + el.dataset.o, 'POST', { status: el.dataset.to }), 'Saqlandi');
      if (r && r.channel === false) toast('Saqlandi, lekin buyurtma kanaliga yuborilmadi. Bot kanalda adminligini tekshiring.');
      await pages.orders();
    });
  },
  async topups() {
    const names = { review: 'Tekshiruvda', approved: 'Tasdiqlangan', rejected: 'Rad etilgan' };
    const rows = await api('/api/admin/topups?status=' + topupStatus);
    view().innerHTML = `<div class="chips">${Object.entries(names).map(([k, v]) => `<button data-st="${k}" class="${k === topupStatus ? 'on' : ''}">${v}</button>`).join('')}</div>
      <div class="card muted">Tasdiqlashdan oldin pul kartaga haqiqatan tushganini bank ilovasida tekshiring.</div>`
      + (rows.map(t => `<div class="card"><b>#${t.id} · ${num(t.price)} so'm → ${num(t.amount)} achko</b><div class="muted">${esc(t.first_name)} · ID ${t.user_id} · ${date(t.created_at)}</div>
        <div class="chips"><button data-r="${t.id}">🧾 Chekni botga yuborish</button>${t.status === 'review' ? `<button data-ok="${t.id}">✅ Tasdiqlash</button><button data-no="${t.id}">❌ Rad etish</button>` : ''}</div></div>`).join('') || '<div class="card muted">Bo\'sh.</div>');
    on('[data-st]', async el => { topupStatus = el.dataset.st; await pages.topups(); });
    on('[data-r]', el => act(() => api(`/api/admin/topups/${el.dataset.r}/receipt`, 'POST', {}), 'Chek botga yuborildi'));
    const decide = async (id, approve) => {
      if (!(await ask(`#${id}: ${approve ? 'tasdiqlansinmi?' : 'rad etilsinmi?'}`))) return;
      await act(() => api('/api/admin/topups/' + id, 'POST', { approve: approve }), 'Saqlandi');
      await pages.topups();
    };
    on('[data-ok]', el => decide(el.dataset.ok, true));
    on('[data-no]', el => decide(el.dataset.no, false));
  },
  async support() {
    const rows = await api('/api/admin/support');
    view().innerHTML = rows.map(m => `<div class="card row"><span class="grow"><b>${esc(m.first_name)}</b> ${m.from_admin ? '✅' : '🔴'}<div class="muted">${m.user_id} · ${date(m.created_at)}</div>
      <div>${esc(m.body.slice(0, 120))}</div></span><button data-c="${m.user_id}">Ochish</button></div>`).join('') || '<div class="card muted">Murojaat yo\'q.</div>';
    on('[data-c]', el => thread(el.dataset.c));
  },
  async payment() {
    const d = await api('/api/admin/payment');
    view().innerHTML = `<div class="card"><label class="muted">Karta raqami (16 raqam)</label><input id="card" inputmode="numeric" value="${esc(d.card_number)}">
      <label class="muted">Karta egasi</label><input id="holder" value="${esc(d.card_holder)}">
      <label class="muted">Paketlar (achko:so'm, vergul bilan)</label><textarea id="packs">${esc(d.topup_packs)}</textarea>
      <label class="muted">Buyurtma kanali (@kanal yoki -100... ID). Bot kanalda administrator bo'lsin.</label><input id="ochat" value="${esc(d.order_chat)}">
      <button class="primary" id="saveP">Saqlash</button></div>`;
    on('#saveP', () => act(() => api('/api/admin/payment', 'POST', { card_number: val('card'), card_holder: val('holder'), topup_packs: val('packs'), order_chat: val('ochat') }), 'Saqlandi'));
  },
  async cast() {
    const rows = await api('/api/admin/broadcasts');
    view().innerHTML = `<div class="card"><textarea id="body" placeholder="Xabar matni"></textarea>
      <input id="photo" placeholder="Rasm: https://... yoki botga rasm yuborib olingan ID (ixtiyoriy)">
      <input id="bt" placeholder="Tugma matni (ixtiyoriy)"><input id="bu" placeholder="Tugma havolasi https://...">
      <button class="primary" id="send">Hammaga yuborish</button> <button id="reload">Yangilash</button></div>
      ${rows.map(b => `<div class="card"><b>#${b.id}</b> ${b.status === 'done' ? '✅' : '⏳'} <span class="muted">${date(b.created_at)}</span><div>${esc(b.body.slice(0, 120))}</div>
        <div class="muted">Yuborildi: ${b.sent} · Xato: ${b.failed} · Jami: ${b.total}</div></div>`).join('')}`;
    on('#send', async () => {
      if (!(await ask('Xabar barcha foydalanuvchilarga yuborilsinmi?'))) return;
      if (await act(() => api('/api/admin/broadcasts', 'POST', { body: val('body'), photo: val('photo'), button_text: val('bt'), button_url: val('bu') }), 'Yuborish boshlandi')) await pages.cast();
    });
    on('#reload', () => pages.cast());
  },
  async promo() {
    const rows = await api('/api/admin/promos');
    view().innerHTML = `<div class="card"><b id="ftitle">Yangi promokod</b><input id="code" placeholder="KOD"><input id="reward" type="number" placeholder="Mukofot (achko)">
      <input id="max" type="number" placeholder="Necha kishi ishlata oladi"><label class="muted">Amal qilish muddati (ixtiyoriy)</label><input id="exp" type="datetime-local">
      <p><label><input type="checkbox" id="active" checked>Faol</label> <label><input type="checkbox" id="ann">Kanalga e'lon</label></p>
      <button class="primary" id="save">Saqlash</button> <button id="clear">Tozalash</button></div>
      ${rows.map(p => `<div class="card"><b>${esc(p.code)}</b> ${p.active ? '🟢' : '⚪'}<div class="muted">${num(p.reward)} achko · ${p.used}/${p.max_uses} ishlatildi · berildi ${num(p.given)}${p.expires_at ? ' · ' + date(p.expires_at) + ' gacha' : ''}</div>
      <button data-edit="${p.id}">Tahrirlash</button> <button data-del="${p.id}">O'chirish</button></div>`).join('')}`;
    let editing = null;
    on('#save', async () => {
      const exp = val('exp');
      const body = { code: val('code'), reward: val('reward'), max_uses: val('max'), expires_at: exp ? new Date(exp).toISOString() : null, active: $('#active').checked, announce: $('#ann').checked };
      const r = await act(() => api('/api/admin/promos' + (editing ? '/' + editing : ''), 'POST', body), 'Saqlandi');
      if (r && r.announced === false) toast('Saqlandi, lekin kanalga yuborilmadi.');
      await pages.promo();
    });
    on('#clear', () => pages.promo());
    on('[data-edit]', el => {
      const p = rows.find(x => String(x.id) === el.dataset.edit); editing = p.id;
      $('#ftitle').textContent = 'Tahrirlash: ' + p.code; $('#code').value = p.code; $('#reward').value = p.reward; $('#max').value = p.max_uses; $('#active').checked = p.active;
      if (p.expires_at) { const d = new Date(p.expires_at); $('#exp').value = new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16); } else $('#exp').value = '';
      window.scrollTo(0, 0);
    });
    on('[data-del]', async el => { if (await ask('O\'chirilsinmi?')) { await act(() => api('/api/admin/promos/' + el.dataset.del, 'DELETE'), 'O\'chirildi'); await pages.promo(); } });
  },
  async channels() {
    const rows = await api('/api/admin/channels');
    view().innerHTML = `<div class="card"><input id="chat" placeholder="@kanal yoki -100... ID"><input id="title" placeholder="Kanal nomi">
      <input id="url" placeholder="https://t.me/... (yopiq kanal uchun)"><button class="primary" id="add">Qo'shish</button><div class="muted">Bot kanalda administrator bo'lishi shart.</div></div>
      ${rows.map(c => `<div class="card row"><span class="grow"><b>${esc(c.title)}</b><div class="muted">${esc(c.chat_id)}</div></span><button data-del="${c.id}">O'chirish</button></div>`).join('')}`;
    on('#add', async () => { if (await act(() => api('/api/admin/channels', 'POST', { chat_id: val('chat'), title: val('title'), url: val('url') }), 'Qo\'shildi')) await pages.channels(); });
    on('[data-del]', async el => { await act(() => api('/api/admin/channels/' + el.dataset.del, 'DELETE'), 'O\'chirildi'); await pages.channels(); });
  },
  async games() {
    const d = await api('/api/admin/games');
    view().innerHTML = `<div class="card"><b>Umumiy</b><label class="muted">Referal mukofoti</label><input id="ref" type="number" value="${esc(d.settings.referral_reward)}">
      <label class="muted">Kunlik bonus (1-kundan, vergul bilan)</label><input id="dbonus" value="${esc(d.settings.daily_bonus)}">
      <label class="muted">3 ta vazifa mukofoti (vergul bilan)</label><input id="trew" value="${esc(d.settings.task_rewards)}">
      <label class="muted">Promokod e'lon kanali (@kanal)</label><input id="chat" value="${esc(d.settings.announce_chat)}"><button class="primary" id="saveS">Saqlash</button></div>
      ${d.games.map(g => `<div class="card"><b>${esc(g.icon)} ${esc(g.title)}</b><label class="muted">Necha natija uchun</label><input id="us_${g.slug}" type="number" value="${g.unit_size}">
      <label class="muted">Necha achko</label><input id="ur_${g.slug}" type="number" value="${g.unit_reward}"><label class="muted">Kunlik limit</label><input id="dl_${g.slug}" type="number" value="${g.daily_limit}">
      <p><label><input type="checkbox" id="en_${g.slug}" ${g.enabled ? 'checked' : ''}>Yoqilgan</label></p><button data-g="${g.slug}">Saqlash</button></div>`).join('')}`;
    on('#saveS', () => act(() => api('/api/admin/settings', 'POST', { referral_reward: val('ref'), announce_chat: val('chat'), daily_bonus: val('dbonus'), task_rewards: val('trew') }), 'Saqlandi'));
    on('[data-g]', el => { const s = el.dataset.g; return act(() => api('/api/admin/games/' + s, 'POST', { unit_size: val('us_' + s), unit_reward: val('ur_' + s), daily_limit: val('dl_' + s), enabled: $('#en_' + s).checked }), 'Saqlandi'); });
  },
  async admins() {
    const rows = await api('/api/admin/admins');
    view().innerHTML = `<div class="card"><input id="uid" type="number" placeholder="Telegram ID">
      <select id="role">${Object.keys(me.roles).map(r => `<option>${r}</option>`).join('')}</select>
      <div id="perms">${Object.entries(me.all_perms).map(([k, v]) => `<p><label><input type="checkbox" value="${k}">${v}</label></p>`).join('')}</div>
      <button class="primary" id="save">Saqlash</button></div>
      ${rows.map(a => `<div class="card"><b>${a.user_id}</b> · ${esc(a.role)}<div class="muted">${a.perms.split(',').map(p => me.all_perms[p] || p).map(esc).join(', ')}</div>
      <button data-edit="${a.user_id}">Tahrirlash</button> <button data-del="${a.user_id}">O'chirish</button></div>`).join('')}`;
    const check = list => document.querySelectorAll('#perms input').forEach(i => { i.checked = list.includes(i.value); });
    $('#role').onchange = () => check(me.roles[$('#role').value]);
    check(me.roles[$('#role').value]);
    on('#save', async () => {
      const perms = [...document.querySelectorAll('#perms input:checked')].map(i => i.value);
      if (await act(() => api('/api/admin/admins', 'POST', { user_id: val('uid'), role: val('role'), perms: perms }), 'Saqlandi')) await pages.admins();
    });
    on('[data-edit]', el => { const a = rows.find(x => String(x.user_id) === el.dataset.edit); $('#uid').value = a.user_id; $('#role').value = a.role; check(a.perms.split(',')); window.scrollTo(0, 0); });
    on('[data-del]', async el => { if (await ask('Admin o\'chirilsinmi?')) { await act(() => api('/api/admin/admins/' + el.dataset.del, 'DELETE'), 'O\'chirildi'); await pages.admins(); } });
  },
  async logs() {
    const rows = await api('/api/admin/logs');
    view().innerHTML = rows.map(l => `<div class="card"><b>${esc(l.action)}</b> <span class="muted">${l.admin_id} · ${date(l.created_at)}</span><div>${esc(l.details)}</div></div>`).join('') || '<div class="card muted">Bo\'sh.</div>';
  },
  async backup() {
    view().innerHTML = '<div class="card">Baza nusxasi bot orqali sizga fayl bo\'lib yuboriladi.<p><button class="primary" id="bk">Nusxa olish</button></p></div>';
    on('#bk', () => act(() => api('/api/admin/backup', 'POST', {}), 'Yuborildi'));
  },
};

async function thread(id) {
  const rows = await api('/api/admin/support/' + id);
  view().innerHTML = `<button id="back">← Orqaga</button><div class="chat">${rows.map(m => `<div class="msg ${m.from_admin ? 'mine' : 'their'}"><b>${m.from_admin ? 'Admin' : id}</b><div>${esc(m.body)}</div><small>${date(m.created_at)}</small></div>`).join('')}</div>
    <div class="card"><textarea id="answer" placeholder="Javob matni"></textarea><button class="primary" id="reply">Javob yuborish</button></div>`;
  on('#back', () => pages.support());
  on('#reply', async () => { if (await act(() => api('/api/admin/support/' + id, 'POST', { body: val('answer') }), 'Yuborildi')) await thread(id); });
}

async function profile(id) {
  const d = await api('/api/admin/users/' + id), u = d.user;
  view().innerHTML = `<button id="back">← Orqaga</button><div class="card"><b>${esc(u.first_name)}</b> ${u.username ? '@' + esc(u.username) : ''}<div class="muted">ID ${u.id} · ${date(u.created_at)}</div>
    <div>Balans: <b>${num(u.balance)}</b> · Referal: ${d.referrals.active}/${d.referrals.total} · Buyurtma: ${d.orders.length}</div></div>
    ${can('balance') ? '<div class="card"><input id="amt" type="number" placeholder="Miqdor"><input id="note" placeholder="Izoh"><button class="primary" data-sign="1">Qo\'shish</button> <button data-sign="-1">Ayirish</button></div>' : ''}
    ${can('block') ? `<div class="card"><button id="blk">${u.is_blocked ? 'Blokdan ochish' : '⛔ Bloklash'}</button></div>` : ''}
    <h2>Tarix</h2><div class="card">${d.history.map(t => `<div class="row"><span class="grow">${esc(t.note)}<div class="muted">${date(t.created_at)}</div></span><b>${num(t.amount)}</b></div>`).join('') || 'Bo\'sh.'}</div>`;
  on('#back', () => pages.users());
  const rid = uuid();
  on('[data-sign]', async el => {
    const amount = Math.abs(parseInt(val('amt'), 10)) * Number(el.dataset.sign);
    if (!amount) return toast('Miqdorni kiriting.');
    if (!(await ask(`${u.id} uchun ${amount} achko?`))) return;
    if (await act(() => api(`/api/admin/users/${u.id}/balance`, 'POST', { amount: amount, note: val('note'), request_id: rid }), 'Bajarildi')) await profile(id);
  });
  on('#blk', async () => { await act(() => api(`/api/admin/users/${u.id}/block`, 'POST', { blocked: !u.is_blocked }), 'Bajarildi'); await profile(id); });
}

function tabs() {
  $('#tabs').innerHTML = TABS.filter(t => can(t[2])).map(t => `<button data-t="${t[0]}" class="${t[0] === tab ? 'on' : ''}">${t[1]}</button>`).join('');
  on('[data-t]', async el => { tab = el.dataset.t; tabs(); view().innerHTML = '<div class="card">Yuklanmoqda...</div>'; await pages[tab](); });
}

(async () => {
  try {
    me = await api('/api/admin/me');
    const first = TABS.find(t => can(t[2]));
    if (!first) throw new Error('Sizga hali ruxsat berilmagan.');
    tab = first[0]; tabs(); await pages[tab]();
  } catch (e) { view().innerHTML = `<div class="card">${esc(e.message)}</div>`; }
})();
