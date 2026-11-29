# PROJECT_PROGRESS.md — The Bioluminescent Abyss

| Phase | Model | Status |
|---|---|---|
| 1 Audit and technical blueprint | Opus | ✅ Complete (approved) |
| 2 Visual architecture and asset planning | Opus | ✅ Complete (approved) |
| 3 Jellyfish modelling | Sonnet | ✅ Complete, awaiting approval |
| 4 Blender environment | Sonnet | — |
| 5 Three.js scene and rendering | Sonnet | — |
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

### Exact next action (Phase 1, superseded)
Wait for the user's approval to begin Phase 2. Then start **Phase 2 (Opus)**: read `CLAUDE.md`, this file and `docs/BLUEPRINT.md`, restore tooling, and produce `docs/VISUAL_ARCHITECTURE.md` with design tokens, camera path, zones, jellyfish placement, lighting hierarchy, asset list and budgets, plus greybox storyboard renders from the real camera path.

---

## Phase 2 — Visual architecture and asset planning (2026-11-29)

### Completed
- **Narrative and camera source of truth:** `blender/layout/narrative.py`. It holds 5 chapters with scroll ranges, rest points, copy and text slots; 12 camera keys (Catmull-Rom with eased rests); jellyfish framing in camera space (screen slot plus distance); light keys (downwell, fog colour, visibility, exposure); and pulse events.
- **Greybox blockout:** `blender/layout/blockout.py` (layout aid only, never ships). It builds the descent terrain profile, zone walls, grotto opening, coral, columns, the Gate, distant silhouettes, about 180 speckled glow emitters (exported as `glow_emitters_plan.json`), light shafts (separate view layer, added after fog), marine snow with depth of field, and the jellyfish stand-in. It renders storyboards from the real camera path.
- **Storyboards:** 6 desktop and 3 portrait frames in `docs/renders/phase2/`, plus type-composited versions (`ui_*.png`) and overview sheets (`sheet_desktop.png`, `sheet_portrait.png`).
- **Storyboard overlay tool:** `tools/storyboard/overlay.py` and `overlay.html`. They set the real copy, navigation, depth gauge and CTA using the design tokens.
- **`docs/VISUAL_ARCHITECTURE.md`:** references, principles, design tokens (colour, type, layout), zones, camera and framing, lighting hierarchy, scroll progression, effects plan, the jellyfish brief for Phase 3, the asset list and budgets, and the storyboard review.

### Owner direction received this phase
- Contact email for the site: **Blakewestin1f@gmail.com**.
- Reference images. Background grotto (heavy influence) and jellyfish (light influence) are described in VISUAL_ARCHITECTURE §1. The images are local only in `.build/refs/` (third-party, not committed).
- The background direction was good. Keep it and layer the reference qualities on top.
- Jellyfish: **bigger** (≈55–60% of screen height through Technology, then about 10% more), **slightly wider** (1.1 m bell, ≈2.4:1), **slightly pinker** (rose core, oral arms and speckles; periwinkle rim).

### Key decisions
- Typography: **Fraunces** (SOFT 100, weight 300) for display and **Hanken Grotesk** for body and UI, both self-hosted via @fontsource. Rose (`--glow-rose`) is reserved for the jellyfish.
- The world is a descending corridor of 5 zones. The Gate (a hero arch) stays hidden until the final pulse backlights it.
- Light shafts must be composited after fog. The blockout proved that transparent shafts get erased by distance fog otherwise.
- Pulses never flood-fill. The final pulse backlights rather than floods (an early version that blew the floor out was rejected).

### Skills used
`frontend-design` (token plan, review against generic defaults, copy guidance), `threejs-animation` and `shader-glsl` (effects plan), `particle-system` (marine snow plan), `accessible-animation` (reduced-motion tiers carried forward), `threejs-performance` and `threejs-asset-pipeline` (budgets).

### Tests performed
| Check | Result |
|---|---|
| Blockout builds and renders headless (Cycles CPU, 1280×720 at 40 samples, plus 540×1170 portrait) | ✅ 9 frames, about 4–8 min each |
| Fog compositing artifacts (edge lines, shafts erased) | ❌ → ✅ fixed (alpha-over before fog, separate shafts view layer) |
| Jellyfish fits the frame at every key (computed NDC extents) | ✅ bell top ≤ 0.65, tips ≥ −0.85 |
| Type overlay on all frames (real fonts, Chromium) | ✅ |
| Finale copy against the jellyfish | ⚠️ overlap → data fixed (NDC y 0.42). The re-render was not done, so this must be verified in Phase 5. |

### Known limitations
- Storyboards are greybox. Materials, the jellyfish stand-in, and the hexagonal bokeh are not representative of final quality.
- Phase 2 does not cover portrait framing for every chapter (only Opening, Craft and Contact were rendered).

### Exact next action (Phase 2, superseded)
Wait for the owner's approval to begin **Phase 3 (jellyfish modelling, Sonnet)**:
1. Read `CLAUDE.md`, this file, and VISUAL_ARCHITECTURE §8 (jellyfish brief).
2. Build `blender/assets/jellyfish/build.py`: 1.1 m ruffled bell with 14 lobes, inner and outer surfaces, 4 horseshoe gonads, canals, manubrium, 4 frilled rose oral arms, 16 tentacles, marginal fringe, photophore points, and the rig attributes `_STRAND`, `_S`, `_RADIAL`, `_LOBE`.
3. Preview renders at the storyboard viewing distances (no anatomy close-ups).
4. Export the GLB and verify the attributes.

---

## Phase 3 — Jellyfish modelling and refinement (2026-11-29)

