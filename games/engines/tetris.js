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
      G.bg(c, '#1e1b4b', '#0b1020');
      G.round(c, OX - 4, OY - 4, COLS * C + 8, ROWS * C + 8, 10, 'rgba(148,163,184,.35)');
      G.rect(c, OX, OY, COLS * C, ROWS * C, '#0b1020');
      for (let x = 1; x < COLS; x++) G.rect(c, OX + x * C, OY, 1, ROWS * C, 'rgba(255,255,255,.06)');
      for (let y = 1; y < ROWS; y++) G.rect(c, OX, OY + y * C, COLS * C, 1, 'rgba(255,255,255,.06)');
      const cell = (x, y, k) => G.block(c, OX + x * C + 1, OY + y * C + 1, C - 2, C - 2, 5, COLORS[k]);
      board.forEach((r, y) => r.forEach((v, x) => { if (v) cell(x, y, v - 1); }));
      if (!s.over) {
        let ghost = cur.y; while (fits(cur.m, cur.x, ghost + 1)) ghost++;
        cur.m.forEach((r, dy) => r.forEach((v, dx) => {
          if (v) G.round(c, OX + (cur.x + dx) * C + 2, OY + (ghost + dy) * C + 2, C - 4, C - 4, 5, 'rgba(255,255,255,.14)');
        }));
        cur.m.forEach((r, dy) => r.forEach((v, dx) => { if (v) cell(cur.x + dx, cur.y + dy, cur.k); }));
      }
      G.round(c, 280, 14, 72, 82, 10, 'rgba(255,255,255,.07)');
      G.text(c, G.t('Keyingi'), 316, 30, 13, '#c7d2fe');
      SHAPES[next].forEach((r, dy) => r.forEach((v, dx) => { if (v) G.block(c, 292 + dx * 14, 52 + dy * 14, 13, 13, 3, COLORS[next]); }));
      G.round(c, 280, 108, 72, 60, 10, 'rgba(255,255,255,.07)');
      G.text(c, G.t('Qatorlar'), 316, 124, 13, '#c7d2fe'); G.text(c, String(s.lines), 316, 149, 22);
    };
    return s;
  };
})(typeof window !== 'undefined' ? window : globalThis);
