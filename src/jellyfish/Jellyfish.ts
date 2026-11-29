import { AdditiveBlending, Color, DoubleSide, FrontSide, BackSide, Group, Mesh, PlaneGeometry, ShaderMaterial, Vector3, type BufferGeometry, type Side } from "three";
import { asset, flattenGeometry, loadGLB, meshesByName } from "../core/assets";
import { lowpass } from "../core/motion";
import vert from "../shaders/jelly.vert.glsl?raw";
import frag from "../shaders/jelly.frag.glsl?raw";

const ATTRS = ["position", "normal", "color", "_radial", "_inner", "_strand", "_s", "_lobe"];
const RAMP = ["#1E8FC0", "#2F6FD8", "#5B6EE2", "#9A70E0", "#FF8FB0"];

/** lag: 0 none, 1 tentacles/strands (trail vector T), 2 oral arms + manubrium (trail vector A). primary: one of the TWO primary glow sources. */
interface Part { mode: 0 | 1 | 2; strength: number; base: number; order: number; side: Side; lag: 0 | 1 | 2; len: number; primary?: boolean; spark?: number; glint?: number; }
const PARTS: Record<string, Part> = {
  Jelly_Manubrium:   { mode: 1, strength: 1.5,  base: 0.30, order: 10, side: DoubleSide, lag: 2, len: 0.9, primary: true, spark: 1.5 },
  Jelly_OralArms:    { mode: 1, strength: 1.1,  base: 0.20, order: 11, side: DoubleSide, lag: 2, len: 1.6, spark: 0.9, glint: 0.5 },
  Jelly_Tentacles:   { mode: 1, strength: 1.2,  base: 0.55, order: 12, side: DoubleSide, lag: 1, len: 2.0, glint: 1.0 },
  Jelly_FineStrands: { mode: 1, strength: 1.2,  base: 0.55, order: 13, side: DoubleSide, lag: 1, len: 2.0, glint: 0.7 },
  Jelly_Fringe:      { mode: 1, strength: 1.2,  base: 0.55, order: 14, side: DoubleSide, lag: 1, len: 2.0 },
  Jelly_Gonads:      { mode: 2, strength: 1.3,  base: 0.95, order: 15, side: DoubleSide, lag: 0, len: 1, primary: true, spark: 0.8 },
  Jelly_Canals:      { mode: 2, strength: 1.15, base: 0.95, order: 16, side: DoubleSide, lag: 0, len: 1 },
  Jelly_RingBeads:   { mode: 2, strength: 1.9,  base: 0.95, order: 17, side: DoubleSide, lag: 0, len: 1, primary: true, spark: 1.0 },
  Jelly_Photophores: { mode: 2, strength: 2.4,  base: 1.0,  order: 20, side: DoubleSide, lag: 0, len: 1 },
};

/** Appendage follow-through tuning (metres of tip offset at "fast" scroll speed, and the time constant of each of the two cascaded low-passes). */
const TENT = { amp: 0.95, tau: 0.40 }, TENT2 = { amp: 1.25, tau: 0.80 }, ARM = { amp: 0.65, tau: 0.25 }, ARM2 = { amp: 0.8, tau: 0.55 }, V_WORLD = 18;   // two families per appendage type: strands mix between them (independent trailing)
const PULSE_PERIOD = 2.0;                 // x1.7 faster than the 3.4 s of iteration 3

/** The hero. Bell contraction cycle + velocity-driven trailing of tentacles and oral arms (System B). Rest pose is the settled state. */
export class Jellyfish {
  readonly group = new Group(); readonly gain = { value: 1 }; readonly opacity = { value: 1 };
  readonly parts = new Map<string, Mesh>(); readonly materials: ShaderMaterial[] = [];
  /** Shared uniforms (by reference in every material). */
  private readonly uTime = { value: 0 }; private readonly uContract = { value: 0 }; private readonly uPrimary = { value: 1 }; private readonly uSwayAmt = { value: 1 }; private readonly uCalm = { value: 1 };
  private readonly lagT = new Vector3(); private readonly lagA = new Vector3(); private readonly lagT2 = new Vector3(); private readonly lagA2 = new Vector3(); private readonly t1b = new Vector3(); private readonly a1b = new Vector3();
  private readonly uContract2 = { value: 0 }; bob = 0; private roll = 0; private pitch = 0; private rollV = 0; private pitchV = 0; private yaw = 0;
  private readonly t1 = new Vector3(); private readonly a1 = new Vector3(); private readonly vel = new Vector3(); private readonly drive = new Vector3(); private readonly prev = new Vector3();
  private havePrev = false; private bonusPhase = 0; private halos: Mesh[] = []; private haloMat?: ShaderMaterial; contract = 0;

