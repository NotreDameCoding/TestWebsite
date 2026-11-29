"""Shared helpers for the Phase 4 environment builds (Blender 4.0, headless, deterministic).

Conventions (see CLAUDE.md):
  * 1 unit = 1 m, Blender Z up; glTF export converts to Y-up.
  * Vertex colour COLOR_0 = rgb albedo/glow tint, a = GLOW weight (0 for inert surfaces).
  * Custom point attributes: _SWAY (0 base -> 1 tip, flora/coral sway weight).
  * LODs are produced by re-running each generator at a lower resolution (no Decimate), so attributes stay exact.
  * Variants live in one GLB as separate named nodes:  <asset>_<variant>_L<lod>.
"""
import bpy, bmesh, math, random, os, sys, json
from mathutils import Vector, Matrix, noise

# ----------------------------------------------------------------------------- args / math
def _argv(): return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default=None):
    a = _argv(); return a[a.index(name) + 1] if name in a else default
def flag(name): return name in _argv()

def clamp01(x): return max(0.0, min(1.0, x))
def smooth(e0, e1, x):
    t = clamp01((x - e0) / (e1 - e0)); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
def lerp3(a, b, t): return tuple(lerp(x, y, t) for x, y in zip(a, b))
def hexlin(h, a=1.0):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (a,)

def fbm(x, y, z, octaves=5, gain=0.5):
    return noise.fractal(Vector((x, y, z)), gain, 2.0, octaves, noise_basis='PERLIN_NEW')
def ridged(x, y, z, octaves=4):
    return noise.ridged_multi_fractal(Vector((x, y, z)), 1.0, 2.0, octaves, 1.0, 2.0, noise_basis='PERLIN_NEW')

# ----------------------------------------------------------------------------- palette (rocks, corals, flora)
SAND = hexlin("#8AAAB2"); SILT = hexlin("#6E909A"); ROCK_LIGHT = hexlin("#6E98A8"); ROCK_MID = hexlin("#4D7384")
ROCK_DARK = hexlin("#355A6C"); BASALT = hexlin("#2C4556"); BASALT_LIGHT = hexlin("#476478")
GLOW = {"cyan": hexlin("#7DF9F0"), "seafoam": hexlin("#9CFFC4"), "violet": hexlin("#9A8CFF"), "amber": hexlin("#FFB45E"),
        "rose": hexlin("#FF86B8"), "orange": hexlin("#FFA25C")}

# ----------------------------------------------------------------------------- raw mesh builder (attributes + vertex colour)
class MB:
    def __init__(self): self.v, self.f, self.col, self.attr = [], [], [], {}
    def vert(self, co, col=(1, 1, 1, 0), **a):
        i = len(self.v); self.v.append((co[0], co[1], co[2])); self.col.append(col)
        for k, val in a.items(): self.attr.setdefault(k, {})[i] = val
        return i
    def face(self, *idx): self.f.append(idx)
    def build(self, name, smooth_shading=True):
        me = bpy.data.meshes.new(name); me.from_pydata(self.v, [], self.f); me.update()
        n = len(self.v)
        for k, d in self.attr.items():
            at = me.attributes.new(k, 'FLOAT', 'POINT'); at.data.foreach_set("value", [d.get(i, 0.0) for i in range(n)])
        ca = me.attributes.new("Col", 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set("color", [c for col in self.col for c in col])
        me.color_attributes.active_color = ca
        if smooth_shading:
            for p in me.polygons: p.use_smooth = True
        return me

def mark_sharp(bm, angle=0.62):
    """Crisp edges where adjacent faces differ by more than `angle` rad; everything else stays smooth-shaded."""
    bm.normal_update()
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0.0) > angle: e.smooth = False

def cracks(x, y, z, off):
    """Thin angular grooves from cellular (Voronoi F2-F1) noise: ~0 on cell boundaries, grows inside cells."""
    return noise.noise(Vector((x + off.x, y + off.y, z + off.z)), noise_basis='VORONOI_F2F1')

