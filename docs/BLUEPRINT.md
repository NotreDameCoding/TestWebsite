# The Bioluminescent Abyss — Technical Blueprint (Phase 1)

Status: Phase 1 deliverable, awaiting approval. Nothing here is implemented yet.
Source of truth for the creative brief: the master build prompt (summarised in `CLAUDE.md`).

---

## 1. Project audit

### Repository
| Item | Finding |
|---|---|
| Existing content | An unrelated vanilla JS game, **deleted in Phase 1** at the owner's request (it remains in git history). The project starts from a blank slate. |
| Owner | **Blake Westin.** The site is a showcase of craft: it shows **no work or project portfolio**. The site itself is the demonstration. Contact is by **email**. |
| Build tooling | None (no `package.json`, no bundler, no tests, no CI). |
| Git | Branch `claude/serene-mayer-xjn1e6`. Remote `NotreDameCoding/TestWebsite`. |
| Skills | 24 project skills in `.claude/skills/` (16 found at audit, plus 8 added after approval), pinned in `skills-lock.json` (see §7). |

### Environment and tooling (verified in this session)
| Tool | Status | Notes |
|---|---|---|
| Node / npm | ✅ Node 22.23, npm 10.9 | npm registry reachable. three 0.187, gsap 3.15, vite 8.4, lenis 1.3, @gltf-transform/cli 4.5, gltfpack 1.3 are all available. |
| Blender | ✅ 4.0.2 (Ubuntu apt build), `/usr/bin/blender` | Runs headless with `blender -b -P script.py`. Python 3.12, `bpy`, `bmesh`, `mathutils`, Geometry Nodes all available. |
| Blender glTF export | ✅ after fix | The exporter (io_scene_gltf2 4.0.44) **failed until `python3-numpy` was installed**. Now exports GLB. |
| Blender Draco | ❌ | `libextern_draco.so` is missing from the Ubuntu build. **Do not use Draco from Blender.** Compress afterwards with gltf-transform (meshopt). |
| Cycles | ✅ CPU only | About 2.7 s for a 640×480, 32-sample still. **No OpenImageDenoise** (`use_denoising=False` is required). |
| EEVEE | ✅ after fix | Needed `libegl1 libgl1-mesa-dri libegl-mesa0`. Runs through software surfaceless EGL. It is slow but fine for preview stills. |
| GPU | ❌ none (`/dev/dri` absent) | 4 CPU cores, 15 GB RAM. All rendering is CPU or software. |
| Browser | ✅ Chromium (Playwright 1.63, `/opt/pw-browsers`) | WebGL2 works through **SwiftShader** (ANGLE/Vulkan). MAX_TEXTURE_SIZE is 8192, and `EXT_color_buffer_float` is available. |
| Python Playwright (for `webapp-testing`) | ✅ after fix | `pip install playwright==1.63.0`. Run with `PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers`. |
| KTX2 (`toktx`) | ❌ not installed | Use WebP textures through gltf-transform by default. Revisit KTX2 in Phase 9 if texture memory becomes a problem. |

**Container persistence.** Blender, numpy, the EGL libraries and Python Playwright were installed into this ephemeral container. The personal "TestWebsite" cloud environment's setup script now installs them for new sessions (D4).

**Profiling limitation.** SwiftShader is a software rasteriser. Frame rates measured here say nothing about real hardware. In-container checks can verify correctness, draw calls, triangle counts, memory and relative cost (`renderer.info`, CPU frame time). **The 60 FPS target can only be confirmed on real GPU hardware** (decision D5).

---

## 2. Recommended architecture

