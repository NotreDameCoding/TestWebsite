// Marine snow / plankton: GPU points wrapped in a box around the camera, drifting, depth-sized, soft.
uniform float uTime; uniform vec3 uBox; uniform float uSize; uniform float uScale; uniform float uDown; uniform vec3 uTrail;
attribute float aSeed;
varying float vA; varying float vAmber;
void main() {
  vec3 p = position;
  float s = aSeed * 6.2831;
  p += vec3(sin(uTime * 0.07 + s) * 1.6, -uTime * 0.05 * (0.4 + aSeed) * uDown + sin(uTime * 0.05 + s * 2.0) * 0.8, cos(uTime * 0.06 + s * 3.0) * 1.6);
  p += uTrail * (0.35 + aSeed);                      // depth-dependent follow-through of the world while the camera travels
  vec3 rel = mod(p - cameraPosition + uBox * 0.5, uBox) - uBox * 0.5;
  vec4 mv = viewMatrix * vec4(cameraPosition + rel, 1.0);
  float dist = max(-mv.z, 0.4);
  gl_PointSize = clamp(uSize * (0.5 + aSeed) * uScale / dist, 1.0, 14.0);
  vA = smoothstep(uBox.x * 0.5, uBox.x * 0.22, length(rel)) * (0.3 + 0.7 * fract(aSeed * 17.0)) * smoothstep(0.3, 2.5, dist);
  vAmber = step(0.975, fract(aSeed * 31.0));
  gl_Position = projectionMatrix * mv;
}
