import { AdditiveBlending, Color, CylinderGeometry, DoubleSide, Group, Mesh, ShaderMaterial } from "three";
import { bv } from "../core/coords";
import vert from "../shaders/shaft.vert.glsl?raw";
import frag from "../shaders/shaft.frag.glsl?raw";

/** Downwelling light shafts (opening chapters). Blender-space placements from the Phase 2 blockout: x, y, base radius, tilt. */
const SHAFTS: [number, number, number, number][] = [[2.0, 8, 3.5, 0.06], [-3.5, 14, 2.6, 0.08], [5.0, 20, 3.5, 0.05], [-1.0, 26, 5.0, 0.07], [3.0, 32, 3.0, 0.05]];   // V2: long cones from the surface down the shaft (strong at the top, faint blue at the cove)
export class Shafts {
  readonly group = new Group(); private mat: ShaderMaterial;
  constructor(count: number) {
    this.mat = new ShaderMaterial({ vertexShader: vert, fragmentShader: frag, transparent: true, depthWrite: false, blending: AdditiveBlending, side: DoubleSide,
      uniforms: { uTime: { value: 0 }, uIntensity: { value: 0 }, uColor: { value: new Color("#CFF6FF") } } });
    SHAFTS.slice(0, count).forEach(([x, y, rb, tilt]) => {
      const m = new Mesh(new CylinderGeometry(rb * 0.35, rb, 150, 24, 1, true), this.mat); m.position.copy(bv(x, y, -40)); m.rotation.set(tilt, 0, 0.6 * tilt); m.renderOrder = 25; m.frustumCulled = false; this.group.add(m);
    });
  }
  update(time: number, downwell: number) { this.mat.uniforms.uTime.value = time; this.mat.uniforms.uIntensity.value = 0.38 * downwell; this.group.visible = downwell > 0.05; }
}