### Completed
- **`blender/assets/jellyfish/build.py`:** a deterministic Blender Python build (seed `20261129`) of the jellyfish rest pose and rig data, with a built-in anatomy and rig-data validator (16 checks), GLB and meta export, and a preview renderer.
- **Model (10 named parts, 80.5k triangles):** bell (inner and outer surfaces, 14 lobes, ruffled skirt, fine ribs; 19.7k tris), radial canals plus ring canal, beaded ring (two glowing bands), 4 horseshoe gonads, manubrium (central column plus 15 frilled curtains), 4 lacy oral arms, photophores (260 on the bell plus beads on the arms and frills), 16 main tentacles, 44 fine threads that follow their parents, and 96 fringe filaments (frayed on one side as in the reference).
- **Rig data exported with the GLB:** `_RADIAL` (apex to margin), `_LOBE` (cos of 14 times the angle), `_INNER` (0 outer, 1 inner surface), `_STRAND` (chain id; fine threads reuse their parent's; fringe is 100+), `_S` (position along the parent chain), and `COLOR_0` (rgb tint, alpha is glow weight). `public/models/jellyfish.meta.json` holds counts, bounds, each chain's length and root, and a rest-pose spine (16 samples per chain) for the Phase 6 Verlet setup.
- **Pipeline:** `tools/optimize-assets.sh` (gltf-transform dedup, prune, meshopt), `tools/check_glb.py` (triangle, size and attribute budget check), and `tools/glb-test/` (Three.js + Playwright load test).
- **Renders:** `docs/renders/phase3/` has front, three-quarter, side and back-three-quarter views at viewing distance, an opening-chapter framing view, and `sheet_views.png`. There are no anatomy close-ups.
- **Output:** `public/models/jellyfish.glb` (0.63 MB after meshopt) and `public/models/jellyfish.meta.json`.

### Owner direction received this phase
- **Follow the reference photo precisely** for the 3D jellyfish (blueprint is advice only). Done: the look is documented in `CLAUDE.md` and `VISUAL_ARCHITECTURE.md` (Phase 3 addendum).
- **Tentacles too uniform**, then **too frizzy and random** after my first pass. Final approach: one family (shared current), gentle S-curves, a few soft tip curls, varied length, thickness and colour, fine threads bundled with their parents.

### Owner direction (late in the phase)
- **Glow too strong in places, tone it down.** Glow weights (`COLOR_0` alpha) on the beads, canals, gonads, photophores and frilled mass are scaled to 0.65, and the preview emission and compositor glow are lower. Phase 5 shaders should start from this baseline and may add glow back only where it earns it.

### Key decisions
- Custom attributes survive both Blender's glTF export and meshopt compression. Three.js lowercases them (`_radial`, `_strand`, `_s`, `_lobe`, `_inner`) and calls `COLOR_0` `color`.
- Blender's export materials are simple (translucent PBR, per-part), and the previews swap in richer node shaders. **The final look is built from the vertex data in Phase 5 shaders**, not from the Blender materials.
- Skinning plan for Phase 6: Verlet chains (16 tentacles, 4 arms) are initialised from each chain's rest spine, and vertices are carried by their rest-frame offsets from that spine. Fine threads follow their parent's chain, so very different shapes from the parent will distort under big bends. Keep the bundle similar (this is why fine threads copy their parent's parameters).
- Blender's tentacle `length` is path length. Vertical extent is a little less because the curves bend.

### Skills used
`threejs-asset-pipeline` (gltf-transform steps), `threejs-skills` and `threejs-animation` (loader, attribute handling, Y-up), `webapp-testing` (Playwright load test), `shader-glsl` (preview material design).

### Tests performed
| Check | Result |
|---|---|
| `validate()`: 14 lobes, 2.4:1 ratio, 16 tentacles at 1.5–2.05× diameter, 4 arms at 1.2–1.47×, attribute ranges and chain ids | ✅ 16/16 |
| Raw and optimised GLB budget and attribute check (`check_glb.py`) | ✅ 80.5k tris, 0.63 MB, all attributes |
| Three.js load test (headless Chromium, meshopt decoder) | ✅ 10 meshes, upright, no console errors |
| Preview renders from 4 angles plus opening framing (Cycles CPU, 64 samples) | ✅ |
| Side-by-side comparison with the reference | ✅ reviewed; remaining differences below |
| Anatomy close-ups | ✅ none produced (renders are whole-organism) |

### Known limitations
- **Triangle count 80.5k vs the 65k target.** Within the Phase 2 budgets overall (≤1.5M on screen), but the bell (19.7k) and photophore beads (14k) are the places to trim if Phase 5 profiling needs it.
- The preview materials are a stand-in. The reference's luminous, speckled, soft translucency (and the dark crown with the pink glowing rim line) comes from Phase 5 shaders.
- The oral arms' frills are still more regular than the reference's lacy edges. Phase 5 can add alpha-edge noise in the shader.
- The reference's tentacles are about 2.5× the bell width, while the blueprint caps at 2.05×. I kept the blueprint cap so the whole organism stays in frame.

### Exact next action
Wait for the owner's approval to begin **Phase 4 (Blender environment, Sonnet)**:
1. Read `CLAUDE.md`, this file, and `VISUAL_ARCHITECTURE.md` (zones, asset list, budgets, grotto and glow references).
2. Build `blender/assets/{terrain,rocks,coral,flora,structures}/build.py` (deterministic, with LODs), starting with the opening grotto, shelf and the Gate.
3. Compose into `public/world-manifest.json` along the camera path from `blender/layout/narrative.py`, check Blender renders from every chapter camera against the Phase 2 storyboards, and export optimised GLBs with `tools/optimize-assets.sh`.
