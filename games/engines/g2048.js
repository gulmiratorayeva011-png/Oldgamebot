(function (root) {
  const G = root.GameEngines;
  G['2048'] = function (seed) {
    const rnd = G.rng(seed);
    const s = { score: 0, over: false, tick: 0, events: [] };
    const g = new Array(16).fill(0);
    function add() {
      const free = [];
      g.forEach((v, i) => { if (!v) free.push(i); });
      if (free.length) g[free[Math.floor(rnd() * free.length)]] = rnd() < 0.9 ? 2 : 4;
    }
    add(); add();
    function line(dir, n) {
      const a = [0,1,2,3];
      if (dir === 1) return a.map(i => n * 4 + i);
      if (dir === 2) return a.map(i => n * 4 + 3 - i);
      if (dir === 3) return a.map(i => i * 4 + n);
      return a.map(i => (3 - i) * 4 + n);
    }
    function move(dir) {
      let moved = false;
      for (let n = 0; n < 4; n++) {
        const idx = line(dir, n), vals = idx.map(i => g[i]).filter(v => v), out = [];
        for (let i = 0; i < vals.length; i++) {
          if (vals[i] === vals[i + 1]) { out.push(vals[i] * 2); s.score += vals[i] * 2; s.events.push('point'); i++; }
          else out.push(vals[i]);
        }
        idx.forEach((p, i) => { const v = out[i] || 0; if (g[p] !== v) moved = true; g[p] = v; });
      }
      return moved;
    }
    const stuck = () => g.every((v, i) => v && (i % 4 === 3 || g[i + 1] !== v) && (i > 11 || g[i + 4] !== v));
    s.step = function (inputs) {
      s.events = [];
      if (s.over) return;
      s.tick++;
      for (const i of inputs) if (i >= 1 && i <= 4 && !s.over && move(i)) { add(); if (stuck()) { s.over = true; s.events.push('over'); } }
    };
    s.cells = () => g.slice();
    s.draw = function (c) {
      G.bg(c, '#1c1917', '#292524');
      G.glow(c, '#f59e0b', 20, () => G.text(c, '2048', G.W / 2, 52, 44, '#fbbf24'));
      G.round(c, 12, 102, 336, 336, 16, '#44403c');
      const col = { 2:'#78716c',4:'#a8a29e',8:'#fb923c',16:'#f97316',32:'#ef4444',64:'#dc2626',128:'#eab308',256:'#84cc16',512:'#10b981',1024:'#06b6d4',2048:'#8b5cf6' };
      g.forEach((v, i) => {
        const x = 20 + (i % 4) * 82, y = 110 + Math.floor(i / 4) * 82;
        if (!v) return G.round(c, x, y, 74, 74, 12, '#57534e');
        G.glow(c, col[v] || '#ec4899', v >= 128 ? 16 : 0, () => G.block(c, x, y, 74, 74, 12, col[v] || '#ec4899'));
        G.text(c, String(v), x + 37, y + 39, v > 999 ? 24 : 32);
      });
      G.text(c, G.t('Suring yoki tugmalarni bosing'), G.W / 2, 480, 15, '#d6d3d1');
    };
    return s;
  };
})(typeof window !== 'undefined' ? window : globalThis);
