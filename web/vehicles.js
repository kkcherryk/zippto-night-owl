// Cars, vans, trucks and delivery scooters, modelled in code. Each one points along +z and is a single mesh.
import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";

const GLASS = "#18222c", RUBBER = "#121417", METAL = "#9aa0a6", HEAD = "#fff4d6", TAIL = "#c3271b", TRIM = "#23272c";
const metal = new THREE.MeshPhongMaterial({ vertexColors: true, shininess: 70, specular: 0x555555 });

function coloured(geometry, hex) {
  const g = geometry.index ? geometry.toNonIndexed() : geometry, c = new THREE.Color(hex), n = g.attributes.position.count;
  g.deleteAttribute("uv"); g.clearGroups();
  g.setAttribute("color", new THREE.Float32BufferAttribute(Array.from({ length: n * 3 }, (_, i) => c.toArray()[i % 3]), 3)); return g;
}
// A side view, drawn as [forward, up] points, given a width and rounded edges
function side(points, width, hex, round = 0.015) {
  const shape = new THREE.Shape(points.map(([z, y]) => new THREE.Vector2(z, y))), depth = width - round * 2;
  const g = new THREE.ExtrudeGeometry(shape, { depth, bevelThickness: round, bevelSize: round, bevelSegments: 2, steps: 1 });
  return coloured(g.translate(0, 0, -depth / 2).rotateY(-Math.PI / 2), hex);
}
const box = (w, h, d, x, y, z, hex) => coloured(new THREE.BoxGeometry(w, h, d).translate(x, y, z), hex);
const pair = (w, h, d, x, y, z, hex) => [box(w, h, d, x, y, z, hex), box(w, h, d, -x, y, z, hex)];
const disc = (r, w, x, z, hex) => coloured(new THREE.CylinderGeometry(r, r, w, 16).rotateZ(Math.PI / 2).translate(x, r, z), hex);
const wheels = (r, x, places) => places.flatMap((z) => [x, -x].flatMap((o) => [disc(r, 0.07, o, z, RUBBER), coloured(new THREE.CylinderGeometry(r * 0.55, r * 0.55, 0.08, 10).rotateZ(Math.PI / 2).translate(o, r, z), METAL)]));
const lamps = (x, y, front, back) => [...pair(0.09, 0.04, 0.03, x, y, front, HEAD), ...pair(0.08, 0.04, 0.03, x, y, back, TAIL)];

const MODELS = {
  car: { size: 0.92, length: 1, lamp: [0.14, 0.2], parts: (paint) => [
    side([[-0.47, 0.09], [-0.485, 0.2], [-0.45, 0.255], [0.18, 0.265], [0.43, 0.225], [0.48, 0.17], [0.47, 0.09]], 0.42, paint),
    side([[-0.38, 0.26], [-0.27, 0.365], [0.0, 0.37], [0.19, 0.265]], 0.37, GLASS), side([[-0.27, 0.375], [-0.24, 0.392], [-0.02, 0.394], [0.01, 0.38]], 0.35, paint),
    side([[-0.1, 0.26], [-0.09, 0.375], [-0.06, 0.375], [-0.06, 0.26]], 0.4, paint, 0.005),
    box(0.4, 0.05, 0.02, 0, 0.12, 0.495, TRIM), ...pair(0.05, 0.035, 0.03, 0.225, 0.29, 0.13, paint), ...lamps(0.15, 0.2, 0.485, -0.49), ...wheels(0.088, 0.19, [0.29, -0.29]),
  ] },
  suv: { size: 0.94, length: 1, lamp: [0.14, 0.24], parts: (paint) => [
    side([[-0.47, 0.11], [-0.48, 0.28], [0.2, 0.3], [0.44, 0.28], [0.48, 0.2], [0.47, 0.11]], 0.44, paint),
    side([[-0.46, 0.29], [-0.41, 0.42], [0.04, 0.425], [0.19, 0.3]], 0.39, GLASS), side([[-0.42, 0.43], [-0.4, 0.45], [0.02, 0.452], [0.04, 0.435]], 0.38, paint),
    side([[-0.18, 0.29], [-0.18, 0.43], [-0.14, 0.43], [-0.14, 0.29]], 0.42, paint, 0.005), ...pair(0.02, 0.02, 0.4, 0.17, 0.475, -0.2, METAL),
    box(0.44, 0.07, 0.03, 0, 0.13, 0.49, TRIM), ...pair(0.05, 0.04, 0.03, 0.235, 0.33, 0.14, paint), ...lamps(0.15, 0.24, 0.485, -0.49), ...wheels(0.1, 0.2, [0.29, -0.29]),
  ] },
  van: { size: 0.96, length: 1.05, lamp: [0.15, 0.22], parts: (paint) => [
    side([[-0.5, 0.11], [-0.5, 0.52], [0.2, 0.52], [0.4, 0.31], [0.51, 0.27], [0.52, 0.11]], 0.44, paint),
    side([[0.2, 0.33], [0.2, 0.49], [0.23, 0.49], [0.375, 0.33]], 0.455, GLASS, 0.008), side([[0.24, 0.5], [0.25, 0.51], [0.41, 0.335], [0.39, 0.33]], 0.38, GLASS, 0.008),
    box(0.45, 0.06, 0.03, 0, 0.13, 0.53, TRIM), ...lamps(0.16, 0.22, 0.525, -0.51), ...wheels(0.095, 0.2, [0.32, -0.3]),
  ] },
  truck: { size: 1.02, length: 1.3, lamp: [0.16, 0.2], parts: (paint) => [
    box(0.36, 0.06, 1.24, 0, 0.16, 0, TRIM), side([[0.29, 0.13], [0.29, 0.5], [0.5, 0.5], [0.6, 0.32], [0.63, 0.28], [0.63, 0.13]], 0.44, paint),
    side([[0.53, 0.49], [0.545, 0.49], [0.63, 0.335], [0.615, 0.33]], 0.38, GLASS, 0.006), side([[0.37, 0.33], [0.37, 0.46], [0.5, 0.46], [0.565, 0.33]], 0.455, GLASS, 0.006),
    side([[-0.62, 0.2], [-0.62, 0.66], [0.24, 0.66], [0.24, 0.2]], 0.48, "#e3ded2"), ...[-0.4, -0.2, 0, 0.17].map((z) => box(0.486, 0.42, 0.012, 0, 0.43, z - 0.05, "#bdb7a9")),
    box(0.44, 0.07, 0.03, 0, 0.13, 0.65, TRIM), ...pair(0.03, 0.09, 0.03, 0.25, 0.38, 0.57, TRIM), ...lamps(0.16, 0.2, 0.645, -0.635), ...wheels(0.105, 0.19, [0.43, -0.28, -0.5]),
  ] },
};

