varying float vA; varying float vAmber; uniform float uGain;
void main() {
  float d = length(gl_PointCoord - 0.5);
  float a = smoothstep(0.5, 0.05, d) * vA;
  if (a < 0.004) discard;
  vec3 col = mix(vec3(0.62, 0.86, 0.95), vec3(1.0, 0.72, 0.38), vAmber);
  gl_FragColor = vec4(col * a * uGain * mix(1.0, 3.0, vAmber), 1.0);
}
