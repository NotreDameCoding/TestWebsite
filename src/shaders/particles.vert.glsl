// Marine snow / plankton: GPU points wrapped in a box around the camera, drifting, depth-sized, soft.
uniform float uTime; uniform vec3 uBox; uniform float uSize; uniform float uScale; uniform float uDown; uniform vec3 uTrail; uniform float uStreak;
attribute float aSeed;
varying float vA; varying float vAmber; varying float vS; varying float vOrb;
void main() {
  vec3 p = position;
  float s = aSeed * 6.2831;
  // slow, individual drift (each speck wanders on its own; nothing sits still)
  p += vec3(sin(uTime * 0.11 + s) * 1.1 + sin(uTime * 0.043 + s * 5.0) * 0.6, sin(uTime * 0.07 + s * 2.0) * 0.5 - uTime * 0.035 * (0.3 + aSeed) * uDown, cos(uTime * 0.09 + s * 3.0) * 1.1 + cos(uTime * 0.05 + s * 7.0) * 0.6);
  p += uTrail * (0.35 + aSeed);                      // depth-dependent follow-through of the world while the camera travels
  vec3 rel = mod(p - cameraPosition + uBox * 0.5, uBox) - uBox * 0.5;
  vec3 wp = cameraPosition + rel;
  // patchy, not uniform: specks gather in drifting clouds and thin out elsewhere
  float cloud = smoothstep(-0.05, 0.55, sin(wp.x * 0.19 + 1.3 + uTime * 0.02) * sin(wp.y * 0.15 + 0.7) * sin(wp.z * 0.17 + 2.1));
  vec4 mv = viewMatrix * vec4(wp, 1.0);
  float dist = max(-mv.z, 0.4);
  float r = fract(aSeed * 17.0);
  float orb = step(0.992, fract(aSeed * 53.0));                                     // a few large, soft, coloured bokeh orbs (like the reference); everything else is faint blue-grey dust
  vOrb = orb; vS = uStreak;
  gl_PointSize = clamp(uSize * (0.5 + aSeed) * uScale / dist * (1.0 + orb * 5.0), 1.0, 6.0 + orb * 18.0) * (1.0 + uStreak * 2.2);
  vA = smoothstep(uBox.x * 0.5, uBox.x * 0.22, length(rel)) * (0.04 + 0.96 * r * r * r) * cloud * smoothstep(0.6, 3.5, dist) * (1.0 + orb * 2.5);
  vAmber = step(0.55, fract(aSeed * 31.0));
  gl_Position = projectionMatrix * mv;
}