### Stack
| Layer | Choice | Why |
|---|---|---|
| Bundler | **Vite** + **TypeScript** | Fast development server, GLSL imports (`?raw` or `vite-plugin-glsl`), static build for any host. This is the production stack the `threejs-skills` guide recommends. |
| 3D | **Vanilla Three.js** (WebGL2 `WebGLRenderer`), **not React Three Fiber** | The prompt says to use R3F/Drei only "if they fit the existing project architecture". With a blank slate there is no React to fit. This experience is one persistent canvas with imperative, blended animation systems and custom shaders. The DOM UI is a few static sections. R3F would add React reconciliation and a second lifecycle without a real benefit. The trade-off is that I write the small helpers Drei would provide. |
| Renderer | `WebGLRenderer`, not WebGPU | WebGL2 is universally supported and lets me test here through SwiftShader. GLSL skills apply directly. WebGPU/TSL would split the shader work and cannot be tested in this container. |
| Scroll / timeline | **GSAP 3 + ScrollTrigger** | Native document scroll, scrubbed master timeline, labels per narrative chapter. |
| Smooth scroll | **None at first.** Lenis is evaluated in Phase 7 only. | Native scrolling is required. Damping the camera on the WebGL side already gives smoothness without touching scroll. Lenis is added only if it measurably improves feel, wired through `gsap.ticker` per the `gsap-web` skill, and **never** under reduced motion. |
| Post-processing | `three/addons` EffectComposer with a restrained, selective bloom plus a final combine pass (tone map, vignette, fine grain) | Bloom is limited to emissive and bioluminescent layers so it never disguises the geometry, as the brief requires. |
| Asset optimisation | `@gltf-transform/cli` (meshopt, quantise, prune, dedup, WebP) | Replaces Blender's missing Draco. `MeshoptDecoder` is a small decoder for the runtime. |
| Testing | Playwright (Node for scripted captures, Python for the `webapp-testing` helper) | Deterministic `?t=` / `?p=` freeze harness for screenshots (pattern from the skills). |

### Runtime module layout (`src/`)
```
src/
  main.ts                 boot: quality tier → renderer → load → start loop
  core/
    renderer.ts           WebGLRenderer, DPR cap, resize, tone mapping, colour space
    loop.ts               single setAnimationLoop; THREE.Timer; fixed-step sim + render
    quality.ts            tier detection (GPU, DPR, cores, memory), adaptive resolution governor
    assets.ts             GLTFLoader + MeshoptDecoder, manifest loader, progress
    input.ts              pointer → world ray, smoothed position and velocity, touch handling
    motion.ts             reduced-motion state (matchMedia + live change), ?reduce=1 override
    debug.ts              ?debug overlays, ?t= / ?p= freeze harness, renderer.info HUD
  world/
    environment.ts        instantiates manifest → InstancedMesh per asset/LOD
    materials/            seabed, rock, coral, flora materials (onBeforeCompile chunks)
    glowField.ts          bioluminescent emitter list → uniform arrays (light that reaches surfaces)
    fog.ts                depth- and height-aware underwater fog and scattering colour
    particles.ts          GPU Points: sediment and plankton, curl-noise drift, cursor wake
    caustics.ts           (optional) faint caustic light, shallow zones only
  jellyfish/
    Jellyfish.ts          composes everything below; owns the blend stack
    bell.ts               bell deformation (contraction cycle) in the vertex shader
    strands.ts            Verlet chains for tentacles and oral arms (CPU, ~20 chains × 24 nodes)
    strandTexture.ts      packs chain nodes into a float DataTexture for GPU skinning
    material/             translucent bell shader (fresnel, SSS approximation, internal glow)
    behaviours/           drift.ts, pulse.ts, cursor.ts, scroll.ts: each outputs offsets, never absolutes
  fx/
    lightPulses.ts        spatial pulse ring buffer (origin, t0, speed, colour) → shared uniforms
    post.ts               composer, selective bloom, final combine pass
  shaders/                *.glsl chunks: noise, curl, fresnel, glowField, pulses, fog
  narrative/
    chapters.ts           data: chapter ids, scroll ranges, camera keys, lighting keys, copy refs
    cameraRig.ts          CatmullRom path + look-target path, progress → pose, damping, safe framing
    scrollDirector.ts     ScrollTrigger master (scrub), timeline labels, uniform tweens
  ui/
    nav.ts, sections.ts, contact.ts
  styles/                 tokens.css, base.css, sections.css
```