def mesh_from_bm(bm, name, colour_fn=None, attr_fns=None, smooth_shading=True):
    """bmesh -> mesh, adding COLOR_0 from colour_fn(vert) and float attributes from attr_fns{name: fn(vert)}."""
    bm.normal_update()
    cols = [colour_fn(v) if colour_fn else (1, 1, 1, 0) for v in bm.verts]
    attrs = {k: [fn(v) for v in bm.verts] for k, fn in (attr_fns or {}).items()}
    me = bpy.data.meshes.new(name); bm.to_mesh(me)
    ca = me.attributes.new("Col", 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set("color", [c for col in cols for c in col])
    me.color_attributes.active_color = ca
    for k, vals in attrs.items():
        at = me.attributes.new(k, 'FLOAT', 'POINT'); at.data.foreach_set("value", vals)
    if smooth_shading:
        for p in me.polygons: p.use_smooth = True
    return me

def tri_count(me): return sum(len(p.vertices) - 2 for p in me.polygons)

# ----------------------------------------------------------------------------- tubes / ribbons
def frames(pts):
    T = []
    for i in range(len(pts)):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        t = b - a; T.append(t.normalized() if t.length > 1e-9 else Vector((0, 0, 1)))
    N = Vector((1, 0, 0)) if abs(T[0].x) < 0.9 else Vector((0, 1, 0))
    N = (N - T[0] * N.dot(T[0])).normalized(); out = []
    for t in T:
        N = N - t * N.dot(t)
        N = N.normalized() if N.length > 1e-6 else Vector((1, 0, 0))
        out.append((t, N, t.cross(N)))
    return out

def tube(B, pts, radii, sides, col_fn, attr_fn=lambda i, u: {}, cap=True):
    fr = frames(pts); rings = []; n = len(pts)
    for i, (p, (t, N, Bn)) in enumerate(zip(pts, fr)):
        u = i / max(1, n - 1); ring = []
        for k in range(sides):
            a = 2 * math.pi * k / sides
            ring.append(B.vert(p + (N * math.cos(a) + Bn * math.sin(a)) * radii[i], col_fn(i, u), **attr_fn(i, u)))
        rings.append(ring)
    for i in range(n - 1):
        for k in range(sides): B.face(rings[i][k], rings[i][(k + 1) % sides], rings[i + 1][(k + 1) % sides], rings[i + 1][k])
    if cap:
        tip = B.vert(pts[-1] + fr[-1][0] * radii[-1], col_fn(n - 1, 1.0), **attr_fn(n - 1, 1.0))
        for k in range(sides): B.face(rings[-1][k], rings[-1][(k + 1) % sides], tip)
    return rings

def ribbon(B, pts, widths, side0, nx, col_fn, attr_fn=lambda i, u: {}, amp=0.0, freq=0.0, phase=0.0, edge_wave=0.0):
    fr = frames(pts); n = len(pts); S = side0.normalized(); rows = []
    for i, (p, (t, _, _)) in enumerate(zip(pts, fr)):
        S = (S - t * S.dot(t))
        S = S.normalized() if S.length > 1e-6 else Vector((1, 0, 0)); Nrm = t.cross(S); u = i / max(1, n - 1); row = []
        for j in range(nx + 1):
            q = (j / nx - 0.5) * 2; e = abs(q)
            lat = q * widths[i] * 0.5 * (1 + edge_wave * e * math.sin(freq * 1.37 * u * 6.283 + phase + q * 2.1))
            oop = amp * (e ** 1.3) * math.sin(freq * u * 6.283 + phase + q * 1.7)
            row.append(B.vert(p + S * lat + Nrm * oop, col_fn(i, u, e), **attr_fn(i, u)))
        rows.append(row)
    for i in range(n - 1):
        for j in range(nx): B.face(rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j])
    return rows

def ico_bm(subdiv, radius=1.0):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius); return bm