export function createVehicle(kind, paint) {
  const model = MODELS[kind], mesh = new THREE.Mesh(mergeGeometries(model.parts(paint)), metal);
  mesh.scale.setScalar(model.size); mesh.castShadow = true;
  const [x, y] = model.lamp, z = model.length / 2; // where the lamps are, so they can glow at night
  mesh.userData = { length: model.length * model.size, heads: [[x, y, z], [-x, y, z]], tails: [[x, y, -z], [-x, y, -z]] };
  return mesh;
}

export function createScooter(jacket) {
  const tilt = (g, angle, y, z, hex, x = 0) => coloured(g.rotateX(angle).translate(x, y, z), hex);
  const limb = (r, l) => new THREE.CapsuleGeometry(r, l, 3, 8);
  const parts = [
    disc(0.075, 0.045, 0, 0.23, RUBBER), disc(0.075, 0.05, 0, -0.2, RUBBER), disc(0.04, 0.055, 0, 0.23, METAL), disc(0.04, 0.06, 0, -0.2, METAL),
    side([[-0.29, 0.13], [-0.27, 0.21], [-0.03, 0.21], [0.0, 0.09], [-0.16, 0.08]], 0.11, "#e9e5dc"), side([[0.0, 0.08], [0.0, 0.1], [0.14, 0.1], [0.14, 0.08]], 0.12, TRIM, 0.006),
    side([[0.12, 0.09], [0.17, 0.3], [0.21, 0.3], [0.19, 0.09]], 0.12, "#e9e5dc"), box(0.22, 0.018, 0.018, 0, 0.32, 0.17, TRIM), box(0.06, 0.04, 0.03, 0, 0.27, 0.225, HEAD), box(0.06, 0.03, 0.02, 0, 0.18, -0.3, TAIL),
    box(0.1, 0.03, 0.2, 0, 0.225, -0.13, TRIM),
    tilt(limb(0.055, 0.13), 0.12, 0.34, -0.06, jacket), coloured(new THREE.SphereGeometry(0.062, 14, 10).translate(0, 0.5, -0.03), "#f1eee6"), box(0.085, 0.032, 0.03, 0, 0.495, 0.022, GLASS),
    ...[0.05, -0.05].flatMap((x) => [tilt(limb(0.03, 0.11), 1.45, 0.24, 0.03, "#2b3440", x), tilt(limb(0.024, 0.1), 0.1, 0.16, 0.1, "#2b3440", x), tilt(limb(0.02, 0.13), 1.15, 0.37, 0.07, jacket, x * 1.5)]),
  ];
  const mesh = new THREE.Mesh(mergeGeometries(parts), metal); mesh.castShadow = true; return mesh;
}
