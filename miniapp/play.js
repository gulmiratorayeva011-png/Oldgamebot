/* O'yin ekrani. Har bir bosish yozib boriladi va server o'yinni qaytadan hisoblaydi. */
const Sound = (() => {
  let ctx = null, on = true;
  try { on = localStorage.getItem('sound') !== '0'; } catch (e) {}
  const F = { jump: 420, point: 880, over: 140 };
  return {
    get on() { return on; },
    toggle() { on = !on; try { localStorage.setItem('sound', on ? '1' : '0'); } catch (e) {} },
    play(name) {
      if (!on || !F[name]) return;
      try {
        ctx = ctx || new (window.AudioContext || window.webkitAudioContext)();
        ctx.resume();
        const o = ctx.createOscillator(), g = ctx.createGain();
        o.type = 'square'; o.frequency.value = F[name];
        g.gain.setValueAtTime(0.06, ctx.currentTime); g.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.15);
        o.connect(g); g.connect(ctx.destination); o.start(); o.stop(ctx.currentTime + 0.16);
      } catch (e) {}
    },
  };
})();

const PADS = {
  tetris: [['◀', 1], ['⟳', 5], ['▶', 2], ['▼', 4], ['⤓', 6]],
  snake: [['◀', 1], ['▲', 3], ['▼', 4], ['▶', 2]],
  '2048': [['◀', 1], ['▲', 3], ['▼', 4], ['▶', 2]],
  racer: [['◀', 1], ['▶', 2]],
};
const DRAG = ['pong', 'breakout', 'galaxy', 'jumper'];   // barmoq bilan suriladigan o'yinlar
const MAX_LOG = 59000, MAX_TICKS = 60 * 60 * 30;

