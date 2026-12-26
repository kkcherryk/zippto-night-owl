// One switch for all animation on the page, plus a loop that only runs while its section is on screen.
const buttons = [...document.querySelectorAll("[data-pause]")];
const listeners = [];
export const motion = { paused: matchMedia("(prefers-reduced-motion: reduce)").matches };

function set(v) {
  motion.paused = v;
  buttons.forEach((b) => { b.textContent = v ? "Play animation" : "Pause animation"; });
  listeners.forEach((f) => f());
}
buttons.forEach((b) => b.addEventListener("click", () => set(!motion.paused)));
set(motion.paused);

export function loop(section, step) {
  let frame = 0, last = 0, visible = false;
  const tick = (now) => { frame = requestAnimationFrame(tick); step(Math.min((now - last) / 1000, 0.033)); last = now; };
  const run = () => {
    cancelAnimationFrame(frame);
    if (!motion.paused && visible && !document.hidden) { last = performance.now(); frame = requestAnimationFrame(tick); }
  };
  listeners.push(run);
  document.addEventListener("visibilitychange", run);
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; run(); }).observe(section);
}
