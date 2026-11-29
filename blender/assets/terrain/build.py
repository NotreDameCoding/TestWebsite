"""Phase 4: seabed terrain -> .build/raw/terrain.glb  (24 m chunks x 3 LODs, skirted so LOD seams never show cracks).

  blender -b --factory-startup -P blender/assets/terrain/build.py -- [--export .build/raw/terrain.glb] [--meta .build/raw/terrain.meta.json] [--preview out.png]
Nodes: terrain_0_<row>_L<lod> (one full-width row per node, 24 m deep); vertex positions are WORLD coordinates (not instanced).
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../lib"))
from common import *
from world import *

LOD_CELLS = (32, 16, 8)          # cells per 24 m chunk edge: 0.75 m, 1.5 m, 3 m
SKIRT = (0.7, 1.4, 2.4)

def make_chunk(cx, cy, lod):
    """One full-width ROW of terrain (cx is always 0): no left-right seams; LOD changes only along the descent, hidden by skirts."""
    nyc = LOD_CELLS[lod]; step = CHUNK / nyc; nxc = int(round((X_MAX - X_MIN) / step)); x0 = X_MIN; y0 = Y_MIN + cy * CHUNK
    H = {}
    for j in range(-1, nyc + 2):                      # one extra ring for slope/cavity estimation
        for i in range(-1, nxc + 2): H[(i, j)] = terrain_height(x0 + i * step, y0 + j * step)
    B = MB(); idx = {}; NRM = []
    for j in range(nyc + 1):
        for i in range(nxc + 1):
            x, y, h = x0 + i * step, y0 + j * step, H[(i, j)]
            dx = (H[(i + 1, j)] - H[(i - 1, j)]) / (2 * step); dy = (H[(i, j + 1)] - H[(i, j - 1)]) / (2 * step)
            nz = 1.0 / math.sqrt(1 + dx * dx + dy * dy)
            lap = (H[(i + 1, j)] + H[(i - 1, j)] + H[(i, j + 1)] + H[(i, j - 1)] - 4 * H[(i, j)]) / (step * step)
            idx[(i, j)] = B.vert((x, y, h), terrain_color(x, y, h, nz, 0.7 - 0.25 * lap)); NRM.append(Vector((-dx, -dy, 1.0)).normalized())   # analytic normal from the GLOBAL height field
    for j in range(nyc):
        for i in range(nxc): B.face(idx[(i, j)], idx[(i + 1, j)], idx[(i + 1, j + 1)], idx[(i, j + 1)])
    edge = [[(i, 0) for i in range(nxc + 1)], [(nxc, j) for j in range(nyc + 1)], [(i, nyc) for i in range(nxc, -1, -1)], [(0, j) for j in range(nyc, -1, -1)]]
    for loop in edge:                                 # skirt: hides LOD steps between rows
        sk = [B.vert((B.v[idx[p]][0], B.v[idx[p]][1], B.v[idx[p]][2] - SKIRT[lod]), B.col[idx[p]]) for p in loop]; NRM.extend(NRM[idx[p]] for p in loop)
        for a in range(len(loop) - 1): B.face(idx[loop[a]], idx[loop[a + 1]], sk[a + 1], sk[a])
    me = B.build(f"terrain_{cx}_{cy}_L{lod}")
    me.normals_split_custom_set_from_vertices([tuple(n) for n in NRM])        # seamless shading across rows and LODs
    lo = [min(v[k] for v in B.v) for k in range(3)]; hi = [max(v[k] for v in B.v) for k in range(3)]
    return me, lo, hi

if __name__ == "__main__":
    clear_scene(); mat = export_material("TerrainMat", (0.8, 0.85, 0.9, 1.0), 0.95)
    nx = 1; ny = int(round((Y_MAX - Y_MIN) / CHUNK))              # rows: one chunk wide (full X range), ny rows along the descent
    objs, meta = [], dict(chunk=CHUNK, x_min=X_MIN, y_min=Y_MIN, nx=nx, ny=ny, lod_cells=LOD_CELLS, chunks={})
    for cy in range(ny):
        for cx in range(nx):
            for lod in range(3):
                me, lo, hi = make_chunk(cx, cy, lod); me.materials.append(mat); objs.append(add_object(me))
                c = meta["chunks"].setdefault(f"{cx}_{cy}", dict(min=[round(v, 2) for v in lo], max=[round(v, 2) for v in hi], tris={}))
                c["tris"][str(lod)] = tri_count(me)
    meta["total_tris"] = sum(sum(c["tris"].values()) for c in meta["chunks"].values())
    print("TERRAIN", len(objs), "nodes", meta["total_tris"], "tris;", {l: sum(c["tris"][str(l)] for c in meta["chunks"].values()) for l in range(3)})
    if arg("--export"): export_glb(objs, arg("--export"))
    if arg("--meta"): write_meta(arg("--meta"), meta)
    if arg("--preview"):
        sc = bpy.context.scene
        for o in objs:
            if not o.name.endswith("L1"): bpy.data.objects.remove(o)
            else: o.data.materials.clear(); o.data.materials.append(preview_material(0.0))
        cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam
        cd.angle = math.radians(60); cd.clip_end = 2000; cd.sensor_fit = 'VERTICAL'
        cam.location = (-70, -34, 28); cam.rotation_euler = (Vector((0, 70, -62)) - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()
        sd = bpy.data.lights.new("s", 'SUN'); sd.energy = 3.2; sd.color = hexlin("#CFEAFF")[:3]; sd.angle = 0.2
        so = bpy.data.objects.new("s", sd); so.rotation_euler = (math.radians(50), math.radians(10), math.radians(25)); sc.collection.objects.link(so)
        sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 24; sc.cycles.use_denoising = False
        sc.render.resolution_x, sc.render.resolution_y = 1600, 900; sc.view_settings.view_transform = 'AgX'
        w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = hexlin("#0B2444"); w.node_tree.nodes["Background"].inputs[1].default_value = 0.8
        sc.render.filepath = arg("--preview"); bpy.ops.render.render(write_still=True); print("PREVIEW", arg("--preview"))
