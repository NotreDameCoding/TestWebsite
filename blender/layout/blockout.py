"""Phase 2 GREYBOX blockout + storyboard renders.  LAYOUT AID ONLY — NOTHING HERE SHIPS.

Builds the descent corridor (terrain profile, walls, zone volumes), proxy props,
glow-emitter plan and a jellyfish stand-in from narrative.py, then renders one
storyboard frame per requested scroll progress p from the real camera path.

Usage:
  blender -b --factory-startup -P blender/layout/blockout.py -- \
      --p 0.03 0.24 0.43 0.64 0.97 --out docs/renders/phase2 [--res 1280 720] [--samples 48] [--tag desktop]
"""
import bpy, bmesh, math, random, sys, os, json
from mathutils import Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import narrative as N  # noqa: E402

# ---------------------------------------------------------------- args
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, n=1, default=None, cast=str):
    if name not in argv: return default
    i = argv.index(name)
    vals = []
    for v in argv[i + 1:]:
        if v.startswith("--"): break
        vals.append(cast(v))
    return vals if n != 1 else vals[0]
P_LIST = arg("--p", n="*", default=[0.03, 0.24, 0.43, 0.64, 0.97], cast=float)
OUT = os.path.abspath(arg("--out", default="docs/renders/phase2"))
RES = arg("--res", n=2, default=[1280, 720], cast=int)
SAMPLES = arg("--samples", default=48, cast=int)
TAG = arg("--tag", default="desktop")
os.makedirs(OUT, exist_ok=True)

SEED = 1729
rng = random.Random(SEED)

def ss(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)

def hexcol(h, a=1.0):
    h = h.lstrip("#")
    srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
    return (*lin, a)

# ---------------------------------------------------------------- terrain profile
def floor_z(y):
    """Floor height beneath the camera corridor, by distance along the descent."""
    z = -9.0 - 1.5 * ss(4, 14, y)                 # twilight shelf, slight lip toward the edge
    z -= 33.5 * ss(13.5, 22.0, y)                 # shelf-wall drop to the coral terrace
    z -= 4.0 * ss(22, 52, y)                      # terrace gently tilts down
    z -= 24.0 * ss(51, 60, y)                     # step into the basalt trench
    z -= 4.0 * ss(60, 84, y)
    z -= 24.0 * ss(83, 93, y)                     # final drop into the abyssal basin
    return z

def walls(x, y):
    h = 0.0
    # shelf: low distant ridges either side
    h += 16.0 * ss(11, 26, abs(x)) * ss(-30, -6, y) * (1 - ss(14, 30, y))   # V-canyon walls framing the opening
    h += 6.0 * ss(32, 48, abs(x)) * (1 - ss(10, 20, y))
    # shelf wall: tall cliff on the LEFT during the descent, lower ridge right
    band = ss(8, 16, y) * (1 - ss(50, 60, y))
    h += 38.0 * ss(-8.5, -16.0, x) * band
    h += 22.0 * ss(12.0, 22.0, x) * band
    # basalt trench: walls both sides
    tband = ss(52, 60, y) * (1 - ss(84, 92, y))
    h += 34.0 * ss(15.0, 24.0, abs(x)) * tband
    # abyssal basin: far rim
    bband = ss(88, 100, y)
    h += 26.0 * ss(48.0, 70.0, abs(x)) * bband
    h += 40.0 * ss(205.0, 235.0, y)
    return h

def terrain_height(x, y):
    base = floor_z(y) + walls(x, y)
    v = Vector((x * 0.045, y * 0.045, 0.3))
    n = noise.fractal(v, 0.7, 2.0, 5, noise_basis='PERLIN_NEW') * 1.6
    r = noise.ridged_multi_fractal(Vector((x * 0.08, y * 0.08, 1.7)), 0.9, 2.1, 4, 1.0, 2.0, noise_basis='PERLIN_NEW')
    wall_w = min(1.0, walls(x, y) / 10.0)
    return base + n + r * 1.2 * (0.3 + 2.5 * wall_w)

