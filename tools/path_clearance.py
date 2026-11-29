"""Run in Blender (needs the terrain noise): blender -b --factory-startup -P tools/path_clearance.py
Checks the camera AND the hero (camera-relative slot + 2.2 m of tentacles) against the seabed along the whole path, incl. 6 m look-ahead.
Prints the worst margins; exit text FAIL if any < MIN."""
import sys, math
sys.path.insert(0, 'blender/lib'); sys.path.insert(0, 'blender/layout')
from world import terrain_height
import narrative as n
MIN_C, MIN_J = 4.0, 2.0
def jelly_pos(p, cp, ct):
    nx, ny, d = n.jelly_frame_at(p)
    f = [ct[i] - cp[i] for i in range(3)]; L = math.sqrt(sum(v * v for v in f)); f = [v / L for v in f]
    r = [f[1], -f[0], 0.0]; rl = math.hypot(r[0], r[1]); r = [r[0] / rl, r[1] / rl, 0.0]       # right = f x up(z)
    u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
    hh = d * math.tan(math.radians(n.VERTICAL_FOV_DEG / 2)); hw = hh * 16 / 9
    return [cp[i] + f[i] * d + r[i] * nx * hw + u[i] * ny * hh for i in range(3)]
worst_c = (1e9, 0); worst_j = (1e9, 0); rows = []
for i in range(0, 401):
    p = i / 400; cp, ct = n.camera_at(p)
    mc = min(cp[2] - terrain_height(cp[0] + dx, cp[1] + dy) for dx in (-2, 0, 2) for dy in (-2, 0, 3, 6))
    jp = jelly_pos(p, cp, ct)
    mj = min(jp[2] - 2.2 - terrain_height(jp[0] + dx, jp[1] + dy) for dx in (-1.5, 0, 1.5) for dy in (-1.5, 0, 1.5))
    if mc < worst_c[0]: worst_c = (mc, p)
    if mj < worst_j[0]: worst_j = (mj, p)
    if i % 20 == 0: rows.append(f"p={p:.2f} cam=({cp[0]:.1f},{cp[1]:.1f},{cp[2]:.1f}) camMargin={mc:.1f} jelly=({jp[0]:.1f},{jp[1]:.1f},{jp[2]:.1f}) jellyMargin={mj:.1f}")
print("\n".join("ROW " + r for r in rows))
print(f"WORST camera {worst_c[0]:.1f} m at p={worst_c[1]:.3f}; hero(+tentacles) {worst_j[0]:.1f} m at p={worst_j[1]:.3f}")
print("RESULT", "PASS" if worst_c[0] >= MIN_C and worst_j[0] >= MIN_J else "FAIL")
