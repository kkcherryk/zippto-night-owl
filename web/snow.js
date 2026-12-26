// A few slow snowflakes for winter nights. Snow is translucent, so each flake is lit like a small ball that light
// passes through (a cheap form of subsurface scattering): wrapped light on the near side, plus light leaking through from behind.
import * as THREE from "three";

const TOP = 13, SPREAD = 17;
const vertex = `
  attribute float seed; uniform float time, scale; uniform vec3 lamp;
  varying float fade, warmth; varying vec3 toLamp;
  void main() {
    vec3 p = position;
    p.y = mod(position.y - time * (0.45 + seed * 0.4), ${TOP}.0);
    p.x += sin(time * 0.4 + seed * 50.0) * 0.6; p.z += cos(time * 0.3 + seed * 90.0) * 0.5;
    vec4 view = viewMatrix * vec4(p, 1.0);
    vec3 d = (viewMatrix * vec4(lamp, 1.0)).xyz - view.xyz;
    toLamp = normalize(d); warmth = 1.0 / (1.0 + dot(d, d) * 0.12);
    fade = smoothstep(0.0, 0.8, p.y) * smoothstep(${TOP}.0, ${TOP - 3}.0, p.y);
    gl_PointSize = (0.045 + seed * 0.04) * scale / -view.z; gl_Position = projectionMatrix * view;
  }`;
const fragment = `
  uniform vec3 beam, moon, glow; uniform float amount; varying float fade, warmth; varying vec3 toLamp;
  float scatter(vec3 n, vec3 l) {
    float wrapped = max(0.0, (dot(n, l) + 0.7) / 1.7);                      // light bends round to the dark side
    float through = pow(max(0.0, -(l + n * 0.35).z), 2.0) * exp(-n.z * 0.9); // light from behind, stronger where the flake is thin
    return wrapped * 0.6 + through * 1.3;
  }
  void main() {
    vec2 q = gl_PointCoord * 2.0 - 1.0; float r = dot(q, q); if (r > 1.0) discard;
    vec3 n = vec3(q.x, -q.y, sqrt(1.0 - r)), l = normalize((viewMatrix * vec4(beam, 0.0)).xyz);
    vec3 c = moon * (0.22 + scatter(n, l)) + glow * warmth * scatter(n, toLamp) * 1.6;
    gl_FragColor = vec4(c, amount * fade * 0.8 * (1.0 - smoothstep(0.35, 1.0, r)));
    #include <colorspace_fragment>
  }`;

export function createSnow(count, lamp) {
  const spots = new Float32Array(count * 3), seeds = new Float32Array(count);
  for (let i = 0; i < count; i++) {
    const a = Math.random() * 6.283, d = Math.sqrt(Math.random()) * SPREAD;
    spots.set([Math.cos(a) * d, Math.random() * TOP, Math.sin(a) * d], i * 3); seeds[i] = Math.random();
  }
  const g = new THREE.BufferGeometry().setAttribute("position", new THREE.BufferAttribute(spots, 3)).setAttribute("seed", new THREE.BufferAttribute(seeds, 1));
  const uniforms = { time: { value: 0 }, amount: { value: 1 }, scale: { value: 1 }, beam: { value: new THREE.Vector3(0.6, 0.78, 0.1) }, lamp: { value: lamp }, moon: { value: new THREE.Color("#dfe3ee") }, glow: { value: new THREE.Color("#ffc070") } };
  const snow = new THREE.Points(g, new THREE.ShaderMaterial({ vertexShader: vertex, fragmentShader: fragment, uniforms, transparent: true, depthWrite: false }));
  snow.frustumCulled = false; return snow;
}
