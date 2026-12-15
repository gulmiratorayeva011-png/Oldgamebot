(function (root) {
  const G = root.GameEngines;
  const FRUITS = ['🍎', '🍊', '🍉', '🍋', '🍇', '🍓'], JUICE = ['#ef4444', '#f97316', '#fb7185', '#facc15', '#a855f7', '#f43f5e'];
  const R = 30;
  // Kesma [a,b] dan nuqtagacha masofa kvadrati.
  function dist2(ax, ay, bx, by, px, py) {
    const dx = bx - ax, dy = by - ay, len = dx * dx + dy * dy;
    const t = len ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / len)) : 0;
    const x = ax + t * dx - px, y = ay + t * dy - py;
    return x * x + y * y;
  }
  G.ninja = function (seed) {
    const rnd = G.rng(seed);
    const s = { score: 0, lives: 3, over: false, tick: 0, events: [] };
    let items = [], halves = [], trail = [], prev = null, wait = 30;
    s.step = function (inputs) {
      s.events = [];
      if (s.over) return;
      s.tick++;
      if (--wait <= 0) {
        const count = 1 + Math.floor(rnd() * Math.min(3, 1 + s.score / 12));
        for (let i = 0; i < count; i++) {
          const x = 60 + rnd() * 240;
          items.push({ x: x, y: G.H + R, vx: (180 - x) / 90 + (rnd() - 0.5) * 1.6, vy: -(9.6 + rnd() * 2.2),
            k: Math.floor(rnd() * FRUITS.length), bomb: rnd() < 0.14 });
        }
        wait = Math.max(45, 85 - s.score);
      }
      for (const it of items) { it.x += it.vx; it.y += it.vy; it.vy += 0.15; }
      for (const h of halves) { h.x += h.vx; h.y += h.vy; h.vy += 0.3; }
      halves = halves.filter(h => h.y < G.H + 40);
      trail = trail.filter(p => s.tick - p.t < 10);
      for (const code of inputs) {
        if (code < 1000) continue;
        const x = Math.floor((code - 1000) / 1000) * 4, y = ((code - 1000) % 1000) * 4;
        if (x > 360 || y > 540) continue;
        const from = prev && s.tick - prev.t <= 6 ? prev : null;
        if (from) {
          for (const it of items) {
            if (it.cut || dist2(from.x, from.y, x, y, it.x, it.y) > R * R) continue;
            it.cut = true;
            if (it.bomb) { s.lives = 0; s.events.push('over'); }
            else {
              s.score++; s.events.push('point');
              for (const d of [-1, 1]) halves.push({ x: it.x, y: it.y, vx: d * 2.5, vy: -3, k: it.k });
            }
          }
        }
        prev = { x: x, y: y, t: s.tick };
        trail.push(prev);
      }
      for (const it of items) if (!it.cut && !it.bomb && it.vy > 0 && it.y > G.H + R) { it.cut = true; s.lives--; s.events.push('jump'); }
      items = items.filter(it => !it.cut && !(it.vy > 0 && it.y > G.H + R));
      if (s.lives <= 0) { s.over = true; if (s.events.indexOf('over') < 0) s.events.push('over'); }
    };
    s.items = () => items.filter(it => !it.bomb && it.y < 500);
    s.bombs = () => items.filter(it => it.bomb);
    s.draw = function (c) {
      G.bg(c, '#3f1d0f', '#1c0f08');
      for (let x = 0; x < G.W; x += 60) G.rect(c, x, 0, 2, G.H, 'rgba(255,255,255,.05)');
      for (const h of halves) { c.save(); c.globalAlpha = 0.75; G.glow(c, JUICE[h.k], 14, () => G.text(c, FRUITS[h.k], h.x, h.y, 30)); c.restore(); }
      for (const it of items) {
        if (it.bomb) G.glow(c, '#ef4444', 22, () => G.text(c, '💣', it.x, it.y, 46));
        else G.glow(c, JUICE[it.k], 16, () => G.text(c, FRUITS[it.k], it.x, it.y, 48));
      }
      for (let i = 1; i < trail.length; i++) {
        c.strokeStyle = 'rgba(224,242,254,' + i / trail.length + ')'; c.lineWidth = 2 + i; c.lineCap = 'round';
        c.beginPath(); c.moveTo(trail[i - 1].x, trail[i - 1].y); c.lineTo(trail[i].x, trail[i].y); c.stroke();
      }
      G.text(c, '❤️'.repeat(Math.max(0, s.lives)), 45, 24, 15); G.text(c, '🍉 ' + s.score, 312, 24, 18);
      if (s.tick < 150) G.text(c, G.t('Mevalarni suring, bombaga tegmang'), G.W / 2, 270, 16, '#fde68a');
    };
    return s;
  };
})(typeof window !== 'undefined' ? window : globalThis);