function openGame(info, onClose) {
  const slug = info.slug, G = window.GameEngines;
  G.t = T;
  let game = G[slug](1), session = null, running = false, busy = false, log = [], ticks = 0, queue = [], paddle = null,
    lastPaddle = null, raf = 0, last = 0, acc = 0, best = info.best;

  FX.clear();
  $('#overlay').innerHTML = `<div class="game"><div class="wrap">
    <div class="row"><button id="gBack">${T('← Orqaga')}</button><b class="grow">${esc(info.icon)} ${esc(T(info.title))}</b>
    <button id="gSound"></button></div>
    <div class="muted" style="margin-top:8px">🏆 ${T('Rekord')}: <b id="gBest">${num(best)}</b> · ${T('{size} natija = {reward} achko · kunlik limit {limit}', { size: num(info.unit_size), reward: num(info.unit_reward), limit: num(info.daily_limit) })}</div>
    <canvas id="gCanvas" width="360" height="540"></canvas>
    <div class="pad" id="gPad">${(PADS[slug] || []).map(p => `<button data-k="${p[1]}">${p[0]}</button>`).join('')}</div>
    <div class="pad"><button class="primary" id="gStart">${T('▶ Boshlash')}</button><button id="gEnd" disabled>${T('⏹ Yakunlash')}</button></div>
    <div class="card" id="gResult">${T('Natija bu yerda ko\'rinadi.')}</div>
    <h2>${T('O\'yin tarixi')}</h2><div id="gHistory" class="card muted">...</div>
  </div></div>`;

  const canvas = $('#gCanvas'), c = canvas.getContext('2d');
  const paint = () => game.draw(c);
  const soundLabel = () => { $('#gSound').textContent = Sound.on ? '🔊' : '🔇'; };
  soundLabel(); paint();

  async function history() {
    try {
      const rows = await api(`/api/games/${slug}/history`);
      const el = $('#gHistory');
      if (el) el.innerHTML = rows.map(r => `<div class="row"><span class="grow">${date(r.created_at)}</span><span>${num(r.score)}</span><b>+${num(r.reward)}</b></div>`).join('') || T('Hali o\'ynalmagan.');
    } catch (e) { toast(e.message); }
  }

  function input(code) { if (running && queue.length < 6) queue.push(code); }

  function step() {
    const now = queue.splice(0, 6);
    if (paddle !== null && paddle !== lastPaddle) { now.push(100 + paddle); lastPaddle = paddle; }
    for (const code of now) log.push([ticks, code]);
    game.step(now); ticks++;
    for (const e of game.events) Sound.play(e);
  }

  function frame(t) {
    if (!running) return;
    acc += Math.min(100, t - last); last = t;
    while (acc >= 1000 / 60 && !game.over) {
      step(); acc -= 1000 / 60;
      if (log.length >= MAX_LOG || ticks >= MAX_TICKS) break;
    }
    paint();
    if (game.over || log.length >= MAX_LOG || ticks >= MAX_TICKS) finish();
    else raf = requestAnimationFrame(frame);
  }

  async function start() {
    if (busy) return;
    busy = true; running = false; cancelAnimationFrame(raf); $('#gStart').disabled = true;
    try {
      const s = await api(`/api/games/${slug}/start`, 'POST', {});
      session = s.session; game = G[slug](s.seed);
      log = []; ticks = 0; queue = []; paddle = null; lastPaddle = null; acc = 0; last = performance.now();
      running = true;
      $('#gStart').textContent = T('↻ Qayta boshlash'); $('#gEnd').disabled = false;
      $('#gResult').textContent = T('O\'yin ketmoqda...');
      raf = requestAnimationFrame(frame);
    } catch (e) { toast(e.message); }
    busy = false;
    if ($('#gStart')) $('#gStart').disabled = false;
  }

  async function finish() {
    running = false; cancelAnimationFrame(raf);
    const box = $('#gResult');
    if (!session || !box) return;
    $('#gEnd').disabled = true; $('#gStart').disabled = true;
    box.textContent = T('Natija tekshirilmoqda...');
    try {
      const r = await api(`/api/sessions/${session}/finish`, 'POST', { ticks: ticks, inputs: log });
      session = null; best = r.best; $('#gBest').textContent = num(best);
      box.innerHTML = `<b>${T('Natija')}: ${num(r.score)}</b><br>${T('Mukofot')}: +${num(r.reward)} ${T('achko')}<br>${T('Balans')}: ${num(r.balance)}${r.limit_reached ? `<br><span class="muted">${T('Kunlik limitga yetildi.')}</span>` : ''}`;
      history();
      if (r.reward > 0) FX.confetti();
    } catch (e) {
      box.innerHTML = `${esc(e.message)}<br><button id="gRetry">${T('Qayta yuborish')}</button>`;
      $('#gRetry').onclick = finish;
    }
    $('#gStart').disabled = false;
  }

  const pointer = e => {
    const r = canvas.getBoundingClientRect();
    return [(e.clientX - r.left) * 360 / r.width, (e.clientY - r.top) * 540 / r.height];
  };
  const movePaddle = x => { paddle = Math.max(0, Math.min(360, Math.round(x / 4) * 4)); };
  const slice = (x, y) => {
    const q = (v, max) => Math.floor(Math.max(0, Math.min(max, v)) / 4);
    if (!running) return;
    const code = 1000 + q(x, 360) * 1000 + q(y, 540);
    if (queue.length) queue[queue.length - 1] = code; else queue.push(code);   // kadrga bitta nuqta
  };
  let down = null;
  canvas.onpointerdown = e => {
    e.preventDefault();
    const [x, y] = pointer(e); down = [x, y];
    if (slug === 'flappy' || slug === 'stack' || slug === 'knife') input(5);
    else if (slug === 'racer') input(x < 180 ? 1 : 2);
    else if (slug === 'memory') { const k = game.cardAt(x, y); if (k >= 0) input(100 + k); }
    else if (slug === 'mole') { const k = game.holeAt(x, y); if (k >= 0) input(100 + k); }
    else if (slug === 'ninja') slice(x, y);
    else if (DRAG.includes(slug)) movePaddle(x);
  };
  canvas.onpointermove = e => {
    if (!down) return;
    if (DRAG.includes(slug)) movePaddle(pointer(e)[0]);
    else if (slug === 'ninja') slice(...pointer(e));
  };
  canvas.onpointercancel = () => { down = null; };
  canvas.onpointerup = e => {
    if (!down) return;
    const [x, y] = pointer(e), dx = x - down[0], dy = y - down[1]; down = null;
    if (slug === 'racer' || slug === 'ninja') return;
    if (PADS[slug] && Math.max(Math.abs(dx), Math.abs(dy)) > 25) input(Math.abs(dx) > Math.abs(dy) ? (dx < 0 ? 1 : 2) : (dy < 0 ? 3 : 4));
    else if (slug === 'tetris') input(5);
  };
  const keys = { ArrowLeft: 1, ArrowRight: 2, ArrowUp: 3, ArrowDown: 4, ' ': slug === 'tetris' ? 6 : 5 };
  const onKey = e => { if (keys[e.key]) { e.preventDefault(); input(keys[e.key]); } };
  document.addEventListener('keydown', onKey);
  document.querySelectorAll('#gPad button').forEach(b => { b.onpointerdown = e => { e.preventDefault(); input(Number(b.dataset.k)); }; });
  $('#gStart').onclick = start;
  $('#gEnd').onclick = finish;
  $('#gSound').onclick = () => { Sound.toggle(); soundLabel(); };
  $('#gBack').onclick = async () => {
    if (running && !(await ask(T('O\'yin saqlanmaydi. Chiqasizmi?')))) return;
    running = false; cancelAnimationFrame(raf); document.removeEventListener('keydown', onKey);
    $('#overlay').innerHTML = ''; onClose();
  };
  history();
}
