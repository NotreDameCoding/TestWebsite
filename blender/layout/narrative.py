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
# (p, camera position, look target). Authored against the terrain profile in
# blockout.py: the camera stays 8-14 m above the local floor.
# Refined directive: keys at 0.14-0.88 were lifted (5-16 m) so the camera clears the shelf/trench cliffs (it previously clipped into terrain around p 0.19, 0.5-0.6, 0.75-0.85; found by the full-descent preview).
CAMERA_KEYS = [
    (0.00, (0.0,   -3.0,   0.0), (0.6,  10.0,  -2.0)),
    (0.03, (0.0,   -1.5,  -0.4), (0.6,  12.0,  -2.8)),
    (0.14, (0.6,    8.0,    2.1), (0.0,   19.0,   -3.9)),
    (0.24, (-2.5,   17.0,   -4.9), (-1.0,   28.0,  -10.9)),
    (0.34, (0.5,   26.0,  -26.9), (-0.5,   38.0,  -33.9)),
    (0.43, (2.0,   33.0,  -33.4), (-1.0,   45.0,  -37.4)),
    (0.54, (0.0,   47.0,  -35.9), (0.0,   58.0,  -44.9)),
    (0.64, (-1.5,   61.0,  -49.5), (0.5,   73.0,  -54.5)),
    (0.76, (0.0,   76.0,  -65.7), (0.0,   88.0,  -77.7)),
    (0.88, (0.0,   90.0,  -72.5), (0.0,  103.0,  -76.0)),
    (0.97, (0.0,   94.0, -90.0), (0.0, 110.0, -93.5)),
    (1.00, (0.0,   93.0, -89.5), (0.0, 110.0, -93.0)),
]

# --- Jellyfish framing --------------------------------------------------------
# (p, ndc_x, ndc_y, distance_m). ndc in [-1, 1] of the 16:9 frame, measured at
# the bell. Rules: whole organism (bell + ~2 m of strands) on screen (bell ndc_y 0.15-0.45 at
# these distances); camera never below the bell looking up into it.
JELLY_KEYS = [
    # Refined directive (owner): a majestic descent. The hero stays LARGE and dominant but is no longer pinned to one slot:
    #   0.00-0.05 initial suspension (high, right of the opening copy) -> 0.05-0.30 initiation + sustained descent (it sinks lower
    #   on screen and sways left in a slow S-curve, a little farther back so the whole organism stays in frame) -> 0.30-0.80
    #   it weaves right/left around the copy slots -> 0.80-0.97 it decelerates and rises into the high final suspension (ndc y 0.5,
    #   tentacle tips clear the bottom copy).  Interpolated with Catmull-Rom (no stop-and-go at keys).  Never straight down.
    (0.00, 0.32, 0.40, 4.6),
    (0.05, 0.32, 0.40, 4.6),
    (0.11, 0.22, 0.33, 5.0),
    (0.18, 0.02, 0.17, 5.6),
    (0.26, -0.20, 0.06, 6.0),
    (0.34, -0.30, 0.04, 6.0),
    (0.43, -0.34, 0.10, 5.6),
    (0.52, -0.12, 0.12, 5.8),
    (0.60, 0.18, 0.10, 5.9),
    (0.66, 0.30, 0.12, 5.6),
    (0.76, 0.15, 0.20, 5.6),
    (0.86, 0.04, 0.34, 5.5),
    (0.93, 0.00, 0.46, 5.5),
    (0.97, 0.00, 0.50, 5.5),
    (1.00, 0.00, 0.50, 5.5),
]

# Portrait (< 0.8 aspect) override: jellyfish centred high, copy in lower third.
PORTRAIT_JELLY_NDC = (0.0, 0.40)

# --- Light per chapter --------------------------------------------------------
# downwell = surface light strength (relative), fog = colour + visibility.
LIGHT_KEYS = [
    # p,    downwell, fog_hex,   visibility_m, exposure
    (0.00, 1.00, "#0A2140", 70.0, 1.00),
    (0.24, 0.55, "#081B36", 62.0, 1.00),
    (0.43, 0.22, "#06152B", 55.0, 1.05),
    (0.64, 0.06, "#040E1F", 48.0, 1.30),
    (0.88, 0.00, "#020812", 60.0, 1.10),
    (1.00, 0.00, "#020812", 90.0, 1.15),   # final pulse lifts visibility for the reveal
]

# Spatial light pulses (scroll-triggered; ambient pulses are time-based at runtime)
PULSE_EVENTS = [
    dict(p=0.40, speed_mps=7.0, max_radius_m=30.0, color="#7DF9F0", strength=0.8),
    dict(p=0.62, speed_mps=8.0, max_radius_m=35.0, color="#7DF9F0", strength=0.7),
    dict(p=0.93, speed_mps=14.0, max_radius_m=140.0, color="#A6FFF4", strength=1.0, finale=True),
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
    t = t * t * (3 - 2 * t)  # ease between keys so rests are calm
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
