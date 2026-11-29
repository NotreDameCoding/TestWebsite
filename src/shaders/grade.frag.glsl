// Final combine (linear): vignette + fine grain. Tone mapping / sRGB happen in OutputPass after this.
uniform sampler2D tDiffuse; uniform float uTime; uniform float uVignette; uniform float uGrain; varying vec2 vUv;
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
void main() {
  vec4 c = texture2D(tDiffuse, vUv);
  vec2 d = vUv - 0.5; float v = smoothstep(0.85, 0.2, length(d * vec2(1.15, 1.0)));
  c.rgb *= mix(1.0 - uVignette, 1.0, v);
  c.rgb += (hash(vUv * 1024.0 + fract(uTime) * 61.0) - 0.5) * uGrain * (0.25 + c.rgb);
  gl_FragColor = vec4(max(c.rgb, 0.0), c.a);
}
