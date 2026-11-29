# CLAUDE.md — The Bioluminescent Abyss

An immersive 3D underwater site for **Blake Westin**. It shows **no work or projects section**: the site itself is the showcase, and the only call to action is contact **by email**. An original, Blender-modelled bioluminescent jellyfish anchors a continuous scroll-driven descent through a Blender-built ecosystem, rendered in Three.js and choreographed with GSAP ScrollTrigger.

The full technical plan is in `docs/BLUEPRINT.md`, and the visual plan (tokens, zones, camera, lighting, budgets) is in `docs/VISUAL_ARCHITECTURE.md`. Phase status and the next action are in `PROJECT_PROGRESS.md`.

## Start of every session / phase (mandatory)
1. Read this file, then `PROJECT_PROGRESS.md`, then the relevant parts of `docs/BLUEPRINT.md` (and `docs/VISUAL_ARCHITECTURE.md` once it exists).
2. Inspect the actual repo state and verify the previous phase's deliverables before building on them.
3. Sessions should run on the personal cloud environment **"TestWebsite"**, whose setup script installs the tooling. If `blender` or Python Playwright is missing, restore them by hand:
   ```bash
   apt-get update && apt-get install -y blender python3-numpy libegl1 libgl1-mesa-dri libegl-mesa0
   pip install playwright==1.63.0   # then run with PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers
   ```
4. Work only on the current approved phase. Do not start the next phase without the user's approval.
5. End the phase by updating `PROJECT_PROGRESS.md`, then commit and push.

## Phase / model allocation
1 Audit and blueprint (Opus) · 2 Visual architecture (Opus) · 3 Jellyfish (Sonnet) · 4 Environment (Sonnet) · 5 Three.js scene (Sonnet) · 6 Animation and interaction (Sonnet) · 7 Scroll narrative and UI (Sonnet) · 8 Integration and refinement (Opus) · 9 Optimisation, accessibility and testing (Opus).

## Non-negotiable creative rules
- **Other marine life is allowed (owner decision, supersedes the original "jellyfish only" rule):** real deep-sea species such as other jellyfish (moon, crown, comb jelly), siphonophores, salps, lanternfish schools, glass squid, pteropod and krill swarms, and seabed life (glass sponges, crinoids, brittle stars, anemones, urchins, tube worms, sea cucumbers). **The hero jellyfish stays the central subject and the brightest, largest animal in every chapter**: other creatures are smaller, dimmer and kept out of the sight line between the camera and the hero. No sharks, turtles, whales or other large animals, and no cartoonish creatures.
- **One continuous descent, no cuts (owner):** the whole site is a single world the camera travels through. Everything is placed along the descent path in one world manifest. The only things that change are the camera pose, the lighting and the copy, never the scene.
- Jellyfish design: about 65% deep-sea and 35% moon jelly. Bell **1.1 m** wide, diameter:height **about 2.4:1** (owner: slightly wider), **rose accent** (core, oral arms, some photophores) on a cyan/periwinkle body, 12–16 marginal lobes, 4 gonads, radial and ring canals, manubrium, 4 frilled oral arms (1.2–1.6× bell diameter), 12–18 tapered tentacles (1.5–2× bell diameter).
- **No anatomy close-ups**, no underside or inside inspection shots, no zoom into internals. The whole organism always stays in frame.
- **Jellyfish scale (owner direction, refined):** it is **large and dominant on screen for the whole descent**; the old fixed "50-60% perceived height" figure was only a generalisation and is superseded by the refined descent directive. It is no longer pinned to one slot: it starts high and right (suspension), sinks lower and sways left in a slow S-curve with a gentle horizontal component (never straight down; 4.6-6.0 m from the camera so the whole organism stays in frame), weaves around the copy slots, then decelerates and rises into the high final suspension (ndc y 0.5, 5.5 m, tentacle tips clear the bottom copy). Source of truth: `blender/layout/narrative.py` `JELLY_KEYS` (Catmull-Rom, ported to `src/narrative/narrative.ts`).
- **Jellyfish look: the owner's reference photo is the visual spec** (it overrides the blueprint's descriptive look; the blueprint's anatomy counts and proportions still apply). Blue-teal crown shading to violet and a pink margin, a pale flared brim with a frayed fringe, fine radial ribs, multi-colour photophores (green, pink, orange, cyan), a beaded orange band under the bell, a clumpy beaded orange-pink frilly mass on a violet body, lacy blue-violet oral arms with orange beads, and many long thin tentacles including a few thick dark violet straps. This supersedes the earlier rose-only accent.
- **Tentacle variation (owner feedback):** strands differ in length, thickness and colour but flow as one family (shared current, gentle S-curves, a few soft tip curls). Fine threads follow their parent tentacle. Avoid frizzy or random shapes: no kinks, no corkscrews, no sideways strands.
- **Owner references** (described in `docs/VISUAL_ARCHITECTURE.md` §1; images are local only in `.build/refs/` because they are third-party): heavy influence from the grotto background (dark framing silhouettes, light shafts, V-canyon, speckled bioluminescence, marine snow, rare amber specks). Light influence from the jellyfish reference (ruffled bell, speckled photophores, fine fringe, warm core). Not its rainbow palette.
- Palette: deep navy, midnight blue, muted teal, cyan, with sparse, intentional bioluminescent accents. Lighting creates hierarchy, and brightness is never uniform.
- No excessive bloom, no visual noise, no generic templates or stock imagery, no primitives standing in for real geometry, no obvious procedural repetition.
- Required copy (verbatim):
  - Opening: "Quality you can feel. Websites that move like they're alive."
  - Middle: "Effects you'll find nowhere else. Not a template. Not a plugin. Built by hand."
  - Middle: "60 frames a second. Custom shaders. Real 3D objects. Runs in your browser."
  - Finale: "Got something ambitious in mind? You made it to the bottom. Let's talk." plus a clear contact CTA.

