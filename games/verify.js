// Server tekshiruvi: o'yinni seed va bosishlar tarixi bo'yicha qaytadan o'ynaydi.
// stdin: {"game","seed","ticks","inputs":[[tick,kod],...]}  stdout: {"score","ticks","over"}
'use strict';
const path = require('path');
const dir = path.join(__dirname, 'engines');
for (const f of ['common', 'flappy', 'snake', 'tetris', 'g2048', 'pong', 'breakout', 'memory', 'galaxy', 'racer', 'jumper', 'stack', 'ninja', 'knife', 'mole']) require(path.join(dir, f + '.js'));
const MAX_TICKS = 60 * 60 * 30, MAX_INPUTS = 60000;

function replay(d) {
  const G = globalThis.GameEngines;
  if (!Object.prototype.hasOwnProperty.call(G, d.game) || typeof G[d.game] !== 'function') throw new Error('game');
  if (!Number.isInteger(d.ticks) || d.ticks < 0 || d.ticks > MAX_TICKS) throw new Error('ticks');
  if (!Array.isArray(d.inputs) || d.inputs.length > MAX_INPUTS) throw new Error('inputs');
  let prev = 0;
  for (const e of d.inputs) {
    if (!Array.isArray(e) || !Number.isInteger(e[0]) || !Number.isInteger(e[1]) || e[0] < prev || e[0] >= d.ticks) throw new Error('input');
    prev = e[0];
  }
  const game = G[d.game](d.seed);
  let i = 0, t = 0;
  for (; t < d.ticks && !game.over; t++) {
    const now = [];
    while (i < d.inputs.length && d.inputs[i][0] === t) now.push(d.inputs[i++][1]);
    if (now.length > 8) throw new Error('too many inputs');
    game.step(now);
  }
  return { score: game.score, ticks: t, over: game.over, cells: game.cells ? game.cells() : null };
}
module.exports = replay;

if (require.main === module) {
  let raw = '';
  process.stdin.on('data', c => { raw += c; if (raw.length > 2e6) process.exit(2); });
  process.stdin.on('end', () => {
    try { process.stdout.write(JSON.stringify(replay(JSON.parse(raw)))); }
    catch (e) { process.stderr.write(String(e.message)); process.exit(1); }
  });
}
