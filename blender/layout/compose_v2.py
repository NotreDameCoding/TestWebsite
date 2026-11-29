"""Descent V2 ("the shaft"): compose the world -> public/world-manifest.json.   See docs/DESCENT_V2.md.

  blender -b --factory-startup -P blender/layout/compose_v2.py -- --out public/world-manifest.json

One vertical V-canyon: no floor until the basin at z = -100.  Rock walls (left, right, back) carry big dark silhouettes and sparse glowing corals;
the open water holds colourful creatures (scaled up and brought nearer so they read as animals, never in the camera-hero sight line);
the basin is a dense, cool, glowing reef cove (the "final environment", after the owner's reference).  Reuses the placement helpers of compose.py.
"""
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import compose as C
from compose import *            # INST, EMIT, rng, add, pick, coral_any, flora_any, benthos_any, add_pelagic, hero_keepout, lod_info ...
import narrative as N

ZN = lambda z: 0 if z > -8 else 1 if z > -30 else 2 if z > -55 else 3 if z > -80 else 4 if z > -96 else 5

def wall_point(side=None, back=False, z_lo=-98, z_hi=-4):
    """A point on the canyon wall at a random depth (solve x or y so that the terrain surface is at the wanted z)."""
    zt = rng.uniform(z_lo, z_hi)
    for _ in range(40):
        if back: x, y = rng.uniform(-30, 30), rng.uniform(29, 47)
        else: s = side if side else rng.choice([-1, 1]); x, y = s * rng.uniform(13.5, 31), rng.uniform(-9, 46)
        z = terrain_height(x, y)
        if abs(z - zt) < 7: return x, y, z
    return x, y, z

def build():
    # ---- surface: the grotto mouth (framing silhouettes + hanging branches). No lip, no floor.
    for a, p, spin in [("grotto_roof_a", (0.5, -1.0, 4.6), 0.0), ("grotto_wall_a", (-7.5, 1.0, -1.0), 0.7), ("grotto_wall_b", (10.5, -1.5, 0.5), 2.2),
                       ("grotto_roof_b", (0.5, -9.0, 5.6), 1.0), ("grotto_wall_c", (-9.0, -7.0, 0.5), 2.0)]:
        q = Quaternion((0, 0, 1), spin); INST.append(dict(a=a, p=list(p), q=[round(q.x, 4), round(q.y, 4), round(q.z, 4), round(q.w, 4)], s=1.0, z=0))
    for i in range(18):
        add(pick("hang", 4), rng.uniform(-9.5, 9.5), rng.uniform(-6.0, 2.5), z=rng.uniform(2.2, 3.4), scale=rng.uniform(0.8, 1.6), align=0.0, zone=0, check=False)
    # ---- the walls: big dark rock silhouettes down the whole shaft (left, right, back)
    for k in range(115):
        x, y, z = wall_point(); a = pick("cliff", 6)
        add(a, x, y, z=z + rng.uniform(-0.8, 1.2), scale=rng.uniform(3.2, 8.5), align=0.92, zone=ZN(z), sink=0.15, check=False)
    for k in range(85):
        x, y, z = wall_point(back=True); a = pick("cliff", 6)
        add(a, x, y, z=z + rng.uniform(-0.8, 1.2), scale=rng.uniform(4.0, 9.5), align=0.92, zone=ZN(z), sink=0.15, check=False)
    for k in range(70):
        x, y, z = wall_point(); add(pick("boulder", 6), x, y, z=z, scale=rng.uniform(1.5, 4.0), align=0.85, zone=ZN(z), check=False)
    # ---- glowing wall gardens (blue-white branching corals, tube corals, fronds): shaped light, spread down the whole fall
    for c in range(78):
        back = rng.random() < 0.35; x0, y0, z0 = wall_point(back=back, z_lo=-97, z_hi=-5)
        for _ in range(rng.randint(3, 8)):
            x, y = x0 + rng.gauss(0, 1.6), y0 + rng.gauss(0, 1.6); z = terrain_height(x, y)
            a, s = coral_any() if rng.random() < 0.6 else flora_any(0.3)
            add(a, x, y, z=z, scale=s * rng.uniform(1.0, 1.5), align=0.9, zone=ZN(z), sink=0.05, check=False)
    # ---- the basin: a wide, cool, glowing cove (the final environment). The landing spot (x 0, y 4) stays clear.
    def clear(x, y): return (x * x + (y - 4.0) ** 2) < 3.6 ** 2
    def garden(cx, cy, n, spread, big=1.0):
        for _ in range(n):
            x, y = cx + rng.gauss(0, spread), cy + rng.gauss(0, spread * 1.1)
            if clear(x, y) or abs(x) > 27 or y > 40 or y < -9: continue
            t = rng.random()
            if t < 0.46: a, s = coral_any(); s *= big
            elif t < 0.66: a, s = pick("flora_frond", 4), rng.uniform(1.2, 2.2) * big
            elif t < 0.82: a, s = pick("flora_bulb", 3), rng.uniform(1.0, 1.9) * big
            elif t < 0.92: a, s = pick("flora_feather", 2), rng.uniform(1.1, 1.8) * big
            else: a, s = pick("flora_pod", 2), rng.uniform(1.0, 2.2) * big
            add(a, x, y, scale=s, zone=5)
    for _ in range(46):
        side = rng.choice([-1, 1]); garden(side * rng.uniform(5.5, 21), rng.uniform(-4, 38), rng.randint(9, 18), rng.uniform(1.8, 3.6))
    for sx in (-1, 1):                                                        # a dense reef on each side of the landing, like the reference's foreground corals
        for _ in range(3): garden(sx * rng.uniform(6, 11), rng.uniform(0, 12), 22, 3.0, 1.25)
    for _ in range(80):                                                       # basin boulders / outcrops (dark silhouettes)
        x, y = rng.uniform(-27, 27), rng.uniform(-8, 40)
        if clear(x, y): continue
        add(pick("boulder", 6), x, y, scale=rng.uniform(1.0, 4.2), zone=5)
    for _ in range(26):                                                       # basalt columns + tall spires framing the cove
        x, y = rng.choice([-1, 1]) * rng.uniform(9, 26), rng.uniform(-6, 38)
        if clear(x, y): continue
        if rng.random() < 0.55: add(pick("column", 5), x, y, scale=rng.uniform(0.9, 1.9), align=0.2, zone=5, sink=0.5)
        else: add(pick("spire", 4), x, y, scale=rng.uniform(5, 10), align=0.0, zone=5, sink=0.4, check=False)
    gz = terrain_height(0, 30) - 3.5; INST.append(dict(a="gate", p=[0.0, 30.0, round(gz, 3)], q=[0, 0, 0, 1], s=1.0, z=5))   # an ancient arch against the back wall, revealed last
    n = 0
    while n < 170:                                                            # benthic life on the floor
        x, y = rng.uniform(-26, 26), rng.uniform(-8, 40)
        if clear(x, y): continue
        a, sc = benthos_any(5)
        if add(a, x, y, scale=sc * 1.2, align=0.5, zone=5, sink=0.03): n += 1