# ----------------------------------------------------------------------------- materials
def export_material(name, base=(0.6, 0.7, 0.75, 1.0), rough=0.9, emit=None, emit_strength=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = base; b.inputs["Roughness"].default_value = rough
    if emit is not None: b.inputs["Emission Color"].default_value = emit; b.inputs["Emission Strength"].default_value = emit_strength
    return m

def preview_material(glow_strength=6.0, rough=0.85):
    """Cycles preview: albedo = COLOR_0 rgb, emission = rgb * glow weight (alpha)."""
    m = bpy.data.materials.new("pv"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_type = 'GEOMETRY'; at.attribute_name = "Col"
    nt.links.new(at.outputs["Color"], b.inputs["Base Color"]); nt.links.new(at.outputs["Color"], b.inputs["Emission Color"])
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = glow_strength
    nt.links.new(at.outputs["Alpha"], mul.inputs[0]); nt.links.new(mul.outputs[0], b.inputs["Emission Strength"])
    b.inputs["Roughness"].default_value = rough
    return m

# ----------------------------------------------------------------------------- scene + export + preview sheet
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def add_object(me, name=None, collection=None):
    ob = bpy.data.objects.new(name or me.name, me); (collection or bpy.context.scene.collection).objects.link(ob); return ob

def export_glb(objs, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_attributes=True, export_colors=True,
                              export_extras=False, export_cameras=False, export_lights=False, export_animations=False, export_yup=True)

def bounds(ob):
    xs = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    return Vector((min(v.x for v in xs), min(v.y for v in xs), min(v.z for v in xs))), Vector((max(v.x for v in xs), max(v.y for v in xs), max(v.z for v in xs)))

def write_meta(path, meta):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True); json.dump(meta, open(path, "w"), indent=1)

def preview_sheet(rows, out, res=(1700, 900), samples=28, anchors=None, glow_strength=6.0, light_power=90.0, spacing=1.2):
    """Arrange objects in rows (list of lists), swap in the preview material, frame by bounding box, light and render."""
    sc = bpy.context.scene; pm = preview_material(glow_strength)
    keep = set(o for row in rows for o in row)
    for o in list(bpy.data.objects):
        if o not in keep: bpy.data.objects.remove(o)
    y = 0.0; allobs = []; widths = []
    for row in rows:
        x = 0.0; rh = 0.0
        for ob in row:
            lo, hi = bounds(ob); w = hi.x - lo.x; d = hi.y - lo.y; rh = max(rh, d)
            ob.location += Vector((x - lo.x, y - (lo.y + hi.y) / 2, -lo.z)); x += w * spacing + 0.5; allobs.append(ob)
            ob.data.materials.clear(); ob.data.materials.append(pm)
        widths.append(x); y -= max(rh, 1.0) * spacing + 1.0
    bpy.context.view_layer.update()
    los = [bounds(o) for o in allobs]
    lo = Vector((min(b[0].x for b in los), min(b[0].y for b in los), min(b[0].z for b in los)))
    hi = Vector((max(b[1].x for b in los), max(b[1].y for b in los), max(b[1].z for b in los)))
    c = (lo + hi) / 2; ext = hi - lo; radius = max(ext.x / (res[0] / res[1]), ext.z * 1.1, ext.y * 0.5, 1.0) * 0.62
    dist = radius / math.tan(math.radians(20)) + ext.y * 0.5
    cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam
    cd.sensor_fit = 'VERTICAL'; cd.angle = math.radians(40); cd.clip_end = 5000
    cam.location = c + Vector((0, -dist * 0.95, dist * 0.28)); cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    for loc, k, col in (((c.x - ext.x * 0.5, c.y - dist * 0.8, c.z + dist * 0.9), 1.0, hexlin("#CFEAFF")[:3]),
                        ((c.x + ext.x * 0.7, c.y - dist * 0.3, c.z + dist * 0.5), 0.45, hexlin("#B8A8FF")[:3])):
        ld = bpy.data.lights.new("l", 'POINT'); ld.energy = light_power * k * dist ** 2; ld.color = col; ld.shadow_soft_size = dist * 0.15
        lo_ = bpy.data.objects.new("l", ld); lo_.location = loc; sc.collection.objects.link(lo_)
    for ob in allobs:                                              # emitter anchors (object custom prop) -> real lights so glow reads
        for an in json.loads(ob.get("anchors", "[]")):
            ld = bpy.data.lights.new("a", 'POINT'); ld.energy = an["strength"] * 3; ld.color = GLOW[an["color"]][:3]; ld.shadow_soft_size = 0.1
            ao = bpy.data.objects.new("a", ld); ao.location = ob.matrix_world @ Vector(an["pos"]); sc.collection.objects.link(ao)
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 3; sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = 'AgX'
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = hexlin("#0B2444"); w.node_tree.nodes["Background"].inputs[1].default_value = 0.9
    sc.render.filepath = out; os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); bpy.ops.render.render(write_still=True); print("PREVIEW", out)
