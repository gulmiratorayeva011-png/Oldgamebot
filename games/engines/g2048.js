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
      G.rect(c, 0, 0, G.W, G.H, '#0b0f0d'); G.rect(c, 12, 102, 336, 336, '#1c2420');
      const col = { 0:'#28332e',2:'#2f4a3c',4:'#2f5f46',8:'#1f7a4d',16:'#179a58',32:'#16b364',64:'#4ade80',128:'#a3e635',256:'#eab308',512:'#f59e0b',1024:'#f97316',2048:'#ef4444' };
      g.forEach((v, i) => {
        const x = 20 + (i % 4) * 82, y = 110 + Math.floor(i / 4) * 82;
        G.rect(c, x, y, 74, 74, col[v] || '#a855f7');
        if (v) G.text(c, String(v), x + 37, y + 37, v > 999 ? 22 : 28);
      });
      G.text(c, G.t('Suring yoki tugmalarni bosing'), G.W / 2, 480, 15, '#9ca3af');
    };
    return s;
  };
})(typeof window !== 'undefined' ? window : globalThis);
