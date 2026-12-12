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
      G.rect(c, 0, 0, G.W, G.H, '#0e1512');
      body.forEach((b, i) => G.rect(c, b[0] * C + 1, b[1] * C + 1, C - 2, C - 2, i ? '#1f9d55' : '#4ade80'));
      if (food) G.rect(c, food[0] * C + 3, food[1] * C + 3, C - 6, C - 6, '#f87171');
    };
    return s;
  };
})(typeof window !== 'undefined' ? window : globalThis);
