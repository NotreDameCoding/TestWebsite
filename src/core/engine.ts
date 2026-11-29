import { AgXToneMapping, AmbientLight, Color, DirectionalLight, FogExp2, MathUtils, PerspectiveCamera, Scene, SRGBColorSpace, Vector3, WebGLRenderer } from "three";
import type { Params } from "./params";
import { pickQuality, type QualityCfg } from "./quality";
import { bv } from "./coords";
import { Narrative } from "../narrative/narrative";
import { ScrollMotion } from "./motion";
import { asset } from "./assets";
import { Environment } from "../world/environment";
import { GlowField } from "../world/glowField";
import { createUniforms, type WorldUniforms } from "../world/uniforms";
import { Jellyfish } from "../jellyfish/Jellyfish";
import { Particles } from "../fx/particles";
import { Shafts } from "../fx/shafts";
import { Post } from "../fx/post";

/** Lights mirror the verified Blender setup (key/rim/fill suns + low ambient); every intensity falls with depth and the finale lifts only a little. */
const SUNS = [
  { name: "down", color: "#8FC6DD", dir: [0.1, 0.2, -0.97], f: (dw: number, b: number) => 3.5 * dw },
  { name: "key",  color: "#9CC8E8", dir: [-0.55, 0.45, -0.62], f: (dw: number, b: number) => 0.12 + 5.0 * dw + 0.5 * b },
  { name: "rim",  color: "#8A7CE6", dir: [0.6, 0.35, -0.55], f: (dw: number, b: number) => 0.10 + 1.2 * dw + 0.25 * b },
  { name: "fill", color: "#7FA8C8", dir: [0.1, 0.8, -0.3], f: (dw: number, b: number) => 0.05 + 1.4 * dw + 0.10 * b },
  { name: "fill2", color: "#8A86D8", dir: [-0.4, -0.6, 0.5], f: (dw: number, b: number) => 0.04 + 0.9 * dw + 0.10 * b },
];

const LAG_MAX_M = 1.3, NDC_X = 0.62, NDC_Y_LO = -0.12, NDC_Y_HI = 0.78;      // max distance (m) the render camera may trail the camera pose at the jelly's progress
export class Engine {
  renderer!: WebGLRenderer; scene = new Scene(); camera = new PerspectiveCamera(40, 1, 0.1, 700);
  q!: QualityCfg; params!: Params; narrative!: Narrative; env!: Environment; glow!: GlowField; jelly!: Jellyfish; particles!: Particles; shafts!: Shafts; post!: Post; u!: WorldUniforms;
  progress = 0; target = 0; width = 1; height = 1;
  /** System A (scroll progress) + System B (velocity-driven response), see motion.ts. */
  readonly motion = new ScrollMotion(); reduceLive = false;
  private suns: DirectionalLight[] = []; private amb = new AmbientLight(0x000000, 1); private fog = new FogExp2(0x020812, 0.02);
  private camPos = new Vector3(); private camTgt = new Vector3(); private jellyPos = new Vector3(); private jCam = new Vector3(); private jTgt = new Vector3(); private fin = { bell: 0, flash: 0, reveal: 0, gate: 0 }; private fwd = new Vector3(); private ndc = new Vector3(); private lastAspect = -1; private pulseO: Vector3[] = []; private colA = new Color('#C9B4FF'); private colB = new Color('#B8C8FF'); private trail = new Vector3(); private tmp = new Vector3(); private evPos = new Vector3(); private evCam = new Vector3(); private evTgt = new Vector3();

