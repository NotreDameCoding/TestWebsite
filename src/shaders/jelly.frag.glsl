// MODE 0 = bell (radial ramp + pale inner surface + fresnel + ribs + speckled photophores + glowing beaded margin band),
// MODE 1 = sheet / strand (vertex tint; glitter on the frilly mass and oral arms; light pulses travelling down tentacles), MODE 2 = glow part (beads, canals, gonads).
// Everything bioluminescent is coloured (green, pink, orange, cyan) and has a form: beads, speckles, travelling glints. No plain white dots.
uniform float uStrength; uniform float uBase; uniform float uGain; uniform float uOpacity; uniform float uPrimary;
uniform float uTime; uniform float uContract; uniform float uSpark; uniform float uGlint;
uniform vec3 uC0; uniform vec3 uC1; uniform vec3 uC2; uniform vec3 uC3; uniform vec3 uC4; uniform vec3 uPale;
varying vec3 vN; varying vec3 vV; varying vec4 vCol; varying float vR; varying float vIn; varying float vS; varying vec3 vP; varying float vSt;
vec3 ramp(float t) {
  if (t < 0.30) return mix(uC0, uC1, t / 0.30);
  if (t < 0.58) return mix(uC1, uC2, (t - 0.30) / 0.28);
  if (t < 0.82) return mix(uC2, uC3, (t - 0.58) / 0.24);
  return mix(uC3, uC4, (t - 0.82) / 0.18);
}
float h31(vec3 p) { p = fract(p * 0.1031); p += dot(p, p.yzx + 33.33); return fract((p.x + p.y) * p.z); }
float h11(float n) { return fract(sin(n * 127.1 + 31.7) * 43758.5453); }
vec3 palMulti(float h) { return h < 0.25 ? vec3(0.35, 1.0, 0.55) : h < 0.5 ? vec3(1.0, 0.35, 0.75) : h < 0.75 ? vec3(1.0, 0.55, 0.2) : vec3(0.3, 0.9, 1.0); }
vec3 palWarm(float h) { return h < 0.55 ? vec3(1.0, 0.5, 0.18) : h < 0.85 ? vec3(1.0, 0.38, 0.55) : vec3(1.0, 0.72, 0.3); }
// sparse twinkling beads on a 3D grid (cells ~ 1/scale m): a bead is a soft coloured disc, never a white pixel
float beads(vec3 p, float scale, float density, out float h) {
  vec3 q = p * scale, c = floor(q), f = fract(q) - 0.5; h = h31(c);
  float on = step(1.0 - density, h), tw = 0.45 + 0.55 * sin(uTime * (1.2 + 3.0 * fract(h * 7.3)) + h * 40.0);
  return on * smoothstep(0.34, 0.04, length(f)) * tw;
}
void main() {
#if MODE == 0
  float fr = pow(1.0 - abs(dot(normalize(vN), normalize(vV))), 2.2);
  vec3 col = mix(ramp(vR), uPale, vIn * 0.28);
  float ang = atan(vP.z, vP.x), rib = 0.5 + 0.5 * cos(ang * 56.0), rib2 = 0.5 + 0.5 * cos(ang * 14.0 + vR * 3.0);   // fine radial ribs + broad lobes
  col *= 0.86 + 0.22 * rib * (1.0 - vIn) + 0.1 * rib2;
  float h; float b = beads(vP, 34.0, 0.16, h);
  col += palMulti(fract(h * 13.7)) * b * (1.0 - vIn) * smoothstep(0.05, 0.4, vR) * (1.0 - 0.35 * vR) * 2.3 * uSpark;         // speckled photophores across the crown
  float rim = smoothstep(0.84, 0.97, vR) * (1.0 - vIn * 0.5);
  float h2; float b2 = beads(vP, 78.0, 0.42, h2);
  col = mix(col, vec3(1.0, 0.40, 0.12) * 1.15, rim * 0.5);
  col += palWarm(fract(h2 * 9.1)) * b2 * rim * 4.6 * uSpark * (1.0 + 0.8 * uContract);                                          // glowing beaded margin band (flashes on every stroke)
  float fac = clamp(fr * 0.9 + 0.10 + vR * 0.30 + vIn * 0.06 + rim * 0.22, 0.0, 1.0);
  gl_FragColor = vec4(col * uStrength * uGain, fac * uOpacity);
#elif MODE == 1
  float fac = clamp(vCol.a * 0.6 + uBase, 0.0, 1.0);
  vec3 col = vCol.rgb;
  float h; float b = beads(vP, 62.0, 0.34, h);
  col += palWarm(fract(h * 9.1)) * b * 2.0 * uSpark;                                                                             // glittering orange-pink beaded mass and orange beads on the arms
  fac = max(fac, b * uSpark * 0.9);
  if (uGlint > 0.0) {                                                                                                          // light pulses running down the strands
    float hs = h11(vSt + 3.0), ph = fract(uTime * (0.10 + 0.12 * hs) + hs * 5.0);
    float spot = smoothstep(0.075, 0.0, abs(vS - ph)) * smoothstep(0.0, 0.12, vS);
    col += palMulti(fract(hs * 7.7)) * spot * 2.4 * uGlint; fac = max(fac, spot * uGlint);
  }
  gl_FragColor = vec4(col * uStrength * uGain * uPrimary, fac * uOpacity);
#else
  float h; float b = beads(vP, 58.0, 0.5, h);
  vec3 col = vCol.rgb * (1.0 + 0.9 * uContract * uSpark) + palWarm(fract(h * 9.1)) * b * 1.6 * uSpark;
  gl_FragColor = vec4(col * uStrength * uGain * uPrimary, uBase * uOpacity);
#endif
}
