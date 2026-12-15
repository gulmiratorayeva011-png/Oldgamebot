// Sinov uchun avtomatik "o'yinchi"lar: o'yinni o'ynab, bosishlar tarixini qaytaradi.
'use strict';
require('../games/verify.js');
const G = globalThis.GameEngines;

function policy(slug, g, t, r) {
  if (slug === 'flappy') {
    // Keyingi quvur oralig'ining pastki qismida ushlab turadi.
    const p = g.pipes.find(p => p.x + 62 >= 77);
    return (!g.started || (g.y > p.top + 98 && g.v > 0)) ? [5] : [];
  }
  if (slug === 'pong' || slug === 'breakout') return [100 + Math.round(Math.max(0, Math.min(360, g.ball()[0] + 25 * Math.sin(t / 37))))];
  if (slug === 'memory') return t % 25 === 0 ? [100 + Math.floor(r() * 16)] : [];
  if (slug === 'galaxy') { const e = g.target(); return [100 + Math.round(e === null ? 180 : e)]; }
  if (slug === 'jumper') return [100 + Math.round(g.target())];
  if (slug === 'knife') return g.safe() ? [5] : [];
  if (slug === 'mole') { const m = g.moles(); return t % 12 === 0 && m.length ? [100 + m[0]] : []; }
  if (slug === 'ninja') {
    const f = g.items().find(f => !g.bombs().some(b => Math.abs(b.x - f.x) < 80 && Math.abs(b.y - f.y) < 80));
    if (!f || t % 9 > 1) return [];
    const x = Math.max(0, Math.min(360, f.x + (t % 9 ? 34 : -34))), y = Math.max(0, f.y);
    return [1000 + Math.floor(x / 4) * 1000 + Math.floor(y / 4)];
  }
  if (slug === 'racer') { const d = g.advice(); return d && t % 4 === 0 ? [d] : []; }
  if (slug === 'stack') return g.aligned() && t % 3 === 0 ? [5] : [];
  return t % 7 === 0 ? [1 + Math.floor(r() * (slug === 'tetris' ? 6 : 4))] : [];
}

// Tetris: har bir shakl uchun eng yaxshi joyni nusxa o'yinda sinab tanlaydi.
function tetrisPlan(slug, seed, log, t) {
  let best = null;
  for (let rot = 0; rot < 4; rot++) for (let dx = -5; dx <= 5; dx++) {
    const g = G[slug](seed);
    let i = 0;
    for (let k = 0; k < t; k++) { const now = []; while (i < log.length && log[i][0] === k) now.push(log[i++][1]); g.step(now); }
    const plan = [...Array(rot).fill(5), ...Array(Math.abs(dx)).fill(dx < 0 ? 1 : 2), 6];
    const before = g.score;
    g.step(plan.slice(0, 8));
    const b = g.board();
    let holes = 0, height = 0;
    for (let x = 0; x < 10; x++) {
      let top = 20;
      for (let y = 0; y < 20; y++) { if (b[y][x]) { if (top === 20) top = y; } else if (top < 20) holes++; }
      height += 20 - top;
    }
    const value = (g.score - before) - holes * 80 - height * 8 - (g.over ? 1e6 : 0);
    if (plan.length <= 8 && (!best || value > best.value)) best = { value, plan };
  }
  return best.plan;
}

function play(slug, seed, maxTicks) {
  if (slug === 'tetris') {
    const g = G[slug](seed), inputs = [];
    let t = 0;
    for (; t < Math.min(maxTicks, 600) && !g.over; t++) {
      const now = t % 10 === 0 ? tetrisPlan(slug, seed, inputs, t) : [];
      for (const c of now) inputs.push([t, c]);
      g.step(now);
    }
    return { game: slug, seed: seed, ticks: t, inputs: inputs, score: g.score, over: g.over };
  }
  const g = G[slug](seed), r = G.rng(seed + 7), inputs = [];
  let t = 0, last = null;
  for (; t < maxTicks && !g.over; t++) {
    let now = policy(slug, g, t, r);
    if (slug === 'pong' || slug === 'breakout' || slug === 'galaxy' || slug === 'jumper') { if (now[0] === last) now = []; else last = now[0]; }
    for (const c of now) inputs.push([t, c]);
    g.step(now);
  }
  return { game: slug, seed: seed, ticks: t, inputs: inputs, score: g.score, over: g.over };
}
module.exports = play;
if (require.main === module) process.stdout.write(JSON.stringify(play(process.argv[2], Number(process.argv[3]), Number(process.argv[4]))));
