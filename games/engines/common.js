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
  G.text = function (c, s, x, y, size, color) {
    c.fillStyle = color || '#fff'; c.font = 'bold ' + (size || 18) + 'px system-ui,sans-serif';
    c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(s, x, y);
  };
})(typeof window !== 'undefined' ? window : globalThis);
