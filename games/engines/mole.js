(function (root) {
  const G = root.GameEngines;
  const LIMIT = 60 * 45;
  G.mole = function (seed) {
    const rnd = G.rng(seed);
    const s = { score: 0, lives: 3, over: false, tick: 0, events: [] };
    const holes = [];
    for (let i = 0; i < 9; i++) holes.push({ kind: 0, left: 0, hit: 0 });
    let wait = 30, freeze = 0;
    s.step = function (inputs) {
      s.events = [];
      if (s.over) return;
      s.tick++;
      if (freeze > 0) freeze--;
      for (const h of holes) { if (h.hit > 0) h.hit--; if (h.left > 0 && --h.left === 0) h.kind = 0; }
      if (--wait <= 0) {
        const free = holes.filter(h => !h.kind && !h.hit);
        if (free.length) {
          const h = free[Math.floor(rnd() * free.length)];
          h.kind = rnd() < 0.18 ? 2 : 1;
          h.left = Math.max(38, 75 - s.score);
        }
        wait = Math.max(17, 42 - Math.floor(s.score / 2));
      }
      for (const code of inputs) {
        const k = code - 100;
        if (k < 0 || k > 8 || freeze) continue;
        const h = holes[k];
        if (h.kind === 1) { s.score++; h.hit = 14; h.kind = 0; h.left = 0; s.events.push('point'); }
        else if (h.kind === 2) { s.lives--; h.kind = 0; h.left = 0; s.events.push('jump'); }
        else freeze = 30;          // bo'sh joyga urish - qisqa to'xtash
      }
      if (s.lives <= 0 || s.tick >= LIMIT) { s.over = true; s.events.push('over'); }
    };
    s.moles = () => holes.map((h, i) => (h.kind === 1 ? i : -1)).filter(i => i >= 0);
    s.holeAt = (x, y) => {
      const c = Math.floor((x - 15) / 110), r = Math.floor((y - 120) / 120);
      return c >= 0 && c < 3 && r >= 0 && r < 3 ? r * 3 + c : -1;
    };
    s.draw = function (c) {
      G.bg(c, '#65a30d', '#14532d');
      G.round(c, 20, 28, 150, 44, 22, 'rgba(0,0,0,.35)'); G.round(c, 190, 28, 150, 44, 22, 'rgba(0,0,0,.35)');
      G.text(c, '⏱ ' + Math.ceil((LIMIT - s.tick) / 60), 95, 51, 20); G.text(c, '🔨 ' + s.score, 265, 51, 20);
      G.text(c, '❤️'.repeat(Math.max(0, s.lives)), G.W / 2, 95, 16);
      holes.forEach((h, i) => {
        const x = 70 + (i % 3) * 110, y = 185 + Math.floor(i / 3) * 120;
        G.round(c, x - 46, y + 8, 92, 36, 18, '#713f12'); G.round(c, x - 38, y + 13, 76, 24, 12, '#1c0a00');
        if (h.kind) G.glow(c, h.kind === 2 ? '#ef4444' : '#000', h.kind === 2 ? 24 : 8, () => G.text(c, h.kind === 2 ? '💣' : '🐹', x, y, 52));
        if (h.hit) G.text(c, '💥', x, y - 6, 26 + h.hit * 2);
      });
      if (freeze) G.text(c, '✋', G.W / 2, 505, 28);
    };
    return s;
  };
})(typeof window !== 'undefined' ? window : globalThis);
