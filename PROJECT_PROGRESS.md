# PROJECT_PROGRESS.md — The Bioluminescent Abyss

| Phase | Model | Status |
|---|---|---|
| 1 Audit and technical blueprint | Opus | ✅ Complete, awaiting approval |
| 2 Visual architecture and asset planning | Opus | ⏸ Not started (needs approval) |
| 3 Jellyfish modelling | Sonnet | — |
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
- D2: owner **Blake Westin**, **no work or projects section**, contact **by email**. The address to publish is **still needed** (ask before Phase 7, and never assume one).
- D3: **GitHub Pages** via GitHub Actions (Phase 9). The owner must set Pages Source to "GitHub Actions".
- D4: personal cloud environment **"TestWebsite"** created (same network as Default, `NotreDameCoding/TestWebsite` attached). Its setup script installs blender, python3-numpy, libegl1, libgl1-mesa-dri, libegl-mesa0 and playwright==1.63.0 (pip). Future sessions should start on it.
- D5: the owner will check real-hardware FPS after Phases 5, 6 and 9.
- D6: **installed** `threejs-shaders`, `threejs-postprocessing`, `threejs-materials`, `threejs-performance`, `threejs-asset-pipeline` (CloudAI-X/threejs-skills) and `gsap-core`, `gsap-timeline`, `gsap-performance` (greensock/gsap-skills). 24 skills total.
- D7: **vanilla Three.js + TypeScript + Vite, without R3F.**

### Exact next action
Wait for the user's approval to begin Phase 2. Then start **Phase 2 (Opus)**: read `CLAUDE.md`, this file and `docs/BLUEPRINT.md`, restore tooling, and produce `docs/VISUAL_ARCHITECTURE.md` with design tokens, camera path, zones, jellyfish placement, lighting hierarchy, asset list and budgets, plus greybox storyboard renders from the real camera path.
