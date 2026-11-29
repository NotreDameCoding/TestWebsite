"""Narrative + camera source of truth (Phase 2).

Pure Python (no bpy) so it can be imported by Blender scripts AND exported to JSON
for the runtime camera rig. Coordinates are Blender world space:
  x = right, y = forward (deeper into the descent), z = up.  1 unit = 1 m.
Runtime (three.js, Y-up) converts with (x, y, z)_blender -> (x, z, -y)_three.

Scroll progress p in [0, 1] drives everything. Camera keys are sampled with a
centripetal Catmull-Rom through CAMERA_KEYS; the jellyfish is placed in
*camera-relative* terms (an NDC screen slot + distance) so framing rules hold by
construction, then drift/cursor offsets are added at runtime.
"""

VERTICAL_FOV_DEG = 40.0          # desktop; portrait widens to ~52 (see VISUAL_ARCHITECTURE)
BELL_DIAMETER_M = 1.1          # owner: slightly wider than the 2.2:1 start (~2.4:1)

# --- Chapters ---------------------------------------------------------------
# p_range: share of total scroll. Copy sits in the text slot while the chapter
# "rests" (rest_p); camera travel happens mostly between rests.
CHAPTERS = [
    dict(id="opening", title="Opening", p_range=(0.00, 0.14), rest_p=0.03,
         zone="twilight-shelf", depth_label_m=200,
         text_slot="left", copy=["Quality you can feel.", "Websites that move like they’re alive."]),
    dict(id="descent", title="Descent", p_range=(0.14, 0.32), rest_p=0.24,
         zone="shelf-wall", depth_label_m=650,
         text_slot=None, copy=[]),
    dict(id="craft", title="Craft", p_range=(0.32, 0.54), rest_p=0.43,
         zone="coral-terrace", depth_label_m=1100,
         text_slot="right", copy=["Effects you’ll find nowhere else.", "Not a template. Not a plugin. Built by hand."]),
    dict(id="technology", title="Technology", p_range=(0.54, 0.76), rest_p=0.64,
         zone="basalt-trench", depth_label_m=2300,
         text_slot="left", copy=["60 frames a second.", "Custom shaders. Real 3D objects. Runs in your browser."]),
    dict(id="contact", title="Contact", p_range=(0.76, 1.00), rest_p=0.97,
         zone="abyssal-basin", depth_label_m=4000,
         text_slot="bottom-center", copy=["Got something ambitious in mind?", "You made it to the bottom. Let’s talk."]),
]

# --- Camera keys ------------------------------------------------------------
# Iteration 3 (owner: "predominantly vertical and lateral, forward minimal"): the path is authored as (p, x, y, z, yaw, pitch) and
# converted to (position, look target).  The camera DROPS where the seabed drops (cliffs at y 14-22, 51-60, 83-93), SWAYS sideways across
# the terraces, and looks off-axis (yaw +-10-25 deg) so the unavoidable forward travel reads as lateral drift past the canyon walls instead of a
# tunnel ride.  Uniform Catmull-Rom (no per-key easing, which made the speed pulse); chapter rests are explicit duplicate keys.
# Clearance (camera and hero >= 6 m above the seabed, incl. look-ahead) is checked by tools/path_clearance.py.
import math as _m
def _key(p, x, y, z, yaw, pitch, reach=12.0):
    cy, sy, cp, sp = _m.cos(_m.radians(yaw)), _m.sin(_m.radians(yaw)), _m.cos(_m.radians(pitch)), _m.sin(_m.radians(pitch))
    return (p, (x, y, z), (round(x + reach * sy * cp, 2), round(y + reach * cy * cp, 2), round(z + reach * sp, 2)))

_PATH = [
    # V2 "shaft": the path is a fall (-z) with a slow +-3 m sway in x and ~7 m of forward drift in y.  No floor exists before the basin (z -100).
    # p      x     y      z     yaw  pitch
    (0.000,  0.0,  -3.0,  -1.8,   6,   7),    # suspended at the grotto mouth
    (0.050,  0.4,  -2.6,  -2.2,   8,   5),    # (hold)
    (0.120, -0.6,  -1.8,  -9.0,   4,  -3),    # it commits and begins to fall
    (0.220, -1.8,  -1.0, -26.0,  -4,  -6),    # falling fast
    (0.340, -2.8,  -0.2, -47.0,  -8,  -5),
    (0.460, -1.2,   0.6, -64.0,  -2,  -5),
    (0.580,  1.6,   1.4, -77.0,   6,  -4),
    (0.700,  2.6,   2.2, -85.5,   8,  -4),
    (0.800,  1.2,   3.0, -90.5,   3,  -6),    # decelerating
    (0.860,  0.2,   3.6, -92.2,   0, -11),    # landed, un-illuminated
    (0.970,  0.0,   4.0, -92.6,   0, -14),
    (1.000,  0.0,   4.0, -92.6,   0, -14),
]
CAMERA_KEYS = [_key(*k) for k in _PATH]

