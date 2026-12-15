const THEMES = [['emerald', 'Zumrad', '#16a34a', '#4ade80'], ['ocean', 'Okean', '#0369a1', '#22d3ee'], ['violet', 'Binafsha', '#6d28d9', '#c084fc'],
  ['sunset', 'Shafaq', '#e11d48', '#fb923c'], ['rose', 'Atirgul', '#be185d', '#f9a8d4'], ['gold', 'Oltin', '#b45309', '#fde047']];
const LANGS = [['uz', '🇺🇿 O\'zbekcha'], ['ru', '🇷🇺 Русский'], ['en', '🇬🇧 English']];
const TABS = [['home', '🏠', 'Asosiy'], ['games', '🎮', 'O\'yinlar'], ['top', '🏆', 'Reyting'], ['shop', '🛍', 'Do\'kon'], ['profile', '👤', 'Profil']];
// Ichki sahifalar va ular pastki menyuda qaysi bo'limga tegishli.
const SUB = { rewards: 'home', referral: 'profile', support: 'profile', guide: 'profile', settings: 'profile', buy: 'shop' };
let tab = new URLSearchParams(location.search).get('tab') || 'home';
let me = null, topMode = 'balance';

function go(next) { tab = next; window.scrollTo(0, 0); render(); }

function nav() {
  const active = SUB[tab] || tab;
  $('#nav').innerHTML = TABS.map(t => `<button data-t="${t[0]}" class="${t[0] === active ? 'on' : ''}"><span>${t[1]}</span>${T(t[2])}</button>`).join('');
  document.querySelectorAll('#nav button').forEach(b => { b.onclick = () => go(b.dataset.t); });
}

const header = () => `<div class="userbar">${avatar(me.user)}<div class="grow"><b>${esc(me.user.first_name)}</b>
  <div class="muted">ID: ${esc(me.user.id)}</div></div><button class="coins" data-go="buy">💰 ${num(me.user.balance)} <i>+</i></button></div>`;
const title = (icon, text) => `<div class="title"><button data-go="${SUB[tab]}">${T('← Orqaga')}</button><h2>${icon} ${esc(text)}</h2></div>`;
const empty = text => `<div class="card muted center">${text}</div>`;

function gameTiles(games) {
  return `<div class="grid">${games.map((g, i) => `<div class="card tile game-tile" data-g="${i}"><div class="ic">${esc(g.icon)}</div><b>${esc(T(g.title))}</b>
    <div class="muted">${T('Rekord')}: ${num(g.best)}</div><div class="bar"><i style="width:${Math.min(100, g.today / (g.daily_limit || 1) * 100)}%"></i></div>
    <div class="muted small">${T('Bugun')}: ${num(g.today)}/${num(g.daily_limit)}</div></div>`).join('')}</div>`;
}
function bindTiles(games) {
  document.querySelectorAll('[data-g]').forEach(el => { el.onclick = () => openGame(games[el.dataset.g], render); });
}

function locked() {
  return `<h2>${T('Majburiy obuna')}</h2><div class="card">${me.channels.map(c => `<p><button class="wide" data-url="${esc(c.url)}">📢 ${esc(c.title)}</button></p>`).join('')}
    <button class="primary wide" id="check">${T('✅ Obuna bo\'ldim')}</button></div>`;
}

const openUrl = url => (tg && tg.openTelegramLink ? tg.openTelegramLink(url) : window.open(url));
function copy(text) {
  const fail = () => toast(T('Belgilab nusxalang.'));
  navigator.clipboard ? navigator.clipboard.writeText(text).then(() => toast(T('Nusxalandi')), fail) : fail();
}
function historyNote(t) {
  const names = { referral: 'Referal bonusi', order: 'Buyurtma', refund: 'Qaytarildi', admin: 'Admin', topup: 'Achko xaridi', bonus: 'Kunlik bonus', task: 'Vazifa mukofoti' };
  return names[t.kind] ? T(names[t.kind]) : t.note;
}