  static async load(url = asset("models/jellyfish.glb")): Promise<Jellyfish> {
    const j = new Jellyfish(), meshes = meshesByName(await loadGLB(url)), geos = new Map<string, BufferGeometry>();
    for (const [name, m] of meshes) geos.set(name, flattenGeometry(m, ATTRS));
    const mk = (mode: number, strength: number, base: number, side: Side, lag: number, len: number, primary: boolean, spark = 0, glint = 0, depthWrite = false) => {
      const m = new ShaderMaterial({
        vertexShader: vert, fragmentShader: frag, transparent: true, depthWrite, side, defines: { MODE: mode, LAG: lag },
        uniforms: { uStrength: { value: strength }, uBase: { value: base }, uGain: j.gain, uOpacity: j.opacity, uTime: j.uTime, uContract: j.uContract, uSwayAmt: j.uSwayAmt, uCalm: j.uCalm,
          uLag: { value: lag === 2 ? j.lagA : j.lagT }, uLag2: { value: lag === 2 ? j.lagA2 : j.lagT2 }, uContract2: j.uContract2, uLen: { value: len }, uSpark: { value: spark }, uGlint: { value: glint }, uPrimary: primary ? j.uPrimary : { value: 1 },
          uC0: { value: new Color(RAMP[0]) }, uC1: { value: new Color(RAMP[1]) }, uC2: { value: new Color(RAMP[2]) }, uC3: { value: new Color(RAMP[3]) }, uC4: { value: new Color(RAMP[4]) }, uPale: { value: new Color("#A8A0E8") } },
      });
      j.materials.push(m); return m;
    };
    const bell = geos.get("Jelly_Bell");
    if (bell) {                                   // two passes so the inner (back) and outer (front) surfaces layer correctly
      const back = new Mesh(bell, mk(0, 0.6, 0, BackSide, 0, 1, false, 0)); back.renderOrder = 18; const front = new Mesh(bell, mk(0, 0.6, 0, FrontSide, 0, 1, false, 1.0)); front.renderOrder = 22;
      back.frustumCulled = front.frustumCulled = false; j.group.add(back, front); j.parts.set("bell_back", back); j.parts.set("bell_front", front);
    }
    for (const [name, p] of Object.entries(PARTS)) {
      const g = geos.get(name); if (!g) continue;
      const mesh = new Mesh(g, mk(p.mode, p.strength, p.base, p.side, p.lag, p.len, !!p.primary, p.spark ?? 0, p.glint ?? 0)); mesh.renderOrder = p.order; mesh.frustumCulled = false; j.group.add(mesh); j.parts.set(name, mesh);
    }
    j.addHalos(); j.group.frustumCulled = false; return j;
  }

  /** Two soft biological halos for the two primary glow sources: the orange-pink frilly core and the beaded margin band. Additive, tiny, restrained. */
  private addHalos() {
    const mat = (this.haloMat = new ShaderMaterial({ transparent: true, depthWrite: false, blending: AdditiveBlending, side: DoubleSide,
      uniforms: { uColor: { value: new Color("#FF9A6A") }, uI: { value: 0.0 }, uAspect: { value: 1 } },
      vertexShader: "varying vec2 vUv; void main(){ vUv = uv; vec4 mv = modelViewMatrix * vec4(0.0,0.0,0.0,1.0); mv.xy += position.xy * vec2(1.0, 1.0); gl_Position = projectionMatrix * mv; }",
      fragmentShader: "uniform vec3 uColor; uniform float uI; uniform float uAspect; varying vec2 vUv; void main(){ vec2 d = (vUv - 0.5) * 2.0; d.x /= uAspect; float r2 = dot(d, d); float g = exp(-r2 * 5.0) * (1.0 - smoothstep(0.7, 1.0, sqrt(r2))); gl_FragColor = vec4(uColor * g * uI, 1.0); }" }));
    const core = new Mesh(new PlaneGeometry(0.95, 0.95), mat.clone()); core.position.set(0, -0.22, 0); core.renderOrder = 9;
    core.frustumCulled = false; this.group.add(core); this.halos.push(core);
  }

  /** Overall glow multiplier (the illumination drives this up). */
  setGlow(g: number) { this.gain.value = g; }
  /** Strength of the two primary glow sources (core + margin band) incl. their halos. */
  setPrimary(k: number) { this.uPrimary.value = k; }
  position(): Vector3 { return this.group.position; }

