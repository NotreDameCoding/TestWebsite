import { Color, DoubleSide, FrontSide, BackSide, Group, Mesh, ShaderMaterial, Vector3, type BufferGeometry, type Side } from "three";
import { flattenGeometry, loadGLB, meshesByName } from "../core/assets";
import vert from "../shaders/jelly.vert.glsl?raw";
import frag from "../shaders/jelly.frag.glsl?raw";

const ATTRS = ["position", "normal", "color", "_radial", "_inner", "_strand", "_s", "_lobe"];
const RAMP = ["#1E8FC0", "#2F6FD8", "#5B6EE2", "#9A70E0", "#FF8FB0"];

interface Part { mode: 0 | 1 | 2; strength: number; base: number; order: number; side: Side; }
const PARTS: Record<string, Part> = {
  Jelly_Manubrium:   { mode: 1, strength: 1.5,  base: 0.30, order: 10, side: DoubleSide },
  Jelly_OralArms:    { mode: 1, strength: 1.1,  base: 0.20, order: 11, side: DoubleSide },
  Jelly_Tentacles:   { mode: 1, strength: 1.2,  base: 0.55, order: 12, side: DoubleSide },
  Jelly_FineStrands: { mode: 1, strength: 1.2,  base: 0.55, order: 13, side: DoubleSide },
  Jelly_Fringe:      { mode: 1, strength: 1.2,  base: 0.55, order: 14, side: DoubleSide },
  Jelly_Gonads:      { mode: 2, strength: 1.15, base: 0.95, order: 15, side: DoubleSide },
  Jelly_Canals:      { mode: 2, strength: 1.15, base: 0.95, order: 16, side: DoubleSide },
  Jelly_RingBeads:   { mode: 2, strength: 1.15, base: 0.95, order: 17, side: DoubleSide },
  Jelly_Photophores: { mode: 2, strength: 2.4,  base: 1.0,  order: 20, side: DoubleSide },
};

/** The hero. Rest-pose rendering (Phase 5); animation systems, cursor and pulses arrive in Phase 6. */
export class Jellyfish {
  readonly group = new Group(); readonly gain = { value: 1 }; readonly opacity = { value: 1 };
  readonly parts = new Map<string, Mesh>(); readonly materials: ShaderMaterial[] = [];

  static async load(url = "/models/jellyfish.glb"): Promise<Jellyfish> {
    const j = new Jellyfish(), meshes = meshesByName(await loadGLB(url)), geos = new Map<string, BufferGeometry>();
    for (const [name, m] of meshes) geos.set(name, flattenGeometry(m, ATTRS));
    const mk = (mode: number, strength: number, base: number, side: Side, depthWrite = false) => {
      const m = new ShaderMaterial({
        vertexShader: vert, fragmentShader: frag, transparent: true, depthWrite, side, defines: { MODE: mode },
        uniforms: { uStrength: { value: strength }, uBase: { value: base }, uGain: j.gain, uOpacity: j.opacity,
          uC0: { value: new Color(RAMP[0]) }, uC1: { value: new Color(RAMP[1]) }, uC2: { value: new Color(RAMP[2]) }, uC3: { value: new Color(RAMP[3]) }, uC4: { value: new Color(RAMP[4]) }, uPale: { value: new Color("#A8A0E8") } },
      });
      j.materials.push(m); return m;
    };
    const bell = geos.get("Jelly_Bell");
    if (bell) {                                   // two passes so the inner (back) and outer (front) surfaces layer correctly
      const back = new Mesh(bell, mk(0, 0.6, 0, BackSide)); back.renderOrder = 18; const front = new Mesh(bell, mk(0, 0.6, 0, FrontSide)); front.renderOrder = 22;
      j.group.add(back, front); j.parts.set("bell_back", back); j.parts.set("bell_front", front);
    }
    for (const [name, p] of Object.entries(PARTS)) {
      const g = geos.get(name); if (!g) continue;
      const mesh = new Mesh(g, mk(p.mode, p.strength, p.base, p.side)); mesh.renderOrder = p.order; mesh.frustumCulled = false; j.group.add(mesh); j.parts.set(name, mesh);
    }
    j.group.frustumCulled = false; return j;
  }
  /** Overall glow multiplier (the illumination drives this up). */
  setGlow(g: number) { this.gain.value = g; }
  position(): Vector3 { return this.group.position; }
}
