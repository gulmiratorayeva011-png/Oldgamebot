(function (root) {
  const G = root.GameEngines;
  const COLS = 10, ROWS = 20, C = 26, OX = 10, OY = 10;
  const SHAPES = [[[1,1,1,1]], [[1,1],[1,1]], [[0,1,0],[1,1,1]], [[1,0,0],[1,1,1]], [[0,0,1],[1,1,1]], [[0,1,1],[1,1,0]], [[1,1,0],[0,1,1]]];
  const COLORS = ['#22d3ee','#facc15','#a78bfa','#3b82f6','#fb923c','#4ade80','#f87171'];
  G.tetris = function (seed) {
    const rnd = G.rng(seed);
    const s = { score: 0, over: false, tick: 0, lines: 0, events: [] };
    const board = [];
    for (let y = 0; y < ROWS; y++) board.push(new Array(COLS).fill(0));
    let bag = [], cur = null, next = null, fall = 0;
    function draw7() {
      if (!bag.length) {
        bag = [0,1,2,3,4,5,6];
        for (let i = 6; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); const t = bag[i]; bag[i] = bag[j]; bag[j] = t; }
      }
      return bag.pop();
    }
    const fits = (m, x, y) => m.every((r, dy) => r.every((v, dx) =>
      !v || (x + dx >= 0 && x + dx < COLS && y + dy < ROWS && !board[y + dy][x + dx])));
    function spawn() {
      const k = next === null ? draw7() : next; next = draw7();
      cur = { m: SHAPES[k], k: k, x: k === 1 ? 4 : 3, y: 0 };
      if (!fits(cur.m, cur.x, cur.y)) { s.over = true; s.events.push('over'); }
    }
    function lock() {
      cur.m.forEach((r, dy) => r.forEach((v, dx) => { if (v) board[cur.y + dy][cur.x + dx] = cur.k + 1; }));
      let n = 0;
      for (let y = ROWS - 1; y >= 0; y--) if (board[y].every(v => v)) { board.splice(y, 1); board.unshift(new Array(COLS).fill(0)); n++; y++; }
      if (n) { s.lines += n; s.score += [0,100,300,500,800][n]; s.events.push('point'); }
      spawn();
    }
    function down() { if (fits(cur.m, cur.x, cur.y + 1)) { cur.y++; return true; } lock(); return false; }
    spawn();
    s.step = function (inputs) {
      s.events = [];
      if (s.over) return;
      s.tick++;
      for (const i of inputs) {
        if (s.over) return;
        if (i === 1 && fits(cur.m, cur.x - 1, cur.y)) cur.x--;
        else if (i === 2 && fits(cur.m, cur.x + 1, cur.y)) cur.x++;
        else if (i === 4) down();
        else if (i === 6) { while (fits(cur.m, cur.x, cur.y + 1)) cur.y++; lock(); s.events.push('jump'); }
        else if (i === 3 || i === 5) {
          const r = cur.m[0].map((_, x) => cur.m.map(row => row[x]).reverse());
          for (const k of [0,-1,1,-2,2]) if (fits(r, cur.x + k, cur.y)) { cur.m = r; cur.x += k; break; }
        }
      }
      if (!s.over && ++fall >= Math.max(6, 48 - Math.floor(s.lines / 5) * 5)) { fall = 0; down(); }
    };
    s.board = () => board; s.piece = () => cur;
    s.draw = function (c) {
      G.rect(c, 0, 0, G.W, G.H, '#0b0f0d'); G.rect(c, OX, OY, COLS * C, ROWS * C, '#151c19');
      const cell = (x, y, k) => G.rect(c, OX + x * C + 1, OY + y * C + 1, C - 2, C - 2, COLORS[k]);
      board.forEach((r, y) => r.forEach((v, x) => { if (v) cell(x, y, v - 1); }));
      if (!s.over) cur.m.forEach((r, dy) => r.forEach((v, dx) => { if (v) cell(cur.x + dx, cur.y + dy, cur.k); }));
      G.text(c, G.t('Keyingi'), 315, 30, 14, '#9ca3af');
      SHAPES[next].forEach((r, dy) => r.forEach((v, dx) => { if (v) G.rect(c, 290 + dx * 14, 50 + dy * 14, 12, 12, COLORS[next]); }));
      G.text(c, G.t('Qatorlar'), 315, 120, 14, '#9ca3af'); G.text(c, String(s.lines), 315, 145, 22);
    };
    return s;
  };
})(typeof window !== 'undefined' ? window : globalThis);
