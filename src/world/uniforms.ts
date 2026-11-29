import { Matrix4, Vector3, Vector4 } from "three";

/** One shared uniform set for every world material (same objects referenced by each compiled program). */
export type WorldUniforms = ReturnType<typeof createUniforms>;
export function createUniforms(glowN: number) {
  return {
    uTime: { value: 0 }, uViewInv: { value: new Matrix4() },
    uGlowPos: { value: Array.from({ length: glowN }, () => new Vector3(1e5, 1e5, 1e5)) },
    uGlowCol: { value: Array.from({ length: glowN }, () => new Vector3()) },
    uGlowR: { value: new Array<number>(glowN).fill(0.1) },
    uJellyPos: { value: new Vector3() }, uJellyCol: { value: new Vector3(1.29 * 0.79, 1.29 * 0.7, 1.29) }, uJellyR: { value: 0.8 },
    uPulse: { value: Array.from({ length: 4 }, () => new Vector4()) }, uPulseP: { value: Array.from({ length: 4 }, () => new Vector4(8, 0, 0, 0)) },
    uPulseCol: { value: new Vector3(0.65, 1.0, 0.96) },
    uGlowGain: { value: 3.0 },
    uDark: { value: 0.3 },                         // pre-illumination multiplier on all environment light (the jelly's own pool is exempt)
    uReveal: { value: new Vector4(0, 24, 3.2, 0.9) },   // x illumination-front radius (m), y edge width, z jelly pool sigma, w pool strength
  };
}
