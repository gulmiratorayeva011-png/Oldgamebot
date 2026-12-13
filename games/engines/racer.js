(function (root) {
  const G = root.GameEngines;
  const LANE = [75, 145, 215, 285], PY = 440, CW = 42, CH = 72, COLORS = ['#f43f5e', '#f59e0b', '#8b5cf6', '#06b6d4'];
  G.racer = function (seed) {
    const rnd = G.rng(seed);
    const s = { score: 0, over: false, tick: 0, events: [] };
    let lane = 1, px = LANE[1], cars = [], wait = 40, road = 0, free = 1;
    const speed = () => Math.min(11, 4 + s.score * 0.09);
    s.step = function (inputs) {
      s.events = [];
      if (s.over) return;
      s.tick++;
      for (const i of inputs) {
        if (i === 1 && lane > 0) { lane--; s.events.push('jump'); }
        if (i === 2 && lane < 3) { lane++; s.events.push('jump'); }
      }
      px += Math.max(-10, Math.min(10, LANE[lane] - px));
      road += speed();
      if (--wait <= 0) {
        // Har doim o'tish mumkin bo'lgan yo'lak qoladi.
        free = Math.max(0, Math.min(3, free + Math.floor(rnd() * 3) - 1));
        const busy = [0, 1, 2, 3].filter(l => l !== free);
        const first = busy[Math.floor(rnd() * busy.length)];
        cars.push({ lane: first, y: -CH, k: Math.floor(rnd() * 4) });
        if (rnd() < 0.4) {
          const rest = busy.filter(l => l !== first);
          cars.push({ lane: rest[Math.floor(rnd() * rest.length)], y: -CH, k: Math.floor(rnd() * 4) });
        }
        wait = Math.ceil(215 / speed()) + 12;
      }
      for (const car of cars) {
        car.y += speed();
        if (Math.abs(LANE[car.lane] - px) < CW - 6 && Math.abs(car.y - PY) < CH - 6) s.over = true;
        if (!car.done && car.y > PY + CH) { car.done = true; s.score++; s.events.push('point'); }
      }
      cars = cars.filter(car => car.y < G.H + CH);
      if (s.over) s.events.push('over');
    };
    // qaysi tomonga burilish kerak (test uchun)
    s.advice = () => {
      const near = l => Math.max(-999, ...cars.filter(c => c.lane === l && c.y < PY + CH).map(c => c.y));
      let best = lane;
      for (const l of [lane - 1, lane + 1, 0, 1, 2, 3]) if (l >= 0 && l < 4 && near(l) < near(best)) best = l;
      return best < lane ? 1 : best > lane ? 2 : 0;
    };
    function car(c, x, y, color, mine) {
      for (const dy of [-24, 16]) for (const dx of [-CW / 2 - 3, CW / 2 - 4]) G.round(c, x + dx, y + dy, 7, 17, 3, '#020617');
      G.block(c, x - CW / 2, y - CH / 2, CW, CH, 13, color);
      G.round(c, x - 14, y + (mine ? -16 : -4), 28, 18, 6, '#bae6fd');
      for (const dx of [-13, 7]) G.round(c, x + dx, y + (mine ? -CH / 2 + 3 : CH / 2 - 8), 7, 5, 2, '#fef08a');
    }
    s.draw = function (c) {
      G.bg(c, '#065f46', '#064e3b');
      G.rect(c, 40, 0, 280, G.H, '#1f2937');
      for (let y = -40 + road % 60; y < G.H; y += 60) {
        for (const x of [110, 180, 250]) G.rect(c, x - 2, y, 4, 30, '#e5e7eb');
        G.rect(c, 34, y, 8, 30, '#ef4444'); G.rect(c, 318, y, 8, 30, '#ef4444');
        G.circle(c, 17, y + 20, 11, '#22c55e'); G.circle(c, 343, y + 45, 11, '#22c55e');
      }
      for (const item of cars) car(c, LANE[item.lane], item.y, COLORS[item.k], false);
      G.glow(c, '#22c55e', 18, () => car(c, px, PY, '#22c55e', true));
      G.round(c, 135, 10, 90, 34, 17, 'rgba(0,0,0,.55)'); G.text(c, '🏁 ' + s.score, G.W / 2, 28, 18);
    };
    return s;
  };
})(typeof window !== 'undefined' ? window : globalThis);
