import type { Params } from "./params";

export type Tier = "low" | "med" | "high";
export interface QualityCfg {
  tier: Tier; dprMax: number; resScale: number; particles: number; glowCount: number; post: boolean; bloom: boolean; bloomScale: number;
  shafts: number; lodScale: number; maxDist: number; msaa: number; fauna: boolean; schoolMax: number;
}
const TIERS: Record<Tier, QualityCfg> = {
  high: { tier: "high", dprMax: 2.0, resScale: 1.0, particles: 36000, glowCount: 32, post: true, bloom: true, bloomScale: 0.5, shafts: 5, lodScale: 1.0, maxDist: 260, msaa: 4, fauna: true, schoolMax: 80 },
  med:  { tier: "med",  dprMax: 1.5, resScale: 1.0, particles: 16000, glowCount: 24, post: true, bloom: true, bloomScale: 0.35, shafts: 4, lodScale: 0.8, maxDist: 200, msaa: 4, fauna: true, schoolMax: 40 },
  low:  { tier: "low",  dprMax: 1.25, resScale: 0.8, particles: 6000, glowCount: 16, post: true, bloom: false, bloomScale: 0.25, shafts: 2, lodScale: 0.6, maxDist: 150, msaa: 0, fauna: true, schoolMax: 20 },
};
export function pickQuality(params: Params, gl: WebGL2RenderingContext): QualityCfg {
  if (params.q) return TIERS[params.q];
  const dbg = gl.getExtension("WEBGL_debug_renderer_info");
  const gpu = dbg ? String(gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL)) : "";
  const mobile = /Android|iPhone|iPad|Mobile/i.test(navigator.userAgent) || (navigator.maxTouchPoints > 1 && innerWidth < 900);
  if (/SwiftShader|llvmpipe|Software/i.test(gpu)) return TIERS.low;
  const mem = (navigator as unknown as { deviceMemory?: number }).deviceMemory ?? 8;
  if (mobile || mem <= 4 || (navigator.hardwareConcurrency ?? 8) <= 4) return TIERS.med;
  return TIERS.high;
}
