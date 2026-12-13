(function (root) {
  const G = root.GameEngines;
  const COLS = 18, ROWS = 27, C = 20;
  G.snake = function (seed) {
    const rnd = G.rng(seed);
    const s = { score: 0, over: false, tick: 0, events: [] };
    let body = [[9, 13], [8, 13], [7, 13]], dir = [1, 0], queue = [], food = null, wait = 0;
    function place() {
      const free = [];
      for (let y = 0; y < ROWS; y++) for (let x = 0; x < COLS; x++)
        if (!body.some(b => b[0] === x && b[1] === y)) free.push([x, y]);
      food = free.length ? free[Math.floor(rnd() * free.length)] : null;
    }
    place();
    s.step = function (inputs) {
      s.events = [];
      if (s.over) return;
      s.tick++;
      const D = { 1: [-1, 0], 2: [1, 0], 3: [0, -1], 4: [0, 1] };
      for (const i of inputs) {
        const last = queue.length ? queue[queue.length - 1] : dir, d = D[i];
        if (d && queue.length < 3 && d[0] !== -last[0] && d[1] !== -last[1]) queue.push(d);
      }
      if (++wait < Math.max(5, 10 - Math.floor(s.score / 5))) return;
      wait = 0;
      if (queue.length) dir = queue.shift();
      const head = [body[0][0] + dir[0], body[0][1] + dir[1]];
      const eat = food && head[0] === food[0] && head[1] === food[1];
      const rest = eat ? body : body.slice(0, -1);
      if (head[0] < 0 || head[1] < 0 || head[0] >= COLS || head[1] >= ROWS ||
          rest.some(b => b[0] === head[0] && b[1] === head[1])) { s.over = true; s.events.push('over'); return; }
      body = [head].concat(rest);
      if (eat) { s.score++; s.events.push('point'); place(); if (!food) s.over = true; }
    };
    s.head = () => body[0]; s.food = () => food;
    s.draw = function (c) {
      G.bg(c, '#052e2b', '#0b1220');
      for (let y = 0; y < ROWS; y++) for (let x = y % 2; x < COLS; x += 2) G.rect(c, x * C, y * C, C, C, 'rgba(255,255,255,.035)');
      if (food) {
        const x = food[0] * C + C / 2, y = food[1] * C + C / 2;
        G.glow(c, '#ef4444', 18, () => G.circle(c, x, y + 1, 8, '#ef4444'));
        G.circle(c, x - 3, y - 2, 2.5, '#fecaca'); G.rect(c, x, y - 11, 2, 5, '#84cc16');
      }
      for (let i = body.length - 1; i >= 0; i--) {
        const b = body[i];
        G.glow(c, '#22c55e', i ? 0 : 16, () => G.round(c, b[0] * C + 1, b[1] * C + 1, C - 2, C - 2, 7,
          i ? 'hsl(' + (145 + i * 4 % 60) + ',70%,' + (52 - Math.min(18, i)) + '%)' : '#86efac'));
      }
      const h = body[0], cx = h[0] * C + C / 2, cy = h[1] * C + C / 2;
      for (const k of [-1, 1]) {
        const ex = cx + dir[0] * 3 + (dir[1] ? k * 4 : 0), ey = cy + dir[1] * 3 + (dir[0] ? k * 4 : 0);
        G.circle(c, ex, ey, 3, '#fff'); G.circle(c, ex + dir[0], ey + dir[1], 1.6, '#111');
      }
      G.text(c, '🍎 ' + s.score, 36, 16, 16);
    };
    return s;
  };
})(typeof window !== 'undefined' ? window : globalThis);
