import { Color, Vector3 } from "three";
import type { WorldUniforms } from "./uniforms";
import { bv } from "../core/coords";

export interface Emitter { p: number[]; c: string; r: number; s: number; hz: number; z: number; i?: number; }
const KIND: Record<string, string> = { cyan: "#7DF9F0", seafoam: "#9CFFC4", violet: "#9A8CFF", amber: "#FFB45E", rose: "#FF86B8", orange: "#FFA25C" };
const K_RADIANCE = 0.18;      // strength -> radiance, calibrated against the Blender verification renders (point light 16 W per unit strength)

/** Picks the nearest N emitters each update and writes them to the shared uniforms (the runtime "glow field"). */
export class GlowField {
  private pos: Float32Array; private col: Float32Array; private rad: Float32Array; private str: Float32Array; private hz: Float32Array; private ph: Float32Array; private n: number;
  private near: { d: number; i: number }[] = [];
  constructor(emitters: Emitter[], private u: WorldUniforms, private count: number, private maxDist = 45) {
    this.n = emitters.length; this.pos = new Float32Array(this.n * 3); this.col = new Float32Array(this.n * 3); this.rad = new Float32Array(this.n); this.str = new Float32Array(this.n); this.hz = new Float32Array(this.n); this.ph = new Float32Array(this.n);
    const v = new Vector3(), c = new Color();
    emitters.forEach((e, i) => {
      bv(e.p[0], e.p[1], e.p[2], v); this.pos.set([v.x, v.y, v.z], i * 3); c.set(KIND[e.c] ?? "#ffffff"); this.col.set([c.r, c.g, c.b], i * 3);
      this.rad[i] = Math.max(0.15, e.r * 2.0); this.str[i] = e.s; this.hz[i] = e.hz; this.ph[i] = (i * 2.399963) % 6.2832;
    });
  }
  update(cam: Vector3, time: number, boost: number) {
    const near = this.near; near.length = 0; const K = this.count, max2 = this.maxDist * this.maxDist, p = this.pos;
    for (let i = 0; i < this.n; i++) {
      const dx = p[i * 3] - cam.x, dy = p[i * 3 + 1] - cam.y, dz = p[i * 3 + 2] - cam.z, d = dx * dx + dy * dy + dz * dz;
      if (d > max2) continue;
      if (near.length < K) { near.push({ d, i }); if (near.length === K) near.sort((a, b) => a.d - b.d); }
      else if (d < near[K - 1].d) { let j = K - 1; while (j > 0 && near[j - 1].d > d) { near[j] = near[j - 1]; j--; } near[j] = { d, i }; }
    }
    const gp = this.u.uGlowPos.value, gc = this.u.uGlowCol.value, gr = this.u.uGlowR.value, gain = 1 + 0.3 * boost;
    for (let k = 0; k < K; k++) {
      const e = near[k];
      if (!e) { gc[k].set(0, 0, 0); gp[k].set(1e5, 1e5, 1e5); continue; }
      const i = e.i, pulse = this.hz[i] > 0 ? 0.75 + 0.25 * Math.sin(6.2832 * this.hz[i] * time + this.ph[i]) : 1;
      gp[k].set(this.pos[i * 3], this.pos[i * 3 + 1], this.pos[i * 3 + 2]);
      const s = this.str[i] * K_RADIANCE * pulse * gain; gc[k].set(this.col[i * 3] * s, this.col[i * 3 + 1] * s, this.col[i * 3 + 2] * s); gr[k] = this.rad[i];
    }
  }
}
