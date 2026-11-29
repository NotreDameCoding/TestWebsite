# The Bioluminescent Abyss — Visual Architecture (Phase 2)

Status: Phase 2 deliverable, awaiting approval.
Source data: `blender/layout/narrative.py` (chapters, camera path, jellyfish framing, light keys, pulses).
Blockout and storyboards: `blender/layout/blockout.py` → `docs/renders/phase2/`.
The blockout is **greybox for layout only**. None of its geometry ships, and every shape is rebuilt as real assets in Phases 3–4.

---

## 1. Inputs and direction

### Owner references (summarised; images kept locally in `.build/refs/`, not committed)
**Background reference: "deepest zone" grotto (heavy influence)**
- The view looks **out of a dark grotto**. Near-black rock and coral silhouettes close the top, sides and bottom of the frame, and a luminous centre pulls the eye in.
- **Soft light shafts** fall from above, carrying glittering particles.
- **A V-shaped canyon** converges into darkness at the centre of the frame and reads as depth.
- **Speckled bioluminescence**: coral and flora glow as clusters of many tiny points, not single bulbs.
- **Dense marine snow** at many sizes, with out-of-focus near specks.
- **Sparse warm amber specks** contrast with the cool palette.

**Jellyfish reference: luminous moon-jelly type (light influence; not final)**
- Broad, flattened, ruffled bell (matches the 2.2:1 spec).
- **Speckled photophores** across the bell.
- A **fine hair-like fringe** at the margin, in addition to the long tentacles.
- A **warm glowing core and oral arms**. This becomes the jellyfish's single warm accent while cyan stays dominant.
- *Not adopted:* the rainbow and pink palette and the shallow coral-reef colours. They would break the deep-sea palette and read as a template.

**Owner direction on the jellyfish:** it is **large on screen**, at about 55–60% perceived height from the opening through Technology (§4). It is **slightly wider** (1.1 m bell, about 2.4:1) and **slightly pinker** (rose core and oral arms, pink speckles, periwinkle rim) than the first stand-in.

### Design principles for this site
1. **One luminous subject in a dark, framed world.** The jellyfish is always the brightest, most detailed thing on screen. The world is darker and framed by silhouettes, and is revealed in pools of light.
2. **Light is information.** Glow marks where life is. Pulses travel outward and *touch* the geometry. Brightness never spreads evenly.
3. **The descent is the story.** Each chapter is a new depth with its own geology and light. The site never cuts away from the world.
4. **Speckle, not bulbs.** The same photophore language (clusters of tiny points) is used on the jellyfish and the flora, so organism and world feel designed together.
5. **Quiet interface.** The type is soft and restrained, and the one bold move is the scale and softness of the display serif.

---

## 2. Design tokens (frontend-design pass)

### Colour
| Token | Hex | Role |
|---|---|---|
| `--abyss` | `#020812` | Page background, deepest water, final fog |
| `--midnight` | `#06152B` | Mid-depth fog, panel shadows |
| `--navy` | `#0A2140` | Upper-water fog (opening) |
| `--teal` | `#2D6A72` | Muted teal: lit rock and sediment tint, hairlines, secondary UI |
| `--glow-cyan` | `#7DF9F0` | Primary bioluminescence: jellyfish, pulses, primary CTA |
| `--glow-seafoam` | `#9CFFC4` | Flora glow (the most common world emitter) |
| `--glow-violet` | `#9A8CFF` | Rare accent in the trench and basin |
| `--glow-rose` | `#FF8FB8` | The jellyfish's own accent: core, oral arms, about 25% of its photophores. Not used in the world, so the jellyfish stays unique. |
| `--jelly-rim` | `#C6E4FF` | Pale periwinkle fresnel rim of the bell |
| `--glow-amber` | `#FFB45E` | Rarest world accent: a few deep specks (≤ 3% of emitters) |
| `--shaft` | `#CFF6FF` | Downwelling light shafts (upper chapters only) |
| `--text` | `#DCEFF2` | Primary text (≥ 12:1 on `--abyss`) |
| `--text-dim` | `rgba(220,239,242,.70)` | Secondary text (≥ 7:1 on `--abyss`) |

