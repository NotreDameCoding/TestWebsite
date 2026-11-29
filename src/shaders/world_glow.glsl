// Shared glow-field lighting for every world material (injected into MeshStandardMaterial via onBeforeCompile).
// Light comes from the world: nearest GLOW_N emitters, the hero jellyfish, and travelling pulse rings. Never per-mesh emissive sampling.
uniform mat4 uViewInv;
uniform vec3 uGlowPos[GLOW_N];
uniform vec3 uGlowCol[GLOW_N];      // linear rgb * strength * pulse (already scaled to radiance units)
uniform float uGlowR[GLOW_N];
uniform vec3 uJellyPos;
uniform vec3 uJellyCol;             // linear rgb * intensity (radiance units)
uniform float uJellyR;
uniform vec4 uPulse[4];             // xyz origin, w current radius
uniform vec4 uPulseP[4];            // x width, y strength, z/w unused
uniform vec3 uPulseCol;
uniform float uGlowGain;
uniform float uDark;
uniform vec4 uReveal;
float gDim = 1.0;

vec3 abyssGlow(vec3 wp, vec3 wn) {
  vec3 acc = vec3(0.0);
  for (int i = 0; i < GLOW_N; i++) {
    vec3 L = uGlowPos[i] - wp; float d2 = dot(L, L); float r = uGlowR[i];
    float att = 1.0 / (r * r * 6.0 + d2);
    float ndl = dot(wn, L * inversesqrt(d2 + 1e-4)) * 0.5 + 0.5;          // wrapped lambert: soft, shadowless, noise-free
    acc += uGlowCol[i] * att * ndl;
  }
  for (int k = 0; k < 4; k++) {
    float st = uPulseP[k].y;
    if (st > 0.0) {
      vec3 L = wp - uPulse[k].xyz; float dist = length(L);
      float x = (dist - uPulse[k].w) / uPulseP[k].x;
      float ring = exp(-x * x);
      float att = 1.0 / (1.0 + dist * dist * 0.004);
      float ndl = dot(wn, -L / max(dist, 1e-3)) * 0.5 + 0.5;
      acc += uPulseCol * st * ring * att * ndl * 0.5;
    }
  }
  return acc / (1.0 + acc * 0.22);      // soft limiter: a coral emitter a metre from the camera must not blow a whole wall out
}

// The hero's own light: exempt from the pre-illumination dimming so nearby silhouettes read faintly around the jelly.
vec3 abyssJelly(vec3 wp, vec3 wn) {
  vec3 L = uJellyPos - wp; float d2 = dot(L, L);
  float att = 1.0 / (uJellyR * uJellyR * 6.0 + d2);
  float ndl = dot(wn, L * inversesqrt(d2 + 1e-4)) * 0.5 + 0.5;
  return uJellyCol * att * ndl;
}
// Spatial illumination: dark world everywhere, a small pool round the jelly, and an expanding front (near objects first, distant formations later).
float abyssDim(vec3 wp) {
  float d = length(wp - uJellyPos);
  float front = (1.0 - smoothstep(uReveal.x - uReveal.y, uReveal.x, d)) * (1.0 - 0.45 * smoothstep(40.0, 240.0, d)) * step(0.5, uReveal.x);
  float pool = uReveal.w * exp(-d * d / (2.0 * uReveal.z * uReveal.z));
  return mix(uDark, 0.5, clamp(max(front, pool), 0.0, 1.0));      // fully revealed = a cool, still-dark cove (like the reference), not a lit room
}
// Bioluminescence keeps most of its strength even in the dark, so coloured light shapes stay readable on the way down.
float abyssGlowGain(float d) { return mix(0.3, 1.0, clamp((d - uDark) / (0.5 - uDark), 0.0, 1.0)); }
