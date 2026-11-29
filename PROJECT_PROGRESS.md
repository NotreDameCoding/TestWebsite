# PROJECT_PROGRESS.md — The Bioluminescent Abyss

| Phase | Model | Status |
|---|---|---|
| 1 Audit and technical blueprint | Opus | ✅ Complete (approved) |
| 2 Visual architecture and asset planning | Opus | ✅ Complete (approved) |
| 3 Jellyfish modelling | Sonnet | ✅ Complete (approved) |
| 4 Blender environment | Sonnet | ✅ Complete (final renders reviewed) |
| 5 Three.js scene and rendering | Sonnet | ✅ Built and verified; **HOLD: owner has changes to make before Phase 6** |
| 6 Organic animation and interactions | Sonnet | — |
| 7 Scroll narrative and interface | Sonnet | — |
| 8 Integration and visual refinement | Opus | — |
| 9 Optimisation, accessibility and testing | Opus | — |

---

## Phase 1 — Project audit and technical blueprint (2026-11-29)

### Completed
- Audited the repository. It held only an unrelated vanilla JS game (Populatle). Per the user, the project **starts from a blank slate**. With the owner's approval, the old files were **deleted** (`index.html`, `style.css`, `script.js`, `README.md`, `data/`).
- Discovered and read all relevant installed skills (16 in `.claude/skills/`), including the mandatory `threejs-skills` detailed guide. Mapped each skill to phases.
- Verified missing-skill sources by listing the actual source repos (`CloudAI-X/threejs-skills`, `greensock/gsap-skills`). No Blender skill exists in the registry or those repos.
- Inspected Blender 4.0.2: headless scripting, Python 3.12, Geometry Nodes, glTF export, EEVEE and Cycles.
- Inspected the browser tooling: Playwright 1.63 Chromium with WebGL2 via SwiftShader, Node and Python bindings.
- Wrote the architecture, folder structure, asset pipeline, scene and camera architecture, a nine-phase plan with acceptance criteria, risks, and decisions needed.

### Files created
- `docs/BLUEPRINT.md`: full technical blueprint
- `CLAUDE.md`: durable conventions
- `PROJECT_PROGRESS.md`: this file

### Environment changes (container only, not persistent)
- `apt-get install python3-numpy`: **required**, because the Blender glTF exporter fails without it.
- `apt-get install libegl1 libgl1-mesa-dri libegl-mesa0`: lets EEVEE render headless through software EGL.
- `pip install playwright==1.63.0`: Python Playwright for the `webapp-testing` skill (use `PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers`).
- Blender itself was installed earlier this session through apt.

### Key technical decisions
- Vite + TypeScript + vanilla Three.js (WebGL2) + GSAP ScrollTrigger. No R3F (blank slate, no React to fit, and an imperative blended animation architecture).
- Native scroll. The camera is damped on the WebGL side. Lenis is deferred to a Phase 7 evaluation.
- Blender scripts are the source of truth. Pipeline: GLB with custom attributes → gltf-transform (meshopt and WebP; Blender Draco is unavailable) → `public/models` + `world-manifest.json`.
- Jellyfish: Blender rest geometry plus rig attributes. Runtime uses a vertex-shader bell and Verlet strands skinned on the GPU.
- Bioluminescent lighting goes through a shared glow-field and pulse uniform block rather than many real lights.

### Skills used
`threejs-skills`, `threejs-animation`, `shader-glsl`, `particle-system`, `gsap-scrolltrigger`, `gsap-web`, `60fps-animation`, `accessible-animation`, `page-transition-animation`, `frontend-design`, `webapp-testing` (all read in full for planning).

### Tests performed
| Check | Result |
|---|---|
| `blender -b --version` | ✅ 4.0.2 |
| bpy module probe (bmesh, mathutils, GN, numpy) | ✅ after installing python3-numpy |
| GLB export from a headless script | ❌ → ✅ (numpy fix) |
| Draco export | ❌ library missing (documented workaround) |
| EEVEE headless render | ❌ → ✅ (EGL libraries, surfaceless fallback) |
| Cycles CPU render | ✅ (denoise must be off) |
| Chromium WebGL2 | ✅ SwiftShader, 8192 max texture, float colour buffers |
| Python Playwright | ✅ |
| npm package availability | ✅ three 0.187, gsap 3.15, vite 8.4, lenis 1.3, gltf-transform 4.5 |

### Known limitations
- No GPU, so real FPS cannot be measured in the container (R1).
- Tooling installs are lost when the container is recycled (R2). This is mitigated by the "TestWebsite" environment setup script, which is unproven until a fresh session starts on it. The install line in `CLAUDE.md` is the fallback.

