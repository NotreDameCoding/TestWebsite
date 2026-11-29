import { MathUtils, Timer } from "three";
import { readParams } from "./core/params";
import { Engine } from "./core/engine";

const params = readParams();
const canvas = document.getElementById("abyss") as HTMLCanvasElement, loading = document.getElementById("loading")!, loadingText = document.getElementById("loading-text")!;
const debug = document.getElementById("debug") as HTMLPreElement; if (params.debug) debug.hidden = false;
interface AbyssApi { ready: boolean; engine?: Engine; render: (t: number, p?: number) => void; stats: () => unknown; error?: string; }
const api: AbyssApi = ((window as unknown as { __abyss: AbyssApi }).__abyss = { ready: false, render: () => {}, stats: () => ({}) });

function scrollProgress() { const max = document.documentElement.scrollHeight - window.innerHeight; return max > 0 ? MathUtils.clamp(window.scrollY / max, 0, 1) : 0; }

async function boot() {
  const engine = new Engine(); api.engine = engine;
  await engine.init(canvas, params, (f) => (loadingText.textContent = `Descending… ${Math.round(f * 100)}%`));
  api.stats = () => engine.stats();
  api.render = (t: number, p?: number) => { if (p !== undefined) params.p = p; engine.update(t, 1 / 60); engine.render(t, 1 / 60); };
  addEventListener("resize", () => engine.resize());
  const finish = () => { api.ready = true; if (params.t !== null) loading.style.display = "none"; else loading.classList.add("done"); };

  if (params.t !== null) {                       // deterministic single frame (screenshots / tests)
    engine.update(params.t, 1 / 60); engine.render(params.t, 1 / 60); engine.update(params.t, 1 / 60); engine.render(params.t, 1 / 60); showDebug(engine, 0); finish(); return;
  }
  const timer = new Timer(); timer.connect(document); let acc = 0, frames = 0, fps = 0;
  engine.renderer.setAnimationLoop((ts) => {
    timer.update(ts); const dt = Math.min(timer.getDelta(), 0.1), time = timer.getElapsed();
    engine.target = scrollProgress(); engine.progress += (engine.target - engine.progress) * (1 - Math.exp(-6 * dt));
    engine.update(time, dt); engine.render(time, dt);
    acc += dt; frames++; if (acc > 0.5) { fps = frames / acc; acc = 0; frames = 0; if (params.debug) showDebug(engine, fps); }
    if (!api.ready) finish();
  });
}
function showDebug(e: Engine, fps: number) {
  const s = e.stats() as Record<string, unknown>;
  debug.textContent = `p ${(e.params.p ?? e.progress).toFixed(3)}  tier ${s.tier}  ${s.size}@${(s.dpr as number).toFixed(2)}x  fps ${fps.toFixed(0)}\ncalls ${s.sceneCalls}  tris ${((s.sceneTriangles as number) / 1000).toFixed(0)}k  geoms ${s.geometries}  progs ${s.programs}  inst ${s.instances}`;
}
boot().catch((e) => { api.error = String(e?.stack ?? e); console.error("boot failed", e); loadingText.textContent = "This experience needs WebGL 2."; });
