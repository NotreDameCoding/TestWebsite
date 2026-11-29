varying vec3 vN; varying vec3 vV; varying float vH; varying vec3 vWP;
void main() {
  vec4 wp = modelMatrix * vec4(position, 1.0); vWP = wp.xyz;
  vN = normalize(normalMatrix * normal); vec4 mv = viewMatrix * wp; vV = normalize(-mv.xyz);
  vH = position.y;                      // cone local y: along the shaft
  gl_Position = projectionMatrix * mv;
}
