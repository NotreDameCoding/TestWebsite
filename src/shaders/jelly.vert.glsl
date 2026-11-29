// Hero jellyfish vertex stage: bell contraction cycle, inertial trailing of tentacles / oral arms (driven by scroll velocity on the CPU),
// and ambient per-strand sway.  Every displacement is a bounded function of (time, uniforms): nothing accumulates here.
//   LAG 0 = bell / glow parts, 1 = tentacles + strands, 2 = oral arms + manubrium
uniform float uTime; uniform float uContract; uniform float uContract2; uniform vec3 uLag; uniform vec3 uLag2; uniform float uLen; uniform float uSwayAmt; uniform float uCalm;
attribute vec4 color; attribute float _radial; attribute float _inner; attribute float _s; attribute float _strand;
varying vec3 vN; varying vec3 vV; varying vec4 vCol; varying float vR; varying float vIn; varying float vS; varying vec3 vP; varying float vSt;
float hash11(float n) { return fract(sin(n * 127.1 + 31.7) * 43758.5453); }
void main() {
  vec3 p = position; vec3 n = normal;
  float r = length(p.xz);
  float rimW = smoothstep(0.08, 0.55, r);
  float c = uContract;
#if LAG == 0
  // bell + parts embedded in it: the margin pulls in and the crown lifts on contraction; a slow flutter runs round the lappets
  p.xz *= 1.0 - 0.22 * c * rimW;
  p.y += 0.07 * c * (1.0 - rimW) - 0.05 * c * rimW * rimW;
  float ang = atan(p.z, p.x);
  p.y -= 0.012 * rimW * rimW * sin(uTime * 1.9 + ang * 3.0) * (0.35 + 0.65 * (1.0 - c));
#else
  float depth = clamp(-p.y / uLen, 0.0, 1.0);
  float w = pow(depth, 1.35);                                       // 0 at the root, 1 at the tip
  float rootW = 1.0 - smoothstep(0.0, 0.5, -p.y);                    // roots stay glued to the contracting margin
  p.xz *= 1.0 - 0.22 * c * rimW * rootW;
  p.y += 0.07 * c * (1.0 - rimW) * rootW;
  float h = hash11(_strand + 1.0);
  float vary = 0.72 + 0.56 * h;                                      // per-strand lag (length / thickness / identity differ)
  float ph = uTime * (0.55 + 0.25 * h) + h * 6.2831 + p.y * 2.2;
  vec3 sway = vec3(sin(ph), 0.12 * sin(ph * 0.7), cos(ph * 0.83 + h * 2.0)) * (0.05 + 0.07 * h) * w * uSwayAmt;
  #if LAG == 2
    sway.x += sin(uTime * 1.1 + p.y * 3.0 + h * 6.2831) * 0.05 * w * uSwayAmt;   // ribbon-like flutter along the arms
  #endif
  // bell thrust: the strands are drawn slightly down and in as the bell contracts, then recover
  float cw = mix(c, uContract2, w);                                    // the stroke travels down the strand
  p.y -= 0.07 * cw * w; p.xz *= 1.0 - 0.05 * cw * w;
  p += mix(uLag, uLag2, h) * w * vary * uCalm + sway;
#endif
  vec4 mv = modelViewMatrix * vec4(p, 1.0);
  vN = normalize(normalMatrix * n); vV = normalize(-mv.xyz);
  vCol = color; vR = _radial; vIn = _inner; vS = _s; vP = position; vSt = _strand;
  gl_Position = projectionMatrix * mv;
}
