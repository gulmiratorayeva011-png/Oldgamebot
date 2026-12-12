const TABS = [['home', '🏠', 'Asosiy'], ['games', '🎮', 'O\'yinlar'], ['top', '🏆', 'Reyting'], ['shop', '🛍', 'Do\'kon'], ['profile', '👤', 'Profil']];
let tab = new URLSearchParams(location.search).get('tab') || 'home';
if (!TABS.some(t => t[0] === tab)) tab = 'home';
let me = null, topMode = 'balance';

function nav() {
  $('#nav').innerHTML = TABS.map(t => `<button data-t="${t[0]}" class="${t[0] === tab ? 'on' : ''}"><span>${t[1]}</span>${t[2]}</button>`).join('');
  document.querySelectorAll('#nav button').forEach(b => { b.onclick = () => { tab = b.dataset.t; render(); }; });
}

const header = () => `<div class="card row">${avatar(me.user)}<div class="grow"><b>${esc(me.user.first_name)}</b>
  <div class="muted">ID: ${esc(me.user.id)}</div></div><b style="color:var(--green)">💰 ${num(me.user.balance)}</b></div>`;

function gameTiles(games) {
  return `<div class="grid">${games.map((g, i) => `<div class="card tile" data-g="${i}"><div class="ic">${esc(g.icon)}</div><b>${esc(g.title)}</b>
    <div class="muted">Rekord: ${num(g.best)}<br>Bugun: ${num(g.today)}/${num(g.daily_limit)}</div></div>`).join('')}</div>`;
}
function bindTiles(games) {
  document.querySelectorAll('[data-g]').forEach(el => { el.onclick = () => openGame(games[el.dataset.g], render); });
}

function locked() {
  return `<h2>Majburiy obuna</h2><div class="card">${me.channels.map(c => `<p><button data-url="${esc(c.url)}">📢 ${esc(c.title)}</button></p>`).join('')}
    <button class="primary" id="check">✅ Obuna bo'ldim</button></div>`;
}

