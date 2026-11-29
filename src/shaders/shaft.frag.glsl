uniform float uTime; uniform float uIntensity; uniform vec3 uColor;
varying vec3 vN; varying vec3 vV; varying float vH; varying vec3 vWP;
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) { vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), u.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), u.x), u.y); }
void main() {
  float facing = abs(dot(normalize(vN), normalize(vV)));
  float soft = pow(facing, 2.0);                                         // bright centre, soft edge (reads as a beam, not a cone)
  float n = 0.55 + 0.45 * noise(vec2(atan(vWP.x, vWP.z) * 3.0 + uTime * 0.05, vWP.y * 0.08 - uTime * 0.03));
  float fade = smoothstep(-35.0, 8.0, vH) * (1.0 - smoothstep(18.0, 35.0, vH));
  gl_FragColor = vec4(uColor * uIntensity * soft * n * fade, 1.0);
}