### Core runtime principles
1. **One canvas, one loop, one clock.** The canvas is `position: fixed` behind native-scrolling DOM sections. It is never replaced between sections.
2. **State is a function of `(time, scrollProgress, pointer)`.** Scrolling backward reverses everything naturally, and the `?t=&p=` harness can freeze any frame for review.
3. **Additive blend stack for the jellyfish.** Each behaviour (pulse cycle, drift, cursor, scroll) writes a *delta* into a shared accumulator: bell contraction amount, body offset and rotation, per-strand forces, glow intensity. Nothing overwrites another system's absolute value. Cursor and scroll contributions are damped (`1 - exp(-λ·dt)`).
4. **Light comes from the world.** Bioluminescence lights nearby surfaces through a shared `glowField` uniform block (about 32 emitters plus up to 4 pulse rings), injected into the environment materials. Only 1–3 real `THREE.Light`s exist (dim moonlight from above, plus the jellyfish key light).
5. **Shaders are patched into standard materials** with `onBeforeCompile` where possible, so PBR lighting and fog stay consistent. Fully custom `ShaderMaterial` is used only for the jellyfish bell, the particles and post-processing.

### Jellyfish technical approach (the hardest asset)
- **Blender** produces the *rest-pose geometry and the rig data*, not a baked animation:
  - Bell (outer and inner surfaces, 12–16 marginal lobes), gonads, canals and manubrium as separate meshes or material groups.
  - Each tentacle and oral arm is a tube or ribbon mesh with per-vertex attributes `_STRAND` (chain index) and `_S` (0→1 along its length). These are exported as glTF custom attributes (`export_attributes=True`).
  - Bell vertices carry `_RADIAL` (0 at the apex, 1 at the margin) and `_LOBE` (angular phase), which drive contraction and lobe flutter in the shader.
- **Three.js** animates it:
  - The bell contracts on a vertex-shader cycle with asymmetric timing (fast contraction, slow relaxation), plus a lobe phase offset.
  - Tentacles and oral arms are driven by **Verlet chains** anchored to the animated bell margin. Bell thrust, drag, water current noise and cursor wake push the chains. Chain nodes go into a float texture each frame, and a vertex shader skins each strand onto its chain (position plus parallel-transport frame).
  - This setup makes cursor proximity, velocity, drift and pulses all interact physically, and it stays cheap: about 20 chains × 24 nodes on the CPU.
- **Material**: two-pass transparency (back faces, then front faces, `depthWrite` off), fresnel rim, wrap-lighting subsurface approximation, internal emissive structures dimmed by bell thickness, and controlled alpha so no blowout.
- **Camera rule**: the camera rig places the jellyfish in camera space and enforces its framing. Per the owner, it is **large on screen** (about 50-60% of the viewport height) for the whole descent, including the finale (`narrative.JELLY_KEYS`; see `VISUAL_ARCHITECTURE.md` §4). The whole organism always stays in frame. There are no anatomy close-ups and no underside sequence.

---

## 3. Folder and asset structure

```
/
├── CLAUDE.md                 durable conventions (read first every session)
├── PROJECT_PROGRESS.md       phase log and the exact next action
├── docs/
│   ├── BLUEPRINT.md          this file
│   ├── VISUAL_ARCHITECTURE.md   Phase 2: camera path, zones, lighting, budgets
│   └── renders/              committed reference renders and screenshots (small PNG/JPG)
├── blender/
│   ├── lib/                  shared bpy helpers: seeded RNG, noise, bmesh ops,
│   │                         attribute writers, material presets, export, preview render
│   ├── assets/
│   │   ├── jellyfish/build.py
│   │   ├── terrain/build.py         seabed tiles along the descent
│   │   ├── rocks/build.py           several silhouettes × LODs
│   │   ├── coral/build.py           several families
│   │   ├── flora/build.py           glowing plants and fronds (sway attributes)
│   │   └── structures/build.py      pillars, arches, distant silhouettes
│   ├── layout/compose.py     places assets along the camera path → world-manifest.json
│   ├── render/preview.py     standard preview/turntable renders (EEVEE, Cycles fallback)
│   └── build_all.sh          rebuild everything deterministically (fixed seeds)
├── public/
│   ├── models/*.glb          optimised exports (outputs of the pipeline, committed)
│   ├── textures/             WebP (optionally KTX2 later)
│   └── world-manifest.json   instance transforms and metadata per asset
├── src/                      runtime (see §2)
├── tools/
│   ├── optimize-assets.mjs   gltf-transform pipeline (raw → public/models)
│   ├── check-assets.mjs      budget checks: triangles, size, attributes present
│   └── capture.mjs           Playwright screenshots at chosen (t, p) frames
├── tests/                    Playwright smoke and interaction tests
├── .build/                   gitignored: raw Blender exports, .blend autosaves, scratch renders
├── index.html, package.json, vite.config.ts, tsconfig.json
```