# --- Jellyfish framing --------------------------------------------------------
# (p, ndc_x, ndc_y, distance_m). ndc in [-1, 1] of the 16:9 frame, measured at
# the bell. Rules: whole organism (bell + ~2 m of strands) on screen (bell ndc_y 0.15-0.45 at
# these distances); camera never below the bell looking up into it.
JELLY_KEYS = [
    # V2: stays big and central, sways gently in x (slight, S-shaped), sinks a little lower in frame while falling (the camera trails it), lands high for the finale.
    (0.00, 0.30, 0.38, 4.6), (0.05, 0.30, 0.38, 4.6), (0.14, 0.12, 0.22, 5.0), (0.26, -0.16, 0.10, 5.2), (0.38, -0.28, 0.06, 5.2),
    (0.50, 0.04, 0.08, 5.2), (0.62, 0.26, 0.08, 5.2), (0.74, 0.10, 0.14, 5.3), (0.82, -0.04, 0.30, 5.4), (0.88, 0.00, 0.44, 5.5),
    (0.97, 0.00, 0.50, 5.5), (1.00, 0.00, 0.50, 5.5),
]

# Portrait (< 0.8 aspect) override: jellyfish centred high, copy in lower third.
PORTRAIT_JELLY_NDC = (0.0, 0.40)

# --- Light per chapter --------------------------------------------------------
# downwell = surface light strength (relative), fog = colour + visibility.
LIGHT_KEYS = [
    # p,    downwell, fog_hex,   visibility_m, exposure     (surface light fades fast with depth; the hero lands in the dark)
    (0.00, 1.00, "#0A2140", 70.0, 1.00),
    (0.20, 0.45, "#081B36", 62.0, 1.00),
    (0.40, 0.12, "#06152B", 55.0, 1.05),
    (0.60, 0.02, "#040E1F", 48.0, 1.30),
    (0.80, 0.00, "#020812", 60.0, 1.10),
    (1.00, 0.00, "#020812", 90.0, 1.15),
]

# Spatial light pulses (scroll-triggered; ambient pulses are time-based at runtime)
PULSE_EVENTS = [
    # the three illumination strokes (the bell contracts at each; see Narrative.finale in src/narrative/narrative.ts)
    dict(p=0.860, speed_mps=14.0, max_radius_m=60.0, color="#7DF9F0", strength=0.6),
    dict(p=0.900, speed_mps=14.0, max_radius_m=140.0, color="#8FE8FF", strength=0.8),
    dict(p=0.945, speed_mps=14.0, max_radius_m=300.0, color="#A6FFF4", strength=1.0, finale=True),
]


def _lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def _catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return tuple(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (-a + 3 * b - 3 * c + d) * t3)
                 for a, b, c, d in zip(p0, p1, p2, p3))


def _sample(keys, idx, p):
    ps = [k[0] for k in keys]
    p = max(ps[0], min(ps[-1], p))
    i = max(0, min(len(keys) - 2, next((j for j in range(len(ps) - 1) if ps[j] <= p <= ps[j + 1]), len(ps) - 2)))
    t = (p - ps[i]) / max(1e-9, ps[i + 1] - ps[i])
    g = lambda j: keys[max(0, min(len(keys) - 1, j))][idx]
    return _catmull(g(i - 1), g(i), g(i + 1), g(i + 2), t)


def camera_at(p):
    """Return (position, target) at scroll progress p."""
    return _sample(CAMERA_KEYS, 1, p), _sample(CAMERA_KEYS, 2, p)


def jelly_frame_at(p):
    """Return (ndc_x, ndc_y, distance) at p (Catmull-Rom through JELLY_KEYS: continuous velocity)."""
    ps = [k[0] for k in JELLY_KEYS]
    p = max(ps[0], min(ps[-1], p))
    i = next((j for j in range(len(ps) - 1) if ps[j] <= p <= ps[j + 1]), len(ps) - 2)
    t = (p - ps[i]) / max(1e-9, ps[i + 1] - ps[i])
    g = lambda j: JELLY_KEYS[max(0, min(len(JELLY_KEYS) - 1, j))][1:]
    return _catmull(g(i - 1), g(i), g(i + 1), g(i + 2), t)


def to_json():
    import json
    return json.dumps(dict(fov=VERTICAL_FOV_DEG, chapters=CHAPTERS, camera=CAMERA_KEYS,
                           jelly=JELLY_KEYS, portrait_jelly_ndc=PORTRAIT_JELLY_NDC,
                           light=LIGHT_KEYS, pulses=PULSE_EVENTS), indent=1)