### Decisions resolved after review (BLUEPRINT §9)
- D1: old game files **deleted**.
- D2: owner **Blake Westin**, **no work or projects section**, contact **by email** at Blakewestin1f@gmail.com (owner-approved for the site).
- D3: **GitHub Pages** via GitHub Actions (Phase 9). The owner must set Pages Source to "GitHub Actions".
- D4: personal cloud environment **"TestWebsite"** created (same network as Default, `NotreDameCoding/TestWebsite` attached). Its setup script installs blender, python3-numpy, libegl1, libgl1-mesa-dri, libegl-mesa0 and playwright==1.63.0 (pip). Future sessions should start on it.
- D5: the owner will check real-hardware FPS after Phases 5, 6 and 9.
- D6: **installed** `threejs-shaders`, `threejs-postprocessing`, `threejs-materials`, `threejs-performance`, `threejs-asset-pipeline` (CloudAI-X/threejs-skills) and `gsap-core`, `gsap-timeline`, `gsap-performance` (greensock/gsap-skills). 24 skills total.
- D7: **vanilla Three.js + TypeScript + Vite, without R3F.**

## Refined descent and lighting directive (2026-11-29)  [built, awaiting owner approval]
Owner priorities applied: the hero is "large", not a fixed 50-60% (CLAUDE.md updated); the jelly must not descend straight down (horizontal S-curve added).

**What changed**
- `src/core/motion.ts` (new): System A (scroll progress = intended state) vs System B (velocity/acceleration response). Jelly leads (spring w 11/s), camera follows (spring w 5.5/s, lag also capped at 0.7 m in world space), world trails (marine snow, depth-dependent). Fixed 1/120 s substeps; velocity/acceleration are exponential filters. Every state settles exactly to the scroll position (verified: end-of-test target-pJ = pJ-pC = 0.00000 in all six interaction tests).
- Jelly path (`JELLY_KEYS`, Catmull-Rom, no stop-and-go): high right suspension -> sinks lower and sways left in an S-curve (5.0-6.0 m so the whole organism stays in frame) -> weaves around the copy slots -> decelerates and rises to the high final suspension (ndc y 0.5, 5.5 m).
- Jelly animation (`Jellyfish.ts` + `jelly.vert.glsl`): bell contraction cycle in the shader (3.4 s, quick power stroke; margin pulls in, crown lifts, strand roots stay glued); tentacles and oral arms trail via two cascaded low-passes of the jelly's world velocity (tentacles 0.62 m / tau 0.42 s, arms 0.42 m / tau 0.26 s), per-strand variation, ambient sway, ribbon flutter on arms, small bounded lean. No overshoot, settles in ~1 s, reverses smoothly.
- Lighting: `uDark` darkens all environment light before the illumination (the jelly keeps a 3.4 m pool of its own light), fog/background x0.5, shafts reduced, soft limiter on glow. The finale is a spatial front (0 -> 300 m over p 0.925-0.99, centred on the jelly, near first, far later; pure function of progress so it reverses). Two primary glow sources = the orange-pink frilly core (manubrium + gonads) and the beaded margin band (ring beads), boosted x1.6, with one small soft core halo (a first version with two billboard halos looked like flat orange smudges and was removed).
- Camera path fix: the camera keys at p 0.14-0.88 were lifted 5-16 m (`CAMERA_KEYS`) because the full-descent preview showed the camera clipping into the cliffs (p ~0.19, 0.5-0.6, 0.75-0.85). World re-composed (`compose.py`), `check_world.py` PASS.
- Harness: `?sim=1` + `window.__abyss.step(dt, p?)` / `trace()` (fixed-dt stepping with REAL scroll input); `tools/preview_motion.py` renders the previews; `asset()` helper makes asset URLs base-aware (also fixes the GitHub Pages base for Phase 9).

**Previews** (`docs/renders/refine/`): `full_sequence.mp4` (one slow scroll, whole descent), `interaction_tests.mp4` (slow, moderate, fast, stop, reverse x2, up-after-settle), `trace_*.png/json` (numbers). Interactive build for the owner's own GPU: artifact https://claude.ai/artifact/Myy9SiE6WdMc2hPyavWw8y (real site + HUD with fps and motion state). Tests: `tools/test_scroll.py` PASS, `tools/capture.py` 0 console errors.

**Known limits / decisions for the owner**
- Video frame rate is 12 fps (software renderer); real-GPU FPS unmeasured (the interactive build shows it in the HUD).
- The first interaction test starts with a one-frame jump from p 0 to 0.10 (test harness artefact, not a user behaviour), so its first second shows a speed spike.
- "Two primary glow sources" was interpreted as core + margin band; tell me if you meant others.
- Mid-descent the camera now floats well above the seabed (needed to clear the cliffs), so p 0.5-0.8 shows few silhouettes; consistent with the dark pre-illumination brief but can be opened up.
- Bell contraction also gently draws the strands; the whole-jelly bob/swim translate was deliberately NOT added.

