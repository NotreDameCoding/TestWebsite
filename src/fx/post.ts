import { HalfFloatType, ShaderMaterial, Vector2, WebGLRenderTarget, type Camera, type Scene, type WebGLRenderer } from "three";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { ShaderPass } from "three/addons/postprocessing/ShaderPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";
import type { QualityCfg } from "../core/quality";
import gradeFrag from "../shaders/grade.frag.glsl?raw";

/** RenderPass that records the scene-only draw stats (before the post passes add their own fullscreen draws). */
class StatsRenderPass extends RenderPass {
  stats = { calls: 0, triangles: 0 };
  override render(renderer: WebGLRenderer, writeBuffer: WebGLRenderTarget, readBuffer: WebGLRenderTarget, dt: number, maskActive: boolean) {
    super.render(renderer, writeBuffer, readBuffer, dt, maskActive); this.stats = { calls: renderer.info.render.calls, triangles: renderer.info.render.triangles };
  }
}
/** HDR chain: scene -> (restrained, high-threshold bloom: only true glows) -> vignette + grain -> tone map / sRGB. */
export class Post {
  readonly composer: EffectComposer; readonly bloom?: UnrealBloomPass; private grade: ShaderPass; private pass: StatsRenderPass;
  constructor(renderer: WebGLRenderer, scene: Scene, camera: Camera, q: QualityCfg, w: number, h: number) {
    const rt = new WebGLRenderTarget(w, h, { type: HalfFloatType, samples: q.msaa });
    this.composer = new EffectComposer(renderer, rt); this.pass = new StatsRenderPass(scene, camera); this.composer.addPass(this.pass);
    if (q.bloom) { this.bloom = new UnrealBloomPass(new Vector2(w, h), 0.20, 0.42, 1.05); this.composer.addPass(this.bloom); }
    this.grade = new ShaderPass(new ShaderMaterial({ uniforms: { tDiffuse: { value: null }, uTime: { value: 0 }, uVignette: { value: 0.5 }, uGrain: { value: 0.03 } },
      vertexShader: "varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }", fragmentShader: gradeFrag }));
    this.composer.addPass(this.grade); this.composer.addPass(new OutputPass());
  }
  get sceneStats() { return this.pass.stats; }
  setSize(w: number, h: number) { this.composer.setSize(w, h); }
  render(time: number, dt: number) { this.grade.uniforms.uTime.value = time; this.composer.render(dt); }
}