Usage ratio on screen is roughly 85% abyss/midnight/navy, 10% teal-lit geometry, 4% cyan/seafoam glow, and under 1% violet and amber. The rose accent belongs only to the jellyfish.

### Typography
| Role | Face | Settings |
|---|---|---|
| Display (headlines, wordmark) | **Fraunces** (variable, self-hosted via `@fontsource-variable/fraunces`) | `SOFT 100`, `WONK 0`, `opsz 144`, weight 300; tracking −0.012em; line-height 1.02 |
| Body / UI | **Hanken Grotesk** (variable) | weight 400–500; dek 17–22 px / 1.5; navigation 14.5 px |

**Why this pairing.** Fraunces' SOFT axis rounds every terminal into something gelatinous, which grounds the type in the jellyfish itself. At weight 300 and large optical size, it reads as soft and luminous rather than editorial. Hanken Grotesk is a quiet, slightly humanist sans that steps back.

**Review against generic defaults.** The cream-background high-contrast serif and the near-black-plus-acid-accent clichés are both avoided. The dark navy and cyan are fixed by the brief, and the soft-serif treatment is the deliberate departure. Removed after review:
- An all-caps "chapter" eyebrow label.
- Numbered section markers. The chapters are a sequence, but depth already encodes it.
- An arrow appended to the CTA.

Type scale (desktop): display 84/64 px (finale), dek 22 px, UI 14.5 px, gauge 12.5 px. Mobile: display 34 px, dek 16 px.

### Layout
- **Text lives in negative space, opposite the jellyfish.** Slots per chapter come from `narrative.py`: Opening left, Craft right, Technology left, Contact bottom-centre. The headline column is at most about 15 characters per line, and the dek at most about 24em.
- Left-aligned everywhere except the finale, which is the single centred moment.
- **Navigation:** the "Blake Westin" wordmark (Fraunces, soft) at top left. Links at top right are *Craft*, *Technology* and *Contact*, in sentence case. Mobile uses a single "Menu" control.
- **Depth gauge** on the right edge: a hairline with a glowing marker and the depth label (200 m → 4,000 m). It is real information (scroll position as depth), it is never animated under reduced motion beyond position, and it is hidden on narrow portrait screens.
- **Contact CTA:** the primary button "Email Blake" (`mailto:Blakewestin1f@gmail.com`) and the secondary "Copy address". The confirmation toast says "Address copied".
- **Portrait:** the jellyfish sits centred high. Copy moves to the lower third over a soft local scrim (no full-screen dimming).

```
Desktop — Opening / Technology (text left)       Desktop — Craft (text right)
┌───────────────────────────────────────────┐   ┌───────────────────────────────────────────┐
│ Blake Westin            Craft Tech Contact│   │ Blake Westin            Craft Tech Contact│
│░░ overhang / silhouettes ░░░░░░░░░░░░░░░░░│   │                                       ┊   │
│                         ╭─────╮          ┊│   │      ╭─────╮       Effects you'll     ┊   │
│ Quality you can          │ JELLY│        ┊ │   │      │ JELLY│       find nowhere      ●   │
│ feel.                    │ ~55% │        ● │   │      │ ~55% │       else.             ┊   │
│ Websites that move…      ╰──┬──╯         ┊│   │      ╰──┬──╯       Not a template…     ┊   │
│                           ║║║║            │   │        ║║║║                               │
│▓▓ seabed / coral ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓│   │▓▓▓ coral garden ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓│
└───────────────────────────────────────────┘   └───────────────────────────────────────────┘
```

---

## 3. World layout: zones along the descent

Coordinates are Blender world space in metres: x right, y forward along the descent, z up. The runtime maps them as `(x, z, −y)`.

