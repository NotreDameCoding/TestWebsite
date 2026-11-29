// Hero jellyfish (rest pose in Phase 5; Phase 6 adds bell contraction / strand skinning here).
attribute vec4 color; attribute float _radial; attribute float _inner; attribute float _s;
varying vec3 vN; varying vec3 vV; varying vec4 vCol; varying float vR; varying float vIn; varying float vS;
void main() {
  vec4 mv = modelViewMatrix * vec4(position, 1.0);
  vN = normalize(normalMatrix * normal); vV = normalize(-mv.xyz);
  vCol = color; vR = _radial; vIn = _inner; vS = _s;
  gl_Position = projectionMatrix * mv;
}
