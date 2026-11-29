// MODE 0 = bell (radial ramp + pale inner surface + fresnel), 1 = sheet / strand (vertex tint, alpha from glow weight), 2 = glow part (beads, canals, gonads)
uniform float uStrength; uniform float uBase; uniform float uGain; uniform float uOpacity; uniform float uPrimary;
uniform vec3 uC0; uniform vec3 uC1; uniform vec3 uC2; uniform vec3 uC3; uniform vec3 uC4; uniform vec3 uPale;
varying vec3 vN; varying vec3 vV; varying vec4 vCol; varying float vR; varying float vIn; varying float vS; varying vec3 vP;
vec3 ramp(float t) {
  if (t < 0.30) return mix(uC0, uC1, t / 0.30);
  if (t < 0.58) return mix(uC1, uC2, (t - 0.30) / 0.28);
  if (t < 0.82) return mix(uC2, uC3, (t - 0.58) / 0.24);
  return mix(uC3, uC4, (t - 0.82) / 0.18);
}
void main() {
#if MODE == 0
  float fr = pow(1.0 - abs(dot(normalize(vN), normalize(vV))), 2.2);
  vec3 col = mix(ramp(vR), uPale, vIn * 0.28);
  float fac = clamp(fr * 0.9 + 0.10 + vR * 0.30 + vIn * 0.06, 0.0, 1.0);
  gl_FragColor = vec4(col * uStrength * uGain, fac * uOpacity);
#elif MODE == 1
  float fac = clamp(vCol.a * 0.6 + uBase, 0.0, 1.0);
  gl_FragColor = vec4(vCol.rgb * uStrength * uGain * uPrimary, fac * uOpacity);
#else
  gl_FragColor = vec4(vCol.rgb * uStrength * uGain * uPrimary, uBase * uOpacity);
#endif
}
