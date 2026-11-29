varying float vA; varying float vAmber; varying float vS; varying float vOrb; uniform float uGain;
void main() {
  vec2 d = gl_PointCoord - 0.5; d.y /= (1.0 + vS * 2.2);                       // falling fast stretches the dust into vertical streaks
  float r = length(d) * (1.0 + vS * 2.2 * 0.0);
  float a = (vOrb > 0.5 ? smoothstep(0.5, 0.0, length(gl_PointCoord - 0.5)) * 0.55 : smoothstep(0.5, 0.05, length(vec2(d.x, d.y)))) * vA;
  if (a < 0.004) discard;
  vec3 dust = vec3(0.30, 0.50, 0.68);                                           // dim blue-grey, never white
  vec3 orb = mix(vec3(0.22, 0.75, 1.0), vec3(1.0, 0.62, 0.22), vAmber);         // cyan or (rarer) amber
  gl_FragColor = vec4((vOrb > 0.5 ? orb : dust) * a * uGain * (vOrb > 0.5 ? 1.6 : 1.0), 1.0);
}
