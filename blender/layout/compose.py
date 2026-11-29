"""Phase 4: compose the world -> public/world-manifest.json  (run in Blender: needs mathutils noise for exact terrain heights).

Places every asset along the descent (zones from docs/VISUAL_ARCHITECTURE.md) on the true seabed surface, aligned to slopes,
clear of the camera corridor, with min-separation so nothing interpenetrates.  Emitters come from each asset's anchors.

Manifest (Blender world space; runtime converts (x,y,z) -> three (x, z, -y), quaternion (x,y,z,w) -> (x, z, -y, w)):
  assets:    id -> {file, lods:{n:tris}, radius}
  terrain:   chunk grid + files
  instances: [{a:asset id, p:[x,y,z], q:[x,y,z,w], s:scale, z:zone}]
  emitters:  [{p, c:colour, r:radius, s:strength, hz:pulse rate, z:zone}]

  blender -b --factory-startup -P blender/layout/compose.py -- --out public/world-manifest.json
"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../lib")); sys.path.insert(0, HERE)
from common import *
from world import *
import narrative as N
from mathutils import Quaternion

SEED = 8081
rng = random.Random(SEED)
ZONES = ["grotto", "twilight-shelf", "shelf-wall", "coral-terrace", "basalt-trench", "abyssal-basin"]
RAD = {"boulder": 1.0, "cliff_ledge": 1.9, "cliff_block": 1.6, "column": 1.1, "coral_branch": 0.7, "coral_fan": 0.9, "coral_mound": 0.8, "coral_tube": 0.4,
       "flora_frond": 0.3, "flora_bulb": 0.3, "flora_feather": 0.2, "flora_pod": 0.25, "spire": 0.9,
       "sponge": 0.35, "crinoid": 0.3, "brittle": 0.2, "anemone": 0.2, "urchin": 0.15, "tubeworm": 0.25, "cucumber": 0.2}
ANCHORS = {}
for fam in ("coral", "flora", "fauna", "benthos"):
    p = os.path.join(HERE, f"../../.build/raw/{fam}.meta.json")
    if os.path.exists(p): ANCHORS.update(json.load(open(p))["anchors"])

INST, EMIT = [], []
GRID = {}
def path_x(y):
    ks = N.CAMERA_KEYS
    for a, b in zip(ks, ks[1:]):
        if a[1][1] <= y <= b[1][1]:
            t = (y - a[1][1]) / max(1e-6, b[1][1] - a[1][1]); return a[1][0] + (b[1][0] - a[1][0]) * t
    return 0.0
def corridor(x, y, half): return y > -6 and abs(x - path_x(y)) < half

def grid_ok(x, y, r):
    cx, cy = int(x // 3), int(y // 3)
    for i in range(cx - 2, cx + 3):
        for j in range(cy - 2, cy + 3):
            for (ox, oy, orr) in GRID.get((i, j), ()):
                if (x - ox) ** 2 + (y - oy) ** 2 < (r + orr) ** 2 * 0.36: return False
    return True
def grid_add(x, y, r): GRID.setdefault((int(x // 3), int(y // 3)), []).append((x, y, r))

def normal_at(x, y):
    e = 1.2; dx = (terrain_height(x + e, y) - terrain_height(x - e, y)) / (2 * e); dy = (terrain_height(x, y + e) - terrain_height(x, y - e)) / (2 * e)
    return Vector((-dx, -dy, 1.0)).normalized()

PULSES = [0, 0, 0, 0, 0.05, 0.12, 0.2, 0.3]
def add(asset, x, y, z=None, scale=1.0, align=0.5, zone=3, sink=0.1, spin=None, check=True, nrm=None, hz_mul=1.0, em_mul=1.0):
    kind = asset.rsplit("_", 1)[0] if asset.rsplit("_", 1)[-1] in "abcdef" and len(asset.rsplit("_", 1)[-1]) == 1 else asset
    rkey = "cliff_ledge" if asset in ("cliff_a", "cliff_b", "cliff_c") else "cliff_block" if asset.startswith("cliff") else kind
    rad = RAD.get(rkey, 1.0) * scale
    if check and not grid_ok(x, y, rad): return False
    if z is None: z = terrain_height(x, y) - sink * scale
    n = nrm if nrm is not None else normal_at(x, y)
    n = (Vector((0, 0, 1)) * (1 - align) + n * align).normalized()
    q = Vector((0, 0, 1)).rotation_difference(n) @ Quaternion((0, 0, 1), spin if spin is not None else rng.uniform(0, 6.283))
    INST.append(dict(a=asset, p=[round(x, 3), round(y, 3), round(z, 3)], q=[round(q.x, 4), round(q.y, 4), round(q.z, 4), round(q.w, 4)], s=round(scale, 3), z=zone))
    if check: grid_add(x, y, rad)
    for an in ANCHORS.get(asset, []):
        w = Vector((x, y, z)) + q @ (Vector(an["pos"]) * scale)
        EMIT.append(dict(p=[round(c, 3) for c in w], c=an["color"], r=round(an["radius"] * scale, 3), s=round(an["strength"] * em_mul, 1), hz=rng.choice(PULSES) * hz_mul, z=zone))
    return True

def pick(prefix, n): return f"{prefix}_{'abcdef'[rng.randrange(n)]}"
def coral_any():
    t = rng.random()
    if t < 0.36: return pick("coral_branch", 4), rng.uniform(0.9, 1.9)
    if t < 0.56: return pick("coral_fan", 3), rng.uniform(0.9, 1.6)
    if t < 0.76: return pick("coral_mound", 3), rng.uniform(0.9, 2.2)
    return pick("coral_tube", 3), rng.uniform(0.9, 1.8)
def flora_any(bias_bulb=0.4):
    t = rng.random()
    if t < bias_bulb: return pick("flora_bulb", 3), rng.uniform(0.8, 1.4)
    if t < bias_bulb + 0.3: return pick("flora_frond", 4), rng.uniform(0.8, 1.4)
    if t < bias_bulb + 0.45: return pick("flora_feather", 2), rng.uniform(0.9, 1.5)
    return pick("flora_pod", 2), rng.uniform(0.9, 1.6)

def compose():
    # ---------------- zone 0: grotto (fixed, from the Phase 2 storyboards) + lip garden
    fixed = [("grotto_roof_a", (0.5, -1.0, 4.6), 0.0), ("grotto_wall_a", (-7.5, 1.0, -1.0), 0.7), ("grotto_wall_b", (10.5, -1.5, 0.5), 2.2), ("grotto_lip_a", (-2.0, 0.5, -6.8), 0.3),
             ("grotto_roof_b", (0.5, -9.0, 5.6), 1.0), ("grotto_wall_c", (-9.0, -7.0, 0.5), 2.0)]
    for a, p, spin in fixed:
        q = Quaternion((0, 0, 1), spin); INST.append(dict(a=a, p=list(p), q=[round(q.x, 4), round(q.y, 4), round(q.z, 4), round(q.w, 4)], s=1.0, z=0))
    for i in range(16):
        x, y = rng.uniform(-9.5, 9.5), rng.uniform(-6.0, 2.5)
        add(pick("hang", 4), x, y, z=rng.uniform(2.2, 3.4), scale=rng.uniform(0.8, 1.5), align=0.0, zone=0, check=False)
    for k in range(34):                                                       # foreground garden on the lip (bottom-left of the opening frame)
        x, y = rng.uniform(-7.5, -1.5), rng.uniform(-0.8, 2.6)
        a, s = coral_any() if k < 14 else flora_any(0.45)
        add(a, x, y, z=-4.75 + rng.uniform(-0.2, 0.1), scale=s * 0.9, align=0.0, zone=0, sink=0.0)
    # ---------------- zone 1: twilight shelf (outcrops, sparse flora, canyon floor)
    for _ in range(40):
        x, y = rng.uniform(-24, 24), rng.uniform(4, 15)
        if corridor(x, y, 3.0): continue
        add(pick("boulder", 6), x, y, scale=rng.uniform(0.8, 3.0), zone=1)
    for _ in range(26):
        x, y = rng.uniform(-18, 18), rng.uniform(3, 15)
        if corridor(x, y, 3.0): continue
        a, s = flora_any(0.5) if rng.random() < 0.7 else coral_any(); add(a, x, y, scale=s, zone=1)
    # ---------------- zone 2: shelf wall (left cliff face: ledges, blocks, hanging flora)
    for k in range(70):
        y = rng.uniform(13, 52); x = rng.uniform(-15.5, -9.0)
        z = terrain_height(x, y) + rng.uniform(-0.8, 1.5)
        a = pick("cliff", 6); s = rng.uniform(1.4, 3.6) if a in ("cliff_a", "cliff_b", "cliff_c") else rng.uniform(1.2, 3.0)
        add(a, x, y, z=z, scale=s, align=0.9, zone=2, sink=0.15, check=False)
    for k in range(70):
        y = rng.uniform(13, 52); x = rng.uniform(-15.0, -8.6)
        a, s = flora_any(0.45) if rng.random() < 0.8 else coral_any(); add(a, x, y, scale=s, align=0.65, zone=2, sink=0.05, check=False)
    for _ in range(26):
        x, y = rng.uniform(8, 20), rng.uniform(14, 50)
        if corridor(x, y, 4.0): continue
        add(pick("boulder", 6), x, y, scale=rng.uniform(1.0, 3.2), zone=2)
    for _ in range(14):
        x, y = rng.uniform(-9, -3), rng.uniform(14, 50)
        if corridor(x, y, 3.5): continue
        add(pick("boulder", 6), x, y, scale=rng.uniform(0.9, 2.6), zone=2)
    # ---------------- zone 3: coral terrace gardens
    for c in range(14):
        cx, cy = rng.choice([-1, 1]) * rng.uniform(4.5, 15), rng.uniform(24, 54)
        for _ in range(rng.randint(8, 16)):
            x, y = cx + rng.gauss(0, 2.6), cy + rng.gauss(0, 2.6)
            if corridor(x, y, 3.6): continue
            if rng.random() < 0.62: a, s = coral_any()
            else: a, s = flora_any(0.35)
            add(a, x, y, scale=s, zone=3)
    for _ in range(34):
        x, y = rng.uniform(-22, 22), rng.uniform(24, 54)
        if corridor(x, y, 4.0): continue
        add(pick("boulder", 6), x, y, scale=rng.uniform(0.9, 3.0), zone=3)
    # ---------------- zone 4: basalt trench (columns, base pools of light, rare accents)
    placed = 0; tries = 0
    while placed < 38 and tries < 600:
        tries += 1; x, y = rng.uniform(-24, 24), rng.uniform(54, 90)
        if corridor(x, y, 5.5): continue
        if add(pick("column", 5), x, y, scale=rng.uniform(0.9, 1.5), align=0.2, zone=4, sink=0.5): placed += 1
    for _ in range(80):
        x, y = rng.uniform(-24, 24), rng.uniform(54, 90)
        if corridor(x, y, 4.2): continue
        t = rng.random()
        if t < 0.45: add(pick("flora_pod", 2), x, y, scale=rng.uniform(1.0, 2.2), zone=4)
        elif t < 0.7: add(pick("boulder", 6), x, y, scale=rng.uniform(0.8, 3.0), zone=4)
        elif t < 0.85: add(pick("flora_bulb", 3), x, y, scale=rng.uniform(0.9, 1.6), zone=4)
        else: add(pick("flora_feather", 2), x, y, scale=rng.uniform(1.0, 1.6), zone=4)
    for k in range(34):                                                       # trench walls
        y = rng.uniform(54, 90); x = rng.choice([-1, 1]) * rng.uniform(15.5, 24); a = pick("cliff", 6)
        add(a, x, y, scale=rng.uniform(2.0, 4.5), align=0.9, zone=4, sink=0.15, check=False)
    # ---------------- zone 5: abyssal basin + the Gate
    for _ in range(64):
        x, y = rng.uniform(-48, 48), rng.uniform(96, 205)
        if abs(x) < 5 and y < 170: continue
        add(pick("boulder", 6), x, y, scale=rng.uniform(1.0, 4.2), zone=5)
    for _ in range(26):
        x, y = rng.uniform(-60, 60), rng.uniform(100, 215)
        if abs(x) < 11 and y < 200: continue                                   # keep the basin centre clear: nothing stands behind the jellyfish
        add(pick("column", 5), x, y, scale=rng.uniform(0.9, 1.7), align=0.2, zone=5, sink=0.5)
    n = 0
    while n < 80:                                                             # glow fields in a ring around the Gate approach (lit by the final pulse)
        a = rng.uniform(0, 6.283); r = rng.uniform(12, 54); x, y = math.cos(a) * r, 150 + math.sin(a) * r * 0.9
        if y < 112: continue
        t = rng.random()
        ok = add(pick("flora_pod", 2), x, y, scale=rng.uniform(1.0, 2.4), zone=5, em_mul=1.0) if t < 0.5 else \
             add(pick("flora_bulb", 3), x, y, scale=rng.uniform(1.0, 1.8), zone=5) if t < 0.75 else \
             add(pick("flora_feather", 2), x, y, scale=rng.uniform(1.0, 1.8), zone=5) if t < 0.88 else add(pick("coral_tube", 3), x, y, scale=rng.uniform(1.0, 1.8), zone=5)
        n += 1 if ok else 0
    # ---- the living reef of the basin: dense, varied gardens along the approach and around the Gate (lit by the final pulse)
    def garden(cx, cy, n, spread, big=1.0):
        for _ in range(n):
            x, y = cx + rng.gauss(0, spread), cy + rng.gauss(0, spread * 1.1)
            if abs(x) < 5.0 or y < 98: continue
            t = rng.random()
            if t < 0.42: a, s = coral_any(); s *= big
            elif t < 0.64: a, s = pick("flora_frond", 4), rng.uniform(1.3, 2.3) * big
            elif t < 0.80: a, s = pick("flora_bulb", 3), rng.uniform(1.0, 1.9) * big
            elif t < 0.90: a, s = pick("flora_feather", 2), rng.uniform(1.1, 1.8) * big
            else: a, s = pick("flora_pod", 2), rng.uniform(1.0, 2.4) * big
            add(a, x, y, scale=s, zone=5)
    for _ in range(58):
        side = rng.choice([-1, 1]); garden(side * rng.uniform(8, 38), rng.uniform(100, 196), rng.randint(9, 20), rng.uniform(2.2, 4.2))
    for sx in (-1, 1):                                                       # dense reef at the Gate's feet
        for _ in range(3): garden(sx * rng.uniform(21, 30), 150 + rng.uniform(-9, 9), 26, 4.5, 1.25)
    for _ in range(10): garden(rng.uniform(-18, 18), rng.uniform(176, 214), 16, 3.8, 1.15)   # beyond the Gate
    gz = terrain_height(0, 150) - 3.5
    INST.append(dict(a="gate", p=[0.0, 150.0, round(gz, 3)], q=[0, 0, 0, 1], s=1.0, z=5))
    for _ in range(14):
        x, y = rng.choice([-1, 1]) * rng.uniform(40, 78), rng.uniform(110, 225); a = pick("spire", 4)
        add(a, x, y, scale=rng.uniform(7, 12), align=0.0, zone=5, sink=0.4, check=False)
    for _ in range(10):
        x, y = rng.uniform(-36, 36), rng.uniform(232, 238); add(pick("spire", 4), x, y, z=terrain_height(x, y) - 1, scale=rng.uniform(9, 14), align=0.0, zone=5, check=False)

# ============================================================ other marine life (owner decision: real deep-sea species, never competing with the hero)
KEEP = None
def hero_keepout():
    """Sample points on the sight line camera -> hero jellyfish (and its body) for every scroll position."""
    pts = []
    for i in range(101):
        p = i / 100; cam, tgt = N.camera_at(p); cam, tgt = Vector(cam), Vector(tgt); f = (tgt - cam).normalized(); r = f.cross(Vector((0, 0, 1))).normalized(); u = r.cross(f)
        nx, ny, d = N.jelly_frame_at(p); hh = d * math.tan(math.radians(N.VERTICAL_FOV_DEG) / 2); jp = cam + f * d + r * (nx * hh * 16 / 9) + u * (ny * hh)
        for k in range(9): pts.append(cam + (jp - cam) * (k / 8))
        pts.append(jp + Vector((0, 0, -1.1)))
    return pts
def clear_of_hero(q, r=3.4): return all((q - k).length > r for k in KEEP)

def water_point(p_lo, p_hi, d, lat, v):
    for _ in range(40):
        p = rng.uniform(p_lo, p_hi); cam, tgt = N.camera_at(p); cam, tgt = Vector(cam), Vector(tgt); f = (tgt - cam).normalized(); r = f.cross(Vector((0, 0, 1))).normalized()
        q = cam + f * rng.uniform(*d) + r * (rng.choice([-1, 1]) * rng.uniform(*lat)) + Vector((0, 0, rng.uniform(*v)))
        floor = terrain_height(q.x, q.y) + 3.0
        if q.z < floor: q.z = floor + rng.uniform(0, 3)
        if q.y < 9 and abs(q.x) < 15: q.z = min(q.z, 1.2)                                   # stay under the grotto roof
        if clear_of_hero(q): return q, ZONES.index(zone_of(q.y))
    return None, 0
def zone_of(y): return "grotto" if y < 2 else "twilight-shelf" if y < 14 else "shelf-wall" if y < 24 else "coral-terrace" if y < 54 else "basalt-trench" if y < 92 else "abyssal-basin"

def add_pelagic(a, pos, yaw, s, zone, f):
    q = Quaternion((0, 0, 1), yaw); idx = len(INST)
    INST.append(dict(a=a, p=[round(c, 3) for c in pos], q=[round(q.x, 4), round(q.y, 4), round(q.z, 4), round(q.w, 4)], s=round(s, 3), z=zone, f=f))
    for an in ANCHORS.get(a, []):
        w = pos + q @ (Vector(an["pos"]) * s); EMIT.append(dict(p=[round(c, 3) for c in w], c=an["color"], r=round(an["radius"] * s, 3), s=round(an["strength"] * 0.8, 1), hz=rng.choice([0.1, 0.2, 0.3, 0.5]), z=zone, i=idx))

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

def benthos_any(zone):
    t = rng.random()
    if zone >= 4: tab = [("sponge", 3, 0.30, (0.8, 1.7)), ("tubeworm", 2, 0.15, (0.9, 1.6)), ("crinoid", 2, 0.14, (0.9, 1.6)), ("brittle", 2, 0.15, (1.0, 1.8)), ("anemone", 2, 0.10, (0.9, 1.6)), ("urchin", 1, 0.09, (1.0, 1.8)), ("cucumber", 1, 0.07, (1.0, 1.8))]
    else: tab = [("anemone", 2, 0.22, (0.9, 1.7)), ("crinoid", 2, 0.20, (0.9, 1.7)), ("brittle", 2, 0.18, (1.0, 1.8)), ("urchin", 1, 0.14, (1.0, 1.8)), ("sponge", 3, 0.14, (0.7, 1.3)), ("cucumber", 1, 0.07, (1.0, 1.8)), ("tubeworm", 2, 0.05, (0.8, 1.4))]
    acc = 0
    for pre, nv, w, sc in tab:
        acc += w
        if t <= acc: return f"{pre}_{'abcdef'[rng.randrange(nv)]}", rng.uniform(*sc)
    return "urchin_a", 1.0

def life():
    global KEEP; KEEP = hero_keepout()
    # ---- seabed life
    for zone, n, xr, yr, al in ((1, 14, (-18, 18), (4, 15), 0.5), (2, 46, (-15.5, -8.6), (13, 52), 0.7), (3, 70, (-22, 22), (24, 54), 0.5), (4, 80, (-24, 24), (54, 90), 0.5), (5, 150, (-52, 52), (100, 205), 0.5)):
        placed = 0; tries = 0
        while placed < n and tries < n * 12:
            tries += 1; x, y = rng.uniform(*xr), rng.uniform(*yr)
            if zone != 2 and corridor(x, y, 4.0): continue
            a, sc = benthos_any(zone)
            if add(a, x, y, scale=sc, align=al, zone=zone, check=(zone != 2), sink=0.03): placed += 1
    # ---- open water: other jellyfish and swimmers, stacked along the whole descent (nothing cuts; each is anchored in the one world)
    # mid-distance group first: close enough to read as life, still smaller and dimmer than the hero and clear of its sight line
    spawn("moon", 2, 0.00, 0.14, 3, (7, 15), (3.8, 9), (-1, 4), (1.0, 1.7)); spawn("comb", 2, 0.14, 0.32, 4, (7, 16), (3.8, 10), (-3, 5), (1.3, 2.4)); spawn("moon", 2, 0.14, 0.32, 2, (8, 16), (4, 10), (-3, 5), (1.0, 1.7))
    spawn("comb", 2, 0.32, 0.54, 4, (7, 16), (3.8, 10), (-3, 5), (1.3, 2.4)); spawn("crown", 1, 0.32, 0.54, 2, (8, 18), (4, 10), (-3, 5), (1.0, 1.7)); spawn("salp", 1, 0.32, 0.54, 2, (8, 18), (4, 10), (-3, 5), (1.0, 1.5))
    spawn("crown", 1, 0.54, 0.76, 4, (7, 16), (3.8, 10), (-3, 5), (1.0, 1.8)); spawn("comb", 2, 0.54, 0.76, 2, (8, 16), (4, 10), (-3, 5), (1.3, 2.4)); spawn("siphono", 2, 0.54, 0.76, 2, (10, 22), (5, 12), (-2, 6), (0.9, 1.3))
    spawn("crown", 1, 0.76, 1.0, 5, (7, 18), (3.8, 11), (-3, 6), (1.0, 1.8)); spawn("moon", 2, 0.76, 1.0, 4, (7, 18), (3.8, 11), (-3, 6), (1.0, 1.7)); spawn("comb", 2, 0.76, 1.0, 5, (7, 18), (3.8, 11), (-3, 6), (1.3, 2.4)); spawn("squid", 1, 0.76, 1.0, 2, (10, 24), (5, 12), (-1, 5), (1.2, 2.0))
    spawn("moon", 2, 0.00, 0.14, 7, (12, 40), (5, 20), (-2, 6), (0.8, 1.6))
    spawn("comb", 2, 0.14, 0.32, 9, (10, 36), (5, 18), (-6, 8), (1.0, 2.2)); spawn("moon", 2, 0.14, 0.32, 6, (12, 40), (6, 22), (-6, 8), (0.8, 1.6)); spawn("siphono", 2, 0.14, 0.32, 2, (14, 40), (8, 22), (-4, 10), (0.8, 1.3))
    spawn("comb", 2, 0.32, 0.54, 9, (10, 36), (5, 18), (-6, 8), (1.0, 2.2)); spawn("salp", 1, 0.32, 0.54, 4, (10, 34), (6, 20), (-4, 8), (0.9, 1.4)); spawn("moon", 2, 0.32, 0.54, 4, (12, 40), (6, 22), (-6, 8), (0.8, 1.5))
    spawn("crown", 1, 0.32, 0.54, 3, (12, 36), (6, 20), (-6, 6), (0.8, 1.4)); spawn("siphono", 2, 0.32, 0.54, 2, (14, 40), (8, 22), (-4, 10), (0.8, 1.3))
    spawn("crown", 1, 0.54, 0.76, 9, (10, 36), (5, 18), (-6, 8), (0.8, 1.5)); spawn("siphono", 2, 0.54, 0.76, 4, (14, 40), (8, 22), (-4, 10), (0.8, 1.3)); spawn("comb", 2, 0.54, 0.76, 4, (10, 34), (5, 18), (-6, 8), (1.0, 2.2))
    spawn("squid", 1, 0.54, 0.76, 2, (12, 32), (6, 16), (-2, 8), (1.0, 1.8))
    for _ in range(3): spawn("fish", 1, 0.54, 0.76, 1, (12, 34), (7, 18), (-2, 8), (1.0, 1.3), "school", dict(n=70, r=2.4, spd=0.9))
    spawn("crown", 1, 0.76, 1.0, 11, (10, 40), (5, 22), (-6, 10), (0.8, 1.5)); spawn("moon", 2, 0.76, 1.0, 9, (10, 40), (5, 22), (-4, 10), (0.8, 1.6)); spawn("comb", 2, 0.76, 1.0, 11, (10, 40), (5, 22), (-6, 10), (1.0, 2.2))
    spawn("siphono", 2, 0.76, 1.0, 7, (14, 44), (8, 24), (-4, 12), (0.8, 1.3)); spawn("salp", 1, 0.76, 1.0, 3, (10, 36), (6, 20), (-4, 8), (0.9, 1.4)); spawn("squid", 1, 0.76, 1.0, 4, (12, 36), (6, 18), (-2, 8), (1.0, 1.8))
    for _ in range(5): spawn("fish", 1, 0.76, 1.0, 1, (12, 38), (7, 20), (-2, 8), (1.0, 1.3), "school", dict(n=80, r=2.6, spd=0.9))
    for _ in range(8): spawn("pteropod", 1, 0.76, 1.0, 1, (10, 34), (5, 18), (-2, 8), (1.0, 1.0), "swarm", dict(n=90, r=2.6, spd=0.25))
    for _ in range(10): spawn("krill", 0, 0.54, 1.0, 1, (10, 36), (5, 20), (-3, 9), (1.0, 1.0), "swarm", dict(kind="krill", n=300, r=3.2, spd=0.2))

def lod_info():
    info = {}
    for fn in ("rocks", "coral", "flora", "grotto", "gate", "fauna", "benthos"):
        p = os.path.join(HERE, f"../../.build/raw/{fn}.meta.json")
        if os.path.exists(p):
            for k, v in json.load(open(p))["assets"].items(): info[k] = dict(file=f"models/{fn}.glb", lods=v["lods"], radius=RAD.get("cliff_ledge" if k in ("cliff_a", "cliff_b", "cliff_c") else "cliff_block" if k.startswith("cliff") else k.rsplit("_", 1)[0], 1.0))
    return info

if __name__ == "__main__":
    compose(); life()
    tm = json.load(open(os.path.join(HERE, "../../.build/raw/terrain.meta.json")))
    used = sorted(set(i["a"] for i in INST if i["a"] != "krill"))
    out = dict(version=1, units="m", conversion="three = (x, z, -y); quaternion (x,y,z,w) -> (x, z, -y, w)", seed=SEED, zones=ZONES,
               camera=dict(fov=N.VERTICAL_FOV_DEG, keys=[[k[0], list(k[1]), list(k[2])] for k in N.CAMERA_KEYS]),
               terrain=dict(file="models/terrain.glb", chunk=tm["chunk"], x_min=tm["x_min"], y_min=tm["y_min"], nx=tm["nx"], ny=tm["ny"], lod_cells=tm["lod_cells"],
                            chunks={k: dict(min=v["min"], max=v["max"]) for k, v in tm["chunks"].items()}),
               lod=dict(near=30, far=90, scale_k=0.3, skip_mid=["flora_", "coral_", "hang_", "moon_", "crown_", "comb_", "siphono_", "salp_", "squid_", "fish_", "pteropod_", "sponge_", "crinoid_", "brittle_", "anemone_", "urchin_", "tubeworm_", "cucumber_"], terrain=dict(near=45, far=110),
                        note="instance LOD by camera distance d: L0 if d < near*k, L1 if d < far*k else L2, k = max(1, scale*scale_k); assets with a skip_mid prefix go L0 -> L2"),
               assets={k: v for k, v in lod_info().items() if k in used}, instances=INST, emitters=EMIT)
    path = arg("--out", "public/world-manifest.json"); os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True); json.dump(out, open(path, "w"), separators=(",", ":"))
    cnt = {}; [cnt.__setitem__(i["a"].rsplit("_", 1)[0], cnt.get(i["a"].rsplit("_", 1)[0], 0) + 1) for i in INST]
    print("COMPOSE", len(INST), "instances", len(EMIT), "emitters", os.path.getsize(path) // 1024, "KB", cnt)