def build_terrain():
    xs = [x * 1.0 for x in range(-80, 81)]
    ys = [y * 1.0 for y in range(-24, 241)]
    verts = [(x, y, terrain_height(x, y)) for y in ys for x in xs]
    nx = len(xs)
    faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i)
             for j in range(len(ys) - 1) for i in range(nx - 1)]
    me = bpy.data.meshes.new("GB_terrain")
    me.from_pydata(verts, [], faces)
    me.update()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new("GB_terrain", me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat_clay("seabed", "#36505A", 0.95))
    return ob

# ---------------------------------------------------------------- materials
_mats = {}
def mat_clay(name, hx, rough=0.85):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexcol(hx); b.inputs["Roughness"].default_value = rough
    _mats[name] = m; return m

def mat_emit(name, hx, strength):
    key = (name, hx, strength)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = hexcol(hx); e.inputs[1].default_value = strength
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o.inputs[0])
    _mats[key] = m; return m

def mat_jelly():
    m = bpy.data.materials.new("GB_jelly"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = hexcol("#7DF9F0"); em.inputs[1].default_value = 1.4
    fr = nt.nodes.new("ShaderNodeLayerWeight"); fr.inputs[0].default_value = 0.35
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fr.outputs["Facing"], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], o.inputs[0])
    m.blend_method = 'BLEND'
    return m

# ---------------------------------------------------------------- helpers
def link(ob, coll="GB"):
    c = bpy.data.collections.get(coll) or bpy.data.collections.new(coll)
    if c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    c.objects.link(ob); return ob

