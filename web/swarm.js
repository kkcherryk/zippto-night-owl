// Key numbers drawn by a flock of dots. Move through them and they scatter;
// press and hold and they circle the pointer; let go and they return.
export function createSwarm(canvas, color) {
  const ctx = canvas.getContext("2d");
  const pointer = { x: -1e4, y: -1e4, held: false };
  let w = 0, h = 0, dpr = 1, dots = [], sprite, text = "", time = 0;

  function points(count) {
    const off = document.createElement("canvas"); off.width = w; off.height = h;
    const g = off.getContext("2d", { willReadFrequently: true });
    const font = (px) => `800 ${px}px Archivo, system-ui, sans-serif`;
    g.font = font(100);
    const size = Math.min((w * 0.94 * 100) / g.measureText(text).width, h * 0.92);
    g.font = font(size); g.textBaseline = "alphabetic";
    const m = g.measureText(text);
    g.fillText(text, 2, (h + m.actualBoundingBoxAscent - m.actualBoundingBoxDescent) / 2);
    const px = g.getImageData(0, 0, w, h).data, all = [];
    for (let y = 0; y < h; y += 2) for (let x = 0; x < w; x += 2) if (px[(y * w + x) * 4 + 3] > 140) all.push([x, y]);
    for (let i = all.length - 1; i > 0; i--) { const j = (Math.random() * (i + 1)) | 0; [all[i], all[j]] = [all[j], all[i]]; }
    return Array.from({ length: count }, (_, i) => all[i % all.length] || [w / 2, h / 2]);
  }

  function aim(snap) {
    if (!text || !w) return;
    points(dots.length).forEach(([x, y], i) => {
      const d = dots[i]; d.hx = x; d.hy = y;
      if (snap) { d.x = x; d.y = y; d.vx = d.vy = 0; }
      else { d.vx += (Math.random() - 0.5) * 420; d.vy += (Math.random() - 0.5) * 420; }
    });
  }

  function resize() {
    const r = canvas.getBoundingClientRect();
    dpr = Math.min(devicePixelRatio || 1, 2);
    w = Math.round(r.width); h = Math.round(r.height);
    if (!w || !h) return;
    canvas.width = w * dpr; canvas.height = h * dpr;
    const rad = 1.5 * dpr;
    sprite = document.createElement("canvas"); sprite.width = sprite.height = Math.ceil(rad * 2 + 2);
    const g = sprite.getContext("2d"); g.fillStyle = color;
    g.beginPath(); g.arc(sprite.width / 2, sprite.height / 2, rad, 0, Math.PI * 2); g.fill();
    dots = Array.from({ length: Math.min(2600, Math.round(w * 5)) }, () => ({ x: 0, y: 0, vx: 0, vy: 0, hx: 0, hy: 0, k: 26 + Math.random() * 26, a: Math.random() * 6.28 }));
    aim(true); draw();
  }

  function draw() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    const o = sprite.width / 2;
    for (const d of dots) ctx.drawImage(sprite, d.x * dpr - o, d.y * dpr - o);
  }

  function step(dt) {
    if (!dots.length) return;
    time += dt;
    const damp = Math.exp(-6.5 * dt), ring = Math.min(h * 0.36, 90);
    for (const d of dots) {
      let tx = d.hx, ty = d.hy;
      if (pointer.held) {
        const a = d.a + time * 1.6, r = ring + (d.k - 39) * 0.9;
        tx = pointer.x + Math.cos(a) * r; ty = pointer.y + Math.sin(a) * r;
      } else {
        const dx = d.x - pointer.x, dy = d.y - pointer.y, q = dx * dx + dy * dy;
        if (q < 2500) { const len = Math.sqrt(q) || 1, f = (1 - len / 50) * 5200 * dt; d.vx += (dx / len) * f; d.vy += (dy / len) * f; }
      }
      d.vx = (d.vx + (tx - d.x) * d.k * dt) * damp; d.vy = (d.vy + (ty - d.y) * d.k * dt) * damp;
      d.x += d.vx * dt; d.y += d.vy * dt;
    }
    draw();
  }

  const at = (e) => { const r = canvas.getBoundingClientRect(); pointer.x = e.clientX - r.left; pointer.y = e.clientY - r.top; };
  const away = () => { pointer.held = false; pointer.x = pointer.y = -1e4; };
  canvas.addEventListener("pointermove", at);
  canvas.addEventListener("pointerdown", (e) => { at(e); pointer.held = true; });
  canvas.addEventListener("pointerup", (e) => { pointer.held = false; if (e.pointerType !== "mouse") away(); });
  canvas.addEventListener("pointerleave", away);
  canvas.addEventListener("pointercancel", away);

  return { step, resize, busy: () => pointer.held, show(t, snap) { text = t; aim(snap); if (snap && dots.length) draw(); } };
}
