import { MathUtils, Timer } from "three";
import { readParams } from "./core/params";
import { Engine } from "./core/engine";

const params = readParams();
const canvas = document.getElementById("abyss") as HTMLCanvasElement, loading = document.getElementById("loading")!, loadingText = document.getElementById("loading-text")!;
const debug = document.getElementById("debug") as HTMLPreElement; const SHOW_HUD = params.debug || !!import.meta.env.VITE_PREVIEW; if (SHOW_HUD) debug.hidden = false;
interface AbyssApi { ready: boolean; engine?: Engine; render: (t: number, p?: number) => void; step: (dt: number, p?: number) => unknown; trace: () => unknown; stats: () => unknown; error?: string; }
const api: AbyssApi = ((window as unknown as { __abyss: AbyssApi }).__abyss = { ready: false, render: () => {}, step: () => ({}), trace: () => ({}), stats: () => ({}) });

function scrollProgress() { const max = document.documentElement.scrollHeight - window.innerHeight; return max > 0 ? MathUtils.clamp(window.scrollY / max, 0, 1) : 0; }

async function boot() {
  const engine = new Engine(); api.engine = engine;
  await engine.init(canvas, params, (f) => (loadingText.textContent = `Descending… ${Math.round(f * 100)}%`));
  api.stats = () => engine.stats();
  api.render = (t: number, p?: number) => { if (p !== undefined) params.p = p; engine.update(t, 1 / 60); engine.render(t, 1 / 60); };
  // Deterministic stepping for previews/tests (?sim=1): fixed dt, REAL scroll input (window.scrollY) unless a scripted progress is passed.
  let simTime = 0; const mq = window.matchMedia?.("(prefers-reduced-motion: reduce)"); engine.reduceLive = !!mq?.matches; mq?.addEventListener?.("change", (e) => { engine.reduceLive = e.matches; engine.jelly.rest(); });
  api.trace = () => { const m = engine.motion, j = engine.jelly.trail; return { target: m.target, pJ: m.pJ, pC: m.camera, v: m.v, a: m.a, speed: m.speed, dir: m.dir, settled: m.settled, tent: j.tentacle.toArray(), arm: j.arm.toArray(), jv: j.velocity.toArray(), jelly: engine.jelly.group.position.toArray(), cam: engine.camera.position.toArray() }; };
  api.step = (dt: number, p?: number) => { simTime += dt; engine.target = p ?? scrollProgress(); engine.update(simTime, dt); engine.render(simTime, dt); return api.trace(); };
  addEventListener("resize", () => engine.resize());
  const finish = () => { api.ready = true; if (params.t !== null) loading.style.display = "none"; else loading.classList.add("done"); };

  if (params.sim) { finish(); loading.style.display = "none"; return; }
  if (params.t !== null) {                       // deterministic single frame (screenshots / tests)
    engine.update(params.t, 1 / 60); engine.render(params.t, 1 / 60); engine.update(params.t, 1 / 60); engine.render(params.t, 1 / 60); showDebug(engine, 0); finish(); return;
  }
  const timer = new Timer(); timer.connect(document); let acc = 0, frames = 0, fps = 0;
  engine.renderer.setAnimationLoop((ts) => {
    timer.update(ts); const dt = Math.min(timer.getDelta(), 0.1), time = timer.getElapsed();
    engine.target = scrollProgress();
    engine.update(time, dt); engine.render(time, dt);
    acc += dt; frames++; if (acc > 0.5) { fps = frames / acc; acc = 0; frames = 0; if (SHOW_HUD) showDebug(engine, fps); }
    if (!api.ready) finish();
  });
}
function showDebug(e: Engine, fps: number) {
  const s = e.stats() as Record<string, unknown>;
  debug.textContent = `p ${(e.params.p ?? e.progress).toFixed(3)}  tier ${s.tier}  ${s.size}@${(s.dpr as number).toFixed(2)}x  fps ${fps.toFixed(0)}\ncalls ${s.sceneCalls}  tris ${((s.sceneTriangles as number) / 1000).toFixed(0)}k  geoms ${s.geometries}  progs ${s.programs}  inst ${s.instances}\nscroll v ${e.motion.v.toFixed(3)}/s  speed ${e.motion.speed.toFixed(2)}  jelly p ${e.motion.pJ.toFixed(3)}  cam p ${e.motion.camera.toFixed(3)}  tentacle trail ${e.jelly.trail.tentacle.length().toFixed(2)} m`;
}
boot().catch((e) => { api.error = String(e?.stack ?? e); console.error("boot failed", e); loadingText.textContent = "This experience needs WebGL 2."; });
