(function (root) {
  const G = root.GameEngines;
  const LIMIT = 60 * 90, ICONS = ['🍎','🚀','🐱','⚽','🎸','🌵','💎','🦊'];
  G.memory = function (seed) {
    const rnd = G.rng(seed);
    const s = { score: 0, over: false, tick: 0, moves: 0, events: [] };
    const cards = [0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7];
    for (let i = 15; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); const t = cards[i]; cards[i] = cards[j]; cards[j] = t; }
    const found = new Array(16).fill(false);
    let open = [], hide = 0;
    s.step = function (inputs) {
      s.events = [];
      if (s.over) return;
      s.tick++;
      if (hide > 0 && --hide === 0) open = [];
      for (const i of inputs) {
        const k = i - 100;
        if (k < 0 || k > 15 || found[k] || open.indexOf(k) >= 0 || open.length >= 2) continue;
        open.push(k); s.events.push('jump');
        if (open.length === 2) {
          s.moves++;
          if (cards[open[0]] === cards[open[1]]) {
            found[open[0]] = found[open[1]] = true; open = []; s.score++; s.events.push('point');
          } else hide = 40;
        }
      }
      if (s.score === 8 || s.tick >= LIMIT) { s.over = true; s.events.push('over'); }
    };
    s.peek = k => cards[k];
    s.cardAt = (x, y) => {
      const c = Math.floor((x - 14) / 84), r = Math.floor((y - 100) / 94);
      return c >= 0 && c < 4 && r >= 0 && r < 4 ? r * 4 + c : -1;
    };
    s.draw = function (c) {
      G.rect(c, 0, 0, G.W, G.H, '#0b0f0d');
      G.text(c, G.t('Vaqt') + ': ' + Math.ceil((LIMIT - s.tick) / 60), 90, 50, 20); G.text(c, G.t('Yurish') + ': ' + s.moves, 270, 50, 20);
      for (let k = 0; k < 16; k++) {
        const x = 14 + (k % 4) * 84, y = 100 + Math.floor(k / 4) * 94, up = found[k] || open.indexOf(k) >= 0;
        G.rect(c, x, y, 76, 86, found[k] ? '#14532d' : up ? '#374151' : '#1f9d55');
        G.text(c, up ? ICONS[cards[k]] : '?', x + 38, y + 43, up ? 38 : 30);
      }
    };
    return s;
  };
})(typeof window !== 'undefined' ? window : globalThis);
