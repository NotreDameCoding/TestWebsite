import { AdditiveBlending, BufferAttribute, BufferGeometry, Points, ShaderMaterial, Vector3 } from "three";
import vert from "../shaders/particles.vert.glsl?raw";
import frag from "../shaders/particles.frag.glsl?raw";

/** GPU marine snow / plankton. Positions wrap in a box around the camera, so a fixed count fills the whole descent. */
export class Particles {
  readonly points: Points; private mat: ShaderMaterial;
  constructor(count: number, box = new Vector3(56, 28, 56)) {
    const g = new BufferGeometry(), pos = new Float32Array(count * 3), seed = new Float32Array(count); let s = 7919;
    const r = () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
    for (let i = 0; i < count; i++) { pos[i * 3] = (r() - 0.5) * box.x; pos[i * 3 + 1] = (r() - 0.5) * box.y; pos[i * 3 + 2] = (r() - 0.5) * box.z; seed[i] = r(); }
    g.setAttribute("position", new BufferAttribute(pos, 3)); g.setAttribute("aSeed", new BufferAttribute(seed, 1));
    this.mat = new ShaderMaterial({ vertexShader: vert, fragmentShader: frag, transparent: true, depthWrite: false, blending: AdditiveBlending,
      uniforms: { uTime: { value: 0 }, uBox: { value: box }, uSize: { value: 0.016 }, uScale: { value: 800 }, uDown: { value: 1 }, uGain: { value: 1 }, uTrail: { value: new Vector3() }, uStreak: { value: 0 } } });
    this.points = new Points(g, this.mat); this.points.frustumCulled = false; this.points.renderOrder = 30;
  }
  update(time: number, viewportH: number, fovDeg: number, gain: number, trail?: Vector3, streak = 0) {
    this.mat.uniforms.uStreak.value = streak;
    if (trail) this.mat.uniforms.uTrail.value.copy(trail);
    this.mat.uniforms.uTime.value = time; this.mat.uniforms.uScale.value = viewportH / (2 * Math.tan((fovDeg * Math.PI) / 360)); this.mat.uniforms.uGain.value = gain;
  }
}