| # | Zone | Forward span (y) | Floor z | Chapter (p) | Foreground | Midground | Background |
|---|---|---|---|---|---|---|---|
| 0 | **Grotto mouth and twilight shelf** | −10 → 14 | −9 → −10.5 | Opening 0–0.14 | Near-black overhang with hanging branches (top), grotto walls (sides), glowing coral at the lip (bottom left) | Shelf outcrops, first speckled flora, light shafts | V-canyon walls converging, open blue water |
| 1 | **Shelf wall** | 14 → 30 | drops to −44 | Descent 0.14–0.32 | Left cliff face with speckled ledges | Ledges, hanging flora, right ridge | Darkening canyon below |
| 2 | **Coral terrace** | 22 → 52 | −44 → −48 | Craft 0.32–0.54 | Coral clusters with speckled glow (bottom) | Coral gardens (branching, fan, mound, tube) | First basalt columns emerging in the haze |
| 3 | **Basalt trench** | 52 → 88 | −72 → −76 | Technology 0.54–0.76 | Column silhouettes (sides) | Columns with cyan light pools at their bases, rare violet and amber accents | Trench walls, columns fading into fog |
| 4 | **Abyssal basin and the Gate** | 88 → 230 | −100 | Contact 0.76–1.0 | Dark floor (kept calm under the copy) | Boulders, speckled glow fields in a ring | **The Gate**: a vast natural arch that is invisible until the final pulse backlights it |

Terrain profile, walls and prop placement are in `blockout.py` (`floor_z`, `walls`, `dress`, `grotto`). Phase 4 rebuilds every zone with real assets, keeping these silhouettes and spans.

---

## 4. Camera path and jellyfish framing

### Camera
- **Vertical FOV** 40° on desktop and about 52° in portrait. The camera stays 6–14 m above the local floor, except inside the grotto.
- Path keys (p → position, target) are in `narrative.CAMERA_KEYS`. They are sampled with Catmull-Rom with smoothstep easing between keys, so each chapter's *rest* is calm and travel happens between rests.
- Scroll weighting: Opening 14%, Descent 18%, Craft 22%, Technology 22%, Contact 24% of total scroll. Total page height is about 10 viewport heights on desktop and 9 on mobile.
- **Damping** on the WebGL side (`λ ≈ 4`) smooths the camera without touching native scroll.
- The camera **never goes below the bell looking up into it**, and there are no close-ups of the anatomy.

### Jellyfish framing (owner direction: large on screen, then about 10% larger again)
The jellyfish is placed in **camera space**: a screen slot plus a distance (`narrative.JELLY_KEYS`). Its own drift and the cursor's influence are added on top at runtime (as damped offsets clamped to ±0.08 NDC), so the framing holds by construction.

| Chapter | Distance | Perceived screen height* | Slot |
|---|---|---|---|
| Opening (p 0–0.14) | 4.5–4.8 m | **≈ 57–61%** | right third, high |
| Descent | 5.0 m | ≈ 55% | right third |
| Craft | 4.9–5.0 m | ≈ 55% | left third (copy right) |
| Technology | 5.0–5.2 m | ≈ 53–55% | right third (copy left) |
| Arrival in the basin (0.76–0.88) | 5.0 → 5.2 m | ≈ 52 → 50% | centred |
| Finale (0.97–1) | 5.5 m | ≈ 50% | centred and high (ndc y 0.5), inside the Gate's opening; tips clear the bottom copy |

\*Bell plus the visible bulk of the tentacles. Measured to the tentacle tips the figure is about 10–12 percentage points higher, and the whole organism always stays inside the frame (the bell top is at most NDC 0.65 and the tips at least NDC −0.85). The finale pulls back on purpose so the Gate reveal can land as the environmental climax.

Portrait: centred at NDC (0, 0.40), about 50% of screen height, with the copy below.

---

## 5. Lighting hierarchy

| Level | Source | Relative brightness | Behaviour |
|---|---|---|---|
| L0 | **Jellyfish** (bell rim, speckled photophores, warm core) | 1.0, the brightest object | Steady base glow plus slow breathing tied to bell contraction, local brightening near the cursor |
| L1 | **Spatial light pulses** from the jellyfish | up to 0.8 transient (finale 1.0) | Travelling rings that light geometry by distance (§7) |
| L2 | **Flora and organism emitters** (speckled clusters) | 0.3–0.6 | Mostly steady. About 30% pulse slowly (0.05–0.35 Hz). Some react to nearby pulses and the cursor. |
| L3 | **Downwelling light and shafts** | 1.0 at the opening → 0 by Technology | Soft cones with slow noise drift, fading with depth (`LIGHT_KEYS.downwell`) |
| L4 | **Ambient scatter and fog** | 0.05–0.1 | Fog colour by depth (`--navy` → `--abyss`). Visibility 70 → 48 m, lifting to 90 m after the final pulse. |

