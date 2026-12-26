// Trees with alpha-cut leaves. Each crown is a ball of flat cards; a leaf picture says which parts of a card are leaf and
// the rest is cut away, so there are real gaps and leafy shadows. Instancing draws every tree in two calls: trunks and crowns.
import * as THREE from "three";

const CARDS = 22, CUT = 0.45;
const seeded = (seed) => () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;

// Green says leaf or gap, red says how light the leaf is. Keeping them apart avoids dark edges around the leaves.
function leafPicture() {
  const c = document.createElement("canvas"); c.width = c.height = 256;
  const g = c.getContext("2d"), rnd = seeded(19);
  g.fillStyle = "rgb(150,0,0)"; g.fillRect(0, 0, 256, 256);
  for (let i = 0; i < 95; i++) {
    const a = rnd() * 6.283, d = Math.sqrt(rnd()) * 96, long = 17 + rnd() * 11;
    g.save(); g.translate(128 + Math.cos(a) * d, 128 + Math.sin(a) * d); g.rotate(a + (rnd() - 0.5) * 1.8);
    g.fillStyle = `rgb(${Math.floor(95 + rnd() * 150)},255,0)`;
    g.beginPath(); g.moveTo(-long, 0); g.quadraticCurveTo(0, -long * 0.75, long, 0); g.quadraticCurveTo(0, long * 0.75, -long, 0); g.fill(); g.restore();
  }
  const t = new THREE.CanvasTexture(c); t.anisotropy = 4; return t;
}

function crown() {
  const rnd = seeded(23), p = [], n = [], uv = [], index = [], m = new THREE.Matrix4(), v = new THREE.Vector3(), out = new THREE.Vector3();
  for (let i = 0; i < CARDS; i++) {
    const y = 1 - (2 * (i + 0.5)) / CARDS, a = i * 2.39996, ring = Math.sqrt(1 - y * y), size = 0.2 + rnd() * 0.06;
    out.set(Math.cos(a) * ring, y, Math.sin(a) * ring);
    m.makeRotationFromEuler(new THREE.Euler(rnd() * 6.283, rnd() * 6.283, rnd() * 6.283)).setPosition(out.x * 0.2, 0.5 + y * 0.2, out.z * 0.2);
    [[-1, -1], [1, -1], [1, 1], [-1, 1]].forEach(([s, t]) => {
      v.set(s * size, t * size, 0).applyMatrix4(m); p.push(v.x, v.y, v.z); uv.push((s + 1) / 2, (t + 1) / 2);
      v.y -= 0.42; v.normalize(); n.push(v.x, v.y, v.z); // light the crown as one round shape, not as separate cards
    });
    index.push(...[0, 1, 2, 0, 2, 3].map((k) => k + i * 4));
  }
  const g = new THREE.BufferGeometry(); g.setIndex(index);
  Object.entries({ position: [p, 3], normal: [n, 3], uv: [uv, 2] }).forEach(([k, [list, size]]) => g.setAttribute(k, new THREE.Float32BufferAttribute(list, size)));
  return g;
}

function leafMaterial() {
  const m = new THREE.MeshLambertMaterial({ alphaMap: leafPicture(), alphaTest: CUT, side: THREE.DoubleSide });
  m.onBeforeCompile = (s) => {
    s.fragmentShader = s.fragmentShader
      .replace("#include <alphamap_fragment>", `
        vec4 leaf = texture2D(alphaMap, vAlphaMapUv);
        vec2 wide = fwidth(vAlphaMapUv * 256.0); float far = max(0.0, log2(max(wide.x, wide.y)));
        diffuseColor.a *= leaf.g * (1.0 + far * 0.22);        // small, distant leaves blur away, so keep them full
        diffuseColor.rgb *= 0.55 + leaf.r * 0.75;`)
      .replace("#include <normal_fragment_begin>", "#include <normal_fragment_begin>\n normal = normalize(vNormal); nonPerturbedNormal = normal;");
  };
  return m;
}

// list: [x, z, size, turn, colour] for each tree
export function createTrees(list) {
  const leaves = new THREE.InstancedMesh(crown(), leafMaterial(), list.length);
  const trunks = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.022, 0.042, 0.44, 5, 1, true).translate(0, 0.22, 0), new THREE.MeshLambertMaterial(), list.length);
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), at = new THREE.Vector3(), size = new THREE.Vector3();
  list.forEach(([x, z, k, turn, colour], i) => {
    m.compose(at.set(x, 0, z), q.setFromAxisAngle(up, turn), size.set(k, k * 1.2, k));
    leaves.setMatrixAt(i, m); trunks.setMatrixAt(i, m); leaves.setColorAt(i, colour);
  });
  return { leaves, trunks };
}
