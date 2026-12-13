(function (root) {
  const G = root.GameEngines;
  const PW = 62, GAP = 140, BIRD_X = 90, R = 13, GROUND = 480, SPACING = 200;
  G.flappy = function (seed) {
    const rnd = G.rng(seed);
    const s = { score: 0, over: false, tick: 0, y: 240, v: 0, started: false, pipes: [], events: [] };
    const pipe = x => ({ x: x, top: 50 + Math.floor(rnd() * 240), passed: false });
    s.pipes = [pipe(420), pipe(420 + SPACING), pipe(420 + SPACING * 2)];
    s.step = function (inputs) {
      s.events = [];
      if (s.over) return;
      s.tick++;
      if (inputs.indexOf(G.KEY.ACTION) >= 0) { s.started = true; s.v = -5.6; s.events.push('jump'); }
      if (!s.started) return;
      s.v = Math.min(s.v + 0.32, 8); s.y += s.v;
      for (const p of s.pipes) {
        p.x -= 2.4;
        if (!p.passed && p.x + PW < BIRD_X - R) { p.passed = true; s.score++; s.events.push('point'); }
        if (BIRD_X + R > p.x && BIRD_X - R < p.x + PW && (s.y - R < p.top || s.y + R > p.top + GAP)) s.over = true;
      }
      if (s.pipes[0].x < -PW) { s.pipes.shift(); s.pipes.push(pipe(s.pipes[s.pipes.length - 1].x + SPACING)); }
      if (s.y + R > GROUND || s.y < -40) s.over = true;
      if (s.over) s.events.push('over');
    };
    s.draw = function (c) {
      G.bg(c, '#3b82f6', '#a5f3fc');
      G.glow(c, '#fde68a', 30, () => G.circle(c, 300, 80, 28, '#fef08a'));
      for (let i = 0; i < 4; i++) {
        const x = ((i * 130 - s.tick * 0.4) % 520 + 520) % 520 - 80, y = 90 + (i % 2) * 70;
        for (const [dx, dy, r] of [[0, 0, 20], [22, -8, 24], [46, 0, 18]]) G.circle(c, x + dx, y + dy, r, 'rgba(255,255,255,.8)');
      }
      for (let i = 0; i < 9; i++) G.circle(c, i * 50 - (s.tick % 50), GROUND + 8, 36, '#4ade80');
      for (const p of s.pipes) {
        for (const [y, h, capY] of [[-10, p.top + 10, p.top - 24], [p.top + GAP, GROUND - p.top - GAP, p.top + GAP]]) {
          const g = G.lin(c, p.x, 0, p.x + PW, 0, '#86efac', '#15803d');
          G.rect(c, p.x, y, PW, h, g); G.round(c, p.x - 5, capY, PW + 10, 24, 7, g);
          G.rect(c, p.x + 8, y, 7, h, 'rgba(255,255,255,.35)');
        }
      }
      G.rect(c, 0, GROUND, G.W, 14, '#65a30d'); G.rect(c, 0, GROUND + 14, G.W, G.H, '#fcd34d');
      for (let i = 0; i < 16; i++) G.rect(c, i * 26 - (s.tick * 2.4 % 26), GROUND, 13, 14, '#84cc16');
      c.save(); c.translate(BIRD_X, s.y); c.rotate(Math.max(-0.4, Math.min(0.9, s.v / 9)));
      G.circle(c, 0, 0, R + 3, '#f59e0b'); G.circle(c, 0, -1, R + 1, '#facc15');
      G.circle(c, -8, s.v < 0 ? 5 : 0, 7, '#fef3c7');
      G.circle(c, 6, -5, 6, '#fff'); G.circle(c, 8, -5, 2.6, '#111');
      G.round(c, 8, 0, 14, 8, 4, '#f97316'); c.restore();
      G.glow(c, '#000', 8, () => G.text(c, String(s.score), G.W / 2, 56, 46));
      if (!s.started) { G.round(c, 70, 310, 220, 40, 20, 'rgba(0,0,0,.45)'); G.text(c, G.t('Uchish uchun bosing'), G.W / 2, 330, 17); }
    };
    return s;
  };
})(typeof window !== 'undefined' ? window : globalThis);
