// "Why the night loses money": two till receipts print out, and a flock of dots
// spells the three key numbers, one after another.
import { createSwarm } from "./swarm.js";
import { motion, loop } from "./motion.js";

const section = document.querySelector(".why");
const buttons = [...section.querySelectorAll(".numbers button")];
const swarm = createSwarm(section.querySelector("#swarm"), getComputedStyle(document.documentElement).getPropertyValue("--moon").trim());
let current = 0, held = 0;

function choose(i, snap) {
  current = i; held = 0;
  buttons.forEach((b, j) => b.setAttribute("aria-pressed", String(i === j)));
  swarm.show(buttons[i].querySelector("b").textContent, snap);
}

const till = section.querySelector(".receipts");
if (!motion.paused) {
  till.classList.add("waiting");
  new IntersectionObserver(([e], o) => { if (e.isIntersecting) { till.classList.replace("waiting", "printing"); o.disconnect(); } }, { threshold: 0.2 }).observe(till);
}

new ResizeObserver(() => swarm.resize()).observe(section);
buttons.forEach((b, i) => b.addEventListener("click", () => choose(i, motion.paused)));
await document.fonts.load("800 100px Archivo", "₹−0123456789").catch(() => {});
choose(0, true);
loop(section, (dt) => {
  swarm.step(dt);
  if (!swarm.busy() && (held += dt) > 5) choose((current + 1) % buttons.length);
});
