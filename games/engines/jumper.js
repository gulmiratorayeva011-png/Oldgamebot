(function (root) {
  const G = root.GameEngines;
  const PW = 66, R = 13;
  G.jumper = function (seed) {
    const rnd = G.rng(seed);
    const s = { score: 0, over: false, tick: 0, events: [] };
    let x = 180, y = 470, vy = -10.5, target = 180, top = 500, id = 0;
    const plats = [{ x: 180, y: 500, id: 0, v: 0 }];
    let reached = 0;
    function add() {
      top -= 62 + rnd() * 28;
      const moving = id > 12 && rnd() < 0.28;
      plats.push({ x: 40 + rnd() * 280, y: top, id: ++id, v: moving ? (rnd() < 0.5 ? -1.4 : 1.4) : 0 });
    }
    while (top > -40) add();
    s.step = function (inputs) {
      s.events = [];
      if (s.over) return;
      s.tick++;
      for (const i of inputs) if (i >= 100 && i <= 460) target = i - 100;
      x += Math.max(-6, Math.min(6, target - x));
      const before = y;
      vy = Math.min(vy + 0.32, 11); y += vy;
      for (const p of plats) {
        if (p.v) { p.x += p.v; if (p.x < 40 || p.x > 320) p.v = -p.v; }
        if (vy > 0 && before + R <= p.y && y + R >= p.y && Math.abs(x - p.x) < PW / 2 + R - 4) {
          y = p.y - R; vy = -10.5; s.events.push('jump');
          if (p.id > reached) { s.score += p.id - reached; reached = p.id; s.events.push('point'); }
        }
      }
      if (y < 250) {           // kamera yuqoriga suriladi
        const d = 250 - y; y = 250; top += d;
        for (const p of plats) p.y += d;
        while (top > -40) add();
        while (plats.length && plats[0].y > G.H + 40) plats.shift();
      }
      if (y > G.H + 20) { s.over = true; s.events.push('over'); }
    };
    s.target = () => {
      const next = plats.filter(p => p.id === reached + 1)[0];
      return next ? next.x + next.v * 8 : 180;
    };
    s.draw = function (c) {
      G.bg(c, '#0c4a6e', '#7c3aed');
      G.stars(c, s.score * 30, 1);
      for (const p of plats) {
        G.glow(c, p.v ? '#f59e0b' : '#22c55e', 12, () => G.block(c, p.x - PW / 2, p.y, PW, 13, 6, p.v ? '#f59e0b' : '#22c55e'));
      }
      const squash = vy < -7 ? 3 : 0;
      G.glow(c, '#f472b6', 16, () => G.round(c, x - R - squash / 2, y - R - squash, R * 2 + squash, R * 2 + squash * 2, R, '#f472b6'));
      for (const dx of [-5, 5]) { G.circle(c, x + dx, y - 4, 4.4, '#fff'); G.circle(c, x + dx, y - 4 + (vy > 0 ? 1.5 : -1.5), 2, '#111'); }
      G.round(c, x - 5, y + 4, 10, 4, 2, '#9d174d');
      G.round(c, 135, 10, 90, 34, 17, 'rgba(0,0,0,.45)'); G.text(c, '⬆️ ' + s.score, G.W / 2, 28, 18);
      if (s.tick < 120) G.text(c, G.t('Barmoq bilan suring'), G.W / 2, 340, 16, '#e0e7ff');
    };
    return s;
  };
})(typeof window !== 'undefined' ? window : globalThis);
