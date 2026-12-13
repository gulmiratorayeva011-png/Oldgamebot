(function (root) {
  const G = root.GameEngines;
  const PW = 74, R = 7, PY = 500, BW = 42, BH = 18;
  G.breakout = function (seed) {
    const rnd = G.rng(seed);
    const s = { score: 0, lives: 3, over: false, tick: 0, events: [] };
    let px = 180, target = 180, x, y, vx, vy, pause, level = 0, bricks = [];
    function wall() {
      bricks = [];
      for (let r = 0; r < 5; r++) for (let c = 0; c < 8; c++) bricks.push({ x: 5 + c * 44, y: 60 + r * 22, r: r });
    }
    function serve() { x = px; y = PY - 20; vx = (rnd() < 0.5 ? -1 : 1) * (1.5 + rnd() * 1.5); vy = -(4.2 + level * 0.5); pause = 40; }
    wall(); serve();
    s.step = function (inputs) {
      s.events = [];
      if (s.over) return;
      s.tick++;
      for (const i of inputs) if (i >= 100 && i <= 460) target = i - 100;
      px += Math.max(-10, Math.min(10, target - px));
      px = Math.max(PW / 2, Math.min(360 - PW / 2, px));
      if (pause > 0) { pause--; x = px; return; }
      x += vx; y += vy;
      if (x < R || x > 360 - R) { vx = -vx; x = x < R ? R : 360 - R; }
      if (y < R) { vy = -vy; y = R; }
      if (vy > 0 && Math.abs(y - PY) <= R + vy && Math.abs(x - px) <= PW / 2 + R) {
        vy = -vy; vx = (x - px) / (PW / 2) * 5; y = PY - R - 1; s.events.push('jump');
      }
      const k = bricks.findIndex(b => x + R > b.x && x - R < b.x + BW && y + R > b.y && y - R < b.y + BH);
      if (k >= 0) {
        bricks.splice(k, 1); vy = -vy; s.score++; s.events.push('point');
        if (!bricks.length) { level++; wall(); serve(); }
      }
      if (y > G.H) { if (--s.lives <= 0) { s.over = true; s.events.push('over'); } else serve(); }
    };
    s.ball = () => [x, y];
    s.draw = function (c) {
      G.bg(c, '#0f172a', '#312e81');
      G.stars(c, s.tick, 0.2);
      const col = ['#f43f5e','#f97316','#eab308','#22c55e','#06b6d4'];
      for (const b of bricks) G.block(c, b.x, b.y, BW, BH, 5, col[b.r]);
      G.glow(c, '#a78bfa', 18, () => G.round(c, px - PW / 2, PY, PW, 12, 6, G.lin(c, px - PW / 2, 0, px + PW / 2, 0, '#c084fc', '#38bdf8')));
      G.glow(c, '#fff', 16, () => G.circle(c, x, y, R, '#fff'));
      G.text(c, '❤️'.repeat(Math.max(0, s.lives)), 45, 25, 15); G.text(c, G.t('Bloklar') + ': ' + s.score, 300, 25, 16);
    };
    return s;
  };
})(typeof window !== 'undefined' ? window : globalThis);