def water_point(p_lo, p_hi, d, lat, v):
    for _ in range(60):
        p = rng.uniform(p_lo, p_hi); cam, tgt = N.camera_at(p); cam, tgt = Vector(cam), Vector(tgt); f = (tgt - cam).normalized(); r = f.cross(Vector((0, 0, 1))).normalized()
        q = cam + f * rng.uniform(*d) + r * (rng.choice([-1, 1]) * rng.uniform(*lat)) + Vector((0, 0, rng.uniform(*v)))
        if abs(q.x) > 11.5 or q.y > 26 or q.y < -8 or q.z < terrain_height(q.x, q.y) + 3.0: continue      # stay inside the shaft, off the walls and floor
        if q.z > -4 and q.y < 8: continue                                                               # stay out from under the grotto roof
        if C.clear_of_hero(q, 3.6): return q, ZN(q.z)
    return None, 0

def spawn(prefix, nvar, p_lo, p_hi, count, d, lat, v, sc, mode="drift", extra=None):
    for _ in range(count):
        q, z = water_point(p_lo, p_hi, d, lat, v)
        if q is None: continue
        a = f"{prefix}_{'abcdef'[rng.randrange(nvar)]}" if nvar else prefix
        f = {"m": mode, "v": [round(rng.uniform(-1, 1) * 0.08, 3), round(rng.uniform(-1, 1) * 0.08, 3), round(rng.uniform(-1, 1) * 0.03, 3)], "ph": round(rng.uniform(0, 6.28), 2)}
        if prefix in ("moon", "crown", "salp"): f["pulse"] = round(rng.uniform(1.6, 4.4), 2)
        if prefix == "squid": f.update(m="swim", spd=round(rng.uniform(0.35, 0.7), 2), wander=14)
        if extra: f.update(extra)
        add_pelagic(a, q, rng.uniform(0, 6.283), rng.uniform(*sc), z, f)

