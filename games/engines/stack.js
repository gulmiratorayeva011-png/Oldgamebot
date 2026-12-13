(function (root) {
  const G = root.GameEngines;
  const H = 26;
  G.stack = function (seed) {
    const rnd = G.rng(seed);
    const s = { score: 0, over: false, tick: 0, events: [] };
    const blocks = [{ x: 90, w: 180 }];
    let cur, pieces = [], flash = 0;
    function next() {
      const w = blocks[blocks.length - 1].w, left = rnd() < 0.5;
      cur = { x: left ? 0 : G.W - w, w: w, v: (left ? 1 : -1) * Math.min(7, 2.6 + s.score * 0.13) };
    }
    next();
    s.step = function (inputs) {
      s.events = [];
      if (s.over) return;
      s.tick++;
      if (flash > 0) flash--;
      for (const p of pieces) { p.y += p.vy; p.vy += 0.5; }
      pieces = pieces.filter(p => p.y < G.H);
      if (inputs.indexOf(G.KEY.ACTION) >= 0) {
        const top = blocks[blocks.length - 1];
        let left = Math.max(cur.x, top.x), right = Math.min(cur.x + cur.w, top.x + top.w);
        if (right - left <= 0) { s.over = true; s.events.push('over'); return; }
        const off = cur.x - top.x;
        if (off < 5 && off > -5) { left = top.x; right = top.x + top.w; flash = 20; }   // aniq tushdi
        else pieces.push({ x: off > 0 ? right : cur.x, w: cur.w - (right - left), y: 430 - H, vy: 0 });
        blocks.push({ x: left, w: right - left });
        s.score++; s.events.push('point');
        next();
        return;
      }
      cur.x += cur.v;
      if (cur.x < 0 || cur.x + cur.w > G.W) { cur.v = -cur.v; cur.x = Math.max(0, Math.min(G.W - cur.w, cur.x)); }
    };
    s.aligned = () => Math.abs(cur.x - blocks[blocks.length - 1].x) < Math.abs(cur.v) * 1.6;
    s.draw = function (c) {
      const hue = 210 + s.score * 7;
      G.bg(c, 'hsl(' + (hue % 360) + ',60%,16%)', 'hsl(' + ((hue + 70) % 360) + ',60%,8%)');
      G.stars(c, s.score * 20, 1);
      const color = i => 'hsl(' + (200 + i * 14) % 360 + ',80%,58%)';
      for (let i = Math.max(0, blocks.length - 6); i < blocks.length; i++) {
        const y = 430 + (blocks.length - 1 - i) * H;
        G.block(c, blocks[i].x, y, blocks[i].w, H - 1, 4, color(i));
      }
      for (const p of pieces) G.block(c, p.x, p.y, p.w, H - 1, 4, color(blocks.length - 1));
      if (!s.over) G.glow(c, color(blocks.length), 18, () => G.block(c, cur.x, 430 - H, cur.w, H - 1, 4, color(blocks.length)));
      G.glow(c, '#000', 8, () => G.text(c, String(s.score), G.W / 2, 90, 64));
      if (flash) G.text(c, '✨ PERFECT ✨', G.W / 2, 160, 22, '#fde68a');
      if (s.score === 0) G.text(c, G.t('Tushirish uchun bosing'), G.W / 2, 200, 17, '#e0e7ff');
    };
    return s;
  };
})(typeof window !== 'undefined' ? window : globalThis);