Rules: Blender scripts are the **source**, and `.blend` files are disposable outputs. Raw exports go in `.build/raw/` (gitignored). Optimised GLBs in `public/models/` are committed so the site builds without Blender.

---

## 4. Blender → GLB asset pipeline

```
blender/assets/<asset>/build.py  (bpy, seeded, parameterised)
   │  blender -b --factory-startup -P build.py -- --seed N --lod 0|1|2 --out .build/raw/<asset>.glb
   ▼
.build/raw/<asset>[_lodN].glb    (Y-up, +Y up / -Z forward per glTF, metres, applied transforms,
   │                              custom attrs _STRAND/_S/_RADIAL/_LOBE/_SWAY, no Draco)
   │  blender -b -P blender/render/preview.py -- <asset>   → docs/renders/<asset>_*.png  (visual check)
   ▼
tools/optimize-assets.mjs  (gltf-transform: dedup → prune → weld → (simplify for LODs) →
   │                        quantize → meshopt → textures→WebP, max 2048 px)
   ▼
public/models/<asset>.glb   +  tools/check-assets.mjs (budget assertions)
   │
blender/layout/compose.py → public/world-manifest.json (asset id, LOD set, instance TRS,
                            glow emitters, zone/chapter tags)
```

Conventions:
- **Units**: 1 Blender unit = 1 m. Jellyfish bell diameter is about 1.0 m, so scene scale stays sane for fog and particles.
- **Modularity**: one GLB per asset family (with variants as separate nodes inside it), never one merged world mesh. Placement lives in the manifest, so composition can change without re-modelling.
- **Instancing**: repeated assets become `InstancedMesh` at runtime from manifest transforms. Variants are chosen by seed to avoid visible repetition (rotation, scale, colour jitter, variant mix).
- **LODs**: LOD0, LOD1 and LOD2 for rocks, coral and terrain tiles (Blender decimate or gltf-transform simplify). Distant silhouettes are dedicated low-poly meshes.
- **Materials in GLB**: base PBR parameters plus vertex colour (AO / cavity baked into vertex colours to avoid texture weight). Runtime shaders add glow, pulses and fog.
- **Textures**: a few tiling detail maps (rock and sand normal/roughness) shared across assets, at 1024–2048 px, in WebP.
- **Verification**: every asset gets a preview render before export is accepted, and a Three.js render screenshot once integrated.

---

## 5. Scene and camera architecture

### World layout (revised by Descent V2, see `docs/DESCENT_V2.md`)
The world is a **single vertical shaft** (a V-canyon open to the surface), not a diorama and no longer a forward-moving corridor. The camera and the hero fall about 90 m (-z) with a slow +-3 m sway in x and about 7 m of forward drift. There is **no floor until the basin at the bottom** (z -100). The copy stays in the same five chapters:

| Chapter | Depth band | Copy | Light character |
|---|---|---|---|
| 0 Opening | Surface: the grotto mouth, hanging branches, light shafts | "Quality you can feel. Websites that move like they're alive." | Faint cool light from above, the jellyfish as the key light |
| 1 Descent | Upper shaft: rock walls, fast fall, colourful comb jellies and moon jellies | (transition) | Surface light fades quickly with depth |
| 2 Craft | Mid shaft: glowing wall corals and fronds (blue-white), crown jellies | "Effects you'll find nowhere else. Not a template. Not a plugin. Built by hand." | Selective coloured light, each bell stroke lights its surroundings a little |
| 3 Tech | Deep shaft: dark walls, siphonophores, glass squid | "60 frames a second. Custom shaders. Real 3D objects. Runs in your browser." | Almost black, sparse coloured accents |
| 4 Cove / Finale | The basin: a cool glowing reef cove under the back wall, an ancient arch | "Got something ambitious in mind? You made it to the bottom. Let's talk." + contact CTA | The hero lands un-illuminated, then three bell strokes reveal the cove in three surges |

