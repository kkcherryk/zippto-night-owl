// Road rules for the city, kept apart from the 3D code so they can be tested.
// Streets form a grid with a crossing every 4 units. A vehicle follows a list of crossings, keeps to the left lane,
// stays behind whatever is ahead of it, and enters a crossing only when it is empty and there is room on the far side.
export const PITCH = 4, LANE = 0.27;
const BOX = 0.55, GAP = 0.22, START = 3, BRAKE = 7;

const key = ([x, z]) => `${x},${z}`;
const way = (a, b) => [Math.sign(b[0] - a[0]), Math.sign(b[1] - a[1])];

// Turns the corner points of a trip into every crossing along the way
export function crossings(corners) {
  const all = [corners[0]];
  corners.slice(1).forEach((to) => {
    let at = all[all.length - 1]; const [ux, uz] = way(at, to);
    while (at[0] !== to[0] || at[1] !== to[1]) { at = [at[0] + ux * PITCH, at[1] + uz * PITCH]; all.push(at); }
  });
  return all;
}

export function createStreets() {
  let fleet = []; const held = new Map(); // crossing -> the vehicle using it
  // "leg" is the stretch from one crossing to the next, "d" is how far along it the middle of the vehicle is
  const node = (v, i) => (v.round ? v.nodes[((i % v.nodes.length) + v.nodes.length) % v.nodes.length] : v.nodes[i]);
  const street = (v, i) => (node(v, i + 1) ? `${key(node(v, i))}>${key(node(v, i + 1))}` : null);
  const last = (v) => !v.round && v.leg === v.nodes.length - 2;

  // round: drives in a loop forever. Otherwise the trip ends at distance "end" along the last stretch.
  function add({ nodes, d = PITCH / 2, half, top, round = false, end = PITCH / 2 }) {
    const v = { nodes, leg: 0, d, half, top, round, end, speed: 0, wait: 0, done: false }, here = street(v, 0);
    if (fleet.some((o) => street(o, o.leg) === here && Math.abs(o.d - d) < o.half + half + 0.5)) return null; // no space yet
    fleet.push(v); return v;
  }
  function remove(v) { fleet = fleet.filter((o) => o !== v); held.forEach((o, k) => { if (o === v) held.delete(k); }); }

  function roomAhead(v) { // how far it may still move
    const here = street(v, v.leg), next = last(v) ? null : street(v, v.leg + 1), cross = key(node(v, v.leg + 1)), line = PITCH - BOX - v.half - 0.26;
    const mine = held.get(cross) === v;
    let room = last(v) ? v.end - v.d : mine ? Infinity : line - v.d;
    if (!last(v) && !mine && room < 0.9 && !held.has(cross)) {
      const clear = fleet.every((o) => o === v || street(o, o.leg) !== next || o.d - o.half > BOX + v.half * 2 + GAP * 2);
      if (clear) { held.set(cross, v); room = Infinity; }
    }
    fleet.forEach((o) => {
      if (o === v) return;
      const where = street(o, o.leg), far = where === here && o.d > v.d ? o.d - v.d : where === next && held.get(cross) === v ? PITCH - v.d + o.d : Infinity;
      room = Math.min(room, far - o.half - v.half - GAP);
    });
    return Math.max(0, room);
  }
  function step(dt) {
    [...fleet].sort((a, b) => b.wait - a.wait).forEach((v) => { // whoever has waited longest is served first
      const room = roomAhead(v);
      v.speed = Math.min(v.top, v.speed + START * dt, Math.sqrt(2 * BRAKE * room)); if (v.speed < 0.02) v.speed = 0;
      v.d += Math.min(room, v.speed * dt); v.wait = v.speed < 0.1 ? v.wait + dt : 0;
      if (v.d >= PITCH) { v.d -= PITCH; v.leg++; if (v.round) v.leg %= v.nodes.length; }
      if ((v.leg || v.round) && v.d > BOX + v.half + 0.04) { const k = key(node(v, v.leg)); if (held.get(k) === v) held.delete(k); }
      if (last(v) && v.end - v.d < 0.03) v.done = true;
    });
  }
  // Where the vehicle is and which way it points. Crossings are driven as a smooth curve from lane to lane.
  function pose(v) {
    const a = node(v, v.leg), b = node(v, v.leg + 1), u = way(a, b), half = PITCH / 8;
    const curve = (at, from, to, k) => {
      const side = (w) => [w[1] * LANE, -w[0] * LANE], [l1, l2] = [side(from), side(to)], straight = from[0] === to[0] && from[1] === to[1];
      const p = [0, 1].map((i) => at[i] - from[i] * half + l1[i]), q = [0, 1].map((i) => at[i] + to[i] * half + l2[i]), c = [0, 1].map((i) => (straight ? (p[i] + q[i]) / 2 : at[i] + l1[i] + l2[i]));
      const [x, z] = [0, 1].map((i) => (1 - k) ** 2 * p[i] + 2 * k * (1 - k) * c[i] + k * k * q[i]), [dx, dz] = [0, 1].map((i) => (1 - k) * (c[i] - p[i]) + k * (q[i] - c[i]));
      return { x, z, turn: Math.atan2(dx, dz) };
    };
    const before = v.leg || v.round ? node(v, v.leg - 1) : null, after = last(v) ? null : node(v, v.leg + 2);
    if (v.d < half && before) return curve(a, way(before, a), u, 0.5 + v.d / PITCH * 4);
    if (v.d > PITCH - half && after) return curve(b, u, way(b, after), (v.d - PITCH + half) / PITCH * 4);
    return { x: a[0] + u[0] * v.d + u[1] * LANE, z: a[1] + u[1] * v.d - u[0] * LANE, turn: Math.atan2(u[0], u[1]) };
  }
  return { add, remove, step, pose, get fleet() { return fleet; } };
}

// A few everyday vehicles, each with its own round trip. They stay clear of the park and cross the river only on the bridges.
const lap = ([x0, x1, z0, z1]) => crossings([[x0, z0], [x1, z0], [x1, z1], [x0, z1], [x0, z0]]).slice(0, -1);
export const LAPS = [["car", "#b3382c", [-6, 2, -2, 6]], ["truck", "#2f5d8a", [-2, 26, -6, 14]], ["car", "#e4e2dc", [-2, 10, 2, 10]], ["van", "#d8a72c", [-22, -2, 2, 14]], ["suv", "#30465e", [2, 10, -10, 6]], ["truck", "#b5542a", [-10, 6, 6, 18]]]
  .map(([kind, paint, box]) => ({ kind, paint, nodes: lap(box) }));

// The way from the store at (0, 0), whose door is on the street z = 2, to a home in the block at (hx, hz)
export function toHome([hx, hz]) {
  const out = hx < 0 ? -1 : 1, rx = hx > 0 ? hx - 2 : hx + 2, rz = hz > 1 ? hz - 2 : hz + 2;
  return crossings([[-2 * out, 2], [rx, 2], [rx, rz], [rx + (hx > 0 ? 4 : -4), rz]]);
}
export const reachable = ([hx, hz]) => !(hx === 0 && hz === 4); // straight across from the store: nothing to drive
