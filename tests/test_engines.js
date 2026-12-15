'use strict';
const assert = require('assert');
const replay = require('../games/verify.js');
const play = require('./bots.js');

for (const slug of ['tetris', 'flappy', 'snake', '2048', 'pong', 'breakout', 'memory', 'galaxy', 'racer', 'jumper', 'stack', 'ninja', 'knife', 'mole']) {
  let best = 0, games = 0;
  for (let seed = 1; seed <= 15; seed++) {
    const run = play(slug, seed, 20000);
    const check = replay(JSON.parse(JSON.stringify(run)));
    assert.strictEqual(check.score, run.score, slug + ' score ' + seed);
    assert.strictEqual(check.ticks, run.ticks, slug + ' ticks ' + seed);
    best = Math.max(best, run.score); games++;
  }
  assert(best > 0, slug + ' never scored');
  console.log(`OK ${slug.padEnd(8)} ${games} o'yin qayta hisoblandi, eng yuqori natija ${best}`);
}
assert.throws(() => replay({ game: 'constructor', seed: 1, ticks: 1, inputs: [] }));
assert.throws(() => replay({ game: 'snake', seed: 1, ticks: 1e9, inputs: [] }));
assert.throws(() => replay({ game: 'snake', seed: 1, ticks: 10, inputs: [[5, 1], [2, 1]] }));
console.log('OK noto\'g\'ri ma\'lumotlar rad etildi');