const views = {
  async home() {
    const games = me.channels.length ? [] : await api('/api/games');
    return { html: header() + `<div class="card hero"><div class="muted">Achko balansi</div><div class="big">${num(me.user.balance)}</div>
      <div class="muted">Reytingda ${num(me.rank)}-o'rin</div></div>` + (me.channels.length ? locked() :
      `<div class="card"><b>🎁 Promokod</b><input id="code" placeholder="Kodni kiriting" maxlength="32"><button class="primary" id="redeem">Faollashtirish</button></div>
       <h2>O'yinlar</h2>${gameTiles(games)}`), bind() {
      bindTiles(games);
      const r = $('#redeem');
      if (r) r.onclick = async () => {
        try { const x = await api('/api/promo', 'POST', { code: $('#code').value }); toast(`+${num(x.reward)} achko!`); render(); }
        catch (e) { toast(e.message); }
      };
    } };
  },
  async games() {
    if (me.channels.length) return { html: header() + locked() };
    const games = await api('/api/games');
    return { html: header() + '<h2>O\'yinlar</h2>' + gameTiles(games), bind() { bindTiles(games); } };
  },
  async top() {
    const data = await api('/api/top');
    const rows = data[topMode].map((u, i) => `<div class="card row"><b style="width:30px">${i < 3 ? ['🥇', '🥈', '🥉'][i] : i + 1}</b>${avatar(u)}
      <span class="grow">${esc(u.first_name)}</span><b>${num(u.result)}</b></div>`).join('');
    return { html: `<div class="chips"><button data-m="balance" class="${topMode === 'balance' ? 'on' : ''}">TOP 100 achko</button>
      <button data-m="referrals" class="${topMode === 'referrals' ? 'on' : ''}">TOP 50 referal</button></div>${rows || '<div class="card muted">Hali hech kim yo\'q.</div>'}`,
      bind() { document.querySelectorAll('[data-m]').forEach(b => { b.onclick = () => { topMode = b.dataset.m; render(); }; }); } };
  },
  async shop() {
    const shop = await api('/api/shop');
    const names = { pending: 'Kutilmoqda', processing: 'Bajarilmoqda', done: 'Bajarildi', cancelled: 'Bekor qilindi' };
    const label = o => o.kind === 'stars' ? `${o.stars} Stars` : 'Premium 1 oy';
    return { html: header() + `<div class="card"><b>Kimga?</b><input id="uname" placeholder="@username" value="${me.user.username ? '@' + esc(me.user.username) : ''}">
      <div class="muted">1 Stars = 5 000 achko. Buyurtmani admin bajaradi.</div></div><h2>⭐ Telegram Stars</h2><div class="grid">
      ${shop.stars.map(p => `<div class="card tile" data-buy="stars" data-s="${p.stars}" data-p="${p.price}"><b>⭐ ${p.stars}</b><div class="muted">${num(p.price)} achko</div></div>`).join('')}</div>
      <h2>💎 Telegram Premium</h2><div class="card tile" data-buy="premium" data-s="0" data-p="${shop.premium.price}"><b>1 oylik Premium</b><div class="muted">${num(shop.premium.price)} achko</div></div>
      <h2>Buyurtmalarim</h2>${shop.orders.map(o => `<div class="card row"><span class="grow">#${o.id} · ${label(o)}<div class="muted">@${esc(o.target_username)} · ${date(o.created_at)}</div></span><span>${names[o.status]}</span></div>`).join('') || '<div class="card muted">Buyurtma yo\'q.</div>'}`,
      bind() {
        let busy = false;
        document.querySelectorAll('[data-buy]').forEach(el => { el.onclick = async () => {
          const username = $('#uname').value.trim();
          if (!username) return toast('Username kiriting.');
          if (me.user.balance < Number(el.dataset.p)) return toast('Achko yetarli emas.');
          if (busy || !(await ask(`${username} uchun ${num(el.dataset.p)} achkoga buyurtma berasizmi?`))) return;
          busy = true;
          try {
            await api('/api/orders', 'POST', { kind: el.dataset.buy, stars: Number(el.dataset.s), username: username, request_id: uuid() });
            toast('Buyurtma qabul qilindi!'); render();
          } catch (e) { toast(e.message); busy = false; }
        }; });
      } };
  },
  async profile() {
    const history = await api('/api/history');
    return { html: header() + `<div class="card">Username: ${me.user.username ? '@' + esc(me.user.username) : '—'}<br>O'rin: ${num(me.rank)}</div>
      <div class="card"><b>👥 Referal</b><div class="muted">Taklif qilingan: ${num(me.referrals.total)} · Tasdiqlangan: ${num(me.referrals.active)} · Ishlangan: ${num(me.referrals.earned)}</div>
      <input readonly value="${esc(me.referral_link)}" id="link"><button class="primary" id="share">Ulashish</button> <button id="copy">Nusxalash</button></div>
      ${me.is_admin ? '<div class="card"><button id="adm">⚙️ Admin panel</button></div>' : ''}
      <h2>Achkolar tarixi</h2><div class="card">${history.map(t => `<div class="row"><span class="grow">${esc(t.note)}<div class="muted">${date(t.created_at)}</div></span><b style="color:${t.amount > 0 ? 'var(--green)' : '#f87171'}">${t.amount > 0 ? '+' : ''}${num(t.amount)}</b></div>`).join('') || '<span class="muted">Hozircha bo\'sh.</span>'}</div>`,
      bind() {
        $('#copy').onclick = () => navigator.clipboard.writeText(me.referral_link).then(() => toast('Nusxalandi'), () => { $('#link').select(); toast('Havolani belgilab nusxalang.'); });
        $('#share').onclick = () => {
          const url = 'https://t.me/share/url?url=' + encodeURIComponent(me.referral_link);
          tg && tg.openTelegramLink ? tg.openTelegramLink(url) : window.open(url);
        };
        const a = $('#adm'); if (a) a.onclick = () => { location.href = '/admin/' + location.hash; };
      } };
  },
};

let renderSeq = 0;
async function render() {
  const seq = ++renderSeq;
  nav();
  try {
    me = await api('/api/me');
    const view = await views[tab]();
    if (seq !== renderSeq) return;
    $('#view').innerHTML = view.html;
    if (view.bind) view.bind();
    document.querySelectorAll('[data-url]').forEach(b => { b.onclick = () => tg && tg.openTelegramLink ? tg.openTelegramLink(b.dataset.url) : window.open(b.dataset.url); });
    const check = $('#check');
    if (check) check.onclick = async () => { await render(); if (me.channels.length) toast('Hali barcha kanallarga obuna bo\'lmadingiz.'); };
  } catch (e) {
    if (seq === renderSeq) $('#view').innerHTML = `<div class="card">${esc(e.message)}</div>`;
  }
}
render();