Rules:
- **Glow lights surfaces.** Each emitter contributes to nearby materials through the shared glow-field block, which in the runtime is the nearest 32 emitters to the camera. The blockout mirrors this with point lights, which is why the coral and column bases pick up light.
- There is **no global brightening**. The finale lights the basin by a *travelling* pulse that backlights the Gate. It never flood-fills the frame. An early storyboard that flooded the floor white was rejected.
- **Bloom is selective.** It applies only to L0–L2 emissive layers, is half-resolution, and has a low intensity. The storyboards' "fog glow" approximates the target and is the maximum strength allowed.
- There is a **vignette** in post (matching the reference's framed darkness), at most about 0.55 strength at the corners.

Glow-emitter plan: `docs/renders/phase2/glow_emitters_plan.json`. It is the seeded blockout distribution of about 180 emitters across the zones (position, colour, radius, strength, pulse rate). Phase 4 replaces the positions with emitters attached to real flora, keeping the per-zone density and colour mix.

---

## 6. Scroll progression (summary)

| p | Event |
|---|---|
| 0.00–0.03 | Load into the grotto. The jellyfish is already present and pulsing. Copy 1 rests (left). Shafts are strongest here. |
| 0.03–0.14 | The camera drifts out from under the overhang. The copy dissolves line by line. |
| 0.14–0.32 | Descent over the shelf edge, beside the left cliff. Speckled ledges pass. Shafts fade. |
| 0.32–0.54 | The coral terrace opens. **Pulse #1** (p 0.40) washes across the gardens. Copy 2 rests (right). |
| 0.54–0.76 | Into the basalt trench. Light pools are visible at the column bases. **Pulse #2** (p 0.62). Copy 3 rests (left). |
| 0.76–0.90 | Drop into the basin. Darkness and sparse speckled fields. The jellyfish moves to centre and the camera pulls back. |
| 0.93 | **Final pulse.** It travels about 140 m, lights the glow fields as it passes, and backlights the Gate around the jellyfish. Visibility lifts. |
| 0.95–1.00 | The contact copy and CTA rest bottom-centre over the calm floor. |

Reverse scrolling replays exactly, because state is a function of p. Scroll-triggered pulses only fire forward. Scrolling back past a pulse's p shows its *settled* lighting, never a re-fire.

---

## 7. Effects plan (what each effect must look like)
- **Light pulses:** the ring radius grows at 7–14 m/s with a gaussian wavefront about 2.5 m wide. Brightness falls off as `1/(1+r²/R²)` and with the pulse's age, and it tints surfaces with `--glow-cyan`. Up to 4 are active.
- **Light shafts:** 4–6 additive cones in the upper zones, with noise-scrolled intensity. They fade by depth and are fogged by distance. They are rendered after fog (verified in the blockout: transparent shafts must not be fog-mixed as background).
- **Marine snow:** GPU points. Near specks render as soft bokeh discs (size grows with distance from the focal plane at the jellyfish), with about 2.5% amber specks. Density is highest in the trench and the basin.
- **Speckled emitters:** instanced micro-spheres or point sprites around each flora tip, sharing the jellyfish's photophore shader.
- **Depth of field:** optional, on the high tier only. The focal plane is at the jellyfish and blur is very mild. Marine snow provides most of the bokeh feel cheaply.

---

## 8. Jellyfish design brief for Phase 3
- Bell diameter **1.1 m** and height about 0.45 m, so diameter:height is **about 2.4:1** (owner: slightly wider than the 2.2:1 start). The bell is broad and flattened, with 14 marginal lobes and a **ruffled skirt**.
- **Speckled photophores** (60–100) across the bell exterior: about 60% cyan, 25% rose, 15% violet.
- **Fine marginal fringe** (about 96 short filaments, 0.08–0.2 m). These are cards or a shader at runtime and **don't count** toward the 12–18 tentacles.
- **16 long tentacles** (1.5–2.0 m) with varied length and curl and slight asymmetry.
- **4 frilled oral arms** (1.25–1.55 m), ribbon-like and twisted, **rose-pink** with a cyan outer edge.
- **4 horseshoe gonads** glowing rose through the bell. Rose is the jellyfish's signature accent. Diffuse arcs, never blobs (an early stand-in with round blobs read as "eyes" and was rejected).
- Material: translucent with a bright **periwinkle** fresnel rim and a transparent centre, an SSS approximation, and internal rose glow dimmed by thickness.
- The storyboards use a **stand-in** that only shows the intended silhouette and light. It is not the model.

---

## 9. Asset list and budgets

Triangle counts are LOD0. Instances come from `world-manifest.json`. Textures are WebP and shared where possible.

| Asset family | Variants | LODs | Tris LOD0 (each) | Instances | Zone | Special data |
|---|---|---|---|---|---|---|
| Jellyfish | 1 | 1 | ≈ 65k total | 1 | all | `_STRAND`, `_S`, `_RADIAL`, `_LOBE`; photophore point set |
| Terrain tiles | 6 (one per zone, plus far basin) | 3 | 60–120k | 6 | 0–4 | vertex AO and cavity colour |
| Grotto set (overhang, walls, lip) | 4 | 2 | 15–30k | 1 each | 0 | hanging-branch cards |
| Cliff and ledge set | 6 | 3 | 8–25k | ≈ 30 | 1 | |
| Boulders | 6 | 3 | 4–12k | ≈ 60 | 0, 2, 4 | |
| Basalt columns | 5 | 3 | 3–6k (faceted hex) | ≈ 40 | 3 | |
| Coral: branching / fan / mound / tube | 4 / 3 / 3 / 3 | 2 | 3–6k | ≈ 150 total | 0, 2 | `_SWAY`; tip anchors for speckle emitters |
| Glow flora: fronds and bulb stalks | 4 / 3 | 2 | 0.8–1.5k | ≈ 400 | 0–4 | `_SWAY`; photophore anchors |
| Hanging branches | 4 | 1 | 0.5k | ≈ 20 | 0 | |
| The Gate (hero arch) | 1 | 2 | ≈ 60k | 1 | 4 | |
| Distant silhouettes | 4 | 1 | ≈ 2k | ≈ 10 | 3–4 | |

**Totals.** About 0.9 M unique LOD0 triangles. The on-screen target is ≤ 1.5 M on desktop and ≤ 350k on mobile (LOD-selected).

**Draw calls.** About 70 (instanced families × LOD) + 8 (jellyfish) + 3 (particles, shafts) + 5 (post) ≈ 90, which is ≤ 120 on desktop.

**Payload.** GLBs about 6–8 MB (meshopt) plus textures about 3 MB (WebP), which is ≤ 12 MB. The opening chapter's assets (grotto, shelf, jellyfish) load first, about 3 MB.

**Particles.** Desktop: marine snow 40k + speckle points 8k. Mobile: 8k + 2k.

**Texture set.** Rock normal/roughness 2048², sand 1024², coral 1024², and one shared noise atlas 1024².

---

## 10. Storyboards

All storyboards come from the real camera path (`blockout.py`). Composited versions with the real type, navigation and depth gauge are made with `tools/storyboard/overlay.py`.

| p | Chapter | Raw | With type |
|---|---|---|---|
| 0.03 | Opening | `renders/phase2/story_desktop_p0.03.png` | `renders/phase2/ui_desktop_p0.03.png` |
| 0.24 | Descent | `story_desktop_p0.24.png` | `ui_desktop_p0.24.png` |
| 0.43 | Craft | `story_desktop_p0.43.png` | `ui_desktop_p0.43.png` |
| 0.64 | Technology | `story_desktop_p0.64.png` | `ui_desktop_p0.64.png` |
| 0.88 | Arrival | `story_desktop_p0.88.png` | `ui_desktop_p0.88.png` |
| 0.97 | Contact (after the final pulse) | `story_desktop_p0.97.png` | `ui_desktop_p0.97.png` |
| 0.03 / 0.43 / 0.97 | Portrait | `story_portrait_p*.png` | `ui_portrait_p*.png` |

Overview sheets: `renders/phase2/sheet_desktop.png`, `renders/phase2/sheet_portrait.png`.

### Storyboard review (final renders)
- ✅ **Opening:** the grotto framing, the soft shaft backlighting the jellyfish, and the copy left in open water all read as intended. The jellyfish is about 60% of screen height.
- ✅ **Descent / Craft / Technology:** speckled ledges, coral glow pools and column-base pools give localised light. The copy sits in calm negative space opposite the jellyfish.
- ✅ **Arrival (0.88):** dark basin with sparse speckled fields (cyan, seafoam, violet, rare amber), and no copy, so the pause works.
- ✅ **Finale (0.97):** the pulse backlights the Gate around the jellyfish without flooding the frame. The CTA reads clearly.
- ⚠️ **Fixed in data, verify in Phase 5:** the desktop finale headline overlapped the tentacle tips. Finale bell NDC y is raised 0.32 → 0.42 (`JELLY_KEYS`).
- ⚠️ **Stand-in only:** the gonad arcs read as dashes from side angles. The Phase 3 model must keep them diffuse and inside the bell.
- Near marine-snow specks render as hexagons in Blender (low-poly specks under depth of field). At runtime they are soft discs.

---

## Phase 3 addendum: the jellyfish now follows the owner's reference photo
After Phase 2 the owner asked that the 3D jellyfish **follow the reference photo precisely**, using the blueprint only as supporting advice. That changes the jellyfish colour direction in §1, §2 and §8:
- **Palette:** the bell shades blue-teal (crown) → violet → pink at the margin. Warm **orange-pink** is the glow of the beaded band, the central frilled mass and the glints on the oral arms. Photophores are green, pink, orange and cyan. The earlier "rose only" accent is superseded. `--glow-rose` stays the jellyfish's pink, and `--glow-orange` (`#FFA25C`) joins it for the jellyfish only. The world keeps cyan, seafoam, violet and rare amber.
- **Anatomy (blueprint counts kept):** 14 lobes, 2.4:1 bell, 4 gonads, radial and ring canals, 4 oral arms (1.32–1.62 m), 16 tentacles (1.65–2.25 m) plus 44 fine threads and about 96 fringe filaments.
- **Tentacle character:** varied length, thickness and colour, but one coherent family. See `CLAUDE.md`.

---

## Phase 4 addendum: the world as built

All geometry is procedural Blender Python (deterministic seeds) exported as GLB, optimised with meshopt (`tools/optimize-assets.sh`), and placed from `public/world-manifest.json`. Total payload **4.8 MB** for the world plus 0.63 MB for the jellyfish.

| File | Contents | LOD0 tris | All LODs | Size |
|---|---|---|---|---|
| `terrain.glb` | 11 full-width rows (144 m × 24 m), 3 LODs each (0.75 / 1.5 / 3 m cells), skirts, analytic normals | 145k | 195k | 1.46 MB |
| `rocks.glb` | 6 boulders, 6 cliff pieces (3 ledges + 3 blocks), 5 basalt columns, 4 distant spires | 113k | 148k | 0.93 MB |
| `coral.glb` | 4 branching, 3 fans (split ribs + veins), 3 mounds, 3 tube clusters | 44k | 63k | 0.60 MB |
| `flora.glb` | 4 frond clusters, 3 bulb stalks (speckled glow), 2 feather plants, 2 glow pods | 9k | 13k | 0.17 MB |
| `grotto.glb` | 2 overhang roofs, 3 walls, 2 floor lips, 4 hanging branches | 115k | 152k | 1.01 MB |
| `gate.glb` | the Gate arch (about 52 m wide) | 18k | 24k | 0.18 MB |

**Layout (693 instances, 698 glow emitters):** grotto 41, twilight shelf 34, shelf wall 167, coral terrace 138, basalt trench 129, abyssal basin 184. Emitters come from the glow anchors recorded on each coral and flora asset: cyan 270, seafoam 180, violet 176, rose 72. The Gate stands at (0, 150) on the basin floor, and the basin centre is kept clear so nothing stands behind the jellyfish.

**Deviations from the Phase 2 plan**
- **Terrain is delivered as rows, not 24 m square chunks.** Square tiles at mixed LODs produced a visible seam; one row per node has no left-right seams at all, and LOD changes only along the direction of travel (hidden by skirts).
- **Cliff pieces:** 6 variants (3 ledges, 3 blocks) are used on the shelf-wall and trench-wall faces. Detail comes from rock instances rather than from the heightfield.
- **Glow pods** (small beaded mounds) were added to the flora set as the main sources of the basin glow fields.
- **Triangle counts** are lower than the Phase 2 estimates (about 444k at LOD0 in total vs about 900k planned), because rock and coral detail is carried by many instances.

**Budget estimate (`tools/check_world.py`, view-cone approximation, no occlusion culling):**

| p | Draw calls | Triangles |
|---|---|---|
| 0.03 | ~115 | ~931k |
| 0.24 | ~113 | ~1,035k |
| 0.43 | ~106 | ~912k |
| 0.64 | ~82 | ~322k |
| 0.88 | ~71 | ~212k |
| 0.97 | ~72 | ~198k |

Within the Phase 2 desktop budget (≤ 120 draw calls, ≤ 1.5 M triangles). Real figures must be measured in Phase 5 with `renderer.info`.

**LOD rule** (stored in the manifest): instance LOD by camera distance d, L0 if d < 30·k, L1 if d < 90·k, else L2, with k = max(1, scale × 0.5). Flora, coral and hanging branches skip L1. Terrain rows use L0 below 45 m, L1 below 110 m, else L2, measured along the descent only.

**Palette change:** after the first in-scene renders the rock and sediment albedos were raised (rock about 0.03–0.12 linear instead of about 0.02), because near-black albedo left cliff faces flat even with side lighting. Runtime fog and lighting darken them again, and it is much easier to darken than to brighten.

**Render lessons (apply to Phase 5 too)**
1. **Many small emissive meshes must not be light sources.** Thousands of tiny emissive pieces (marine snow, bead and speckle meshes) each act as a light, which dusts every surface with colored salt-and-pepper noise. In Cycles set `emission_sampling = 'NONE'` on emissive materials. In the runtime the same rule applies by design: glow lights surfaces only through the shared glow-field uniform block (nearest 32 emitters), never per-mesh.
2. **Glow lights are shadowless, soft and nearest-32.** Shadowless point lights with a large soft radius light nearby rock and sand without noise.
3. **Form comes from a side key light**, not from the downwelling light alone: a cool key from the right and front, a violet rim, and faint shadowless fills.
4. **Terrain needs continuous normals** from the global height function, or chunk edges show up as lines under any nearby light.

### Owner decisions after the first Phase 4 renders
1. **One continuous descent, no cuts.** The site is a single world. Everything is stacked along the descent path in one manifest, and only the camera, lighting and copy change.
2. **Darker before the illumination.** The key, rim, fill and ambient light now fall with depth (`key = 0.12 + 5.0*dw`, where `dw` is the downwelling light), so the trench and basin are genuinely dark. The final pulse (p 0.90 to 0.97) raises the key and glow lights, so the illumination is an event and not the baseline.
3. **Bigger hero jellyfish all the way down.** About 50% of screen height through the arrival and the illumination (see §4). It no longer shrinks at the finale.
4. **More lively environment, with other marine life.** The original "jellyfish only" rule is replaced: real deep-sea life is allowed, and the hero stays the brightest and largest subject.

### Marine life added in Phase 4
| Group | Species (all built as GLB, 3 LODs) | Notes |
|---|---|---|
| Other jellyfish | moon jelly (2 variants), crown jelly (deep red with a glowing blue ring), comb jelly (2; eight iridescent cilia rows) | Smaller and dimmer than the hero. Bell pulse data `_RADIAL`. |
| Colonial / drifting | siphonophore (2, 3–5 m, glowing chain), salp chain | `_SWAY` along the chain for the runtime wave. |
| Swimmers | lanternfish (schools of 70–80, photophore row), glass squid (photophores, trailing tentacles) | Schools and swarms are a single record with a count and radius (`f.m = "school"`); the runtime spawns and animates the copies. |
| Swarms | pteropods (sea butterflies), krill clouds (particles, no mesh) | Soft glow specks in the basin. |
| Seabed | glass sponge (3, diamond lattice), crinoid / feather star (2), brittle star (2), anemone (2), urchin, tube-worm cluster (2, red plumes), sea cucumber | About 350 placed on the terrain, concentrated in the trench and basin. |

**Placement rules:** open-water animals are spawned along the whole descent at 7–40 m ahead of the camera and 3.8–24 m to the side. Every candidate is rejected if it comes within 3.4 m of the sight line from the camera to the hero (checked at 101 scroll positions), and nothing hangs inside the grotto roof. Behaviour fields in the manifest (`f`): `drift` velocity, `pulse` period, `swim` speed and wander radius, `school` / `swarm` count and radius. Glow anchors become emitters attached to the instance (`i`), at 0.8× the strength of world emitters.

**Lighting budget:** with all marine life the view-cone estimate stays under 1.3 M triangles. Draw calls are about 31 with one `THREE.BatchedMesh` per family and material, or about 158 with one `InstancedMesh` per asset-LOD. **Phase 5 must use batching** to stay inside the 120 draw-call budget.

5. **The final illumination comes FROM the jellyfish.** The hero must stand out and read as the light source, not the scene flooding. For p 0.90 to 0.97: the overall exposure drops by about 32%; the key, fill and ambient boosts are small (key +0.5, ambient +0.05); world glow lights rise only 30%; the Gate gets a faint backlight (about 4 kW instead of 24 kW) so it reads as a silhouette; and the jellyfish glows about 2.7x harder with a strong, soft point light at its centre (about 9 kW, radius 2.2 m) that lights the floor and nearby reef with natural inverse-square falloff. In the runtime, implement the same hierarchy: the pulse wavefront is centred on the jellyfish (`narrative.PULSE_EVENTS`), brightness is highest near the jelly and falls off with distance, and nothing else in the frame may exceed the jellyfish's brightness.

---

## Phase 5 addendum: the real-time scene

The Three.js site (`src/`) renders the same world, camera path, lighting and hero as the Blender verification frames, driven by `public/world-manifest.json` and `public/narrative.json`.

| Check | Result |
|---|---|
| Console / WebGL errors (all chapters, three tiers, portrait, live scroll) | none |
| Draw calls (scene) | 29-38 (budget 120) |
| Triangles on screen | 0.25 M - 1.11 M (budget 1.5 M) |
| Programs compiled | 19-20 |
| Instances | 2,580 (med) / 3,190 (high, with fish schools) |
| Shipped size | 6.8 MB (JS 186 KB gzip, models 5.4 MB) |
| Frame budget | not measurable here (software rendering): to confirm on real hardware |

**Quality tiers** (`?q=`): high (DPR 2, 36k particles, 32 glow lights, MSAA x4, all shafts), med (DPR 1.5, 16k, 24, MSAA x4), low (DPR 1.25 and 0.8 scale, 6k, 16 glow lights, no bloom, no MSAA). Auto-detection falls back to low on software renderers, med on mobile or <= 4 GB / <= 4 cores.

**Calibration against the Blender references** (mean luminance, three.js / Blender): opening 1.07, descent 1.12, craft 1.15, technology 1.01, arrival 0.70 (deliberately darker), final illumination matched by eye (the jellyfish is the brightest object; halo restrained). A key finding: the pulse rings were originally the dominant light in the middle chapters, so they are now subtle.

**Known gaps to address in later phases:** the jellyfish is a static pose (animation, cursor and travelling pulses are Phase 6); the opening shaft is slightly too bright in portrait; glass sponges read as pale vases; no scroll copy or navigation yet (Phase 7).


## Descent V2 addendum (2026-11-29): "The Shaft"
Supersedes the zone table in section 3 (terraced corridor) wherever they differ. Full spec: `docs/DESCENT_V2.md`. World: one V-canyon (side walls |x| 14-31 m, back wall y 30-46 m, closed behind), floor only at z -100. Terrain profile: `blender/lib/world.py` (`walls`, `floor_z`); placement: `blender/layout/compose_v2.py` (walls = large dark cliff silhouettes, glowing wall gardens, open-water creatures scaled up and kept out of the hero sight line, a cool reef cove with an arch at the back wall); camera path and finale strokes: `blender/layout/narrative.py` (`_PATH`, `PULSE_EVENTS`) and `Narrative.finale()`. Palette rule: no white light; cyan / violet / seafoam with rare amber orbs; coral and fronds are tinted blue-white at runtime; rock albedo x0.4. Finale timeline: land dark at p 0.86, strokes at 0.86 / 0.90 / 0.945, reveal radius 60 / 140 / 300 m.
