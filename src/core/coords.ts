import { Quaternion, Vector3 } from "three";

/** Blender world space (x right, y forward along the descent, z up) -> three.js (x, z, -y). */
export function bv(x: number, y: number, z: number, out = new Vector3()): Vector3 { return out.set(x, z, -y); }
/** Blender quaternion (x,y,z,w) -> three.js quaternion (x, z, -y, w). */
export function bq(q: ArrayLike<number>, out = new Quaternion()): Quaternion { return out.set(q[0], q[2], -q[1], q[3]); }