  /**
   * Advance the jelly's own motion.  `pos` = the jelly's scroll-defined world position this frame; velocity is estimated from it, so the trailing
   * reacts to ANY motion (scroll, reversal, camera travel) and settles to zero when the jelly stops.  `calm` (0..1) scales the response (reduced motion).
   */
  animate(time: number, dt: number, pos: Vector3, speed: number, calm = 1, scripted?: { g: number; bell: number }) {
    this.uTime.value = time; this.uCalm.value = calm; this.uSwayAmt.value = 1;
    // bell: asymmetric contraction cycle (quick power stroke, slow recovery) with an irregular rhythm; faster scrolling quickens it a little
    const period = PULSE_PERIOD * (1 + (1 - calm) * 1.2);                    // reduced motion: slow, gentle breathing
    this.bonusPhase += dt * 0.22 * Math.min(speed, 1.2) / period;
    const cyc = (t: number) => { const ph = ((t / period + 0.12 * Math.sin(t * 0.37) + this.bonusPhase) % 1 + 1) % 1; return ph < 0.26 ? Math.sin((ph / 0.26) * Math.PI * 0.5) : Math.pow(1 - (ph - 0.26) / 0.74, 1.6); };
    const g = scripted ? scripted.g : 0, sb = scripted ? scripted.bell : 0, c = cyc(time) * (1 - g) + sb * g, c2 = cyc(time - 0.35) * (1 - g) + sb * g * 0.9, amt = 0.55 + 0.45 * calm; this.contract = c; this.uContract.value = c * amt; this.uContract2.value = c2 * amt;   // the contraction wave reaches the strand tips ~0.5 s later
    this.bob = lowpass(this.bob, 0.04 * (c - 0.3) * calm, 0.18, dt);                                                                                  // tiny recoil: the body rises on the power stroke
    // jelly world velocity (EMA) -> soft-clipped drive (<= 1) -> cascaded low-passes per appendage family (no overshoot, settles in ~1 s)
    if (!this.havePrev || dt <= 1e-5) { this.prev.copy(pos); this.havePrev = true; } else {
      this.vel.lerp(this.drive.subVectors(pos, this.prev).divideScalar(dt), 1 - Math.exp(-dt / 0.12)); this.prev.copy(pos);
    }
    const len = this.vel.length(), k = len > 1e-6 ? Math.tanh(len / V_WORLD) / len : 0;           // |drive| = tanh(|v| / V_WORLD) <= 1
    this.drive.copy(this.vel).multiplyScalar(-k * calm);                                           // trail opposite to the motion (up while descending)
    const stage = (a: Vector3, b: Vector3, cfg: { amp: number; tau: number }) => {
      a.x = lowpass(a.x, this.drive.x * cfg.amp, cfg.tau, dt); a.y = lowpass(a.y, this.drive.y * cfg.amp, cfg.tau, dt); a.z = lowpass(a.z, this.drive.z * cfg.amp, cfg.tau, dt);
      b.x = lowpass(b.x, a.x, cfg.tau, dt); b.y = lowpass(b.y, a.y, cfg.tau, dt); b.z = lowpass(b.z, a.z, cfg.tau, dt);
    };
    stage(this.t1, this.lagT, TENT); stage(this.t1b, this.lagT2, TENT2); stage(this.a1, this.lagA, ARM); stage(this.a1b, this.lagA2, ARM2);
    // body orientation: a damped spring (zeta 0.55, a little overshoot = follow-through) leans the bell into lateral / forward motion, plus a slow independent yaw wander
    const tr = -Math.tanh(this.vel.x / V_WORLD) * 0.2 * calm, tp = Math.tanh(this.vel.z / V_WORLD) * 0.14 * calm, W = 3.4, Z = 0.55;
    this.rollV += (W * W * (tr - this.roll) - 2 * Z * W * this.rollV) * dt; this.roll += this.rollV * dt;
    this.pitchV += (W * W * (tp - this.pitch) - 2 * Z * W * this.pitchV) * dt; this.pitch += this.pitchV * dt;
    this.yaw = 0.16 * Math.sin(time * 0.19) * calm + 0.3 * Math.tanh(this.vel.x / V_WORLD) * calm;
    this.group.rotation.set(this.pitch + 0.025 * Math.sin(time * 0.43) * calm, this.yaw, this.roll + 0.03 * Math.sin(time * 0.31 + 1.0) * calm);
    // halos breathe with the bell; they ride the same primary multiplier
    const pr = this.uPrimary.value;
    this.halos.forEach((h, i) => { const m = h.material as ShaderMaterial; m.uniforms.uI.value = 0.30 * (pr - 0.6) * (0.8 + 0.4 * c) * this.gain.value / (1 + 0.35 * this.gain.value); });
  }
  /** Snap every inertial state to rest (frozen frames, reduced motion toggles). */
  rest() { this.t1b.set(0, 0, 0); this.a1b.set(0, 0, 0); this.lagT2.set(0, 0, 0); this.lagA2.set(0, 0, 0); this.roll = this.pitch = this.rollV = this.pitchV = 0; this.vel.set(0, 0, 0); this.t1.set(0, 0, 0); this.a1.set(0, 0, 0); this.lagT.set(0, 0, 0); this.lagA.set(0, 0, 0); this.havePrev = false; }
  get trail() { return { tentacle: this.lagT, arm: this.lagA, velocity: this.vel }; }
}
