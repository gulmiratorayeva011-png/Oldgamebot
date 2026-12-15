/* Fon effektlari va konfetti. Ranglar tanlangan mavzudan olinadi. Tanlov shu qurilmada saqlanadi. */
const FX = (() => {
  const KINDS = ['aurora', 'stars', 'bubbles', 'snow', 'off'];
  let kind = 'aurora';
  try { const v = localStorage.getItem('fx'); if (KINDS.includes(v)) kind = v; } catch (e) {}
  const canvas = document.createElement('canvas');
  canvas.id = 'fx';
  const top = document.createElement('canvas');          // konfetti hamma narsaning ustida
  top.id = 'confetti';
  document.body.prepend(canvas, top);
  const c = canvas.getContext('2d'), tc = top.getContext('2d');
  const still = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  let W = 0, H = 0, dots = [], confetti = [], colors = ['#16a34a', '#4ade80'], raf = 0, last = 0;

  function reset() {
    W = canvas.width = top.width = innerWidth; H = canvas.height = top.height = innerHeight;
    const count = { aurora: 34, stars: 60, bubbles: 24, snow: 70, off: 0 }[kind];
    dots = Array.from({ length: count }, () => ({ x: Math.random() * W, y: Math.random() * H, r: Math.random(),
      vx: Math.random() - 0.5, vy: Math.random() - 0.5, p: Math.random() * 6.28 }));
  }
  function colorsFromTheme() {
    const style = getComputedStyle(document.documentElement);
    colors = ['--a1', '--a2'].map(n => style.getPropertyValue(n).trim() || '#16a34a');
  }
  const circle = (x, y, r, color, alpha) => {
    c.globalAlpha = alpha; c.fillStyle = color; c.beginPath(); c.arc(x, y, r, 0, 6.29); c.fill();
  };
  function orb(x, y, r, color, alpha) {
    const g = c.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, color); g.addColorStop(1, 'transparent');
    circle(x, y, r, g, alpha);
  }
  function paint(t) {
    c.clearRect(0, 0, W, H);
    const time = t / 1000;
    if (kind === 'aurora') {
      orb(W * (0.2 + 0.15 * Math.sin(time / 7)), H * (0.18 + 0.08 * Math.cos(time / 9)), W * 0.8, colors[0], 0.6);
      orb(W * (0.85 + 0.12 * Math.cos(time / 8)), H * (0.55 + 0.1 * Math.sin(time / 11)), W * 0.7, colors[1], 0.32);
      orb(W * (0.3 + 0.2 * Math.cos(time / 13)), H * (0.92 + 0.05 * Math.sin(time / 6)), W * 0.75, colors[0], 0.5);
    }
    for (const d of dots) {
      if (kind === 'snow') {
        d.y += 0.4 + d.r; d.x += Math.sin(time + d.p) * 0.4;
        circle(d.x, d.y, 1 + d.r * 2.6, '#ffffff', 0.25 + d.r * 0.4);
      } else if (kind === 'bubbles') {
        d.y -= 0.25 + d.r * 0.7; d.x += Math.sin(time + d.p) * 0.35;
        circle(d.x, d.y, 6 + d.r * 16, colors[1], 0.1);
        c.globalAlpha = 0.35; c.strokeStyle = colors[1]; c.stroke();
        circle(d.x - 3, d.y - 3 - d.r * 4, 1.5 + d.r * 2, '#ffffff', 0.35);
      } else {
        d.x += d.vx * 0.35; d.y += d.vy * 0.35;
        circle(d.x, d.y, kind === 'stars' ? 0.8 + d.r * 1.8 : 1 + d.r * 1.6, kind === 'stars' ? '#ffffff' : colors[1],
          kind === 'stars' ? 0.25 + 0.55 * Math.abs(Math.sin(time + d.p)) : 0.5);
      }
      d.x = (d.x + W + 20) % (W + 20); d.y = (d.y + H + 20) % (H + 20);
    }
    c.globalAlpha = 1;
  }
  function fall() {
    tc.clearRect(0, 0, W, H);
    for (const f of confetti) {
      f.x += f.vx; f.y += f.vy; f.vy += 0.18; f.a += f.va;
      tc.save(); tc.translate(f.x, f.y); tc.rotate(f.a); tc.fillStyle = f.color; tc.fillRect(-4, -2, 8, 5); tc.restore();
    }
    confetti = confetti.filter(f => f.y < H + 20);
    if (!confetti.length) tc.clearRect(0, 0, W, H);
  }
  function frame(t) {
    raf = 0;
    const game = document.querySelector('.game');
    if (t - last >= 30) {        // ~30 kadr: batareyani tejaydi
      last = t;
      if (!game && kind !== 'off' && !still) paint(t);
      if (confetti.length) fall();
    }
    run();
  }
  function run() {
    if (!raf && !document.hidden && (confetti.length || (kind !== 'off' && !still))) raf = requestAnimationFrame(frame);
  }
  function apply() { colorsFromTheme(); if (!dots.length && kind !== 'off') reset(); paint(performance.now()); run(); }

  addEventListener('resize', () => { reset(); paint(performance.now()); });
  document.addEventListener('visibilitychange', run);
  reset(); apply();
  return {
    KINDS,
    get kind() { return kind; },
    set(next) {
      if (!KINDS.includes(next)) return;
      kind = next;
      try { localStorage.setItem('fx', kind); } catch (e) {}
      reset(); apply();
    },
    apply,
    clear() { confetti = []; tc.clearRect(0, 0, W, H); },
    confetti() {
      if (still) return;
      const palette = [colors[0], colors[1], '#fde047', '#f472b6', '#60a5fa'];
      for (let i = 0; i < 110; i++) {
        confetti.push({ x: W / 2 + (Math.random() - 0.5) * 80, y: H * 0.45, vx: (Math.random() - 0.5) * 11, vy: -Math.random() * 11 - 2,
          a: Math.random() * 6, va: (Math.random() - 0.5) * 0.4, color: palette[i % palette.length] });
      }
      run();
    },
  };
})();
