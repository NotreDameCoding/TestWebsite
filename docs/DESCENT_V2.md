# Descent V2 — "The Shaft": refined directive

This is the owner's rough brief, rewritten as a precise, buildable spec. It supersedes the terraced-descent world of Phases 2-5 wherever they differ.
Rough brief: *"Redo the entire environment; the jellyfish only goes down, little to no horizontal travel in Z, slight movement in X, no floor until the bottom; at the bottom it is un-illuminated, then a little more scrolling illuminates the environment; it should feel like it travels down fast; pulse 1.7x faster; each pulse gives off a bit of light; a cool pulse-driven illumination at the bottom; more detailed, more bioluminescent, closer to the reference jellyfish; a cooler final environment like the reference background; luminescence along the way must not be plain white specks."*

## 1. Space and path
- **One vertical shaft** (a V-canyon open to the surface). Blender space: x right, y forward, z up. The camera and hero travel along **-z** (down) about 90 m. Forward travel (y) is limited to ~4 m, lateral travel (x) to a slow +-3 m sway. No seabed, ledge or terrace exists between the surface and the bottom: below the hero is open, dark water.
- The shaft is bounded by tall rock walls left and right (x about +-14 to 30 m, V-shaped, open at the top) and a back wall ahead (y about 30-46 m). The back wall is what the viewer sees moving upward as they descend, so the speed of the fall is readable from the rock face (parallax), not from a floor.
- The **basin floor exists only at the bottom** (z about -100): a wide, calm, glowing reef cove, the "final environment".

## 2. Scroll timeline (progress p)
| p | state |
|---|---|
| 0.00-0.05 | suspended at the grotto mouth (surface), pulsing, lit by the shafts of light |
| 0.05-0.80 | the descent: accelerates, then falls fast, light fades with depth |
| 0.80-0.86 | decelerates and lands near the floor, **not illuminated** (only its own light) |
| 0.86-0.97 | illumination: three bell strokes, each sends a light ring through the world; the world is revealed in three surges (near, mid, far) |
| 0.97-1.00 | final rest, copy and contact |

Everything is still a pure function of p (plus time), so reverse scrolling un-reveals the world.

## 3. Motion
- Native scroll stays the source of intent; velocity, acceleration and direction still drive lag, lean and follow-through (iteration 3 architecture unchanged).
- **Fast fall cues**: the camera covers the path quickly, appendages trail upward strongly, marine snow is stretched into short streaks along the fall, wall features stream past.
- **Pulse rate x1.7** (period 3.4 s -> 2.0 s). **Each pulse emits a little light** (hero light swells on the power stroke and lights the nearest wall/creatures).
- Illumination choreography: strokes at p 0.86 / 0.90 / 0.945; each stroke is a deep bell contraction, a flash from the hero, an expanding ring and a step in the reveal radius (60 m, 140 m, 300 m).

## 4. Luminescence rules
- No luminous thing may read as a plain white dot. Every light source has **a colour** (cyan, violet, seafoam; amber only rarely), **a form** (coral branch, comb jelly, siphonophore, frond) and, where it is bright, a soft coloured halo.
- Marine snow is dim blue-grey; only a few large, soft, coloured orbs (amber/cyan bokeh like the reference) appear.
- Creatures are scaled up and brought nearer (but never in the camera-hero sight line, never larger or brighter than the hero) so they read as animals.

## 5. Final environment (reference background)
Dark framing silhouettes (rock arches, branches), a V-canyon, blue-white branching corals with glowing tips, speckled cool bioluminescence, soft light shafts from far above, a few amber orbs. Cool palette (navy, midnight, cyan); the corals are tinted blue-white at runtime.

## 6. Hero (reference jellyfish)
Teal crown with green/pink/orange speckled photophores, flared pale brim with a frayed fringe, a **glowing beaded orange band** at the margin, a **glittering orange-pink beaded mass** under the bell, lacy blue-violet oral arms with orange beads, long thin tentacles with light pulses running down them. Added through procedural glitter/ribs/bead shading and travelling light pulses on the existing 80k-triangle model.

## 7. Acceptance
Hero only moves down (plus slight x); no floor visible before the bottom; the hero lands dark; the three-stroke illumination reads as the jelly lighting its world; the fall feels fast; pulses are 1.7x faster; no white-speck luminescence; the bottom looks like the reference; budgets hold (draw calls under 120, triangles under 1.5 M); no console errors; scroll test passes.
