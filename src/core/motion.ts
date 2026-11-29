/**
 * Scroll-motion architecture (refined directive).
 *
 *   System A  (intended state)  native scroll progress `target`  ->  everything that defines WHERE things are (camera pose, jelly slot,
 *                               light milestones, copy).  Pure function of progress, so a settled frame is deterministic.
 *   System B  (physical response) scroll velocity / acceleration / direction  ->  transient, bounded, damped offsets that always
 *                               settle back to System A.  Nothing here integrates unboundedly: every state is a critically damped
 *                               spring or a first-order low-pass of a soft-clipped input, so there is no drift or runaway oscillation.
 *
 * Three layers with deliberately different responses (jelly leads, camera follows, world trails):
 *   pJ  jelly progress   critically damped spring, w = 11 /s   (leads, ~0.18 s lag)
 *   pC  camera progress  critically damped spring toward pJ, w = 5.5 /s, lag soft-clipped (~0.4 s lag, bounded in metres)
 *   w   world drift      first-order low-pass of the scroll velocity (marine snow / shafts trail the camera, depth dependent)
 * Appendages (tentacles, oral arms) use two cascaded low-passes of the jelly's world velocity (see Jellyfish.ts): no overshoot, settle in ~1 s.
 *
 * All integration is fixed-substep (1/120 s) so results do not depend on the display refresh rate.
 */
import { MathUtils } from "three";

const STEP = 1 / 120, MAX_DT = 0.1;
const V_REF = 0.10;                      // progress/s that counts as "fast" (a flick); ~0.02 is a slow, deliberate scroll

export class ScrollMotion {
  /** Raw native scroll progress (System A input). */
  target = 0;
  /** Lead (jelly) and follow (camera) progress; both converge exactly to `target`. */
  pJ = 0; pC = 0;
  /** Filtered scroll velocity (progress/s, signed), acceleration, normalised unsigned speed (0 slow .. 1 fast .. 1.6 cap), smoothed direction -1..1. */
  v = 0; a = 0; speed = 0; dir = 0;
  /** World-trail drift (signed, normalised velocity lowpass) for particles and shafts. */
  drift = 0;
  /** Tuning (can be overridden by reduced motion). */
  wJ = 11; wC = 5.5; maxLag = 0.016;

  private vJ = 0; private vC = 0; private last = NaN; private started = false;

  /** Jump to a state with no inertia (frozen ?p= frames, first frame, reduced motion). */
  snap(p: number) { this.target = this.pJ = this.pC = p; this.vJ = this.vC = this.v = this.a = this.speed = this.dir = this.drift = 0; this.last = p; this.started = true; }

  /** Camera progress with the soft-clipped lag applied (the camera never falls more than `maxLag` behind the jelly). */
  get camera(): number { const lag = this.pJ - this.pC, m = this.maxLag; return this.pJ - m * Math.tanh(lag / m); }

  update(target: number, dtRaw: number, reduce = false) {
    this.target = target;
    if (!this.started) { this.snap(target); return; }
    const dt = MathUtils.clamp(dtRaw, 1e-4, MAX_DT);
    // --- velocity / acceleration of the scroll input (exponential filters: frame-rate independent) ---
    const raw = (target - this.last) / dt; this.last = target;
    const av = 1 - Math.exp(-dt / 0.10), vPrev = this.v;
    this.v += av * (raw - this.v);
    this.a += (1 - Math.exp(-dt / 0.18)) * ((this.v - vPrev) / dt - this.a);
    this.speed = Math.min(1.6, Math.abs(this.v) / V_REF);
    this.dir += (1 - Math.exp(-dt / 0.25)) * (MathUtils.clamp(this.v / (V_REF * 0.5), -1, 1) - this.dir);
    this.drift += (1 - Math.exp(-dt / 0.9)) * (MathUtils.clamp(this.v / V_REF, -1.6, 1.6) - this.drift);
    if (reduce) { this.pJ = this.pC = target; this.vJ = this.vC = 0; this.speed *= 0.0; this.drift = 0; return; }
    // --- two chained critically damped springs, fixed substeps ---
    let rest = dt;
    while (rest > 1e-9) {
      const h = Math.min(STEP, rest); rest -= h;
      this.vJ += (this.wJ * this.wJ * (target - this.pJ) - 2 * this.wJ * this.vJ) * h; this.pJ += this.vJ * h;
      this.vC += (this.wC * this.wC * (this.pJ - this.pC) - 2 * this.wC * this.vC) * h; this.pC += this.vC * h;
    }
  }
  /** True once everything has settled onto the scroll-defined state. */
  get settled() { return Math.abs(this.target - this.pJ) < 1e-5 && Math.abs(this.pJ - this.pC) < 1e-5 && Math.abs(this.v) < 1e-4; }
}

/** Soft-limited, frame-rate independent first-order follower (used for appendage trailing). */
export function lowpass(cur: number, target: number, tau: number, dt: number) { return cur + (target - cur) * (1 - Math.exp(-dt / tau)); }
