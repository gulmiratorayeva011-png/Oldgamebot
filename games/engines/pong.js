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
      G.bg(c, '#1a0b2e', '#06121f');
      for (let i = 0; i < 360; i += 24) G.round(c, i + 6, 268, 12, 4, 2, 'rgba(255,255,255,.25)');
      c.strokeStyle = 'rgba(255,255,255,.14)'; c.lineWidth = 3; c.beginPath(); c.arc(180, 270, 56, 0, Math.PI * 2); c.stroke();
      G.text(c, String(s.lost), 34, 232, 38, '#fb7185'); G.text(c, String(s.score), 34, 310, 38, '#34d399');
      G.glow(c, '#fb7185', 18, () => G.round(c, ax - PW / 2, AY - 10, PW, 11, 5, '#fb7185'));
      G.glow(c, '#34d399', 18, () => G.round(c, px - PW / 2, PY, PW, 11, 5, '#34d399'));
      if (pause <= 0) for (let k = 3; k > 0; k--) G.circle(c, x - vx * k * 2, y - vy * k * 2, R - k, 'rgba(56,189,248,' + (0.35 - k * 0.08) + ')');
      G.glow(c, '#38bdf8', 22, () => G.circle(c, x, y, R, '#e0f2fe'));
    };
    return s;
  };
})(typeof window !== 'undefined' ? window : globalThis);