## Architecture decisions (see BLUEPRINT §2 for reasoning)
- **Vite + TypeScript + vanilla Three.js (WebGL2)**, without React Three Fiber (decided). GSAP 3 + ScrollTrigger.
- **Hosting: GitHub Pages** through a GitHub Actions workflow (set Vite `base` to the repository path). The owner enables Pages with Source set to "GitHub Actions".
- Navigation covers the narrative chapters plus Contact. Contact email (owner-approved for publication): **Blakewestin1f@gmail.com**, as a `mailto:` link plus a copy-address button. Publish no other personal details.
- **Native scroll only.** Never lock or hijack it. Lenis is optional and only if it proves its worth in Phase 7, wired through `gsap.ticker`. It is never enabled under reduced motion.
- **One persistent fixed canvas, one render loop (`setAnimationLoop` + `THREE.Timer`), one source of time.** Scene state is a pure function of `(time, scrollProgress, pointer)`, so reverse scrolling and freeze-frames work.
- **Additive animation blend stack**: jellyfish behaviours (pulse, drift, cursor, scroll) write deltas into shared accumulators and never overwrite each other. Cursor input is damped and proximity- and velocity-based, and the jellyfish **never follows** the cursor.
- Jellyfish strands are **Verlet chains on the CPU, skinned on the GPU** from a float DataTexture. The bell deforms in the vertex shader from `_RADIAL` / `_LOBE` attributes.
- Bioluminescence lights surfaces through a shared **glow-field uniform block** (emitters plus pulse rings) patched into materials with `onBeforeCompile`. Real `THREE.Light`s are kept to 1–3.
- Bloom is selective and restrained. Post-processing ends with one combine pass (tone mapping, vignette, grain).
- Quality tiers (`?q=low|med|high`) plus an adaptive resolution governor. Mobile keeps the 3D experience at reduced cost.
- Reduced motion is **tiered** (see `accessible-animation` skill): camera travel becomes chapter cross-dissolves, pulses are softened, glow and fades are kept, and it is live-toggleable. `?reduce=1` forces it.