const FX_NAMES = { aurora: 'Shafaq nuri', stars: 'Yulduzlar', bubbles: 'Pufakchalar', snow: 'Qor', off: 'O\'chirilgan' };
const levelBar = l => `<div class="level"><b>${l.icon} ${T(l.name)}</b><span>${num(l.total)}${l.next ? ' / ' + num(l.next) : ''}</span></div>
  <div class="bar"><i style="width:${l.percent}%"></i></div>`;

async function claim(path) {
  try {
    const r = await api(path, 'POST', {});
    FX.confetti(); toast(T('+{n} achko!', { n: num(r.reward) })); render();
  } catch (e) { toast(e.message); }
}

const views = {
  async home() {
    const games = me.channels.length ? [] : await api('/api/games');
    const rewards = me.channels.length ? null : await api('/api/rewards');
    const open = rewards ? rewards.tasks.filter(t => t.ready && !t.claimed).length + (rewards.bonus.claimed ? 0 : 1) : 0;
    const quick = [['buy', '💳', 'Sotib olish'], ['referral', '👥', 'Referal'], ['support', '🆘', 'Support'], ['guide', '📖', 'Qo\'llanma']];
    return { html: header() + `<div class="hero"><div class="label">${T('Achko balansi')}</div><div class="big">${num(me.user.balance)}</div>
      <div class="label">🏆 ${T('Reytingda {n}-o\'rin', { n: num(me.rank) })}</div>${levelBar(me.level)}<span class="orb a"></span><span class="orb b"></span></div>
      ${rewards ? `<div class="card row gold" data-go="rewards"><div class="gift small-gift">🎁</div><div class="grow"><b>${T('Bonus va vazifalar')}</b>
      <div class="muted">${rewards.bonus.claimed ? T('{n} kun ketma-ket', { n: rewards.bonus.streak }) : T('Bugungi bonus: +{n}', { n: rewards.bonus.amount })}</div></div>${open ? `<span class="dot">${open}</span>` : '›'}</div>` : ''}
      <div class="quick">${quick.map(q => `<button data-go="${q[0]}"><span>${q[1]}</span>${T(q[2])}</button>`).join('')}</div>` + (me.channels.length ? locked() :
      `<div class="card promo"><b>🎁 ${T('Promokod')}</b><div class="inline"><input id="code" placeholder="${T('Kodni kiriting')}" maxlength="32"><button class="primary" id="redeem">${T('Faollashtirish')}</button></div></div>
       <h2>${T('O\'yinlar')}</h2>${gameTiles(games)}`), bind() {
      bindTiles(games);
      const r = $('#redeem');
      if (r) r.onclick = async () => {
        try { const x = await api('/api/promo', 'POST', { code: $('#code').value }); toast(T('+{n} achko!', { n: num(x.reward) })); render(); }
        catch (e) { toast(e.message); }
      };
    } };
  },
  async rewards() {
    if (me.channels.length) return { html: title('🎁', T('Bonus va vazifalar')) + locked() };
    const r = await api('/api/rewards'), b = r.bonus;
    const days = b.amounts.map((a, i) => {
      const done = i < b.day || (i === b.day && b.claimed);
      return `<div class="day ${done ? 'done' : i === b.day ? 'today' : ''}">${T('{n}-kun', { n: i + 1 })}<b>${done ? '✅' : '🎁'}</b>+${a}</div>`;
    }).join('');
    return { html: title('🎁', T('Bonus va vazifalar')) + `<div class="card"><b>${T('Kunlik bonus')}</b><div class="muted">${T('Har kuni kiring, mukofot oshib boradi.')}</div>
      <div class="days">${days}</div><button class="primary wide" id="bonus" ${b.claimed ? 'disabled' : ''}>${b.claimed ? T('✅ Bugun olindi') : T('Olish: +{n}', { n: b.amount })}</button></div>
      <h2>${T('Kunlik vazifalar')}</h2>` + r.tasks.map(t => `<div class="card row"><div class="grow"><b>${T(t.title)}</b><div class="bar"><i style="width:${t.progress / t.target * 100}%"></i></div>
      <div class="muted">${t.progress}/${t.target}</div></div>${t.claimed ? '✅' : `<button class="${t.ready ? 'primary' : ''}" data-task="${t.key}" ${t.ready ? '' : 'disabled'}>+${t.reward}</button>`}</div>`).join(''),
      bind() {
        $('#bonus').onclick = () => claim('/api/rewards/bonus');
        document.querySelectorAll('[data-task]').forEach(el => { el.onclick = () => claim('/api/rewards/tasks/' + el.dataset.task); });
      } };
  },
  async games() {
    if (me.channels.length) return { html: header() + locked() };
    const games = await api('/api/games');
    return { html: header() + `<h2>${T('O\'yinlar')}</h2>` + gameTiles(games), bind() { bindTiles(games); } };
  },
  async top() {
    const list = (await api('/api/top'))[topMode];
    const podium = [1, 0, 2].filter(i => list[i]).map(i => `<div class="place p${i + 1}">${avatar(list[i])}<b>${esc(list[i].first_name)}</b>
      <div class="muted">${num(list[i].result)}</div><div class="step">${['🥇', '🥈', '🥉'][i]}</div></div>`).join('');
    const rows = list.slice(3).map((u, i) => `<div class="card row"><b class="pos">${i + 4}</b>${avatar(u)}<span class="grow">${esc(u.first_name)}</span><b>${num(u.result)}</b></div>`).join('');
    return { html: `<div class="seg"><button data-m="balance" class="${topMode === 'balance' ? 'on' : ''}">${T('TOP 100 achko')}</button>
      <button data-m="referrals" class="${topMode === 'referrals' ? 'on' : ''}">${T('TOP 50 referal')}</button></div>
      ${list.length ? `<div class="podium">${podium}</div>${rows}` : empty(T('Hali hech kim yo\'q.'))}`,
      bind() { document.querySelectorAll('[data-m]').forEach(b => { b.onclick = () => { topMode = b.dataset.m; render(); }; }); } };
  },
  async shop() {
    const shop = await api('/api/shop');
    const names = { pending: 'Yangi', processing: 'Kutilmoqda', done: 'Bajarildi', cancelled: 'Rad etildi' };
    const label = o => o.kind === 'stars' ? `${o.stars} Stars` : T('Premium 1 oy');
    return { html: header() + `<div class="seg"><button class="on">${T('Stars va Premium')}</button><button data-go="buy">${T('Achko olish')}</button></div>
      <div class="card"><b>${T('Kimga?')}</b><input id="uname" placeholder="@username" value="${me.user.username ? '@' + esc(me.user.username) : ''}">
      <div class="muted">${T('1 Stars = 5 000 achko. Buyurtmani admin bajaradi.')}</div></div><h2>⭐ Telegram Stars</h2><div class="grid">
      ${shop.stars.map(p => `<div class="card tile pack" data-buy="stars" data-s="${p.stars}" data-p="${p.price}"><b>⭐ ${p.stars}</b><div class="price">${num(p.price)}</div></div>`).join('')}</div>
      <h2>💎 Telegram Premium</h2><div class="hero tile" data-buy="premium" data-s="0" data-p="${shop.premium.price}"><div class="mid">💎 ${T('1 oylik Premium')}</div><div class="label">${num(shop.premium.price)} ${T('achko')}</div><span class="orb a"></span></div>
      <h2>${T('Buyurtmalarim')}</h2>${shop.orders.map(o => `<div class="card row"><span class="grow">#${o.id} · ${label(o)}<div class="muted">@${esc(o.target_username)} · ${date(o.created_at)}</div></span><span class="badge ${o.status}">${T(names[o.status])}</span></div>`).join('') || empty(T('Buyurtma yo\'q.'))}`,
      bind() {
        let busy = false;
        document.querySelectorAll('[data-buy]').forEach(el => { el.onclick = async () => {
          const username = $('#uname').value.trim();
          if (!username) return toast(T('Username kiriting.'));
          if (me.user.balance < Number(el.dataset.p)) return toast(T('Achko yetarli emas.'));
          if (busy || !(await ask(T('{user} uchun {n} achkoga buyurtma berasizmi?', { user: username, n: num(el.dataset.p) })))) return;
          busy = true;
          try {
            await api('/api/orders', 'POST', { kind: el.dataset.buy, stars: Number(el.dataset.s), username: username, request_id: uuid() });
            toast(T('Buyurtma qabul qilindi!')); render();
          } catch (e) { toast(e.message); busy = false; }
        }; });
      } };
  },
  async buy() {
    if (me.channels.length) return { html: title('💳', T('Achko sotib olish')) + locked() };
    const info = await api('/api/topups');
    const names = { waiting: 'Chek kutilmoqda', review: 'Tekshirilmoqda', approved: 'Tasdiqlandi', rejected: 'Rad etildi' };
    return { html: title('💳', T('Achko sotib olish')) + `<div class="card muted">${T('Paketni tanlang, ko\'rsatilgan kartaga to\'lang va chek rasmini botga yuboring.')}</div>
      <div id="pay"></div><div class="grid">${info.packs.map(p => `<div class="card tile pack" data-pack="${p.amount}" data-price="${p.price}"><div class="ic">💰</div><b>${num(p.amount)}</b>
      <div class="price">${T('{n} so\'m', { n: num(p.price) })}</div></div>`).join('')}</div>
      <h2>${T('To\'lovlarim')}</h2>${info.items.map(t => `<div class="card row"><span class="grow">#${t.id} · ${num(t.amount)} ${T('achko')}<div class="muted">${T('{n} so\'m', { n: num(t.price) })} · ${date(t.created_at)}</div></span><span class="badge ${t.status}">${T(names[t.status])}</span></div>`).join('') || empty(T('To\'lov yo\'q.'))}`,
      bind() {
        let busy = false;
        document.querySelectorAll('[data-pack]').forEach(el => { el.onclick = async () => {
          if (busy || !(await ask(T('{amount} achko uchun {price} so\'mlik to\'lov yaratilsinmi?', { amount: num(el.dataset.pack), price: num(el.dataset.price) })))) return;
          busy = true;
          try {
            const p = await api('/api/topups', 'POST', { amount: Number(el.dataset.pack) });
            $('#pay').innerHTML = `<div class="card pay"><b>${T('To\'lov #{id}', { id: p.id })} — ${T('{n} so\'m', { n: num(p.price) })}</b><div class="muted">${T('Kartaga o\'tkazing')}</div>
              <div class="cardno">${esc(p.card.replace(/(\d{4})(?=\d)/g, '$1 '))}</div><div class="muted">${esc(p.holder)}</div><button id="copyCard">${T('Nusxalash')}</button>
              <p>${T('So\'ng chek skrinshotini botga rasm qilib yuboring.')}</p><button class="primary wide" id="openBot">${T('Botni ochish')}</button></div>`;
            $('#copyCard').onclick = () => copy(p.card);
            $('#openBot').onclick = () => { openUrl(me.bot_link); if (tg && tg.close) tg.close(); };
            window.scrollTo(0, 0);
          } catch (e) { toast(e.message); }
          busy = false;
        }; });
      } };
  },
  async referral() {
    const r = me.referrals;
    return { html: title('👥', T('Referal')) + `<div class="hero ref"><div class="gift">🎁</div><div class="mid">${T('Do\'stlarni taklif qiling')}</div>
      <div class="big">+${num(me.referral_reward)}</div><div class="label">${T('achko')} · ${T('har bir yangi do\'st uchun')}</div><span class="orb a"></span><span class="orb b"></span></div>
      <div class="stats3"><div class="card"><b>${num(r.total)}</b>${T('Taklif qilingan')}</div><div class="card"><b>${num(r.active)}</b>${T('Tasdiqlangan')}</div><div class="card"><b>${num(r.earned)}</b>${T('Ishlangan')}</div></div>
      <div class="card steps">${['Havolani ulashing', 'Do\'stingiz botga kiradi', 'Sizga achko qo\'shiladi'].map((s, i) => `<div class="row"><i>${i + 1}</i><span>${T(s)}</span></div>`).join('')}</div>
      <div class="card"><div class="link">${esc(me.referral_link)}</div><div class="inline"><button class="primary grow" id="share">${T('📤 Ulashish')}</button><button id="copy">${T('Nusxalash')}</button></div></div>`,
      bind() {
        $('#copy').onclick = () => copy(me.referral_link);
        $('#share').onclick = () => openUrl('https://t.me/share/url?url=' + encodeURIComponent(me.referral_link));
      } };
  },
  async support() {
    const rows = await api('/api/support');
    return { html: title('🆘', T('Support')) + `<div class="card muted">${T('Savolingizni yozing, admin javob beradi.')}</div>
      <div class="chat">${rows.map(m => `<div class="msg ${m.from_admin ? 'their' : 'mine'}"><b>${m.from_admin ? T('Support') : T('Siz')}</b><div>${esc(m.body)}</div><small>${date(m.created_at)}</small></div>`).join('')}</div>
      <div class="card"><textarea id="msg" maxlength="2000" placeholder="${T('Xabar matni')}"></textarea><button class="primary wide" id="sendMsg">${T('Yuborish')}</button></div>`,
      bind() {
        $('#sendMsg').onclick = async () => {
          $('#sendMsg').disabled = true;
          try { await api('/api/support', 'POST', { body: $('#msg').value }); toast(T('Yuborildi')); render(); }
          catch (e) { toast(e.message); $('#sendMsg').disabled = false; }
        };
      } };
  },
  async guide() {
    const items = [['💰', 'Achko yig\'ish', 'O\'yin o\'ynang, do\'st taklif qiling yoki promokod kiriting.'],
      ['🎮', 'O\'yinlar', 'Ilovada 14 ta o\'yin, chatda 2048, Minalar va X-O. Har birida kunlik limit bor.'],
      ['💳', 'Achko sotib olish', 'Paket tanlang, kartaga to\'lang, chek rasmini botga yuboring. Admin tasdiqlaydi.'],
      ['🛍', 'Do\'kon', 'Stars yoki Premium tanlang va username yozing. Admin bajargach xabar keladi.'],
      ['👥', 'Referal', 'Havolangizni ulashing, yangi do\'st uchun achko olasiz.'],
      ['🆘', 'Support', 'Savol bo\'lsa Support bo\'limiga yozing.']];
    return { html: title('📖', T('Qo\'llanma')) + items.map((x, i) => `<div class="card row guide"><div class="num">${x[0]}</div><div class="grow"><b>${i + 1}. ${T(x[1])}</b><div class="muted">${T(x[2])}</div></div></div>`).join('') };
  },
  async settings() {
    return { html: title('⚙️', T('Til va rang')) + `<h2>${T('Til')}</h2><div class="card">${LANGS.map(l => `<button class="wide choice ${l[0] === LANG ? 'on' : ''}" data-lang="${l[0]}">${l[1]}</button>`).join('')}</div>
      <h2>${T('Rang')}</h2><div class="grid">${THEMES.map(t => `<button class="swatch ${t[0] === me.user.theme ? 'on' : ''}" data-theme-pick="${t[0]}" style="background:linear-gradient(135deg,${t[2]},${t[3]})">${t[0] === me.user.theme ? '✓ ' : ''}${T(t[1])}</button>`).join('')}</div>
      <h2>${T('Fon effekti')}</h2><div class="chips">${FX.KINDS.map(k => `<button class="${k === FX.kind ? 'on' : ''}" data-fx="${k}">${T(FX_NAMES[k])}</button>`).join('')}</div>`,
      bind() {
        document.querySelectorAll('[data-fx]').forEach(b => { b.onclick = () => { FX.set(b.dataset.fx); render(); }; });
        document.querySelectorAll('[data-theme-pick]').forEach(b => { b.onclick = () => save({ theme: b.dataset.themePick }); });
      } };
  },
  async profile() {
    const history = await api('/api/history');
    const menu = [['referral', '👥', 'Referal'], ['buy', '💳', 'Achko sotib olish'], ['support', '🆘', 'Support'], ['guide', '📖', 'Qo\'llanma'], ['settings', '🎨', 'Til va rang']];
    return { html: `<div class="hero profile">${avatar(me.user)}<div class="mid">${esc(me.user.first_name)}</div>
      <div class="label">${me.user.username ? '@' + esc(me.user.username) + ' · ' : ''}ID ${esc(me.user.id)}</div>${levelBar(me.level)}<span class="orb a"></span><span class="orb b"></span></div>
      <div class="stats3"><div class="card"><b>${num(me.user.balance)}</b>${T('Balans')}</div><div class="card"><b>${num(me.rank)}</b>${T('O\'rin')}</div><div class="card"><b>${num(me.referrals.active)}</b>${T('Referal')}</div></div>
      <div class="card menu">${menu.map(m => `<button data-go="${m[0]}"><span>${m[1]}</span><span class="grow">${T(m[2])}</span>›</button>`).join('')}
      ${me.is_admin ? `<button id="adm"><span class="grow">${T('⚙️ Admin panel')}</span>›</button>` : ''}</div>
      <h2>${T('Achkolar tarixi')}</h2><div class="card">${history.map(t => `<div class="row line"><span class="grow">${esc(historyNote(t))}<div class="muted">${date(t.created_at)}</div></span><b class="${t.amount > 0 ? 'plus' : 'minus'}">${t.amount > 0 ? '+' : ''}${num(t.amount)}</b></div>`).join('') || `<span class="muted">${T('Hozircha bo\'sh.')}</span>`}</div>`,
      bind() { const a = $('#adm'); if (a) a.onclick = () => { location.href = '/admin/' + location.hash; }; } };
  },
};