There is **no work or projects section**. The five chapters above are the whole site. Navigation targets are the chapters plus **Contact**, which is a `mailto:` link with a copy-address button as a fallback for visitors without a mail client.
Deviations from the original blueprint (owner decisions): the corridor is now a shaft; the mid-descent spatial pulses were removed (the three finale strokes replace them); particle count is 2.6 k, not 30-60 k (owner: far too many white specks); the jellyfish has no scroll "rests" during the fall (Phase 7 must time the copy to p windows instead of relying on rests).

### Camera rig
- `CatmullRomCurve3` for the **camera position** and a second curve for the **look target**, both authored in Blender as curve objects. They are exported in the manifest so the world and the path are designed together.
- Scroll progress `p ∈ [0,1]` comes from one scrubbed ScrollTrigger, mapped through per-chapter easing so text "rests" get more scroll distance. The pose target is then **damped** in the loop. The scroll itself is never smoothed or hijacked.
- The jellyfish **travels with the descent**. It is positioned relative to the path (`subjectAnchor(p)`) with its own drift added, so it stays in frame and in its intended composition slot (left or right third, depending on where the chapter's text sits).
- **Framing guard**: the minimum camera-to-jellyfish distance and maximum screen height are clamped. The camera is never placed below the bell looking up into it.
- Subtle **parallax from the pointer** (±1–2°) is damped and disabled under reduced motion.
- Navigation links scroll to chapter anchors (`scroll-margin-top` accounts for the fixed nav). The scene follows because it is driven by scroll position.

### Rendering order and budgets (initial targets, finalised in Phase 2)
Order: opaque world (front to back) → flora with alpha-tested fronds → jellyfish back faces → jellyfish front faces → particles (additive) → post-processing.

| Budget | Desktop (high) | Mobile (low) |
|---|---|---|
| Draw calls | ≤ 120 | ≤ 60 |
| Triangles on screen | ≤ 1.5 M | ≤ 350 k |
| Particles | 2.6 k (owner: restrained) | 0.9 k |
| Total GLB + textures (gzip) | ≤ 12 MB | same assets, lower LODs selected |
| Render resolution | DPR ≤ 2, governor may lower to 0.75× | DPR ≤ 1.5, base 0.75× |
| Post-processing | half-resolution bloom | quarter-resolution bloom or off |

The adaptive governor watches frame time over a moving window and steps resolution and effects down or up with hysteresis.

### Reduced motion (tiered, per `accessible-animation`)
- **Tier 1 (removed)**: scroll-scrubbed camera *travel* is replaced by short cross-dissolves between static, composed chapter views. Pointer parallax, Lenis and particle drift speed are removed.
- **Tier 2 (softened)**: the jellyfish bell pulse is slowed to a gentle breathing cycle. Light pulses become slow brightness swells with no travelling ring.
- **Tier 3 (kept)**: text fades, focus rings, glow, and static lighting changes per chapter.
- The setting is live-toggleable with no reload. `?reduce=1` forces it for testing.

---

## 6. Nine-phase plan with acceptance criteria

Each phase ends with: `PROJECT_PROGRESS.md` updated, visual evidence in `docs/renders/`, changes committed and pushed, and a pause for approval.

### Phase 1 — Audit and blueprint (Opus) ✅ *this session*
Acceptance: audit, architecture, folder structure, pipeline, camera architecture, phase plan, risks and skill map documented. `CLAUDE.md` and `PROJECT_PROGRESS.md` exist. No implementation.

### Phase 2 — Visual architecture and asset planning (Opus)
Deliverables: `docs/VISUAL_ARCHITECTURE.md`, plus a **blockout** of the camera path and zones in Blender, rendered as greyboxes from the actual camera keys. Greyboxes are layout aids only and never ship.
Milestones: (1) design tokens: palette hexes, typography, layout of text over negative space; (2) the camera path curve and 5 zone volumes with foreground, midground and background plans per chapter; (3) jellyfish screen placement and scale per chapter; (4) lighting hierarchy and glow-emitter plan; (5) asset list with triangle and texture budgets per asset.
Acceptance: storyboard renders (one per chapter, from the real camera) show readable composition with negative space for copy. Each asset on the list has an owner zone, a budget and LOD needs. Approved by you.

### Phase 3 — Jellyfish modelling (Sonnet; Opus for hard calls)
Deliverables: `blender/assets/jellyfish/build.py`, `public/models/jellyfish.glb`, preview renders.
Milestones: (1) bell with 2.2:1 diameter-to-height ratio, 12–16 lobes, inner and outer surfaces and thickness; (2) gonads, canals and manubrium; (3) 4 oral arms (1.2–1.6× bell diameter), frilled ribbons; (4) 12–18 marginal tentacles (1.5–2× diameter), tapered, with asymmetry; (5) rig attributes (`_STRAND`, `_S`, `_RADIAL`, `_LOBE`) plus translucent preview material.
Acceptance: three-quarter and side silhouette renders at viewing distance read as an original moon-jelly / deep-sea hybrid, not a stock model. Attributes are verified present in the GLB. Triangles are within budget. A minimal Three.js test page loads the GLB with no errors. No anatomy close-up renders are produced.

### Phase 4 — Blender environment (Sonnet; Opus for composition)
Deliverables: terrain tiles, rock, coral, flora and structure families with LODs, and `world-manifest.json`, all following the Phase 2 layout.
Milestones: (1) seabed and terrain along the path (slopes, ridges, trenches, erosion); (2) rock and pillar families; (3) coral families; (4) glowing flora with sway attributes; (5) composition pass, manifest export and optimisation.
Acceptance: Blender renders from every chapter camera match the storyboards. No obvious primitives or repetition is visible. Every asset passes `check-assets`. Total size is within budget.

### Phase 5 — Three.js scene and rendering (Sonnet; Opus for shader architecture)
Deliverables: the Vite + TypeScript app scaffold, asset loading, environment instancing, materials, fog, glow field, GPU particles, jellyfish render (static pose), post-processing, and the initial camera on its path.
Acceptance: Playwright captures at p = 0, 0.25, 0.5, 0.75 and 1 match the storyboards. No console or WebGL errors. `renderer.info` is within the draw-call and triangle budget. Quality tiers are switchable with `?q=`. Bloom is restrained (verified side by side with bloom off).

### Phase 6 — Organic animation and interaction (Sonnet; Opus if blending gets unstable)
Deliverables: bell cycle, Verlet strands with GPU skinning, oral arms, drift, glow behaviour, cursor field (proximity and velocity, with falloff), environment sway, particle wake, spatial light pulses.
Acceptance: frame-sequence captures show non-repeating, asymmetric motion. The cursor test (scripted pointer sweeps at several speeds) shows a local, damped response and no following. Each behaviour can be toggled to prove the blend is additive. Pulses visibly light nearby geometry with distance falloff. CPU simulation cost per frame is measured.

### Phase 7 — Scroll narrative and interface (Sonnet)
Deliverables: chapter director (ScrollTrigger master scrub), camera progression, environment reveals, lighting progression, text sections and transitions, navigation, contact section, final pulse.
Acceptance: native scroll only, with nothing locked. Forward and reverse scrolling produce identical states at the same `p`. Navigation jumps land on correct chapters with the fixed nav accounted for. Text never sits over busy geometry (verified in screenshots). Keyboard navigation works. The decision on Lenis is recorded.

### Phase 8 — Integration and visual refinement (Opus)
Deliverables: a full critique pass with screenshot and frame-sequence review of the whole descent, plus fixes for composition, timing, colour, contrast, motion feel and distracting effects.
Acceptance: a documented before/after set for every change. No new features without a documented reason. The jellyfish is the clear subject in every chapter capture.

### Phase 9 — Optimisation, accessibility and final testing (Opus)
Deliverables: performance pass (profiling, LOD and instancing tuning, texture compression, adaptive governor tuning), reduced-motion path, accessibility audit, mobile pass, cross-browser checks, production build, and **GitHub Pages deployment through a GitHub Actions workflow** (Vite `base` set to the repository path).
Acceptance: the Phase 9 checklist in the prompt passes with evidence: desktop and mobile emulation captures, forward and reverse scroll, cursor, blend toggles, load and error states, reduced-motion captures in both modes, keyboard path, contrast ratios, zero console errors, and budgets met. Real-hardware FPS is confirmed by you (see D5).

---

## 7. Skills inventory and usage

| Skill (installed) | Used in | How |
|---|---|---|
| `threejs-skills` (+ `references/detailed-guide.md`) | 5–9 | Renderer setup, colour space and tone mapping, LOD, loading, `THREE.Timer`, disposal checklist |
| `threejs-animation` (+ `r3f-and-perf.md`, `resource-disposal.md`) | 5–7, 9 | Render loop, damping, `CatmullRom` scroll camera, InstancedMesh, adaptive DPR, post-processing, `?t=` harness, disposal |
| `shader-glsl` (+ `glsl-cookbook.md`) | 5–6 | Noise and fbm, fresnel, fog, glow field, pulses, post-processing combine; GLSL ES 3.00 rules |
| `particle-system` (+ `particle-recipes.md`) | 5–6 | GPU Points with seed and life attributes, curl-noise drift, cursor wake, seeded RNG |
| `gsap-scrolltrigger` | 7 | Scrubbed master timeline, labels, refresh order, cleanup |
| `gsap-web` (+ `scrolltrigger-lenis.md`, cookbook) | 7 | Timeline structure, SplitText for headings, Lenis evaluation and wiring |
| `60fps-animation` | 7, 9 | The DOM UI animates only transform and opacity; layout-thrash avoidance |
| `accessible-animation` (+ `patterns.md`) | 5–9 | Tiered reduced-motion model, `gsap.matchMedia`, live toggling, verifying both paths |
| `frontend-design` | 2, 7, 8 | Token plan (palette, type, layout), avoiding templated tells, copy guidance, self-critique with screenshots |
| `webapp-testing` | 5–9 | Python Playwright with the `with_server.py` helper for dev-server tests, console capture |
| `micro-interaction` | 7 | Navigation and CTA hover/press feedback (CSS, not Framer, since there is no React) |
| `page-transition-animation` | — | Not used. It targets Next.js route transitions, and this is a single-page scroll. Its View Transitions notes might help the reduced-motion chapter cross-dissolve. |
| `glassmorphism` | 7 (maybe) | Only if the navigation needs a frosted treatment. To be judged against the design plan, not by default. |
| `svg-animation` | 7 (maybe) | A small logo or icon draw-on if a mark exists |
| `ascii-animation`, `lottie-animation` | — | Not relevant |
| `anthropic-skills:gsap-scrolltrigger`, `modern-web-design`, `web-design-guidelines`, `ui-ux-pro-max` (built-in) | 2, 8, 9 | Secondary references: design review and Web Interface Guidelines audit in Phases 8–9 |

### Skills added in Phase 1 (installed after approval)
Sources were verified with `npx skills add <repo> --list`.

| Skill | Source | Used in | How |
|---|---|---|---|
| `threejs-shaders` | CloudAI-X/threejs-skills | 5–6 | Extending built-in materials (`onBeforeCompile`), instanced attributes, vertex displacement |
| `threejs-postprocessing` | CloudAI-X/threejs-skills | 5, 8 | Composer chain, selective bloom, final combine pass |
| `threejs-materials` | CloudAI-X/threejs-skills | 5 | PBR and transparency settings, blending modes |
| `threejs-performance` | CloudAI-X/threejs-skills | 5, 9 | `renderer.info`, draw-call reduction, instancing, LOD, fill rate |
| `threejs-asset-pipeline` | CloudAI-X/threejs-skills | 3–5 | gltf-transform inspect, validate and optimise; meshopt and WebP; loader setup |
| `gsap-core` | greensock/gsap-skills | 7 | Tweens, easing, `gsap.matchMedia()` for reduced motion |
| `gsap-timeline` | greensock/gsap-skills | 7 | Chapter master timeline, labels, position parameter |
| `gsap-performance` | greensock/gsap-skills | 7, 9 | Transform-only DOM motion, batching |

**Blender**: no Blender skill was found in the skills registry (`npx skills find blender` returned nothing) or in these source repos. I will not invent one. Blender work uses the `bpy` API directly, with the conventions in `CLAUDE.md`.

---

## 8. Risks and dependencies

| # | Risk | Impact | Mitigation |
|---|---|---|---|
| R1 | **No GPU in the container.** SwiftShader FPS is meaningless, and heavy scenes render slowly when captured. | Cannot prove 60 FPS here. Captures are slow. | Budget-driven development (`renderer.info`, triangles, draw calls), CPU-side timing, small capture resolutions. Real-hardware check by you (D5). |
| R2 | Environment is ephemeral. Blender, numpy, EGL and Python Playwright disappear in a new session. | Phase 3+ sessions start broken. | Personal cloud environment **"TestWebsite"** created with a setup script that installs them (unproven until a fresh session starts on it). Fallback: the install line in `CLAUDE.md`. |
| R3 | Blender 4.0.2 (apt) lacks Draco and OIDN, and is older than current releases. | Missing compression and noisy Cycles previews. | gltf-transform meshopt; EEVEE previews; Cycles with more samples or no denoise. Nothing in the plan requires newer Blender features. |
| R4 | Translucent jellyfish sorting and overdraw | Visual artifacts and fill-rate cost | Two-pass back/front, `depthWrite` off, limited layering, half-resolution bloom, test at high DPR |
| R5 | Strand simulation stability (Verlet) under cursor impulses and tab stalls | Explosions or jitter | Fixed timestep with clamped accumulator, constraint iterations, impulse caps, damping |
| R6 | Procedural-looking environment ("avoid generic procedural geometry") | Fails the quality bar | Hand-tuned parameters per family, multi-scale noise and erosion passes, deliberate silhouettes from the storyboards, render review at every step |
| R7 | Scope: 9 phases of high-polish 3D with limited sessions | Phases overrun | Strict phase gates, `PROJECT_PROGRESS.md` "next action", no feature creep (Phase 8 rule) |
| R8 | Transparency plus bloom plus fog on mobile GPUs | Low FPS on phones | Quality tiers, adaptive governor, mobile LODs, fewer particles. The 3D stays on mobile. |
| R9 | Text legibility over a moving 3D scene | Accessibility failures | Composition slots reserved for copy in Phase 2, subtle local scrim gradients, contrast checks in Phase 9 |
| R10 | Asset weight hurting first load | Slow first paint | Staged loading: the opening chapter's assets first, the rest streamed. Meshopt and WebP. Accessible loading state. |

External dependencies: npm packages (three, gsap, vite, typescript, @gltf-transform/*, meshoptimizer), web fonts (chosen in Phase 2, self-hosted), GitHub Pages.

---

## 9. Decisions (resolved after Phase 1 review)

| # | Decision | Outcome |
|---|---|---|
| D1 | Old game files | **Deleted** in Phase 1. |
| D2 | Content | Owner **Blake Westin**. **No work or projects section.** Contact is **by email** at **Blakewestin1f@gmail.com** (given by the owner for the site), as a `mailto:` link plus a copy-address button. |
| D3 | Hosting | **GitHub Pages**, deployed by a GitHub Actions workflow (Phase 9). The repo is already on GitHub, it costs nothing, and it serves static Vite output over HTTPS with compression. The owner must set Settings → Pages → Source to "GitHub Actions", and the site deploys from the default branch. |
| D4 | Environment setup | **Done.** Personal environment "TestWebsite" with a setup script. |
| D5 | Real-hardware FPS | **Owner will test** at the end of Phases 5, 6 and 9. |
| D6 | Extra skills | **Installed** (see §7). |
| D7 | Stack | **Vanilla Three.js + TypeScript + Vite, without React Three Fiber**: the better fit for a single persistent canvas with imperative, blended animation systems and minimal DOM UI. |