## Blender conventions
- Blender 4.0.2, run headless: `blender -b --factory-startup -P blender/assets/<asset>/build.py -- <args>`.
- **Scripts are the source of truth.** `.blend` files are disposable. Every build is deterministic (fixed seeds) and parameterised.
- 1 unit = 1 m. Jellyfish bell diameter is about 1.0 m. Apply transforms before export. glTF Y-up.
- Export with `bpy.ops.export_scene.gltf(..., export_attributes=True)`. Custom attributes are prefixed with `_` (`_STRAND`, `_S`, `_RADIAL`, `_LOBE`, `_SWAY`). **Never enable Draco** (the library is missing in this build). Compression happens in `tools/optimize-assets.mjs` (gltf-transform meshopt + WebP).
- Raw exports go in `.build/raw/` (gitignored). Optimised outputs go in `public/models/` (committed). Placement goes in `public/world-manifest.json`, produced by `blender/layout/compose.py`.
- One GLB per asset family with variants and LODs. Never one merged world mesh.
- Preview renders: EEVEE works headless through software EGL. Cycles is CPU-only and **must set `scene.cycles.use_denoising = False`** (no OIDN). Every asset gets preview renders in `docs/renders/` before it is accepted.
- `bpy` has numpy only because `python3-numpy` is installed (the glTF exporter needs it).

## World assets (Phase 4)
- Build scripts: `blender/assets/{rocks,terrain,life,grotto,gate}/build.py` (shared helpers in `blender/lib/common.py`, terrain profile in `blender/lib/world.py`). Layout: `blender/layout/compose.py` writes `public/world-manifest.json`. Verification renders: `blender/layout/render_world.py`.
- Rebuild order: assets -> `tools/optimize-assets.sh .build/raw/X.glb public/models/X.glb` -> `compose.py` -> `python3 tools/check_world.py` (budgets) -> `render_world.py`.
- Node names are `<asset>_<variant>_L<lod>`; terrain rows are `terrain_0_<row>_L<lod>` with world-space vertices. Vertex colour alpha is the glow weight; `_SWAY` is the sway weight on coral and flora.
- Manifest coordinates are Blender space (Z up). Runtime conversion: position (x, y, z) -> three (x, z, -y); quaternion (x, y, z, w) -> (x, z, -y, w). The LOD rule is in the manifest.
- **Finale lighting (owner):** the final illumination must come FROM the jellyfish (brighter jelly glow, a strong soft light centred on it with natural falloff, lower overall exposure). The hero must stand out as the brightest thing in the frame; the Gate and world glows are quiet by comparison.
- **Lighting rule (owner):** darker before the illumination. Key/rim/fill/ambient fall with depth; the final pulse (p 0.90-0.97) is what lights the basin and the Gate.
- **Draw calls:** use `THREE.BatchedMesh` per family + material in Phase 5 (about 31 draw calls vs about 158 for one InstancedMesh per asset-LOD).
- **Marine life:** `fauna.glb` (open water) and `benthos.glb` (seabed); manifest instances may carry `f` behaviour (`drift`, `swim`, `school`, `swarm`) and attached emitters (`i`).
- **Render rules:** emissive materials must not be sampled as lights (`emission_sampling = 'NONE'`); glow lights are shadowless, soft and nearest-32; terrain uses analytic normals; rock albedo was lifted so cliffs keep form.