## Iteration 3 — movement, fluidity and environment (2026-11-29)  [built, awaiting owner approval]
Owner feedback: too much forward travel, jelly feels like an object on a path, choppy scrolling, camera clips the upper structure at the start, far too many white specks, background too visible, jelly too static.

**Causes found and fixes**
- *Forward travel*: the camera path went ~1:1 forward/down and the terraces forced long forward glides. New path (`CAMERA_KEYS`, authored as p/x/y/z/yaw/pitch in `narrative.py`): it hugs each seabed drop (about 30 m down for 6 m forward, z chosen from the terrain profile), sways laterally across the terraces and looks off-axis (yaw +-10-22 deg) so the unavoidable forward travel reads as lateral drift. `tools/path_clearance.py` checks camera (>= 4 m) and hero incl. tentacles (>= 2 m) against the seabed along the whole path: PASS.
- *Camera collision at the start*: the opening camera sat inside/against the grotto roof and lip. It now sits between lip and roof (z -1.8) and the lip reads as a framing foreground silhouette. The geometry was not hidden or removed. (The lip is still the brightest environment object in the opening; can be dimmed further.)
- *Choppiness (CPU side)*: (1) per-key smoothstep easing made camera speed pulse at every key: replaced with uniform Catmull-Rom (rests are explicit duplicate keys); (2) per-frame allocations (Color parsing from strings, Vector3s, pulse-origin recomputation) caused GC hitches: removed; (3) `scrollHeight` read every frame forced layout: cached. (GPU side, unmeasurable here): the world fragment shader loops 32 emitters per pixel and the tier ran at DPR 2 + MSAA 4 + 36k particles, so I cut glow emitters 32->20 (med 16, low 12), DPR cap 2 -> 1.75, particles 36k -> 2.6k, and added an adaptive resolution governor (0.55-1.0x pixel ratio from frame time, hysteresis + cooldown; the HUD shows the live dpr). Motion is never traded for pixels.
- *Physical movement*: the hero now leads (camera lag up to 1.3 m, relaxed automatically so the hero never leaves the frame box). Body leans into lateral/forward motion with a damped spring (small overshoot), slow independent yaw wander, tiny recoil bob on each bell stroke. Two trailing families per appendage type (fast and slow time constants) mixed per strand, so strands lag independently; the bell stroke travels down the strands with a delay; irregular bell rhythm; stronger contraction (22%).
- *Particles*: 36k -> 2.6k (high), 1.8k (med), 0.9k (low); smaller, power-law brightness (most almost invisible), drifting in patchy clouds, a few amber.
- *Darkness*: `uDark` 0.2 x (1 - 0.7 x downwell), fog colour x0.26 and 2x density until the reveal, jelly light 75 (was 200) and a smaller pool, world glow limited by a soft limiter. The finale reveal is unchanged.
Previews: `docs/renders/refine/` (regenerated) and the interactive artifact (same URL, updated).

**For the owner to judge**: down/left/right dominance, momentum, scroll fluidity on real hardware (HUD fps/dpr), camera clearance, particle restraint, darkness, jelly liveliness.

## Descent V2 "The Shaft" (2026-11-29)  [built, awaiting owner approval]
Owner brief (redefined in `docs/DESCENT_V2.md`): redo the environment; the hero only goes down (slight x), no floor until the bottom; land un-illuminated then illuminate with pulses; fast fall; pulses x1.7; each pulse gives a little light; more detailed / bioluminescent / reference-accurate hero; a cooler final environment like the reference; luminescence must not be white specks; compare with the blueprint.
- World rebuilt: new terrain profile (V-canyon, floor only at z -100), `compose_v2.py` (1,611 instances, 2,697 emitters: wall cliffs, glowing wall gardens, creatures scaled up and kept out of the sight line, cool reef cove, arch). Budgets PASS (about 23 draw calls, under 1 M triangles estimated, 1.3 M measured at one frame before the LOD tightening).
- Camera path is a fall; finale = three bell strokes with rings and a 60/140/300 m reveal; hero light flashes; bell contraction scripted by p during the finale (reversible).
- Hero: coloured speckled photophores, ribs, beaded orange margin band, glittering core, orange beads on arms, travelling light pulses; pulse period 3.4 -> 2.0 s; trailing amplitude raised for the fast fall.
- Blueprint comparison: `docs/BLUEPRINT.md` section 5 and `docs/VISUAL_ARCHITECTURE.md` updated (shaft layout, deviations listed: no mid-descent pulses, 2.6 k particles, no scroll rests during the fall so Phase 7 must time the copy to p windows). Everything else (stack, budgets, reduced-motion tiers, hosting, copy, contact) still matches. Reduced motion now also slows the bell to a gentle breathing.
- Known gaps: the opening grotto mouth is mostly dark silhouettes; fauna moon-jelly rings still read pale; the cove is a first pass (dense reef + arch) and can be made richer; real-GPU FPS unmeasured.

### Exact next action
**Wait for the owner to review and approve. Do NOT start Phase 6.**