def life():
    C.KEEP = C.hero_keepout()
    bands = [(0.02, 0.2), (0.2, 0.4), (0.4, 0.6), (0.6, 0.8), (0.8, 0.9)]
    for lo, hi in bands:                                                      # near group: close enough to read as animals; smaller than the hero
        spawn("comb", 2, lo, hi, 6, (5.5, 11), (3.6, 7.5), (-3, 4), (1.7, 2.8)); spawn("moon", 2, lo, hi, 4, (6, 12), (3.8, 8), (-3, 4), (1.3, 2.0))
        spawn("crown", 1, lo, hi, 4, (6, 12), (3.8, 8), (-3, 4), (1.3, 2.0)); spawn("siphono", 2, lo, hi, 2, (8, 15), (4.5, 9), (-2, 5), (1.0, 1.6))
        spawn("salp", 1, lo, hi, 2, (7, 13), (4, 8), (-3, 4), (1.2, 2.0)); spawn("squid", 1, lo, hi, 1, (9, 16), (5, 9), (-2, 4), (1.2, 2.0))
    for lo, hi in bands:                                                      # far group: depth and scale
        spawn("comb", 2, lo, hi, 6, (12, 26), (4.5, 10), (-6, 8), (1.6, 2.8)); spawn("crown", 1, lo, hi, 4, (12, 26), (4.5, 10), (-6, 8), (1.2, 2.0))
        spawn("moon", 2, lo, hi, 3, (12, 26), (4.5, 10), (-6, 8), (1.2, 2.0)); spawn("siphono", 2, lo, hi, 2, (14, 30), (5, 10), (-4, 8), (0.9, 1.4))
    # a few around the landing (visible only once the cove is revealed)
    spawn("comb", 2, 0.86, 1.0, 8, (6, 18), (4, 10), (-2, 6), (1.7, 2.8)); spawn("crown", 1, 0.86, 1.0, 6, (6, 18), (4, 10), (-2, 6), (1.3, 2.0)); spawn("moon", 2, 0.86, 1.0, 5, (6, 18), (4, 10), (-2, 6), (1.3, 2.0))
    spawn("siphono", 2, 0.86, 1.0, 4, (10, 22), (5, 10), (-1, 6), (1.0, 1.6))

LOD = json.load(open(os.path.join(HERE, "../../.build/world-manifest.v1.json")))["lod"]
COOL = [("cyan", 0.52), ("violet", 0.20), ("seafoam", 0.16), ("amber", 0.04), ("rose", 0.03), ("orange", 0.05)]
def recolour():
    """No white / warm-uniform light: cool palette (cyan, violet, seafoam) with rare amber orbs, like the reference."""
    for e in EMIT:
        t = rng.random(); acc = 0
        for name, w in COOL:
            acc += w
            if t <= acc: e["c"] = name; break

if __name__ == "__main__":
    build(); life(); recolour()
    tm = json.load(open(os.path.join(HERE, "../../.build/raw/terrain.meta.json")))
    used = sorted(set(i["a"] for i in INST))
    out = dict(version=2, units="m", conversion="three = (x, z, -y); quaternion (x,y,z,w) -> (x, z, -y, w)", seed=C.SEED, zones=ZONES,
               camera=dict(fov=N.VERTICAL_FOV_DEG, keys=[[k[0], list(k[1]), list(k[2])] for k in N.CAMERA_KEYS]),
               terrain=dict(file="models/terrain.glb", chunk=tm["chunk"], x_min=tm["x_min"], y_min=tm["y_min"], nx=tm["nx"], ny=tm["ny"], lod_cells=tm["lod_cells"],
                            chunks={k: dict(min=v["min"], max=v["max"]) for k, v in tm["chunks"].items()}),
               lod=dict(LOD, near=20, far=60, scale_k=0.12),
               assets={k: v for k, v in lod_info().items() if k in used}, instances=INST, emitters=EMIT)
    path = arg("--out", "public/world-manifest.json"); os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True); json.dump(out, open(path, "w"), separators=(",", ":"))
    cnt = {}; [cnt.__setitem__(i["a"].rsplit("_", 1)[0], cnt.get(i["a"].rsplit("_", 1)[0], 0) + 1) for i in INST]
    print("COMPOSE_V2", len(INST), "instances", len(EMIT), "emitters", os.path.getsize(path) // 1024, "KB", cnt)
