// Runs the 3D city behind the opening screen.
import { motion, loop } from "./motion.js";
import { opening, visitorTime } from "./sky.js";

const section = document.querySelector(".hero");
const canvas = document.querySelector("#city");
const total = document.querySelector("#total");
const buttons = [...document.querySelectorAll(".hours button")];

function show(hour, sum) {
  buttons.forEach((b, i) => b.setAttribute("aria-pressed", String(i === hour)));
  total.textContent = sum;
}
async function start() {
  const sky = opening(visitorTime()), shade = document.querySelector(".daylight");
  document.querySelector("#sky").textContent = `A full day passes every 90 seconds, starting from your time of day, in ${sky.season}. Orders shown are midnight to 4 AM.`;
  try {
    await document.fonts.load("800 44px Archivo").catch(() => {});
    const { createCity } = await import("./city.js");
    const city = createCity(canvas, buttons.map((b) => Number(b.querySelector("b").textContent)), show, sky, ({ day }) => { const o = day.toFixed(2); if (shade.dataset.o !== o) shade.style.opacity = shade.dataset.o = o; });
    new ResizeObserver(city.resize).observe(canvas);
    buttons.forEach((b, i) => b.addEventListener("click", () => (motion.paused ? city.still(i) : city.setHour(i))));
    city.resize();
    if (motion.paused) city.still(0);
    loop(section, city.step);
  } catch { canvas.hidden = true; } // no WebGL: the hourly numbers below still tell the story
}
start();
