(function (root) {
  const G = root.GameEngines;
  const PW = 76, R = 7, WIN = 7, PY = 505, AY = 25;
  G.pong = function (seed) {
    const rnd = G.rng(seed);
    const s = { score: 0, lost: 0, over: false, tick: 0, events: [] };
    let px = 180, target = 180, ax = 180, x, y, vx, vy, pause;
    function serve(d) { x = 180; y = 270; vx = (rnd() < 0.5 ? -1 : 1) * (1.5 + rnd() * 2); vy = 4 * d; pause = 45; }
    serve(1);
    s.step = function (inputs) {
      s.events = [];
      if (s.over) return;
      s.tick++;
      for (const i of inputs) if (i >= 100 && i <= 460) target = i - 100;
      px += Math.max(-9, Math.min(9, target - px));
      px = Math.max(PW / 2, Math.min(360 - PW / 2, px));
      ax += Math.max(-3, Math.min(3, x - ax));
      ax = Math.max(PW / 2, Math.min(360 - PW / 2, ax));
      if (pause > 0) { pause--; return; }
      x += vx; y += vy;
      if (x < R || x > 360 - R) { vx = -vx; x = x < R ? R : 360 - R; }
      for (const [p, py, d] of [[px, PY, -1], [ax, AY, 1]]) {
        if (vy * d < 0 && Math.abs(y - py) <= R + Math.abs(vy) && Math.abs(x - p) <= PW / 2 + R) {
          vy = d * Math.min(Math.abs(vy) + 0.25, 9);
          vx = (x - p) / (PW / 2) * 5.5;
          y = py + d * (R + 1);
          s.events.push('jump');
        }
      }
      if (y < 0) { s.score++; s.events.push('point'); serve(1); }
      else if (y > G.H) { s.lost++; serve(-1); }
      if (s.score >= WIN || s.lost >= WIN) { s.over = true; s.events.push('over'); }
    };
    s.ball = () => [x, y];
    s.draw = function (c) {
      G.rect(c, 0, 0, G.W, G.H, '#0b0f0d');
      for (let i = 0; i < 360; i += 24) G.rect(c, i + 6, 269, 12, 2, '#374151');
      G.text(c, String(s.lost), 30, 240, 30, '#f87171'); G.text(c, String(s.score), 30, 300, 30, '#4ade80');
      G.rect(c, ax - PW / 2, AY - 9, PW, 9, '#f87171'); G.rect(c, px - PW / 2, PY, PW, 9, '#4ade80');
      c.fillStyle = '#fff'; c.beginPath(); c.arc(x, y, R, 0, Math.PI * 2); c.fill();
    };
    return s;
  };
})(typeof window !== 'undefined' ? window : globalThis);
