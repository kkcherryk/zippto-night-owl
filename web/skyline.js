// "Two cities come close" section: each lit window is one order on an average night.
// The switches show the 8-week result of each recommendation, using totals from outputs/metrics.json.
import { motion } from "./motion.js";

const section = document.querySelector(".findings");
const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const SHAPES = [ // [width, height] per building, with 2 x 2 windows in each unit
  [[2, 6], [3, 10], [2, 8], [3, 5]], [[3, 7], [2, 11], [3, 6], [2, 5]],
  [[2, 8], [3, 6], [2, 9], [3, 6]], [[3, 5], [2, 9], [2, 7], [3, 8]],
];
const ACROSS = 13, FLOORS = 12.4;

const cities = [...section.querySelectorAll("[data-city]")].map((el, i) => {
  const windows = SHAPES[i].flatMap(([w, h], b) => Array.from({ length: w * h * 4 }, (_, k) => ({ b, x: (k % (w * 2)) / 2, y: Math.floor(k / (w * 2)) / 2 })));
  // Fixed shuffle, so the same windows light up on every visit
  let seed = 7 + i * 31;
  for (let k = windows.length - 1; k > 0; k--) { seed = (seed * 16807) % 2147483647; const j = seed % (k + 1); [windows[k], windows[j]] = [windows[j], windows[k]]; }
  return { el, canvas: el.querySelector("canvas"), orders: Number(el.dataset.orders), closes: el.hasAttribute("data-closes"), shape: SHAPES[i], windows, lit: 0, goal: 0 };
});

function draw(c) {
  const box = c.canvas.getBoundingClientRect(), dpr = Math.min(devicePixelRatio || 1, 2);
  if (!box.width) return;
  c.canvas.width = box.width * dpr; c.canvas.height = box.height * dpr;
  const g = c.canvas.getContext("2d"); g.scale(dpr, dpr);
  const u = Math.min(box.width / ACROSS, box.height / FLOORS), left = (box.width - ACROSS * u) / 2, wall = css("--tower"), far = css("--far"), off = css("--unlit"), on = css("--lamp");
  g.fillStyle = far; // hazy buildings behind
  [[0.3, 2.6, 6.6], [3.6, 2, 9], [6.4, 2.6, 10.6], [10, 2.7, 7.4]].forEach(([x, w, h]) => g.fillRect(left + x * u, box.height - h * u, w * u, h * u));
  const starts = []; let x = 0.3;
  c.shape.forEach(([w, h]) => { starts.push(x); g.fillStyle = wall; g.fillRect(left + x * u, box.height - (h + 0.7) * u, (w + 0.4) * u, (h + 0.7) * u); x += w + 0.8; });
  c.windows.forEach((p, k) => {
    g.fillStyle = k < c.lit ? on : off;
    g.fillRect(left + (starts[p.b] + 0.32 + p.x) * u, box.height - (p.y + 0.72) * u, 0.27 * u, 0.33 * u);
  });
}

const fee = section.querySelector("#fee"), close = section.querySelector("#close");
const out = section.querySelector("#outcome"), note = section.querySelector("#outcome-note"), results = JSON.parse(section.querySelector("#scenarios").textContent);
const isOn = (b) => b.getAttribute("aria-checked") === "true";
const lakh = (v) => `${v < 0 ? "−" : "+"}₹${(Math.abs(v) / 1e5).toFixed(2)} lakh`;
let shown = results.now, target = results.now, frame = 0, seen = false;

function tick() {
  let busy = false;
  cities.forEach((c) => {
    if (c.lit === c.goal) return;
    c.lit = motion.paused ? c.goal : c.lit + Math.sign(c.goal - c.lit); busy = true; draw(c);
  });
  if (shown !== target) { shown = motion.paused || Math.abs(target - shown) < 900 ? target : shown + (target - shown) * 0.12; busy = true; }
  out.textContent = lakh(shown); out.classList.toggle("up", shown > 0);
  frame = busy ? requestAnimationFrame(tick) : 0;
}
function update() {
  const key = isOn(fee) ? (isOn(close) ? "both" : "fee") : isOn(close) ? "close" : "now";
  target = results[key];
  note.textContent = { now: "over 8 weeks, with no changes", fee: "over 8 weeks, if every order pays ₹25", close: "over 8 weeks, with two cities closed at night", both: "over 8 weeks with both changes: just above break-even" }[key];
  cities.forEach((c) => { const shut = c.closes && isOn(close); c.goal = shut || !seen ? 0 : c.orders; c.el.classList.toggle("shut", shut); });
  if (!frame) frame = requestAnimationFrame(tick);
}
[fee, close].forEach((b) => b.addEventListener("click", () => { b.setAttribute("aria-checked", String(!isOn(b))); update(); }));
new ResizeObserver(() => cities.forEach(draw)).observe(section);
new IntersectionObserver(([e], o) => { if (e.isIntersecting) { seen = true; update(); o.disconnect(); } }, { threshold: 0.25 }).observe(section);
