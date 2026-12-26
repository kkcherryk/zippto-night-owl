// A 3D city that goes from day to night and back. Every scooter that leaves the store is one order,
// and the number per hour is Zippto's real average, so the streets empty as the night goes on.
import * as THREE from "three";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { FullScreenQuad } from "three/addons/postprocessing/Pass.js";
import { createSnow } from "./snow.js";
import { createScooter } from "./vehicles.js";
import { createTraffic } from "./traffic.js";
import { createStreets, toHome, reachable } from "./streets.js";
import { skyAt } from "./sky.js";

const HOUR_SECONDS = 12;
const HALF = 34, REACH = 31, DELIVER = 11;
const ROADS = Array.from({ length: 16 }, (_, i) => -30 + i * 4), BLOCKS = Array.from({ length: 15 }, (_, i) => -28 + i * 4);

// The layout borrows ideas from New York: a grid, a big park, a river on one side, a downtown skyline
const RIVER = 3.3, riverX = (z) => 17 + 2.4 * Math.sin(z * 0.12), BRIDGES = [-6, 14];
const PARK = { x0: -17.5, x1: -6.5, z0: -21.5, z1: -6.5 };
const inPark = (x, z, m = 0) => x > PARK.x0 + m && x < PARK.x1 - m && z > PARK.z0 + m && z < PARK.z1 - m;
const POND = { x: -12.6, z: -11.6, rx: 2.5, rz: 1.5 };

// Opening camera: turn around the city, height angle, distance (radians, radians, units)
const START = [0.42, 0.39, 43];

const seeded = (seed) => () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;
const rnd = seeded(7); // fixed, so the city looks the same on every visit

// What each season changes: lawn, tree colours [hue, spread, saturation, lightness], and specks painted on the ground
const LAWN = { spring: "#6f9a4e", summer: "#4f8a4a", autumn: "#8d8142", winter: "#7d8a72" };
const LEAVES = { spring: [[0.27, 0.05, 0.42, 0.42], [0.95, 0.03, 0.55, 0.72]], summer: [[0.31, 0.06, 0.45, 0.32]], autumn: [[0.05, 0.07, 0.72, 0.42], [0.11, 0.03, 0.7, 0.48]], winter: [[0.36, 0.05, 0.2, 0.36], [0.1, 0.02, 0.12, 0.66]] };
const SPECKS = {
  spring: { count: 1500, size: 3, alpha: 0.7, colors: ["#f6c9d3", "#fff3f0", "#f0a8bb"] }, summer: { count: 700, size: 3, alpha: 0.4, colors: ["#e9d27a", "#7fb061"] },
  autumn: { count: 2600, size: 4, alpha: 0.75, colors: ["#c9662b", "#dd9a3c", "#8f4522"] }, winter: { count: 900, size: 15, alpha: 0.2, colors: ["#ffffff", "#f1ece6"] },
};
const any = (list) => list[Math.floor(Math.random() * list.length)];