  async init(canvas: HTMLCanvasElement, params: Params, onProgress: (f: number) => void) {
    this.params = params;
    const renderer = (this.renderer = new WebGLRenderer({ canvas, antialias: false, powerPreference: "high-performance", alpha: false, stencil: false }));
    this.q = pickQuality(params, renderer.getContext() as WebGL2RenderingContext); if (!params.bloom) this.q = { ...this.q, bloom: false };
    renderer.toneMapping = AgXToneMapping; renderer.outputColorSpace = SRGBColorSpace; renderer.info.autoReset = false;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, this.q.dprMax) * this.q.resScale);
    this.measure(); renderer.setSize(this.width, this.height, false);
    this.u = createUniforms(this.q.glowCount); this.narrative = await Narrative.load();
    this.env = new Environment(this.u, this.q); await this.env.load(asset("world-manifest.json"), (f) => onProgress(f * 0.8));
    this.glow = new GlowField(this.env.manifest.emitters, this.u, this.q.glowCount); this.jelly = await Jellyfish.load(); onProgress(0.9);
    this.particles = new Particles(this.q.particles); this.shafts = new Shafts(this.q.shafts);
    this.scene.add(this.env.group, this.jelly.group, this.particles.points, this.shafts.group, this.amb);
    for (const s of SUNS) { const l = new DirectionalLight(s.color, 0); const d = bv(s.dir[0], s.dir[1], s.dir[2]).normalize(); l.position.copy(d).multiplyScalar(-100); this.scene.add(l); this.suns.push(l); }
    this.scene.fog = this.fog;
    this.post = new Post(renderer, this.scene, this.camera, this.q, renderer.domElement.width, renderer.domElement.height); onProgress(1);
  }
  private measure() { this.width = this.params.res?.[0] ?? window.innerWidth; this.height = this.params.res?.[1] ?? window.innerHeight; }
  /** Dynamic resolution (0.55..1 of the tier's pixel ratio), driven by the frame-time governor in main.ts. */
  setScale(k: number) { this.scale = k; this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, this.q.dprMax) * this.q.resScale * k); this.renderer.setSize(this.width, this.height, false); this.post.setSize(this.width, this.height); }
  private scale = 1;
  resize() { this.measure(); this.renderer.setSize(this.width, this.height, false); this.post.setSize(this.width, this.height); }

  /** Everything that depends on scroll progress p and time: pure function of (p, time) so reverse scrolling and frozen frames are exact. */
  update(time: number, dt: number) {
    const frozen = this.params.p !== null, reduce = this.params.reduce || this.reduceLive, m = this.motion;
    if (frozen) { m.snap(this.params.p as number); this.jelly.rest(); } else m.update(this.target, dt, reduce);
    // intended state (System A) is evaluated at the jelly's progress pJ; the render camera follows at pC with a bounded lag; they settle to the same p
    const p = m.pJ, pc = m.camera; this.progress = p;
    const L = this.narrative.light(p), F = this.narrative.finale(p, this.fin), boost = L.boost, aspect = this.width / this.height, portrait = aspect < 0.8;
    this.camera.aspect = aspect; this.camera.fov = portrait ? 52 : this.narrative.data.fov; this.camera.updateProjectionMatrix();
    this.narrative.camera(p, this.jCam, this.jTgt);
    this.narrative.camera(pc, this.camPos, this.camTgt);
    const lagM = this.camPos.distanceTo(this.jCam);                                  // the camera trails the hero by a bounded number of METRES (jelly leads, camera follows)
    if (lagM > 1e-4) { const k = (LAG_MAX_M * Math.tanh(lagM / LAG_MAX_M)) / lagM; if (k < 0.999) this.narrative.camera(p - (p - pc) * k, this.camPos, this.camTgt); }
    this.camera.position.copy(this.camPos); this.camera.up.set(0, 1, 0); this.camera.lookAt(this.camTgt); this.camera.updateMatrixWorld(true);
    this.narrative.jellyPosition(p, aspect, this.jCam, this.jTgt, this.jellyPos);
    this.camera.updateMatrixWorld(true); this.ndc.copy(this.jellyPos).project(this.camera);
    if (!(this.ndc.x > -NDC_X && this.ndc.x < NDC_X && this.ndc.y > NDC_Y_LO && this.ndc.y < NDC_Y_HI) && lagM > 1e-4) {   // keep the hero framed: relax the camera lag, never the hero
      const over = Math.max(Math.abs(this.ndc.x) - NDC_X, NDC_Y_LO - this.ndc.y, this.ndc.y - NDC_Y_HI, 0), k = MathUtils.clamp(1 - over * 2.2, 0.25, 1);
      this.narrative.camera(p - (p - pc) * k * Math.min(1, LAG_MAX_M * Math.tanh(lagM / LAG_MAX_M) / lagM), this.camPos, this.camTgt);
      this.camera.position.copy(this.camPos); this.camera.lookAt(this.camTgt); this.camera.updateMatrixWorld(true);
    }
    this.jelly.animate(time, dt, this.jellyPos, m.speed, reduce ? 0.35 : 1, { g: MathUtils.smoothstep(p, 0.83, 0.85), bell: Math.min(1.25, F.bell * 1.25) }); this.jelly.group.position.copy(this.jellyPos); this.jelly.group.position.y += this.jelly.bob;
    this.jelly.setGlow(0.9 + 1.8 * boost + 0.9 * F.flash); this.jelly.setPrimary(1.2 - 0.15 * boost);          // two primary sources stay prominent; the rest of the body is restrained until the illumination

    // world lighting + fog: dark world before the illumination (60/40 look), the jelly lights its own pool, the finale front reveals the rest spatially
    const rev = MathUtils.smoothstep(p, 0.86, 0.97), fogDim = 0.26 + 0.5 * rev; L.fog.multiplyScalar(fogDim);
    this.fog.color.copy(L.fog); this.fog.density = (1.8 / L.visibility) * (1 + 1.0 * (1 - rev)); this.scene.background = L.fog;
    this.suns.forEach((l, i) => (l.intensity = 0.52 * SUNS[i].f(L.downwell, boost))); this.amb.color.copy(L.fog); this.amb.intensity = Math.PI * (0.18 + 0.4 * L.downwell + 0.05 * boost);
    this.renderer.toneMappingExposure = L.exposure * (1 - 0.32 * boost);
    const R = F.reveal; this.u.uDark.value = 0.2 * (1 - 0.7 * L.downwell); this.u.uReveal.value.set(R, 24 + 0.12 * R, 3.0, 0.45);

    // shared uniforms: time, camera, the hero as a light source, pulse rings, glow field
    const u = this.u; u.uTime.value = time; u.uViewInv.value.copy(this.camera.matrixWorld);
    const P = (75 + 5200 * boost) * (1 + 1.1 * F.flash) * (1 + 0.55 * this.jelly.contract), col = boost < 0.05 ? this.colA : this.colB;
    u.uJellyPos.value.copy(this.jellyPos); u.uJellyCol.value.set(col.r, col.g, col.b).multiplyScalar(P * 0.00806); u.uJellyR.value = 0.8 + 1.4 * boost;
    if (aspect !== this.lastAspect) {                                  // pulse origins depend only on the aspect: compute once, not every frame
      this.lastAspect = aspect; this.pulseO = this.narrative.data.pulses.map((ev) => { this.narrative.camera(ev.p, this.evCam, this.evTgt); return this.narrative.jellyPosition(ev.p, aspect, this.evCam, this.evTgt, new Vector3()); });
    }
    this.narrative.data.pulses.forEach((ev, k) => {
      const age = (p - ev.p) / 0.07, r = Math.max(0, Math.min(1.2, age)) * ev.max_radius_m, st = age > 0 && age < 1.2 ? ev.strength * Math.max(0, 1 - r / ev.max_radius_m) : 0;
      const o = this.pulseO[k]; u.uPulse.value[k].set(o.x, o.y, o.z, r); u.uPulseP.value[k].set(1.6 + r * 0.05, k < 4 ? st : 0, 0, 0);
    });
    this.glow.update(this.camPos, time, boost); this.env.update(this.camPos, this.frameCount === 0); this.frameCount++;
    const off = this.params.off;                                  // debug: ?off=glow,suns,amb,hero,emis
    if (off.has("fog")) this.fog.density = 0;
    if (off.size) {
      if (off.has("glow")) u.uGlowCol.value.forEach((c) => c.set(0, 0, 0)); if (off.has("hero")) u.uJellyCol.value.set(0, 0, 0); if (off.has("emis")) u.uGlowGain.value = 0;
      if (off.has("suns")) this.suns.forEach((l) => (l.intensity = 0)); if (off.has("amb")) this.amb.intensity = 0;
    }
    this.fwd.subVectors(this.camTgt, this.camPos).normalize(); this.trail.copy(this.fwd).multiplyScalar(m.drift * 2.2);          // the world trails the camera a little, per particle depth
    this.particles.update(time, this.height * this.renderer.getPixelRatio(), this.camera.fov, 0.7, this.trail, Math.min(1.5, m.speed) * (1 - rev));
    this.shafts.update(time, Math.max(L.downwell * (0.28 + 0.72 * boost), 0.3 * Math.min(1, F.reveal / 160)));
  }
  private frameCount = 0;

  render(time: number, dt: number) {
    this.renderer.info.reset();
    if (this.params.off.has("post")) this.renderer.render(this.scene, this.camera); else this.post.render(time, dt);
  }
  stats() {
    const i = this.renderer.info, s = this.post.sceneStats;
    return { tier: this.q.tier, p: this.params.p ?? this.progress, sceneCalls: s.calls, sceneTriangles: s.triangles, geometries: i.memory.geometries, textures: i.memory.textures, programs: i.programs?.length ?? 0, instances: this.env.instanceCount, size: [this.width, this.height], dpr: this.renderer.getPixelRatio() };
  }
}
