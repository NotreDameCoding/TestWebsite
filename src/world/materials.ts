import { DoubleSide, MeshStandardMaterial } from "three";
import glowGlsl from "../shaders/world_glow.glsl?raw";
import type { WorldUniforms } from "./uniforms";

export type MatKind = "solid" | "glass";

/** Standard PBR material extended with: vertex-colour glow weight (COLOR_0.a) as emission, the shared glow field, translucent glass variant. */
export function makeWorldMaterial(u: WorldUniforms, kind: MatKind, glowN: number): MeshStandardMaterial {
  const glass = kind === "glass";
  const m = new MeshStandardMaterial({ vertexColors: true, roughness: glass ? 0.35 : 0.92, metalness: 0.0, transparent: glass, depthWrite: !glass });
  if (glass) m.side = DoubleSide;
  m.onBeforeCompile = (shader) => {
    shader.defines = { ...(shader.defines ?? {}), GLOW_N: glowN };
    Object.assign(shader.uniforms, { uViewInv: u.uViewInv, uGlowPos: u.uGlowPos, uGlowCol: u.uGlowCol, uGlowR: u.uGlowR, uJellyPos: u.uJellyPos, uJellyCol: u.uJellyCol,
      uJellyR: u.uJellyR, uPulse: u.uPulse, uPulseP: u.uPulseP, uPulseCol: u.uPulseCol, uGlowGain: u.uGlowGain, uDark: u.uDark, uReveal: u.uReveal });
    let f = shader.fragmentShader;
    f = glowGlsl + "\n" + f;
    f = f.replace("#include <color_fragment>", `#include <color_fragment>
      float glowW = diffuseColor.a; diffuseColor.a = 1.0;`);
    f = f.replace("#include <emissivemap_fragment>", glass ? `#include <emissivemap_fragment>
      float fres = pow(1.0 - abs(dot(normalize(normal), normalize(vViewPosition))), 2.0);
      diffuseColor.a = clamp(0.10 + 0.55 * fres + 0.8 * glowW, 0.0, 0.95);
      totalEmissiveRadiance += diffuseColor.rgb * (glowW * 1.6 + fres * 0.25) * uGlowGain;` : `#include <emissivemap_fragment>
      totalEmissiveRadiance += diffuseColor.rgb * glowW * uGlowGain;`);
    f = f.replace("#include <lights_fragment_end>", `#include <lights_fragment_end>
      { vec3 wpos = (uViewInv * vec4(-vViewPosition, 1.0)).xyz; vec3 wnor = normalize((uViewInv * vec4(normal, 0.0)).xyz);
        gDim = abyssDim(wpos);
        reflectedLight.indirectDiffuse += (abyssGlow(wpos, wnor) * sqrt(gDim) + abyssJelly(wpos, wnor) / max(gDim, 0.05)) * diffuseColor.rgb; }`);
    f = f.replace("#include <opaque_fragment>", `outgoingLight *= gDim;\n#include <opaque_fragment>`);
    shader.fragmentShader = f;
  };
  m.customProgramCacheKey = () => `world-${kind}-${glowN}`;
  return m;
}
