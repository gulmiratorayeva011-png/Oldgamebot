(function (root) {
  const G = root.GameEngines;
  const CX = 180, CY = 180, RAD = 78, FULL = 3600, GAP = 150, FLY = 6;
  G.knife = function (seed) {
    const rnd = G.rng(seed);
    const s = { score: 0, over: false, tick: 0, level: 1, events: [] };
    let rot = 0, speed = 24, change = 120, knives = [], flying = 0, inLevel = 0, flash = 0, lost = 0;
    const need = () => Math.min(10, 5 + s.level);
    const gap = (a, b) => { const d = Math.abs(a - b) % FULL; return Math.min(d, FULL - d); };
    // hozir otilsa, qaysi burchakka tegadi
    const landing = () => (FULL - (rot + speed * FLY) % FULL + FULL) % FULL;
    s.step = function (inputs) {
      s.events = [];
      if (s.over) return;
      s.tick++;
      if (flash > 0) flash--;
      if (--change <= 0) {
        const fast = 20 + Math.min(30, s.level * 4);
        speed = (rnd() < 0.5 && s.level > 1 ? -1 : 1) * Math.floor(12 + rnd() * fast);
        change = 90 + Math.floor(rnd() * 120);
      }
      rot = (rot + speed + FULL) % FULL;
      if (flying > 0 && --flying === 0) {
        const angle = (FULL - rot) % FULL;
        if (knives.some(k => gap(k, angle) < GAP)) { s.over = true; lost = 1; s.events.push('over'); return; }
        knives.push(angle); s.score++; inLevel++; s.events.push('point');
        if (inLevel >= need()) { s.level++; inLevel = 0; knives = []; flash = 40; }
      }
      if (inputs.indexOf(G.KEY.ACTION) >= 0 && flying === 0) { flying = FLY; s.events.push('jump'); }
    };
    s.safe = () => flying === 0 && change > FLY + 1 && knives.every(k => gap(k, landing()) > GAP + 40);
    function blade(c, len) {
      G.round(c, -4, -2, 8, len * 0.55, 3, '#e2e8f0'); G.round(c, -6, len * 0.5, 12, len * 0.5, 4, '#b45309');
    }
    s.draw = function (c) {
      G.bg(c, '#172554', '#020617');
      G.stars(c, s.tick, 0.3);
      c.save(); c.translate(CX, CY);
      for (const k of knives) { c.save(); c.rotate((k + rot) / FULL * Math.PI * 2); c.translate(0, RAD - 12); blade(c, 56); c.restore(); }
      c.rotate(rot / FULL * Math.PI * 2);
      G.glow(c, flash ? '#fde047' : '#f59e0b', flash ? 40 : 18, () => G.circle(c, 0, 0, RAD, '#d97706'));
      for (const [r, col] of [[66, '#fbbf24'], [50, '#d97706'], [34, '#fbbf24'], [18, '#d97706']]) G.circle(c, 0, 0, r, col);
      G.text(c, '⭐', 0, 0, 22);
      c.restore();
      const y = flying ? 430 - (430 - CY - RAD + 12) * (FLY - flying) / FLY : 430;
      c.save(); c.translate(CX, y); blade(c, 60); c.restore();
      for (let i = 0; i < need(); i++) G.circle(c, 22, 500 - i * 20, 5, i < inLevel ? '#475569' : '#f8fafc');
      G.glow(c, '#000', 8, () => G.text(c, String(s.score), 320, 500, 40));
      G.text(c, G.t('Bosqich') + ' ' + s.level, CX, 30, 18, '#fde68a');
      if (s.score === 0 && !lost) G.text(c, G.t('Otish uchun bosing'), CX, 515, 16, '#c7d2fe');
    };
    return s;
  };
})(typeof window !== 'undefined' ? window : globalThis);
