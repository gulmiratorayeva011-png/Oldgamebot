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
      G.rect(c, 0, 0, G.W, G.H, '#70c5ce');
      c.fillStyle = '#eaf7d8';
      for (let i = 0; i < 8; i++) { c.beginPath(); c.arc(i * 52, GROUND, 38, Math.PI, 0); c.fill(); }
      for (const p of s.pipes) {
        for (const [y, h, capY] of [[0, p.top, p.top - 24], [p.top + GAP, GROUND - p.top - GAP, p.top + GAP]]) {
          G.rect(c, p.x, y, PW, h, '#73bf2e'); G.rect(c, p.x + 6, y, 8, h, '#9ce659');
          G.rect(c, p.x - 4, capY, PW + 8, 24, '#558022'); G.rect(c, p.x - 1, capY + 3, PW + 2, 18, '#73bf2e');
        }
      }
      G.rect(c, 0, GROUND, G.W, 16, '#9ce659'); G.rect(c, 0, GROUND + 16, G.W, G.H, '#ded895');
      c.fillStyle = '#f7d51d'; c.beginPath(); c.arc(BIRD_X, s.y, R + 1, 0, Math.PI * 2); c.fill();
      c.fillStyle = '#fff'; c.beginPath(); c.arc(BIRD_X + 6, s.y - 5, 5, 0, Math.PI * 2); c.fill();
      G.rect(c, BIRD_X + 7, s.y - 6, 3, 3, '#000'); G.rect(c, BIRD_X + 8, s.y + 1, 12, 6, '#f75a2e');
      G.text(c, String(s.score), G.W / 2, 50, 40);
      if (!s.started) G.text(c, G.t('Uchish uchun bosing'), G.W / 2, 330, 20, '#333');
    };
    return s;
  };
})(typeof window !== 'undefined' ? window : globalThis);
