(function (root) {
  const G = root.GameEngines;
  const SY = 480, COLORS = ['#f43f5e', '#a855f7', '#f59e0b', '#22d3ee'];
  G.galaxy = function (seed) {
    const rnd = G.rng(seed);
    const s = { score: 0, lives: 3, over: false, tick: 0, events: [] };
    let px = 180, target = 180, bullets = [], foes = [], booms = [], wait = 30;
    s.step = function (inputs) {
      s.events = [];
      if (s.over) return;
      s.tick++;
      for (const i of inputs) if (i >= 100 && i <= 460) target = i - 100;
      px += Math.max(-8, Math.min(8, target - px));
      px = Math.max(18, Math.min(342, px));
      if (s.tick % 14 === 0) bullets.push({ x: px, y: SY - 22 });
      if (--wait <= 0) {
        const hp = rnd() < Math.min(0.35, s.score / 150) ? 2 : 1;
        foes.push({ x: 24 + rnd() * 312, y: -20, v: 1.3 + rnd() * 0.9 + Math.min(2.4, s.score / 45), hp: hp, k: Math.floor(rnd() * 4) });
        wait = Math.max(18, 55 - Math.floor(s.score / 2));
      }
      for (const b of bullets) b.y -= 9;
      for (const f of foes) f.y += f.v;
      for (const b of bullets) {
        const f = foes.find(f => f.hp > 0 && Math.abs(f.x - b.x) < 20 && Math.abs(f.y - b.y) < 18);
        if (f && !b.used) {
          b.used = true;
          if (--f.hp === 0) { s.score++; s.events.push('point'); booms.push({ x: f.x, y: f.y, t: s.tick, k: f.k }); }
        }
      }
      for (const f of foes) {
        if (f.hp > 0 && (f.y > G.H || (Math.abs(f.x - px) < 30 && Math.abs(f.y - SY) < 26))) {
          f.hp = 0; s.lives--; s.events.push('jump');
        }
      }
      bullets = bullets.filter(b => !b.used && b.y > -10);
      foes = foes.filter(f => f.hp > 0);
      booms = booms.filter(b => s.tick - b.t < 18);
      if (s.lives <= 0) { s.over = true; s.events.push('over'); }
    };
    // eng pastdagi dushman (test uchun)
    s.target = () => (foes.length ? foes.reduce((a, b) => (a.y > b.y ? a : b)).x : null);
    s.draw = function (c) {
      G.bg(c, '#020617', '#1e1b4b');
      G.stars(c, s.tick, 3);
      for (const b of bullets) G.glow(c, '#4ade80', 12, () => G.round(c, b.x - 2, b.y - 8, 4, 14, 2, '#bbf7d0'));
      for (const f of foes) {
        G.glow(c, COLORS[f.k], 16, () => {
          G.round(c, f.x - 18, f.y - 6, 36, 13, 6, COLORS[f.k]); G.circle(c, f.x, f.y - 5, 9, COLORS[f.k]);
        });
        G.circle(c, f.x, f.y - 6, 4, '#e0f2fe');
        for (const k of [-11, 0, 11]) G.circle(c, f.x + k, f.y + 1, 2, '#fff');
        if (f.hp > 1) G.rect(c, f.x - 12, f.y - 19, 24, 3, '#facc15');
      }
      for (const b of booms) {
        const age = s.tick - b.t;
        for (let i = 0; i < 8; i++) {
          const dx = [1, .7, 0, -.7, -1, -.7, 0, .7][i], dy = [0, .7, 1, .7, 0, -.7, -1, -.7][i];
          G.circle(c, b.x + dx * age * 2.4, b.y + dy * age * 2.4, Math.max(.5, 4 - age / 5), COLORS[b.k]);
        }
      }
      G.glow(c, '#f97316', 14, () => G.round(c, px - 4, SY + 14, 8, 10 + s.tick % 8, 4, '#fdba74'));
      c.fillStyle = G.lin(c, px, SY - 24, px, SY + 18, '#e0f2fe', '#0ea5e9');
      c.beginPath(); c.moveTo(px, SY - 24); c.lineTo(px + 20, SY + 16); c.lineTo(px, SY + 8); c.lineTo(px - 20, SY + 16); c.closePath(); c.fill();
      G.circle(c, px, SY - 3, 5, '#1d4ed8');
      G.text(c, '❤️'.repeat(Math.max(0, s.lives)), 45, 24, 15); G.text(c, '👾 ' + s.score, 312, 24, 18);
      if (s.tick < 120) G.text(c, G.t('Barmoq bilan suring'), G.W / 2, 300, 16, '#c7d2fe');
    };
    return s;
  };
})(typeof window !== 'undefined' ? window : globalThis);