async function save(prefs) {
  try { await api('/api/prefs', 'POST', prefs); } catch (e) { return toast(e.message); }
  render();
}

function appearance() {
  LANG = me.user.lang || 'uz';
  document.documentElement.lang = LANG;
  document.documentElement.dataset.theme = me.user.theme;
  FX.apply();
  const color = getComputedStyle(document.documentElement).getPropertyValue('--bg').trim();
  if (tg && tg.isVersionAtLeast && tg.isVersionAtLeast('6.1')) { tg.setHeaderColor(color); tg.setBackgroundColor(color); }
}

function languageScreen() {
  $('#nav').innerHTML = '';
  $('#view').innerHTML = `<div class="hero center"><div class="gift">🌍</div><div class="mid">Tilni tanlang<br>Выберите язык<br>Choose a language</div><span class="orb a"></span></div>
    <div class="card">${LANGS.map(l => `<button class="wide choice" data-lang="${l[0]}">${l[1]}</button>`).join('')}</div>`;
  document.querySelectorAll('[data-lang]').forEach(b => { b.onclick = () => save({ lang: b.dataset.lang }); });
}

let renderSeq = 0;
async function render() {
  const seq = ++renderSeq;
  if (!views[tab]) tab = 'home';
  try {
    me = await api('/api/me');
    if (seq !== renderSeq) return;
    appearance();
    if (!me.user.lang) return languageScreen();
    nav();
    const view = await views[tab]();
    if (seq !== renderSeq) return;
    $('#view').innerHTML = view.html;
    if (view.bind) view.bind();
    document.querySelectorAll('[data-go]').forEach(b => { b.onclick = () => go(b.dataset.go); });
    document.querySelectorAll('[data-lang]').forEach(b => { b.onclick = () => save({ lang: b.dataset.lang }); });
    document.querySelectorAll('[data-url]').forEach(b => { b.onclick = () => openUrl(b.dataset.url); });
    const check = $('#check');
    if (check) check.onclick = async () => { await render(); if (me.channels.length) toast(T('Hali barcha kanallarga obuna bo\'lmadingiz.')); };
  } catch (e) {
    if (seq === renderSeq) $('#view').innerHTML = `<div class="card">${esc(e.message)}</div>`;
  }
}
render();