function paint(w, h, fn) {
  const c = document.createElement("canvas"); c.width = w; c.height = h; fn(c.getContext("2d"), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}
const glowMap = () => paint(64, 64, (g) => {
  const r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  r.addColorStop(0, "#fff"); r.addColorStop(0.3, "rgba(255,255,255,.5)"); r.addColorStop(1, "rgba(255,255,255,0)");
  g.fillStyle = r; g.fillRect(0, 0, 64, 64);
});

// Night colours follow the page colours: blues are moved to --hue, warm lights and trees stay as they are
const theme = getComputedStyle(document.documentElement), accent = theme.getPropertyValue("--moon").trim();
const hue = parseFloat(theme.getPropertyValue("--hue")), sat = parseFloat(theme.getPropertyValue("--sat"));
function tint(hex) {
  const c = new THREE.Color(hex), hsl = c.getHSL({}, THREE.SRGBColorSpace);
  return `#${c.setHSL(hue / 360, Math.min(1, hsl.s * sat), hsl.l, THREE.SRGBColorSpace).getHexString()}`;
}

const mix = (a, b, k) => `#${new THREE.Color(a).lerp(new THREE.Color(b), k).getHexString()}`;

// Blends a material between its night and its day picture. Every such material shares one "how light is it" number.
function twoFaced(material, [night, day], light) {
  material.map = night;
  material.onBeforeCompile = (s) => {
    s.uniforms.dayMap = { value: day }; s.uniforms.daylight = light;
    s.fragmentShader = `uniform sampler2D dayMap; uniform float daylight;\n${s.fragmentShader.replace("#include <map_fragment>", "diffuseColor *= mix(texture2D(map, vMapUv), texture2D(dayMap, vMapUv), daylight);")}`;
  };
  return material;
}

export function createCity(canvas, ordersPerHour, onOrder, { season, start }, onSky) {
  let noon = false; // which picture is being painted right now
  const by = (night, day) => (noon ? day : tint(night));
  const both = (w, h, fn) => [false, true].map((v) => { noon = v; return paint(w, h, fn); });
  const daylight = { value: 1 }, shifting = []; // plain colours that change with the light
  const shift = (color, night, day) => { shifting.push([color, new THREE.Color(night), new THREE.Color(day)]); return color; };
  const plain = (night, day) => { const m = new THREE.MeshLambertMaterial(); shift(m.color, tint(night), day); return m; };
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  const scene = new THREE.Scene(), city = new THREE.Group(); scene.add(city);
  const camera = new THREE.PerspectiveCamera(34, 1, 1, 220);
  const deep = theme.getPropertyValue("--deep").trim();
  const backdrop = paint(4, 256, () => {}), air = backdrop.image.getContext("2d"); scene.background = backdrop;
  scene.fog = new THREE.Fog(deep, 42, 74);
  const dome = new THREE.HemisphereLight(); shift(dome.color, tint("#9db7ff"), "#d6e6ef"); shift(dome.groundColor, tint("#1a2238"), "#a8927a"); scene.add(dome);
  const beam = new THREE.DirectionalLight(); scene.add(beam); // one light is the sun by day and the moon by night
  // Soft shadows. They are drawn again as the sun, the cars and the riders move.
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap; renderer.shadowMap.autoUpdate = false;
  const shade = beam.shadow, reach = 33; beam.castShadow = true; shade.radius = innerWidth > 820 ? 3.5 : 2;
  shade.mapSize.setScalar(innerWidth > 820 ? 4096 : 2048); shade.bias = -0.0006; shade.normalBias = 0.05;
  Object.assign(shade.camera, { left: -reach, right: reach, top: reach, bottom: -reach, near: 5, far: 110 });
  const shadowed = (mesh, casts = true) => { mesh.castShadow = casts; mesh.receiveShadow = true; city.add(mesh); };

  // ---- streets
  const S = 2048, U = S / (HALF * 2), at = (v) => (v + HALF) * U;
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(HALF * 2, HALF * 2), twoFaced(new THREE.MeshLambertMaterial({ transparent: true }), both(S, S, (g) => {
    g.fillStyle = by("#2a3350", "#77706a"); g.fillRect(0, 0, S, S);
    g.fillStyle = by("#414e72", "#b3a595"); BLOCKS.forEach((x) => BLOCKS.forEach((z) => g.fillRect(at(x - 1.5), at(z - 1.5), 3 * U, 3 * U)));
    g.strokeStyle = by("#a9b6d8", "#efe6d6"); g.lineWidth = 1.5; g.setLineDash([10, 12]);
    ROADS.forEach((r) => { g.beginPath(); g.moveTo(at(r), 0); g.lineTo(at(r), S); g.moveTo(0, at(r)); g.lineTo(S, at(r)); g.stroke(); });
    // park: lawn, paths and a pond
    const p = PARK; g.setLineDash([]);
    g.fillStyle = mix(LAWN[season], "#0f2a22", noon ? 0 : 0.45); g.fillRect(at(p.x0), at(p.z0), (p.x1 - p.x0) * U, (p.z1 - p.z0) * U);
    g.strokeStyle = "#a59f8a"; g.lineWidth = 0.28 * U; g.beginPath();
    g.moveTo(at(p.x0), at(p.z1)); g.bezierCurveTo(at(-13), at(-8), at(-16), at(-15), at(p.x1), at(p.z0));
    g.moveTo(at(p.x0), at(p.z0)); g.bezierCurveTo(at(-9), at(-20), at(-7), at(-14), at(p.x1), at(p.z1));
    g.moveTo(at(p.x0), at(-14.6)); g.lineTo(at(p.x1), at(-14.6)); g.stroke();
    g.beginPath(); g.ellipse(at(POND.x), at(POND.z), POND.rx * U, POND.rz * U, 0.2, 0, 7); g.fillStyle = by("#3b6fa3", "#6f9fb0"); g.fill(); g.strokeStyle = "#a9a48c"; g.lineWidth = 0.12 * U; g.stroke();
    // riverside walk, under the water strip
    g.strokeStyle = by("#6d7ba0", "#a89b8b"); g.lineWidth = (RIVER * 2 + 0.9) * U; g.beginPath();
    for (let z = -HALF; z <= HALF; z++) g.lineTo(at(riverX(z)), at(z));
    g.stroke();
    // season: specks scattered over the lawn and pavements
    const speck = SPECKS[season], loose = seeded(99);
    for (let i = 0; i < speck.count; i++) {
      const lawn = loose() < 0.55, x = lawn ? p.x0 + loose() * (p.x1 - p.x0) : (loose() - 0.5) * 2 * HALF, z = lawn ? p.z0 + loose() * (p.z1 - p.z0) : (loose() - 0.5) * 2 * HALF;
      g.globalAlpha = speck.alpha * (0.4 + loose() * 0.6); g.fillStyle = speck.colors[Math.floor(loose() * speck.colors.length)];
      g.beginPath(); g.ellipse(at(x), at(z), speck.size * (0.5 + loose()), speck.size * (0.3 + loose() * 0.6), loose() * 3, 0, 7); g.fill();
    }
    g.globalAlpha = 1;
    const edge = g.createRadialGradient(S / 2, S / 2, S * 0.42, S / 2, S / 2, S * 0.5);
    edge.addColorStop(0, "#000"); edge.addColorStop(1, "rgba(0,0,0,0)");
    g.globalCompositeOperation = "destination-in"; g.fillStyle = edge; g.fillRect(0, 0, S, S);
  }), daylight));
  ground.rotation.x = -Math.PI / 2; shadowed(ground, false);

  // ---- buildings: one texture tile is 8 x 8 windows, repeated by real size
  // Height map: white wall, dark windows with a soft edge, so the windows look set into the wall
  const relief = paint(256, 256, (g) => {
    g.fillStyle = "#fff"; g.fillRect(0, 0, 256, 256);
    for (let i = 0; i < 64; i++) [["#aaa", 5], ["#555", 6], ["#000", 7]].forEach(([shade, m]) => { g.fillStyle = shade; g.fillRect((i % 8) * 32 + m, Math.floor(i / 8) * 32 + m, 32 - m * 2, 34 - m * 2); });
  });
  relief.wrapS = relief.wrapT = THREE.RepeatWrapping; relief.colorSpace = THREE.NoColorSpace;
  const facades = [["#3a4560", "#c4a888", 0.07], ["#4a4f63", "#d8c9b4", 0.04], ["#343d57", "#a9795c", 0.09], ["#514b57", "#b9ab9c", 0.05]].map(([wall, sunlit, lit]) => {
    const cells = Array.from({ length: 64 }, () => [rnd() < lit, rnd()]);
    const draw = (glow) => (glow ? paint : both)(256, 256, (g) => {
      g.fillStyle = glow ? "#000" : by(wall, sunlit); g.fillRect(0, 0, 256, 256);
      cells.forEach(([on, k], i) => {
        const x = (i % 8) * 32 + 7, y = Math.floor(i / 8) * 32 + 7;
        g.fillStyle = on && (glow || !noon) ? (k < 0.85 ? "#e0a864" : "#c9b8a4") : glow ? "#000" : by("#1a2135", k < 0.3 ? "#7d95a0" : "#566670");
        g.globalAlpha = on && glow ? 0.45 + k * 0.55 : 1; g.fillRect(x, y, 18, 20); g.globalAlpha = 1;
      });
    });
    const maps = draw(false), emissiveMap = draw(true);
    [...maps, emissiveMap].forEach((t) => { t.wrapS = t.wrapT = THREE.RepeatWrapping; });
    return twoFaced(new THREE.MeshLambertMaterial({ emissiveMap, emissive: 0xffffff, bumpMap: relief, bumpScale: 2.5 }), maps, daylight);
  });
  const frost = season === "winter" ? 0.1 : 0, roof = plain(mix("#3b4664", "#ffffff", frost), mix("#b8a48e", "#ffffff", frost)); // a little frost in winter
  // Buildings are collected per material and merged, so the whole city is a handful of draw calls
  const parts = new Map();
  function add(geometry, mat, keep) {
    if (!parts.has(mat)) parts.set(mat, { position: [], normal: [], uv: [], index: [] });
    const out = parts.get(mat), base = out.position.length / 3;
    ["position", "normal", "uv"].forEach((k) => out[k].push(...geometry.attributes[k].array));
    geometry.groups.forEach((g, side) => { if (keep(side)) for (let i = g.start; i < g.start + g.count; i++) out.index.push(geometry.index.array[i] + base); });
  }
  const isRoof = (side) => side === 2, isWall = (side) => side !== 2 && side !== 3;
  const block = (w, h, d, x, z, y = 0) => new THREE.BoxGeometry(w, h, d).translate(x, y + h / 2, z);
  // A box with extra points near its edges. Each of those points is displaced onto a curve, which rounds the
  // edges and gives smooth shading. The base sits a little below y, and windows are fitted to the flat part of the wall.
  const v3 = new THREE.Vector3();
  function soft(w, h, d, x, z, y = 0, du = 0) {
    const r = Math.min(0.13, w * 0.11, d * 0.11, h * 0.3), g = new THREE.BoxGeometry(1, 1, 1, 5, 5, 5);
    const { position: p, normal: n, uv } = g.attributes, half = [w / 2 - r, (h + r) / 2 - r, d / 2 - r];
    const step = (c) => { const i = Math.round((c + 0.5) * 5); return i < 3 ? [-1, (i - 2) / 2] : [1, (i - 3) / 2]; };
    const fit = (size) => Math.max(1, Math.round(size * 3.36)) / 8, clamp = (v) => Math.min(1, Math.max(0, v));
    for (let i = 0; i < p.count; i++) {
      const [sx, ox] = step(p.getX(i)), [sy, oy] = step(p.getY(i)), [sz, oz] = step(p.getZ(i));
      v3.set(ox, oy, oz).normalize(); n.setXYZ(i, v3.x, v3.y, v3.z);
      const px = sx * half[0] + v3.x * r, py = sy * half[1] + v3.y * r + (h - r) / 2, pz = sz * half[2] + v3.z * r;
      p.setXYZ(i, x + px, y + py, z + pz);
      const side = i < 72, along = side ? pz : px, flat = half[side ? 2 : 0]; // the first 72 points are the two x walls
      uv.setXY(i, clamp((along + flat) / (flat * 2)) * fit(flat * 2) + du, clamp(py / (h - r)) * fit(h - r));
    }
    return g;
  }
  function building(x, z, w, d, h) {
    const g = soft(w, h, d, x, z, 0, Math.floor(rnd() * 8) / 8);
    add(g, facades[Math.floor(rnd() * 4)], isWall); add(g, roof, isRoof);
    if (rnd() < 0.6) add(soft(w * 0.3, 0.18, d * 0.3, x + w * 0.15, z - d * 0.1, h), roof, (side) => side !== 3);
  }
  const homes = [], beacons = [];
  function tower(x, z, h) { // a stepped tower with a mast and a red warning light
    const w = 2.5 + rnd() * 0.3, f = 0.55 + rnd() * 0.12;
    building(x, z, w, w, h * f);
    const up = (size, y, height) => {
      const g = soft(size, height, size, x, z, y), m = facades[Math.floor(rnd() * 4)]; add(g, m, isWall); add(g, roof, isRoof);
    };
    up(w * 0.72, h * f, h * (0.85 - f)); up(w * 0.42, h * 0.85, h * 0.15);
    if (h > 7) { add(block(0.09, 1.7, 0.09, x, z, h), roof, () => true); beacons.push(x, h + 1.75, z); }
  }
  // Skyline: tallest in two clusters, low rows of houses elsewhere
  const skyline = (x, z) => Math.max(Math.exp(-((x - 5) ** 2 + (z + 18) ** 2) / 62), 0.72 * Math.exp(-((x + 17) ** 2 + (z - 13) ** 2) / 46), x > 21 ? 0.42 : 0);
  BLOCKS.forEach((x) => BLOCKS.forEach((z) => {
    const far = Math.hypot(x, z);
    if ((!x && !z) || far > REACH || inPark(x, z) || Math.abs(x - riverX(z)) < RIVER + 2.1) return;
    if (far < DELIVER) homes.push([x, z]);
    const sky = skyline(x, z), pairs = [-0.68, 0.68];
    if (sky > 0.3 && rnd() < 0.85) return tower(x, z, 3.2 + sky * (4.5 + rnd() * 5));
    const kind = rnd(), low = far < 9 ? 0.34 : 1; // keep the streets around the store open to view
    if (kind < 0.3) [-0.96, 0, 0.96].forEach((o) => pairs.forEach((q) => building(x + o, z + q, 0.86, 1.1, 0.5 + rnd() * 0.5))); // small houses
    else if (kind < 0.55) building(x, z, 2.5, 2.5, (1.1 + rnd() * 2.2) * low);
    else if (kind < 0.8) pairs.forEach((o) => building(x + o, z, 1.2, 2.5, (0.9 + rnd() * 2.2) * low));
    else pairs.forEach((o) => pairs.forEach((q) => building(x + o, z + q, 1.2, 1.2, (0.8 + rnd() * 2) * low)));
  }));

  // ---- bridges
  const steel = plain("#7f8db3", "#c9beb0"), all = () => true;
  const cable = [], bridgeLights = [];
  BRIDGES.forEach((z) => {
    const c = riverX(z), span = RIVER + 1.1;
    add(block(span * 2, 0.12, 1, c, z, 0.16), steel, all);
    [-1.9, 1.9].forEach((o) => { [-0.44, 0.44].forEach((q) => add(block(0.16, 2.1, 0.12, c + o, z + q), steel, all)); add(block(0.16, 0.14, 1, c + o, z, 1.75), steel, all); });
    const sag = (x) => (Math.abs(x) <= 1.9 ? 0.75 + 1.35 * (x / 1.9) ** 2 : 2.1 - 1.8 * ((Math.abs(x) - 1.9) / (span - 1.9)));
    [-0.46, 0.46].forEach((q) => { for (let x = -span; x < span - 0.01; x += span / 14) {
      const n = x + span / 14; cable.push(c + x, sag(x), z + q, c + n, sag(n), z + q, c + x, sag(x), z + q, c + x, 0.28, z + q); bridgeLights.push(c + x, sag(x), z + q);
    } });
  });
  city.add(new THREE.LineSegments(new THREE.BufferGeometry().setAttribute("position", new THREE.Float32BufferAttribute(cable, 3)), new THREE.LineBasicMaterial({ color: tint("#9fb0d8") })));

  // ---- river: a curved strip with light streaks that drift downstream
  const water = both(256, 512, (g) => {
    const rnd = seeded(41); g.fillStyle = by("#15356b", "#5f8c9c"); g.fillRect(0, 0, 256, 512);
    for (let i = 0; i < 260; i++) { g.globalAlpha = 0.1 + rnd() * 0.35; g.fillStyle = rnd() < 0.35 ? (noon ? "#ffffff" : "#ffd28a") : by("#7fa6e6", "#a9cbd4"); g.fillRect(rnd() * 256, rnd() * 512, 8 + rnd() * 34, 1.5 + rnd() * 2); }
  });
  water.forEach((w) => { w.wrapT = THREE.RepeatWrapping; });
  const wp = [], wu = [], wi = [];
  for (let z = -HALF, k = 0; z <= HALF; z++, k++) {
    [-RIVER, RIVER].forEach((o, side) => { wp.push(riverX(z) + o, 0.03, z); wu.push(side, z / 9); });
    if (z < HALF) wi.push(k * 2, k * 2 + 2, k * 2 + 1, k * 2 + 1, k * 2 + 2, k * 2 + 3);
  }
  const river = new THREE.BufferGeometry(); river.setIndex(wi);
  river.setAttribute("position", new THREE.Float32BufferAttribute(wp, 3)); river.setAttribute("uv", new THREE.Float32BufferAttribute(wu, 2));
  river.computeVertexNormals(); shadowed(new THREE.Mesh(river, twoFaced(new THREE.MeshLambertMaterial(), water, daylight)), false);
  const boat = new THREE.Group();
  const deck = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.18, 1.5).translate(0, 0.12, 0), new THREE.MeshLambertMaterial({ color: tint("#dfe5f2") }));
  const cabin = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.22, 0.8).translate(0, 0.32, -0.1), new THREE.MeshBasicMaterial({ color: 0xffd28a }));
  boat.add(deck, cabin); city.add(boat);

  // ---- trees
  const spotsForTrees = [];
  for (let i = 0; i < 900 && spotsForTrees.length < 230; i++) {
    const x = PARK.x0 + rnd() * (PARK.x1 - PARK.x0), z = PARK.z0 + rnd() * (PARK.z1 - PARK.z0);
    if (inPark(x, z, 0.35) && ((x - POND.x) / (POND.rx + 0.5)) ** 2 + ((z - POND.z) / (POND.rz + 0.5)) ** 2 > 1 && Math.abs(z + 14.6) > 0.4) spotsForTrees.push([x, z]);
  }
  for (let z = -29; z < 30; z += 1.5) if (!BRIDGES.some((b) => Math.abs(b - z) < 1.2) && Math.hypot(riverX(z), z) < REACH) spotsForTrees.push([riverX(z) - RIVER - 0.75, z]);
  const foliage = new THREE.MeshLambertMaterial({ flatShading: true }); shift(foliage.color, "#c8c8c8", "#ffffff");
  const leaves = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(0.34, 0), foliage, spotsForTrees.length);
  const m4 = new THREE.Matrix4(), q4 = new THREE.Quaternion(), leaf = new THREE.Color();
  spotsForTrees.forEach(([x, z], i) => {
    const k = 0.7 + rnd() * 0.8;
    leaves.setMatrixAt(i, m4.compose(new THREE.Vector3(x, 0.42 * k, z), q4.setFromAxisAngle(new THREE.Vector3(0, 1, 0), rnd() * 6), new THREE.Vector3(k, k * 1.25, k)));
    const kind = LEAVES[season], [hu, spread, sa, li] = kind[rnd() < 0.72 ? 0 : kind.length - 1];
    leaves.setColorAt(i, leaf.setHSL((hu + (rnd() - 0.5) * spread + 1) % 1, sa, li + (rnd() - 0.5) * 0.1));
  });
  shadowed(leaves);

  parts.forEach((p, mat) => {
    const g = new THREE.BufferGeometry();
    Object.entries({ position: 3, normal: 3, uv: 2 }).forEach(([k, n]) => g.setAttribute(k, new THREE.Float32BufferAttribute(p[k], n)));
    g.setIndex(p.index); shadowed(new THREE.Mesh(g, mat));
  });

  // ---- the night store
  shadowed(new THREE.Mesh(soft(2.7, 1, 2.4, 0, -0.1), plain("#8a97b8", "#e0d3c2")));
  const front = new THREE.MeshBasicMaterial({ map: paint(512, 190, (g, w, h) => {
    g.fillStyle = "#fff3c4"; g.fillRect(0, 0, w, h);
    for (let s = 0; s < 3; s++) for (let i = 0; i < 30; i++) { // stocked shelves behind the glass
      g.fillStyle = ["#c2410c", "#15803d", "#1d4ed8", "#b91c1c", "#a16207", "#e5e7eb"][Math.floor(rnd() * 6)];
      g.fillRect(12 + i * 16.4, 82 + s * 34 - 4 - rnd() * 8, 12, 24);
    }
    g.fillStyle = tint("#1e3a8a"); g.fillRect(0, 0, w, 62);
    g.fillStyle = accent; g.font = "800 44px Archivo, sans-serif"; g.textAlign = "center"; g.fillText("NIGHT STORE", w / 2, 46);
    g.fillStyle = tint("#334155"); for (let i = 0; i <= 4; i++) g.fillRect((i * w) / 4 - 4, 62, 8, h);
  }) });
  const glass = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 0.96), front); glass.position.set(0, 0.5, 1.115); city.add(glass);
  const lamp = new THREE.PointLight(0xffe08a, 15, 9); lamp.position.set(0, 1.5, 2.3); city.add(lamp);

  // ---- street lights
  const spots = []; ROADS.forEach((x) => ROADS.forEach((z) => { if (Math.hypot(x, z) < REACH && !inPark(x, z) && Math.abs(x - riverX(z)) > RIVER + 0.6) spots.push(x + 0.45, 0.55, z + 0.45); }));
  for (let i = 0; i < 26; i++) spots.push(PARK.x0 + rnd() * 11, 0.5, PARK.z0 + rnd() * 15);
  const glow = glowMap(), nightOnly = []; // lamps and stars that fade out in the morning
  const lights3d = (list, color, size, fog = true) => {
    const g = list.isBufferGeometry ? list : new THREE.BufferGeometry().setAttribute("position", new THREE.Float32BufferAttribute(list, 3));
    const p = new THREE.Points(g, new THREE.PointsMaterial({ map: glow, color, size, fog, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
    p.frustumCulled = false; nightOnly.push(p.material); city.add(p); return p;
  };
  lights3d(bridgeLights, tint("#cfe0ff"), 0.4);
  const warning = lights3d(beacons, 0xff4433, 1.1);
  const stars = []; for (let i = 0; i < 420; i++) { const a = rnd() * 6.283, e = 0.03 + rnd() * 0.9; stars.push(Math.cos(a) * Math.cos(e) * 120, Math.sin(e) * 120, Math.sin(a) * Math.cos(e) * 120); }
  lights3d(stars, tint("#bfd0ff"), 0.9, false);
  lights3d(spots, 0xffb95e, 0.75);

  // ---- the sun and the moon, far behind the city
  const orb = (color, size, halo) => {
    const g = new THREE.Group(), face = (map, scale, opacity) => {
      const s = new THREE.Sprite(new THREE.SpriteMaterial({ map, color, fog: false, transparent: true, opacity, depthWrite: false })); s.scale.setScalar(scale); g.add(s);
    };
    face(glow, size * halo, 0.45); face(paint(128, 128, (c) => { c.fillStyle = "#fff"; c.arc(64, 64, 61, 0, 7); c.fill(); }), size, 1); scene.add(g); return g;
  };
  const sun = orb("#ffb35c", 6.5, 5), moon = orb(tint("#e6ecff"), 3.2, 3.5);
  const facing = (side, out, y, to) => to.set(Math.sin(START[0] + side) * out, y, -Math.cos(START[0] + side) * out);

  // ---- a little snow, on winter nights only
  const snow = season === "winter" ? createSnow(innerWidth > 820 ? 300 : 150, lamp.position) : null;
  if (snow) city.add(snow);

  // ---- traffic
  const streets = createStreets();
  function place(body, trip) {
    const { x, z, turn } = streets.pose(trip), over = BRIDGES.includes(Math.round(z)) ? RIVER + 2.3 - Math.abs(x - riverX(Math.round(z))) : 0;
    body.position.set(x, 0.28 * Math.min(1, Math.max(0, over)), z); body.rotation.y = turn; // up and over the bridges
  }
  const traffic = createTraffic(streets, innerWidth > 820 ? 6 : 4, place); city.add(traffic.group);
  lights3d(traffic.heads, 0xffe9bd, 0.6); lights3d(traffic.tails, 0xff3b30, 0.3);

  // ---- riders
  const sprite = (color, size) => {
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: glow, color, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
    s.scale.setScalar(size); return s;
  };
  const paintJob = new THREE.MeshLambertMaterial({ color: accent, emissive: accent });
  const lampGlow = sprite(0xfff1c2, 1).material, tailGlow = sprite(0xff3b30, 1).material; nightOnly.push(lampGlow, tailGlow);
  const crate = new THREE.BoxGeometry(0.2, 0.2, 0.18).translate(0, 0.34, -0.22);
  function makeRider() {
    const g = createScooter("#c2571a"), bag = new THREE.Mesh(crate, paintJob); bag.castShadow = true; g.add(bag);
    [[lampGlow, 0.5, 0.27, 0.26], [tailGlow, 0.3, 0.18, -0.32]].forEach(([m, size, y, z]) => { const s = new THREE.Sprite(m); s.scale.setScalar(size); s.position.set(0, y, z); g.add(s); });
    g.scale.setScalar(1.25); city.add(g); return g;
  }
  const pool = [], riders = [], pings = [];
  const doors = homes.filter(reachable);
  function dispatch() { // false when the street outside the store is busy, so the rider waits a moment
    const home = any(doors), trip = streets.add({ nodes: toHome(home), half: 0.4, top: 3.4 });
    if (!trip) return false;
    const body = pool.pop() || makeRider(); body.visible = true; body.scale.setScalar(0.01); place(body, trip);
    riders.push({ body, trip, size: 0 }); return true;
  }
  function park(i) { riders[i].body.visible = false; pool.push(riders[i].body); streets.remove(riders[i].trip); riders.splice(i, 1); }
  function drive(dt) {
    streets.step(dt); traffic.update();
    for (let i = riders.length - 1; i >= 0; i--) {
      const r = riders[i]; place(r.body, r.trip);
      if (r.trip.done && !r.told) { r.told = true; const p = sprite(accent, 0.1); p.position.set(r.body.position.x, 0.5, r.body.position.z); city.add(p); pings.push({ p, t: 0 }); }
      r.size = Math.min(1, Math.max(0, r.size + (r.told ? -2 : 4) * dt)); r.body.scale.setScalar(1.15 * Math.max(0.01, r.size)); // delivered: the scooter goes off duty
      if (r.told && !r.size) park(i);
    }
  }

  // ---- bloom: only the brightest things glow. At night that means lit windows, the store and headlamps
  // The city is drawn straight to the screen. A small copy is used only to find and blur the bright spots, which are then added on top.
  const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType })); composer.renderToScreen = false;
  const bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), 0.45, 0.5, 0.55);
  composer.addPass(new RenderPass(scene, camera)); composer.addPass(bloom);
  const halo = new FullScreenQuad(new THREE.ShaderMaterial({
    uniforms: { map: { value: bloom.renderTargetsHorizontal[0].texture } }, transparent: true, depthTest: false, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: "varying vec2 at; void main() { at = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }",
    fragmentShader: "uniform sampler2D map; varying vec2 at; void main() { gl_FragColor = vec4(texture2D(map, at).rgb, 1.0); }",
  }));

  // ---- the light at this moment of the loop
  const warm = new THREE.Color("#ff7f3a"), white = new THREE.Color("#fff0d8"), moonlight = new THREE.Color(tint("#bfd0ff")), high = new THREE.Color(), haze = new THREE.Color();
  const tones = Object.fromEntries(Object.entries({ night: deep, top: "#86b3cc", low: "#e6d8c3", duskTop: "#4d3f5e", duskLow: "#ea8246" }).map(([k, v]) => [k, new THREE.Color(v)]));
  let dark24 = 0, frame = 0;
  function setSky(seconds) {
    const s = skyAt(start + seconds), { day, glow: red } = s; dark24 = 1 - day; daylight.value = day;
    shifting.forEach(([c, night, noonColor]) => c.lerpColors(night, noonColor, day));
    high.lerpColors(tones.night, tones.top, day).lerp(tones.duskTop, red * 0.75); haze.lerpColors(tones.night, tones.low, day).lerp(tones.duskLow, red * 0.8);
    const fade = air.createLinearGradient(0, 0, 0, 105); fade.addColorStop(0, `#${high.getHexString()}`); fade.addColorStop(1, `#${haze.getHexString()}`);
    air.fillStyle = fade; air.fillRect(0, 0, 4, 256); backdrop.needsUpdate = true; scene.fog.color.copy(haze);
    dome.intensity = 1.45 + day * 0.65;
    // the light swings from the horizon, over the city, towards the viewer and back
    const up = Math.max(0.12, s.arc), sunny = Math.min(1, Math.max(0, (s.arc + 0.06) / 0.4));
    if (s.arc > -0.06) {
      facing(s.side, Math.cos(up), Math.sin(up), beam.position); beam.position.x += 0.35 * Math.sin(up);
      beam.color.lerpColors(warm, white, Math.min(1, Math.max(0, s.arc) * 1.7)); beam.intensity = 3.6 * Math.sqrt(sunny);
    } else {
      facing(0.9, 0.62, 0.78, beam.position); beam.color.copy(moonlight); beam.intensity = 2.7 * Math.min(1, Math.max(0, (dark24 - 0.86) / 0.14));
    }
    beam.position.setLength(60);
    facing(s.side, 78, 15 - s.drop * 29, sun.position); sun.visible = s.drop > 0 && s.drop < 1;
    moon.visible = s.moon !== null; if (moon.visible) { facing(-0.08 + s.moon * 0.26, 78, -13 + 17 * Math.sin(Math.PI * s.moon) ** 0.7, moon.position); moon.children.forEach((c, i) => { c.material.opacity = dark24 * (i ? 0.95 : 0.35); }); }
    nightOnly.forEach((m) => { m.opacity = dark24; }); warning.material.opacity = (0.55 + 0.45 * Math.sin(t * 2.6)) * (0.3 + dark24 * 0.7);
    front.color.setScalar(1 + dark24 * 0.1); lamp.intensity = 15 * (0.12 + dark24 * 0.88); paintJob.emissiveIntensity = 0.15 + dark24 * 0.5;
    bloom.strength = 0.12 + dark24 * 0.33; bloom.threshold = 1 - dark24 * 0.45;
    if (snow) { snow.visible = dark24 > 0.3; snow.material.uniforms.amount.value = Math.max(0, (dark24 - 0.3) / 0.7); }
    onSky(s);
  }

  // ---- the night
  let hour = 0, clock = 0, sent = 0, lights = 1, t = 0, grabbed = null, lastStep = 0, sharp = 1.75, slow = 0, touched = false;
  let now = [...START], goal = [...START];
  const total = () => ordersPerHour.slice(0, hour).reduce((x, y) => x + y, 0) + sent;
  function setHour(i) { hour = i; clock = 0; sent = 0; onOrder(hour, total()); }

  function resize() {
    const r = canvas.getBoundingClientRect(); if (!r.width) return;
    const { width: w, height: h } = r, phone = w <= 820;
    renderer.setPixelRatio(Math.min(devicePixelRatio || 1, sharp)); renderer.setSize(w, h, false);
    composer.setPixelRatio(0.5); composer.setSize(w, h);
    camera.aspect = w / h;
    if (snow) snow.material.uniforms.scale.value = renderer.domElement.height / (2 * Math.tan((camera.fov * Math.PI) / 360));
    // Slide the picture so the store sits beside the headline, or below it on phones
    camera.setViewOffset(w, h, phone ? 0 : -w * 0.2, phone ? -h * 0.07 : 0, w, h);
    draw();
  }
  function draw() {
    const [spin, tilt, dist] = now;
    const around = spin + Math.sin(t * 0.12) * (touched ? 0.05 : 0.22), out = Math.cos(tilt) * dist; // the camera circles the city, so sun and shadows stay put
    camera.position.set(-Math.sin(around) * out, Math.sin(tilt) * dist, Math.cos(around) * out);
    camera.lookAt(0, tilt < 0.6 ? 1.5 : 0, 0);
    scene.fog.near = dist + 4; scene.fog.far = dist + 40;
    facades.forEach((f) => { f.emissiveIntensity = lights * dark24 * 1.15; });
    // Shadows and glow are the heavy parts, so they take turns: one is redrawn on even frames, the other on odd ones
    const turn = frame++ % 2, all = idle();
    if (all || turn) renderer.shadowMap.needsUpdate = true;
    if (bloom.enabled && (all || !turn)) composer.render();
    renderer.setRenderTarget(null); renderer.render(scene, camera);
    if (bloom.enabled) { renderer.autoClear = false; halo.render(renderer); renderer.autoClear = true; }
  }
  const idle = () => performance.now() - lastStep > 250; // animation is paused, so apply changes at once
  function aim(next) {
    touched = true; goal = next;
    if (idle()) { now = [...goal]; draw(); }
  }
  function step(dt) {
    t += dt; clock += dt;
    // On a slow device, draw fewer pixels until it keeps up
    const time = performance.now(), gap = time - lastStep; lastStep = time;
    slow = gap > 21 && gap < 250 ? slow + 1 : Math.max(0, slow - 1);
    if (slow > 45 && sharp > 1) { slow = 0; sharp = Math.max(1, Math.min(sharp, devicePixelRatio || 1) * 0.88); resize(); }
    else if (slow > 90) bloom.enabled = false; // still slow at the lowest sharpness
    const ease = 1 - Math.exp(-dt * 3.2); now = now.map((v, i) => v + (goal[i] - v) * ease);
    setSky(t); drive(dt); water[0].offset.y = t * 0.03; if (snow) snow.material.uniforms.time.value = t;
    const bz = ((t * 0.9) % 56) - 28; boat.position.set(riverX(bz) + 0.9, 0, bz); boat.rotation.y = Math.atan2(riverX(bz + 0.5) - riverX(bz), 0.5);
    const n = ordersPerHour[hour];
    if (sent < n && clock > ((sent + 0.3) / n) * HOUR_SECONDS) { if (dispatch()) { sent++; onOrder(hour, total()); } }
    if (sent >= n && clock > HOUR_SECONDS + (hour === ordersPerHour.length - 1 ? 4 : 0)) setHour((hour + 1) % ordersPerHour.length);
    lights += ([1.15, 0.8, 0.5, 0.3][hour] - lights) * dt * 0.8; // people go to bed
    for (let i = pings.length - 1; i >= 0; i--) {
      const q = pings[i]; q.t += dt; q.p.scale.setScalar(0.4 + q.t * 2.4); q.p.material.opacity = 1 - q.t;
      if (q.t >= 1) { city.remove(q.p); q.p.material.dispose(); pings.splice(i, 1); }
    }
    draw();
  }
  function still(i) { // one finished frame, for people who switch motion off
    setHour(i); while (riders.length) park(0);
    for (let k = 0, tries = 0; k < Math.min(6, ordersPerHour[i]) && tries < 400; tries++) { if (tries % 8 === 0 && dispatch()) k++; drive(0.05); }
    sent = ordersPerHour[i]; lights = [1.15, 0.8, 0.5, 0.3][i]; onOrder(hour, total()); draw();
  }

  setSky(0); traffic.update();
  // Drag sideways to go all the way round. With a mouse, drag up and down to tilt from street level to straight down;
  // on touch screens that gesture is left to page scrolling.
  canvas.addEventListener("pointerdown", (e) => { grabbed = { x: e.clientX, y: e.clientY, from: [...goal] }; canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener("pointermove", (e) => {
    if (!grabbed) return;
    const [turn, tilt, dist] = grabbed.from;
    const lift = e.pointerType === "mouse" ? (e.clientY - grabbed.y) * 0.005 : 0;
    aim([turn + (e.clientX - grabbed.x) * 0.008, Math.min(1.52, Math.max(0.2, tilt + lift)), dist]);
  });
  ["pointerup", "pointercancel"].forEach((n) => canvas.addEventListener(n, () => { grabbed = null; }));
  return { step, resize, setHour, still };
}
