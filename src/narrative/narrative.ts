import { Vector3, Color, MathUtils } from "three";
import { bv } from "../core/coords";
import { asset } from "../core/assets";

/** Runtime port of blender/layout/narrative.py (the camera / jellyfish framing / light source of truth). Blender space in, three space out. */
export interface Chapter { id: string; title: string; p_range: [number, number]; rest_p: number; zone: string; depth_label_m: number; text_slot: string | null; copy: string[]; }
export interface PulseEvent { p: number; speed_mps: number; max_radius_m: number; color: string; strength: number; finale?: boolean; }
export interface NarrativeData {
  fov: number; chapters: Chapter[]; camera: [number, number[], number[]][]; jelly: [number, number, number, number][];
  portrait_jelly_ndc: [number, number]; light: [number, number, string, number, number][]; pulses: PulseEvent[];
}
export interface LightState { downwell: number; fog: Color; visibility: number; exposure: number; boost: number; }

export const FINALE_P = [0.86, 0.90, 0.945];
const smooth01 = (t: number) => t * t * (3 - 2 * t);
const cr = (a: number, b: number, c: number, d: number, t: number) =>
  0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t * t * t);

const _f = new Vector3(), _r = new Vector3(), _u = new Vector3(), _UP = new Vector3(0, 1, 0);
export class Narrative {
  private lightCols: Color[]; private ls: LightState = { downwell: 0, fog: new Color(), visibility: 1, exposure: 1, boost: 0 };
  constructor(public data: NarrativeData) { this.lightCols = data.light.map((k) => new Color(k[2])); }
  static async load(url = asset("narrative.json")): Promise<Narrative> { return new Narrative(await (await fetch(url)).json()); }

  private sampleKeys(idx: 1 | 2, p: number): number[] {
    const keys = this.data.camera; p = MathUtils.clamp(p, keys[0][0], keys[keys.length - 1][0]);
    let i = keys.length - 2;
    for (let j = 0; j < keys.length - 1; j++) if (keys[j][0] <= p && p <= keys[j + 1][0]) { i = j; break; }
    const t = (p - keys[i][0]) / Math.max(1e-9, keys[i + 1][0] - keys[i][0]);      // uniform Catmull-Rom: continuous velocity, no per-key stop-and-go
    const g = (j: number) => keys[Math.max(0, Math.min(keys.length - 1, j))][idx] as number[];
    return [0, 1, 2].map((c) => cr(g(i - 1)[c], g(i)[c], g(i + 1)[c], g(i + 2)[c], t));
  }
  /** Camera position and look target (three space) at scroll progress p. */
  camera(p: number, pos = new Vector3(), tgt = new Vector3()) {
    const a = this.sampleKeys(1, p), b = this.sampleKeys(2, p); bv(a[0], a[1], a[2], pos); bv(b[0], b[1], b[2], tgt); return { pos, tgt };
  }
  /** Hero jellyfish screen slot (ndc x, y) and distance from the camera. */
  jellyFrame(p: number): { nx: number; ny: number; d: number } {
    const k = this.data.jelly; p = MathUtils.clamp(p, k[0][0], k[k.length - 1][0]);
    let i = k.length - 2; for (let j = 0; j < k.length - 1; j++) if (k[j][0] <= p && p <= k[j + 1][0]) { i = j; break; }
    const t = (p - k[i][0]) / Math.max(1e-9, k[i + 1][0] - k[i][0]), g = (j: number) => k[Math.max(0, Math.min(k.length - 1, j))];     // Catmull-Rom: continuous velocity (no stop-and-go at keys)
    const c = (ch: number) => cr(g(i - 1)[ch], g(i)[ch], g(i + 1)[ch], g(i + 2)[ch], t);
    return { nx: c(1), ny: c(2), d: c(3) };
  }
  /** World position (three space) of the hero jellyfish for a camera pose, aspect and scroll progress. */
  jellyPosition(p: number, aspect: number, camPos: Vector3, camTgt: Vector3, out = new Vector3()): Vector3 {
    let { nx, ny, d } = this.jellyFrame(p); const portrait = aspect < 0.8;
    if (portrait) [nx, ny] = this.data.portrait_jelly_ndc;
    const fov = MathUtils.degToRad(portrait ? 52 : this.data.fov), hh = d * Math.tan(fov / 2), hw = hh * aspect;
    const f = _f.subVectors(camTgt, camPos).normalize(), r = _r.crossVectors(f, _UP).normalize(), u = _u.crossVectors(r, f);
    return out.copy(camPos).addScaledVector(f, d).addScaledVector(r, nx * hw).addScaledVector(u, ny * hh);
  }
  /** Allocation-free: the returned object is reused every call (copy what you keep). */
  light(p: number): LightState {
    const k = this.data.light; p = MathUtils.clamp(p, k[0][0], k[k.length - 1][0]); let i = k.length - 2;
    for (let j = 0; j < k.length - 1; j++) if (k[j][0] <= p && p <= k[j + 1][0]) { i = j; break; }
    const t = (p - k[i][0]) / Math.max(1e-9, k[i + 1][0] - k[i][0]), a = k[i], b = k[i + 1], o = this.ls;
    o.fog.copy(this.lightCols[i]).lerp(this.lightCols[i + 1], t); o.downwell = MathUtils.lerp(a[1], b[1], t); o.visibility = MathUtils.lerp(a[3], b[3], t);
    o.exposure = MathUtils.lerp(a[4], b[4], t); o.boost = MathUtils.smoothstep(p, 0.86, 0.96); return o;
  }
  /** The three illumination strokes (pure function of p, so scrolling back un-reveals): bell contraction, hero flash, reveal radius (m). */
  finale(p: number, out: { bell: number; flash: number; reveal: number; gate: number } = { bell: 0, flash: 0, reveal: 0, gate: 0 }) {
    const S = MathUtils.smoothstep; let bell = 0, flash = 0;
    for (const pk of FINALE_P) {
      const u = (p - pk) / 0.03; if (u > 0 && u < 1) bell = Math.max(bell, u < 0.35 ? Math.sin((u / 0.35) * Math.PI * 0.5) : Math.pow(1 - (u - 0.35) / 0.65, 1.6));
      const w = (p - pk - 0.009) / 0.013; flash += Math.exp(-w * w);
    }
    out.bell = bell; out.flash = flash; out.gate = S(p, 0.82, 0.85);
    out.reveal = 60 * S(p, 0.86, 0.89) + 80 * S(p, 0.90, 0.93) + 160 * S(p, 0.945, 0.98); return out;
  }
  chapterAt(p: number): Chapter { return this.data.chapters.find((c) => p >= c.p_range[0] && p <= c.p_range[1]) ?? this.data.chapters[this.data.chapters.length - 1]; }
}
