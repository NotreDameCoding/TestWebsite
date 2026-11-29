import { AdditiveBlending, Color, CylinderGeometry, DoubleSide, Group, Mesh, ShaderMaterial } from "three";
import { bv } from "../core/coords";
import vert from "../shaders/shaft.vert.glsl?raw";
import frag from "../shaders/shaft.frag.glsl?raw";

/** Downwelling light shafts (opening chapters). Blender-space placements from the Phase 2 blockout: x, y, base radius, tilt. */
const SHAFTS: [number, number, number, number][] = [[2.0, 15, 3.5, 0.10], [-3.5, 19, 2.6, 0.14], [5.0, 22, 3.5, 0.08], [-1.0, 30, 5.0, 0.12], [3.0, 40, 3.0, 0.10]];
export class Shafts {
  readonly group = new Group(); private mat: ShaderMaterial;
  constructor(count: number) {
    this.mat = new ShaderMaterial({ vertexShader: vert, fragmentShader: frag, transparent: true, depthWrite: false, blending: AdditiveBlending, side: DoubleSide,
      uniforms: { uTime: { value: 0 }, uIntensity: { value: 0 }, uColor: { value: new Color("#CFF6FF") } } });
    SHAFTS.slice(0, count).forEach(([x, y, rb, tilt]) => {
      const m = new Mesh(new CylinderGeometry(rb * 0.35, rb, 70, 24, 1, true), this.mat); m.position.copy(bv(x, y, 20)); m.rotation.set(tilt, 0, 0.6 * tilt); m.renderOrder = 25; m.frustumCulled = false; this.group.add(m);
    });
  }
  update(time: number, downwell: number) { this.mat.uniforms.uTime.value = time; this.mat.uniforms.uIntensity.value = 0.38 * downwell; this.group.visible = downwell > 0.05; }
}