def blob(name, loc, scale, mat, rough=1.0, subd=3, seed=0):
    """Noise-displaced icosphere: greybox rock/boulder/mound."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=subd, radius=1.0)
    off = Vector((seed * 3.1, seed * 1.7, seed * 0.9))
    for v in bm.verts:
        d = noise.fractal(v.co * 1.3 + off, 0.6, 2.0, 4) * 0.35 * rough
        v.co *= 1.0 + d
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); ob.location = loc; ob.scale = scale
    ob.rotation_euler = (rng.uniform(0, 0.3), rng.uniform(0, 0.3), rng.uniform(0, 6.28))
    ob.data.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    return link(ob)

def cyl(name, loc, r1, r2, h, mat, verts=8, tilt=(0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r1, radius2=r2, depth=h)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, h / 2))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); ob.location = loc; ob.rotation_euler = (tilt[0], tilt[1], rng.uniform(0, 6.28))
    ob.data.materials.append(mat); return link(ob)

def sphere(name, loc, r, mat):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=r)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); ob.location = loc; ob.data.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    return link(ob)

def ground(x, y):
    return terrain_height(x, y)

def path_x(y):
    """Approximate camera x at forward distance y (for keeping props off the corridor)."""
    ks = N.CAMERA_KEYS
    for a, b in zip(ks, ks[1:]):
        if a[1][1] <= y <= b[1][1]:
            t = (y - a[1][1]) / max(1e-6, b[1][1] - a[1][1]); return a[1][0] + (b[1][0] - a[1][0]) * t
    return 0.0

EMITTERS = []  # glow-emitter plan, exported to JSON
GLOW = {"cyan": "#7DF9F0", "seafoam": "#9CFFC4", "violet": "#9A8CFF", "amber": "#FFB45E"}
def emitter(loc, kind, r, strength, pulse_hz=0.0, zone="", speckle=True):
    """One glow-field emitter. Visually a SPECKLED cluster (many tiny photophores, per the
    background reference) rather than a single bulb; lighting comes from one light."""
    EMITTERS.append(dict(pos=[round(c, 2) for c in loc], color=kind, radius=r, strength=strength, pulse_hz=pulse_hz, zone=zone))
    mat = mat_emit("glow_" + kind, GLOW[kind], strength * 0.6)
    if speckle:
        for i in range(rng.randint(8, 16)):
            d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), abs(rng.gauss(0, 1)))).normalized() * rng.uniform(0.05, r * 4 + 0.2)
            sphere("GB_glow", Vector(loc) + d, rng.uniform(0.012, 0.03), mat)
    else:
        sphere("GB_glow", loc, r, mat)
    # the runtime glow field lights nearby surfaces; mirror that with a real light here
    ld = bpy.data.lights.new("GB_glow_light", 'POINT'); ld.energy = strength * 3.5
    ld.color = hexcol(GLOW[kind])[:3]; ld.shadow_soft_size = max(0.2, r * 2)
    lo = bpy.data.objects.new("GB_glow_light", ld); lo.location = loc; link(lo)

# ---------------------------------------------------------------- zone dressing
def dress():
    rock = mat_clay("rock", "#3A4C56", 0.9); rock_dark = mat_clay("rock_dark", "#24323A", 0.9)
    coral = mat_clay("coral", "#557680", 0.7); basalt = mat_clay("basalt", "#202B33", 0.8)
    # ZONE 0 twilight shelf: cropped foreground rock left, outcrops at the edge, open water beyond
    blob("GB_fg_rock_L", (-5.5, 4.0, ground(-5.5, 4.0) + 2.5), (4.0, 3.2, 6.5), rock_dark, 1.3, seed=1)
    blob("GB_fg_rock_R", (7.5, 9.0, ground(7.5, 9.0) + 1.0), (3.0, 2.5, 3.5), rock_dark, 1.2, 4, seed=2)
    for i in range(10):
        x, y = rng.uniform(-14, 14), rng.uniform(6, 13.5)
        if abs(x - path_x(y)) < 3: continue
        blob("GB_shelf_rock", (x, y, ground(x, y)), (rng.uniform(0.6, 1.8),) * 3, rock, seed=10 + i)
        if rng.random() < 0.5: emitter((x + 0.6, y, ground(x, y) + 1.2), "seafoam", 0.10, 18, 0.0, "twilight-shelf")
    # ZONE 1 shelf wall: ledges on the left cliff with glowing flora
    for i in range(14):
        y = rng.uniform(14, 50); x = rng.uniform(-13.5, -9.5); z = ground(x, y)
        blob("GB_ledge", (x + 1.2, y, z - rng.uniform(4, 22)), (2.5, 1.6, 0.8), rock, 0.8, seed=30 + i)
    for i in range(18):
        y = rng.uniform(15, 48); x = rng.uniform(-11, -9); zf = floor_z(y) + rng.uniform(4, 26)
        emitter((x, y, zf), rng.choice(["seafoam", "cyan"]), rng.uniform(0.08, 0.18), rng.uniform(14, 30), rng.choice([0, 0.15, 0.3]), "shelf-wall")
    # ZONE 2 coral terrace: clustered gardens, a clear corridor down the middle
    for c in range(9):
        cx, cy = rng.choice([-1, 1]) * rng.uniform(4.5, 13), rng.uniform(26, 52)
        for k in range(rng.randint(3, 6)):
            x, y = cx + rng.uniform(-2.5, 2.5), cy + rng.uniform(-2.5, 2.5)
            if abs(x - path_x(y)) < 3.5: continue
            z = ground(x, y); kind = rng.random()
            if kind < 0.45:   # branching
                for b in range(rng.randint(4, 8)):
                    cyl("GB_coral_branch", (x, y, z), 0.14, 0.04, rng.uniform(1.2, 3.2), coral, 6,
                        (rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5)))
            elif kind < 0.75:  # fan
                f = blob("GB_coral_fan", (x, y, z + 1.4), (1.6, 0.12, 1.4), coral, 0.6, 2, seed=c * 10 + k)
                f.rotation_euler = (0, 0, rng.uniform(0, 3.14))
            else:              # mound
                blob("GB_coral_mound", (x, y, z), (1.3, 1.3, 0.8), coral, 0.7, seed=c * 10 + k)
            if rng.random() < 0.85:
                emitter((x, y, z + rng.uniform(0.6, 2.4)), rng.choice(["cyan", "seafoam", "seafoam"]),
                        rng.uniform(0.08, 0.16), rng.uniform(22, 40), rng.choice([0, 0.2, 0.35]), "coral-terrace")
    # ZONE 3 basalt trench: columns of varied height, sparse violet accents
    placed = 0
    while placed < 26:
        x, y = rng.uniform(-17, 17), rng.uniform(56, 88)
        if abs(x - path_x(y)) < 5: continue
        h = rng.uniform(8, 34); r = rng.uniform(1.0, 3.4)
        cyl("GB_pillar", (x, y, ground(x, y) - 1), r, r * rng.uniform(0.6, 0.9), h, basalt, 6,
            (rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08)))
        if rng.random() < 0.3:   # rare accents high on the columns
            emitter((x + r, y, ground(x, y) + rng.uniform(2, h * 0.6)), rng.choice(["violet", "cyan", "amber"]),
                    rng.uniform(0.1, 0.2), rng.uniform(20, 40), rng.choice([0.1, 0.25]), "basalt-trench")
        if rng.random() < 0.8:   # pools of light at the column bases
            a = rng.uniform(0, 6.28)
            emitter((x + math.cos(a) * (r + 0.6), y + math.sin(a) * (r + 0.6), ground(x, y) + 0.4), "cyan",
                    rng.uniform(0.1, 0.18), rng.uniform(30, 55), rng.choice([0.0, 0.08]), "basalt-trench")
        placed += 1
    # ZONE 4 abyssal basin: hero formation (the "gate"), scattered boulders, glow fields
    bpy.ops.mesh.primitive_torus_add(major_radius=26, minor_radius=6.0, major_segments=64, minor_segments=16,
                                     location=(0, 150, -106), rotation=(math.radians(90), 0, 0))
    gate = bpy.context.active_object; gate.name = "GB_gate"; gate.data.materials.append(rock_dark)
    for v in gate.data.vertices:
        d = noise.fractal(v.co * 0.25, 0.6, 2.0, 4) * 2.5
        v.co += v.normal * d
    for i in range(40):
        x, y = rng.uniform(-45, 45), rng.uniform(96, 200)
        if abs(x) < 4 and y < 115: continue
        blob("GB_boulder", (x, y, ground(x, y)), (rng.uniform(1, 4),) * 3, rock, seed=200 + i)
    for i in range(46):  # glow fields that the final pulse will light
        a = rng.uniform(0, 6.28); r = rng.uniform(14, 52)
        x, y = math.cos(a) * r, 150 + math.sin(a) * r * 0.9
        if y < 112: continue   # keep the floor under the finale copy calm
        emitter((x, y, ground(x, y) + 0.5), rng.choice(["cyan", "seafoam", "seafoam", "violet", "amber"]),
                rng.uniform(0.12, 0.3), rng.uniform(10, 26), rng.choice([0.05, 0.12, 0.2]), "abyssal-basin")
    # distant silhouettes
    for i in range(7):
        x = rng.choice([-1, 1]) * rng.uniform(40, 75); y = rng.uniform(120, 220)
        blob("GB_far", (x, y, ground(x, y)), (rng.uniform(8, 16), rng.uniform(8, 16), rng.uniform(14, 34)), rock_dark, 1.3, seed=300 + i)


def grotto():
    """Opening: the camera starts under a dark overhang looking out (background reference)."""
    dark = mat_clay("grotto", "#0C151B", 0.95)
    blob("GB_grotto_roof", (0.5, -1.0, 4.6), (14.0, 9.5, 2.6), dark, 1.5, 4, seed=901)
    blob("GB_grotto_L", (-7.5, 1.0, -1.0), (4.0, 6.5, 8.0), dark, 1.4, 4, seed=902)
    blob("GB_grotto_R", (10.5, -1.5, 0.5), (3.4, 5.0, 7.0), dark, 1.6, 4, seed=903)
    blob("GB_grotto_floor", (-2.0, 0.5, -6.8), (7.0, 3.5, 2.2), dark, 1.2, 3, seed=904)
    m = mat_clay("hang", "#0A1217", 0.9)
    for i in range(16):   # silhouetted branches hanging from the overhang
        x = rng.uniform(-9, 9); y = rng.uniform(-3.5, 2.5)
        cu = bpy.data.curves.new("GB_hang", 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = rng.uniform(0.02, 0.06)
        sp = cu.splines.new('POLY'); n = 8; sp.points.add(n - 1); L = rng.uniform(1.0, 3.5)
        for k in range(n):
            t = k / (n - 1); sp.points[k].co = (x + 0.3 * math.sin(t * 5 + i), y + 3.5 + 0.2 * t, 2.4 - t * L, 1); sp.points[k].radius = 1 - 0.8 * t
        ob = bpy.data.objects.new("GB_hang", cu); ob.data.materials.append(m); link(ob)
    # foreground coral at the grotto lip with speckled glow (bottom-left, like the reference)
    coral = mat_clay("coral_fg", "#2E4650", 0.7)
    for k in range(9):
        x, y = rng.uniform(-6.5, -2.0), rng.uniform(1.0, 3.5); z = -5.2
        cyl("GB_fg_coral", (x, y, z), 0.08, 0.02, rng.uniform(0.6, 1.4), coral, 6, (rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6)))
    for k in range(5):
        emitter((rng.uniform(-6, -2.5), rng.uniform(1.0, 3.5), -4.4 + rng.uniform(0, 0.6)), rng.choice(["cyan", "seafoam"]), 0.08, 14, 0.2, "grotto")

SHAFTS = []
def light_shafts():
    """Downwelling shafts (runtime: additive noise-scrolled cones, depth-faded)."""
    m = bpy.data.materials.new("GB_shaft"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = hexcol("#CFF6FF"); em.inputs[1].default_value = 0.9
    add = nt.nodes.new("ShaderNodeAddShader")
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = 0.5
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'
    mul2 = nt.nodes.new("ShaderNodeMath"); mul2.operation = 'MULTIPLY'; mul2.inputs[1].default_value = 0.28
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.0
    nt.links.new(lw.outputs["Facing"], inv.inputs[1]); nt.links.new(inv.outputs[0], pw.inputs[0])
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], mul.inputs[0]); nt.links.new(pw.outputs[0], mul.inputs[1])
    nt.links.new(mul.outputs[0], mul2.inputs[0]); nt.links.new(mul2.outputs[0], em.inputs[1])
    nt.links.new(tr.outputs[0], add.inputs[0]); nt.links.new(em.outputs[0], add.inputs[1]); nt.links.new(add.outputs[0], o.inputs[0])
    for (x, y, rb, tilt) in [(2.0, 15, 3.5, 0.10), (-3.5, 19, 2.6, 0.14), (5.0, 22, 3.5, 0.08), (-1.0, 30, 5.0, 0.12), (3.0, 40, 3.0, 0.1)]:
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=24, radius1=rb, radius2=rb * 0.35, depth=70)
        me = bpy.data.meshes.new("GB_shaft"); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new("GB_shaft", me); ob.location = (x, y, 20); ob.rotation_euler = (tilt, -tilt * 0.6, 0)
        me.materials.append(m); link(ob, "GB_shafts"); SHAFTS.append(ob)
    return m

def marine_snow():
    """Suspended sediment/plankton: thousands of tiny specks (DOF turns near ones into bokeh)."""
    pale = mat_emit("GB_snow", "#BFEAF2", 1.2); amber = mat_emit("GB_snow_amber", "#FFC27A", 6.0)
    bm = bmesh.new(); bm_a = bmesh.new()
    for i in range(3200):
        y = rng.uniform(-4, 112); px = path_x(y)
        pos, _ = N.camera_at(min(1, max(0, (y + 2) / 112)))
        x = px + rng.uniform(-14, 14); z = pos[2] + rng.uniform(-9, 6)
        r = rng.uniform(0.008, 0.03)
        target = bm_a if rng.random() < 0.025 else bm
        bmesh.ops.create_icosphere(target, subdivisions=1, radius=r, matrix=__import__("mathutils").Matrix.Translation((x, y, z)))
    for b, mat, nm in ((bm, pale, "GB_snow"), (bm_a, amber, "GB_snow_amber")):
        me = bpy.data.meshes.new(nm); b.to_mesh(me); b.free(); ob = bpy.data.objects.new(nm, me); me.materials.append(mat); link(ob)

# ---------------------------------------------------------------- jellyfish stand-in
def camera_basis(pos, tgt, aspect):
    pos, tgt = Vector(pos), Vector(tgt)
    f = (tgt - pos).normalized(); r = f.cross(Vector((0, 0, 1))).normalized(); u = r.cross(f)
    return pos, f, r, u

def jelly_world(p, aspect):
    pos, tgt = N.camera_at(p)
    c, f, r, u = camera_basis(pos, tgt, aspect)
    nx, ny, d = N.jelly_frame_at(p)
    if aspect < 0.8: nx, ny = N.PORTRAIT_JELLY_NDC
    fov = math.radians(N.VERTICAL_FOV_DEG if aspect >= 0.8 else 52.0)
    hh = d * math.tan(fov / 2); hw = hh * aspect
    return c + f * d + r * (nx * hw) + u * (ny * hh)

def build_jelly():
    """Stand-in that shows the INTENDED silhouette + light (not the Phase 3 model):
    broad ruffled bell, speckled photophores, fine marginal fringe, 16 curving tentacles,
    4 frilled oral arms and a warm amber-rose core (its single warm accent)."""
    root = bpy.data.objects.new("GB_jelly", None); link(root)
    # translucent bell: transparent centre, brighter fresnel rim
    m = bpy.data.materials.new("GB_jelly_bell"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = hexcol("#C6E4FF"); em.inputs[1].default_value = 1.6
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = 0.55
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.12, 0.12, 0.12, 1); ramp.color_ramp.elements[1].color = (0.85, 0.85, 0.85, 1)
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], ramp.inputs[0]); nt.links.new(ramp.outputs[0], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], o.inputs[0])
    strand_m = mat_emit("GB_jelly_strand", "#7DF9F0", 0.9)
    warm_m = mat_emit("GB_jelly_warm", "#FF8FB8", 1.3)
    speck_ms = [mat_emit("GB_speck_c", "#BFFFFA", 9.0), mat_emit("GB_speck_v", "#B4A8FF", 7.0), mat_emit("GB_speck_p", "#FFA6CF", 8.0)]

    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=24, radius=0.5)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.02], context='VERTS')
    lobes = 14
    for v in bm.verts:
        a = math.atan2(v.co.y, v.co.x); rim = 1 - min(1, max(0, v.co.z) / 0.12)
        v.co.z *= 0.45 / 0.5
        k = (1 + 0.06 * rim * math.cos(a * lobes)) * 1.1      # owner: slightly wider bell (1.1 m)
        v.co.x *= k; v.co.y *= k
        v.co.z += rim * (0.035 * math.sin(a * lobes * 2 + 0.7) - 0.03)   # ruffled skirt
    me = bpy.data.meshes.new("GB_jelly_bell"); bm.to_mesh(me); bm.free()
    bell = bpy.data.objects.new("GB_jelly_bell", me); me.materials.append(m); bell.parent = root; link(bell)
    for p in me.polygons: p.use_smooth = True
    jr = random.Random(7)
    # speckled photophores on the bell surface (mostly cyan, some violet, rare amber)
    for i in range(70):
        a = jr.uniform(0, 6.283); t = jr.uniform(0.15, 1.0)
        r = 0.55 * math.sin(t * math.pi / 2); z = 0.45 * math.cos(t * math.pi / 2)
        q = jr.random(); mm = speck_ms[0] if q < 0.6 else (speck_ms[2] if q < 0.85 else speck_ms[1])
        sp = sphere("GB_jelly_speck", (r * math.cos(a) * 1.01, r * math.sin(a) * 1.01, z + 0.005), jr.uniform(0.006, 0.012), mm)
        sp.parent = root
    # warm core (gonads/manubrium glow seen through the bell)
    for i in range(4):   # four horseshoe gonads: faint warm arcs seen through the bell
        a0 = i / 4 * 6.283 + 0.2
        cu = bpy.data.curves.new("GB_jelly_gonad", 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.014
        sp = cu.splines.new('POLY'); sp.points.add(9)
        for k in range(10):
            a = a0 + k / 9 * 1.15; rr = 0.19 + 0.03 * math.sin(k / 9 * math.pi)
            sp.points[k].co = (rr * math.cos(a), rr * math.sin(a), 0.12, 1)
        ob = bpy.data.objects.new("GB_jelly_gonad", cu); ob.data.materials.append(warm_m); ob.parent = root; link(ob)

    def strand(name, angle, rr, z0, length, radius, mat, curl, phase, taper=0.85, n=18):
        cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = 1
        sp = cu.splines.new('POLY'); sp.points.add(n - 1)
        for i in range(n):
            s = i / (n - 1)
            off = curl * s * s
            x = math.cos(angle) * rr + off * math.sin(phase + s * 4.0) + 0.25 * s * s * math.cos(angle)
            y = math.sin(angle) * rr + off * math.cos(phase + s * 3.3) + 0.25 * s * s * math.sin(angle)
            sp.points[i].co = (x, y, z0 - s * length, 1); sp.points[i].radius = 1 - taper * s
        ob = bpy.data.objects.new(name, cu); ob.data.materials.append(mat); ob.parent = root; link(ob)
    for i in range(16):   # long marginal tentacles: varied length + curl, slight asymmetry
        a = i / 16 * 6.283 + jr.uniform(-0.08, 0.08)
        strand("GB_tentacle", a, 0.55, -0.03, jr.uniform(1.5, 2.0), 0.005, strand_m, jr.uniform(0.15, 0.45), jr.uniform(0, 6))
    fringe_m = mat_emit("GB_jelly_fringe", "#7DF9F0", 0.35)
    for i in range(96):   # fine marginal fringe (shader/cards at runtime, not counted as tentacles)
        a = i / 96 * 6.283
        strand("GB_fringe", a, 0.56, -0.03, jr.uniform(0.08, 0.2), 0.0012, fringe_m, 0.03, jr.uniform(0, 6), 0.6, 5)
    for i in range(4):    # frilled oral arms: thicker ribbons, warm-tinted, gentle spiral
        a = i / 4 * 6.283 + 0.78
        for f in range(3):  # three twisted strands read as a frilled ribbon at viewing distance
            strand("GB_oral_arm", a + f * 0.12, 0.07 + f * 0.015, 0.02, jr.uniform(1.25, 1.55), 0.022 - f * 0.005,
                   warm_m if f != 0 else strand_m, 0.22, jr.uniform(0, 6), 0.7)
    light = bpy.data.lights.new("GB_jelly_light", 'POINT'); light.energy = 45; light.color = hexcol("#7DF9F0")[:3]
    light.shadow_soft_size = 0.5
    lo = bpy.data.objects.new("GB_jelly_light", light); lo.parent = root; lo.location = (0, 0, 0.1); link(lo)
    return root

# ---------------------------------------------------------------- lighting / world / render
def light_at(p):
    ks = N.LIGHT_KEYS
    for a, b in zip(ks, ks[1:]):
        if a[0] <= p <= b[0]:
            t = (p - a[0]) / (b[0] - a[0])
            ca, cb = hexcol(a[2]), hexcol(b[2])
            return (a[1] + (b[1] - a[1]) * t, tuple(x + (y - x) * t for x, y in zip(ca, cb)),
                    a[3] + (b[3] - a[3]) * t, a[4] + (b[4] - a[4]) * t)
    k = ks[-1]; return k[1], hexcol(k[2]), k[3], k[4]

def setup_render(fog_col, vis, exposure):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 4; sc.cycles.transparent_max_bounces = 16
    sc.render.resolution_x, sc.render.resolution_y = RES; sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = math.log2(exposure)
    w = sc.world or bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = fog_col; bg.inputs[1].default_value = 0.55
    w.mist_settings.start = 3.0; w.mist_settings.depth = vis; w.mist_settings.falloff = 'LINEAR'
    vl = sc.view_layers[0]; vl.use_pass_mist = True
    sc.use_nodes = True; nt = sc.node_tree; nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    ao = nt.nodes.new("CompositorNodeAlphaOver"); ao.inputs[1].default_value = fog_col
    nt.links.new(rl.outputs["Image"], ao.inputs[2])
    mix = nt.nodes.new("CompositorNodeMixRGB"); mix.inputs[2].default_value = fog_col
    nt.links.new(rl.outputs["Mist"], mix.inputs[0]); nt.links.new(ao.outputs[0], mix.inputs[1])
    gl = nt.nodes.new("CompositorNodeGlare"); gl.glare_type = 'FOG_GLOW'; gl.threshold = 0.6; gl.mix = -0.55; gl.size = 7
    nt.links.new(mix.outputs[0], gl.inputs[0])
    rs = nt.nodes.new("CompositorNodeRLayers"); rs.layer = "Shafts"      # shafts added AFTER fog
    ad = nt.nodes.new("CompositorNodeMixRGB"); ad.blend_type = 'ADD'; ad.inputs[0].default_value = 1.0
    nt.links.new(gl.outputs[0], ad.inputs[1]); nt.links.new(rs.outputs["Image"], ad.inputs[2])
    gl = ad
    em = nt.nodes.new("CompositorNodeEllipseMask"); em.width = 0.95; em.height = 0.9
    bl = nt.nodes.new("CompositorNodeBlur"); bl.filter_type = 'FAST_GAUSS'; bl.use_relative = True; bl.factor_x = 30; bl.factor_y = 30
    nt.links.new(em.outputs[0], bl.inputs[0])
    vm = nt.nodes.new("CompositorNodeMixRGB"); vm.blend_type = 'MULTIPLY'; vm.inputs[0].default_value = 0.55
    nt.links.new(gl.outputs[0], vm.inputs[1]); nt.links.new(bl.outputs[0], vm.inputs[2])
    comp = nt.nodes.new("CompositorNodeComposite"); nt.links.new(vm.outputs[0], comp.inputs[0])

def place_camera(p, aspect):
    pos, tgt = N.camera_at(p)
    cam = bpy.context.scene.camera
    if cam is None:
        cd = bpy.data.cameras.new("GB_cam"); cam = bpy.data.objects.new("GB_cam", cd); link(cam)
        bpy.context.scene.camera = cam
    cam.location = pos
    cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.sensor_fit = 'VERTICAL'
    cam.data.angle = math.radians(N.VERTICAL_FOV_DEG if aspect >= 0.8 else 52.0)
    cam.data.clip_end = 400
    return cam

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_terrain(); dress(); grotto(); shaft_m = light_shafts(); marine_snow(); jelly = build_jelly()
    sun_d = bpy.data.lights.new("GB_downwell", 'SUN'); sun_d.color = hexcol("#8FC6DD")[:3]; sun_d.angle = math.radians(12)
    sun = bpy.data.objects.new("GB_downwell", sun_d); sun.rotation_euler = (math.radians(14), math.radians(-8), 0); link(sun)
    sc = bpy.context.scene
    gb = bpy.data.collections["GB"]
    for ob in list(sc.collection.objects):          # gather loose objects so holdout works
        gb.objects.link(ob); sc.collection.objects.unlink(ob)
    sc.render.film_transparent = True
    sc.view_layers[0].layer_collection.children["GB_shafts"].exclude = True
    vs = sc.view_layers.new("Shafts"); vs.layer_collection.children["GB"].holdout = True
    aspect = RES[0] / RES[1]
    for p in P_LIST:
        dw, fog, vis, expo = light_at(p)
        sun_d.energy = 3.5 * dw
        for sh in SHAFTS: sh.hide_render = dw < 0.05
        shaft_m.node_tree.nodes["Math.001"].inputs[1].default_value = 0.28 * dw
        setup_render(fog, vis, expo)
        jelly.location = jelly_world(p, aspect)
        pulse = bpy.data.objects.get("GB_pulse")
        if p >= 0.93 and pulse is None:   # storyboard stand-in for the final pulse wavefront
            pd = bpy.data.lights.new("GB_pulse", 'POINT'); pd.energy = 1.4e4; pd.color = hexcol("#A6FFF4")[:3]
            pd.shadow_soft_size = 6.0
            pulse = bpy.data.objects.new("GB_pulse", pd); pulse.location = (0, 142, -96); link(pulse)
        if pulse is not None: pulse.hide_render = p < 0.93
        cam = place_camera(p, aspect)
        cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 2.0
        cam.data.dof.focus_distance = N.jelly_frame_at(p)[2]
        bpy.context.scene.render.filepath = os.path.join(OUT, f"story_{TAG}_p{p:.2f}.png")
        bpy.ops.render.render(write_still=True)
        print("RENDERED", p, bpy.context.scene.render.filepath, "jelly", tuple(round(c, 2) for c in jelly.location))
    with open(os.path.join(OUT, "glow_emitters_plan.json"), "w") as fh:
        json.dump(dict(seed=SEED, count=len(EMITTERS), emitters=EMITTERS), fh, indent=0)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(".build/blockout.blend"))

if __name__ == "__main__":
    main()
