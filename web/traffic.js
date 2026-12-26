// Puts the everyday vehicles on the streets. The driving rules are in streets.js.
import * as THREE from "three";
import { LAPS } from "./streets.js";
import { createVehicle } from "./vehicles.js";

export function createTraffic(streets, count, place) {
  const group = new THREE.Group();
  const cars = LAPS.slice(0, count).map(({ kind, paint, nodes }) => {
    const body = createVehicle(kind, paint); group.add(body);
    return { body, trip: streets.add({ nodes, round: true, half: body.userData.length / 2, top: kind === "truck" ? 1.6 : 2 }) };
  });
  const lampSpots = () => new THREE.BufferGeometry().setAttribute("position", new THREE.BufferAttribute(new Float32Array(cars.length * 6), 3));
  const heads = lampSpots(), tails = lampSpots(), p = new THREE.Vector3();
  function update() {
    cars.forEach(({ body, trip }, i) => {
      place(body, trip); body.updateMatrix();
      [[heads, "heads"], [tails, "tails"]].forEach(([g, name]) => body.userData[name].forEach((at, k) => { p.fromArray(at).applyMatrix4(body.matrix); g.attributes.position.setXYZ(i * 2 + k, p.x, p.y, p.z); g.attributes.position.needsUpdate = true; }));
    });
  }
  return { group, heads, tails, update };
}
