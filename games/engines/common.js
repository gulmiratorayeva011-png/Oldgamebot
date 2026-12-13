/* Barcha o'yinlar uchun umumiy kod. Brauzerda ham, serverda (Node) ham aynan shu ishlaydi. */
(function (root) {
  const G = root.GameEngines || (root.GameEngines = {});
  G.t = s => s;
  G.W = 360; G.H = 540; G.TPS = 60;
  G.rng = function (seed) {           // mulberry32: bir xil seed -> bir xil o'yin
    let a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      let t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  };
  G.KEY = { LEFT: 1, RIGHT: 2, UP: 3, DOWN: 4, ACTION: 5, DROP: 6 };
  G.rect = function (c, x, y, w, h, color) { c.fillStyle = color; c.fillRect(x, y, w, h); };
  // ---- bezak (faqat chizishda ishlatiladi, o'yin mantig'iga ta'sir qilmaydi) ----
  G.lin = function (c, x0, y0, x1, y1, a, b) {
    const g = c.createLinearGradient(x0, y0, x1, y1); g.addColorStop(0, a); g.addColorStop(1, b); return g;
  };
  G.bg = function (c, top, bottom) { G.rect(c, 0, 0, G.W, G.H, G.lin(c, 0, 0, 0, G.H, top, bottom)); };
  G.round = function (c, x, y, w, h, r, color) {
    r = Math.max(0, Math.min(r, w / 2, h / 2));
    c.beginPath(); c.moveTo(x + r, y); c.arcTo(x + w, y, x + w, y + h, r); c.arcTo(x + w, y + h, x, y + h, r);
    c.arcTo(x, y + h, x, y, r); c.arcTo(x, y, x + w, y, r); c.closePath(); c.fillStyle = color; c.fill();
  };
  G.block = function (c, x, y, w, h, r, color) {   // hajmli g'isht
    G.round(c, x, y, w, h, r, color);
    G.round(c, x + 2, y + 2, w - 4, h * 0.36, r, 'rgba(255,255,255,.28)');
    G.round(c, x + 2, y + h - 5, w - 4, 3, 2, 'rgba(0,0,0,.28)');
  };
  G.circle = function (c, x, y, r, color) { c.fillStyle = color; c.beginPath(); c.arc(x, y, r, 0, Math.PI * 2); c.fill(); };
  G.glow = function (c, color, blur, paint) { c.save(); c.shadowColor = color; c.shadowBlur = blur; paint(); c.restore(); };
  G.stars = function (c, tick, speed) {
    for (let i = 0; i < 46; i++) {
      const y = (i * 97 + tick * speed * (1 + i % 3) / 3) % G.H;
      G.rect(c, (i * 53) % G.W, y, 1 + i % 2, 1 + i % 2, 'rgba(255,255,255,' + (0.25 + (i % 4) * 0.15) + ')');
    }
  };
  G.text = function (c, s, x, y, size, color) {
    c.fillStyle = color || '#fff'; c.font = 'bold ' + (size || 18) + 'px system-ui,sans-serif';
    c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(s, x, y);
  };
})(typeof window !== 'undefined' ? window : globalThis);
