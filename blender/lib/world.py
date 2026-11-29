"""World terrain profile shared by the terrain build and the layout/compose step (so placed assets sit exactly on the seabed).

Blender world space, metres: x right, y forward along the descent, z up.  Matches blender/layout/narrative.py CAMERA_KEYS.
Zones along y: grotto mouth + twilight shelf (-10..14), shelf wall (14..30), coral terrace (22..52), basalt trench (52..88),
abyssal basin + the Gate (88..230).
"""
import math
from mathutils import Vector
from common import smooth as ss, fbm, ridged, clamp01

X_MIN, X_MAX, Y_MIN, Y_MAX = -72.0, 72.0, -24.0, 72.0
CHUNK = 24.0
BOTTOM = -100.0

def floor_z(y):
    return BOTTOM                                   # V2 "shaft": no ledge or terrace anywhere; the only floor is the basin at the very bottom

def walls(x, y):
    """V-shaped canyon: side walls (x about 14..30) and a back wall (y about 30..46) rise from the basin to above the surface (z > 0)."""
    h = 0.0
    h += 122.0 * ss(14.0, 31.0, abs(x))
    h += 122.0 * ss(30.0, 46.0, y)
    h += 122.0 * ss(-12.0, -24.0, y)                # closed behind the camera
    return h

def terrain_height(x, y):
    w = walls(x, y); base = floor_z(y) + w
    n = fbm(x * 0.045, y * 0.045, 0.3, 5) * 1.6
    r = ridged(x * 0.08, y * 0.08, 1.7, 4)
    wall_w = min(1.0, w / 10.0)
    h = base + n + r * 1.2 * (0.3 + 1.2 * wall_w)
    h += wall_w * (4.5 * fbm(x * 0.05 + 7.0, y * 0.05, 3.3, 3) + 1.6 * fbm(x * 0.16, y * 0.16 + 5.0, 1.1, 3))      # lumpy, irregular faces (not parallel pleats)
    h += 0.30 * fbm(x * 0.35, y * 0.35, 5.1, 3)                                   # surface roughness
    # sediment ripples on the flats, rock terraces on slopes
    flat = 1.0 - clamp01(wall_w * 1.6)
    h += flat * 0.07 * math.sin((x * 0.9 + 3.0 * fbm(x * 0.05, y * 0.05, 9.0, 2)) * 2.2 + y * 0.3)
    h += wall_w * 0.40 * math.sin(h * 2.2 + 4.0 * fbm(x * 0.1, y * 0.1, 2.2, 3))
    return h

def terrain_color(x, y, h, nz, cav):
    """Albedo: pale sediment on flats, dark layered rock on slopes, darker in crevices."""
    from common import SAND, SILT, ROCK_MID, ROCK_DARK, lerp3
    flat = smooth_ = clamp01((nz - 0.55) / 0.35)
    sed = lerp3(SILT, SAND, 0.5 + 0.5 * fbm(x * 0.08, y * 0.08, 4.4, 2))
    rock = lerp3(ROCK_DARK, ROCK_MID, 0.5 + 0.5 * fbm(x * 0.2, y * 0.2, h * 0.3, 2))
    c = lerp3(rock, sed, smooth_ ** 1.5)
    k = 0.55 + 0.45 * clamp01(cav)
    return tuple(v * k for v in c[:3]) + (0.0,)
