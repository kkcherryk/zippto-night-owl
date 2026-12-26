// The sky runs in a loop: 30 seconds of day, a 15 second sunset, 30 seconds of night and a 15 second sunrise.
// The season, and the part of the loop the page opens on, come from the visitor's own clock.
// Add ?at=2026-07-01T14:00 to the address to preview another date and time.
export const DAY = 30, TURN = 15, LOOP = 2 * (DAY + TURN);
const STARTS = { day: 0, dusk: DAY, night: DAY + TURN, dawn: 2 * DAY + TURN };
const SEASONS = ["winter", "winter", "spring", "spring", "spring", "summer", "summer", "summer", "autumn", "autumn", "autumn", "winter"];
const smooth = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
const lerp = (a, b, k) => a + (b - a) * k;

export function opening(date) {
  const hour = date.getHours() + date.getMinutes() / 60, month = date.getMonth();
  const cold = Math.cos(((month + date.getDate() / 31) / 12) * 2 * Math.PI); // 1 in midwinter, -1 in midsummer
  const rise = 6.2 + 0.6 * cold, set = 18.3 - 0.6 * cold;
  const phase = Math.abs(hour - rise) < 0.8 ? "dawn" : Math.abs(hour - set) < 0.8 ? "dusk" : hour > rise && hour < set ? "day" : "night";
  return { season: SEASONS[month], phase, start: STARTS[phase] };
}

// Everything the city needs to know about the sky at one moment of the loop.
// Angles are in radians. "side" is measured to the right of the opening view, so the sun rises and sets where people are looking.
export function skyAt(seconds) {
  const t = ((seconds % LOOP) + LOOP) % LOOP, night = DAY + TURN, dawn = night + DAY;
  const phase = t < DAY ? "day" : t < night ? "dusk" : t < dawn ? "night" : "dawn";
  const low = phase === "dusk" ? (t - DAY) / TURN : phase === "dawn" ? (LOOP - t) / TURN : phase === "day" ? 0 : 1; // 0 = full day, 1 = full night
  const moon = (t - night + 6) / (DAY + 12); // the moon comes up as the sunset ends and goes down as the sunrise starts
  return {
    phase, day: 1 - smooth(0.12, 0.95, low), glow: Math.sin(Math.PI * Math.min(1, low / 1.05)) ** 1.5,
    arc: phase === "day" ? 0.5 + 1.5 * Math.sin((Math.PI * t) / DAY) ** 2 : lerp(0.5, -0.25, low), // sun: 0 is the horizon, past 1.57 it is behind the viewer
    side: phase === "day" ? lerp(-0.2, 0.1, t / DAY) : phase === "dusk" ? 0.1 : -0.2,
    drop: low, moon: moon > 0 && moon < 1 ? moon : null,
  };
}

export function visitorTime() {
  const asked = new Date(new URLSearchParams(location.search).get("at") ?? NaN);
  return Number.isNaN(asked.getTime()) ? new Date() : asked;
}