## Runtime (Phase 5) -- Vite + TypeScript + three.js
- Run: `npm run dev` (http://127.0.0.1:5173), `npm run build` (typecheck + production build, about 6.8 MB total), `npm run typecheck`. `python3 tools/export-narrative.py` regenerates `public/narrative.json` from `blender/layout/narrative.py` (the camera / jellyfish framing / light source of truth, ported to `src/narrative/narrative.ts`).
- Layout: `src/core` (engine, params, quality, assets, coords), `src/world` (environment, glowField, materials, uniforms), `src/jellyfish`, `src/fx` (particles, shafts, post), `src/narrative`, `src/shaders/*.glsl` (`?raw` imports), `src/ui`, `src/styles`.
- **URL harness:** `?p=` freeze scroll progress, `?t=` freeze time (renders a deterministic frame and stops), `?q=low|med|high`, `?res=WxH`, `?debug` (HUD), `?bloom=0`, `?reduce=1` (Phase 7), `?off=glow,suns,amb,hero,emis,fog,post` (isolate lighting terms when debugging).
- **Captures / tests:** `PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers python3 tools/capture.py --p 0.03 0.43 --q high --res 1280x720 --nodebug --out docs/renders/phase5` (fails on any console error; prints draw calls and triangles), `python3 tools/test_scroll.py` (live native-scroll test, reverse scrolling).
- **Rendering rules:** world materials are `MeshStandardMaterial` patched with `onBeforeCompile` (glow-field lighting, vertex-colour alpha as glow weight, glass variant). Every world geometry is normalised to one float layout (`position, normal, color, _sway`) so each family + material class is ONE `BatchedMesh` (about 31-38 draw calls total); per-instance LOD via `setGeometryIdAt`. Terrain is plain meshes (rows). Jellyfish parts use custom `ShaderMaterial`s (`jelly.*.glsl`), the bell in two passes. Post: HDR composer, restrained bloom (strength 0.2, threshold 1.05), vignette + grain, AgX tone mapping. Colour attribute alpha must stay the GLOW weight (never opacity).
- **Calibration:** light intensities mirror the Blender verification renders (suns x0.52, world emission gain 3.0, glow radiance K 0.18, hero light 160 + 9000*boost x 0.00806). Pulse rings are deliberately subtle (strength x0.5).

## Verification rules
- Judge visuals from **actual renders and browser screenshots**, never from code alone.
- Runtime supports `?t=<seconds>` (freeze time), `?p=<0..1>` (freeze scroll progress), `?q=`, `?reduce=1` and `?debug` (a `renderer.info` HUD) for deterministic captures. Seed all randomness.
- Chromium (Playwright, `/opt/pw-browsers`) runs WebGL2 through **SwiftShader**. FPS measured in the container is meaningless. Check budgets (draw calls, triangles, memory, CPU ms), and ask the user for real-hardware FPS.
- Check for console errors in every capture run. Do not claim something works without testing it.

## Code conventions
- Small modules in `src/core`, `src/world`, `src/jellyfish`, `src/fx`, `src/narrative`, `src/ui`, `src/shaders`. No monoliths.
- GLSL in `.glsl` files under `src/shaders/`, as shared chunks (noise, fresnel, glowField, pulses, fog).
- Dispose GPU resources on teardown. The DOM UI animates only `transform` and `opacity`.
- Avoid unnecessary dependencies. Justify any new package in `PROJECT_PROGRESS.md`.

## Git
- Develop on `claude/serene-mayer-xjn1e6`. Commit at stable points, push at the end of each phase, and do not open PRs unless asked.


## Scroll-motion architecture (refined directive, 2026-11-29)
- **System A (intended state)** = native scroll progress. **System B (physical response)** = scroll velocity / acceleration / direction -> bounded, damped transients that always settle back to A. Code: `src/core/motion.ts` (`ScrollMotion`), `src/jellyfish/Jellyfish.ts` (`animate`), `src/shaders/jelly.vert.glsl`.
- Three layers with different responses: jelly leads (`pJ`, critically damped spring w=11/s), camera follows (`pC`, spring toward pJ w=5.5/s, lag capped at 1.3 m in WORLD metres and relaxed so the hero stays inside a screen-space safe box), world trails (marine-snow trail `drift`, per-particle depth factor). Fixed 1/120 s substeps (frame-rate independent). Velocity/acceleration are exponential filters (tau 0.10 / 0.18 s).
- Appendages: jelly world velocity -> soft-clipped drive (tanh) -> two cascaded low-passes per family (tentacles amp 0.62 m tau 0.42 s, oral arms amp 0.42 m tau 0.26 s): no overshoot, settles in ~1 s, reverses smoothly. Per-strand variation via hash of `_STRAND`. Bell contraction cycle (3.4 s, quick power stroke) is done in the vertex shader (margin pulls in, crown lifts, strand roots stay glued), not by moving the whole jelly.
- Harness: `?sim=1` disables the loop; `window.__abyss.step(dt, p?)` advances the REAL engine with a fixed dt reading the real `scrollY`; `__abyss.trace()` dumps the motion state. `tools/preview_motion.py` uses it for the previews in `docs/renders/refine/`. `?p=` frames are snapped (no inertia), so a settled frame is deterministic.
- **Pre-illumination darkness:** `uDark` (0.2 x (1 - 0.7 x downwell)) multiplies all environment light; the jelly keeps its own pool (sigma 3.4 m) so nearby silhouettes read faintly; fog/background x0.5. The finale reveal is spatial: an expanding front (`uReveal.x`, 0 -> 300 m over p 0.925-0.99) centred on the jelly, near objects first, distant formations later; still a pure function of progress so it reverses with scroll. The two primary glow sources are the orange-pink frilly core (manubrium + gonads) and the beaded margin band (ring beads), each with a soft halo; `uPrimary` 2.1 pre-illumination.

- **Camera path rule (iteration 3):** `CAMERA_KEYS` come from `_PATH` (p, x, y, z, yaw, pitch) in `narrative.py`; z follows the seabed profile (camera hugs each drop, minimal forward travel, lateral sway, off-axis yaw). After editing it run `blender -b --factory-startup -P tools/path_clearance.py` (must print PASS), then `python3 tools/export-narrative.py`. Interpolation is uniform Catmull-Rom (no per-key easing); chapter rests are duplicate keys.
- **Performance rules:** no per-frame allocations in `update()` (reuse Colors/Vectors), cache layout reads, particles are sparse (<= 2.6k), world glow emitters <= 20 per fragment on high, adaptive resolution governor in `main.ts` (0.55-1.0x).

## Descent V2 "The Shaft" (2026-11-29, supersedes the terraced world; spec in `docs/DESCENT_V2.md`)
- World: one vertical V-canyon, floor only at z -100 (`blender/lib/world.py`), composed by `blender/layout/compose_v2.py` (rebuild: terrain build -> `tools/optimize-assets.sh` -> `compose_v2.py -- --out public/world-manifest.json` -> `python3 tools/check_world.py`). Path = fall (-z) with +-3 m x sway; `tools/path_clearance.py` was written for the old terraced world and is not valid for V2.
- Timeline: hero lands un-illuminated at p 0.86; three bell strokes at p 0.86 / 0.90 / 0.945 (`Narrative.finale`, `FINALE_P`) each flash the hero, send a ring and step the reveal radius (60 / 140 / 300 m). Every normal bell stroke (period 2.0 s, x1.7 faster; slower under reduced motion) also lights the surroundings a little.
- Luminescence rules: no white light. Emitters are recoloured cool (cyan 52%, violet 20%, seafoam 16%, amber 4%, rose 3%, orange 5%); corals/fronds are tinted blue-white (`cool` material), rock albedo x0.4, fauna leans cyan; marine snow is dim blue-grey with a few large coloured bokeh orbs and stretches into streaks when falling fast. Revealed brightness is capped (`abyssDim` max 0.5) so the cove stays cool and dark, while bioluminescence keeps >= 30% strength even in the dark (`abyssGlowGain`).
- Hero detail is shader-driven (`jelly.frag.glsl`): speckled coloured photophores, fine ribs, glowing beaded orange margin band, glittering orange-pink core, orange beads on the arms, light pulses travelling down the tentacles.
