"""Phase 4 verification: render the composed world (real GLB assets + real jellyfish) from the chapter cameras.

Loads raw GLBs from .build/raw, instances them from public/world-manifest.json (LOD by distance), lights from the glow emitters,
reuses the Phase 2 light/fog/shaft/snow/camera setup from blockout.py so frames are directly comparable to the storyboards.

  blender -b --factory-startup -P blender/layout/render_world.py -- --p 0.03 0.24 --res 1280 720 --samples 40 --out docs/renders/phase4 --tag desktop
"""
import os, sys, json, math, random, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "../.."))
sys.path.insert(0, os.path.join(HERE, "../lib")); sys.path.insert(0, HERE)
import bpy
from mathutils import Vector, Quaternion
import blockout as G                                   # same CLI flags (--p --res --samples --out --tag) and the Phase 2 look
from common import hexlin as hl, preview_material, GLOW

spec = importlib.util.spec_from_file_location("jb", os.path.join(ROOT, "blender/assets/jellyfish/build.py")); JB = importlib.util.module_from_spec(spec); spec.loader.exec_module(JB)
MAN = json.load(open(os.path.join(ROOT, "public/world-manifest.json")))

GLASS = {"moon", "crown", "comb", "siphono", "salp", "squid", "pteropod", "sponge"}
def glass_material(strength=2.4, name="pv_glass"):
    """Translucent preview for jellies / squid / sponge: mostly transparent, glow weight (vertex alpha) brightens it."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_type = 'GEOMETRY'; at.attribute_name = "Col"
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs[1].default_value = strength; nt.links.new(at.outputs["Color"], em.inputs[0])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader"); fac = nt.nodes.new("ShaderNodeMath"); fac.operation = 'MULTIPLY_ADD'
    nt.links.new(at.outputs["Alpha"], fac.inputs[0]); fac.inputs[1].default_value = 0.75; fac.inputs[2].default_value = 0.22
    nt.links.new(fac.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0]); m.use_backface_culling = False
    return m

def import_glbs():
    src = {}; pm = preview_material(glow_strength=4.0, rough=0.9); pg = glass_material(); pgs = glass_material(0.7, "pv_sponge")
    for fn in ("terrain", "rocks", "coral", "flora", "grotto", "gate", "fauna", "benthos"):
        before = set(bpy.data.objects.keys()); bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, f".build/raw/{fn}.glb"))
        for name in set(bpy.data.objects.keys()) - before:
            ob = bpy.data.objects[name]
            if ob.type == 'MESH':
                me = ob.data; me.use_fake_user = True; me.materials.clear(); me.materials.append((pgs if ob.name.startswith("sponge") else pg) if ob.name.split("_")[0] in GLASS else pm); src[ob.name] = me
            bpy.data.objects.remove(ob)
    return src

JELLY_MATS = {}
def import_jelly():
    before = set(bpy.data.objects.keys()); bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, ".build/raw/jellyfish.glb")); pms = JB.prev_materials(); JELLY_MATS.update(pms)
    new = [bpy.data.objects[n] for n in set(bpy.data.objects.keys()) - before]
    for ob in new:
        if ob.type == 'MESH' and ob.material_slots: ob.material_slots[0].material = pms[ob.material_slots[0].material.name.split(".")[0]]
    return next(o for o in new if o.parent is None)

def lod_for(a, d, s=1.0):
    r = MAN.get("lod", dict(near=30, far=90, scale_k=0.3, skip_mid=["flora_", "coral_", "hang_"])); k = max(1.0, s * r["scale_k"])
    return 0 if d < r["near"] * k else (2 if a.startswith(tuple(r["skip_mid"])) else (1 if d < r["far"] * k else 2))

def build_instances(src, cam):
    made = []; cp = Vector(cam.location)
    def mk(name, loc, quat, scale):
        ob = bpy.data.objects.new(name, src[name]); ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = quat; ob.location = loc; ob.scale = (scale,) * 3
        G.link(ob); made.append(ob)
    T = MAN["terrain"]; nx, ny = T["nx"], T["ny"]
    for k, c in T["chunks"].items():                                  # rows: LOD by distance along the descent only
        d = max(c["min"][1] - cp.y, cp.y - c["max"][1], 0.0)
        if d > 330: continue
        cx, cy = k.split("_"); mk(f"terrain_{cx}_{cy}_L{0 if d < 45 else 1 if d < 110 else 2}", (0, 0, 0), (1, 0, 0, 0), 1.0)
    fwd = (Vector(cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))))
    for it in MAN["instances"]:
        p = Vector(it["p"]); d = (p - cp).length; big = it["a"].startswith(("grotto", "gate")) or it["a"].startswith("spire")
        if d > (400 if big else 230): continue
        if not big and (p - cp).dot(fwd) < -6: continue
        q = it["q"]; f = it.get("f", {})
        if f.get("m") in ("school", "swarm"):                                          # a school / swarm: many copies of one small animal
            if it["a"] == "krill": continue
            rr = random.Random(int(abs(p.x * 7 + p.y * 13 + p.z * 3) * 100)); qq = Quaternion((q[3], q[0], q[1], q[2])); base_yaw = rr.uniform(0, 6.283)
            for _ in range(min(f.get("n", 40), 70)):
                off = Vector((rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(0, 0.6))) * f.get("r", 2.0) * 0.5; pp = p + off; dd = (pp - cp).length
                mk(f'{it["a"]}_L{lod_for(it["a"], dd, it["s"])}', pp, Quaternion((0, 0, 1), base_yaw + rr.uniform(-0.35, 0.35)), it["s"] * rr.uniform(0.9, 1.1))
            continue
        mk(f'{it["a"]}_L{lod_for(it["a"], d, it["s"])}', p, (q[3], q[0], q[1], q[2]), it["s"])
    return made

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    src = import_glbs(); jelly = import_jelly(); sc = bpy.context.scene
    shaft_m = G.light_shafts(); G.marine_snow()
    sun_d = bpy.data.lights.new("GB_downwell", 'SUN'); sun_d.color = G.hexcol("#8FC6DD")[:3]; sun_d.angle = math.radians(12)
    sun = bpy.data.objects.new("GB_downwell", sun_d); sun.rotation_euler = (math.radians(14), math.radians(-8), 0); G.link(sun)
    key_d = bpy.data.lights.new("GB_key", 'SUN'); key_d.color = G.hexcol("#9CC8E8")[:3]; key_d.angle = math.radians(8)
    key = bpy.data.objects.new("GB_key", key_d); key.rotation_mode = 'QUATERNION'; key.rotation_quaternion = Vector((-0.55, 0.45, -0.62)).normalized().to_track_quat('-Z', 'Y'); G.link(key)
    rim_d = bpy.data.lights.new("GB_rim", 'SUN'); rim_d.color = G.hexcol("#8A7CE6")[:3]; rim_d.angle = math.radians(10)
    rim = bpy.data.objects.new("GB_rim", rim_d); rim.rotation_mode = 'QUATERNION'; rim.rotation_quaternion = Vector((0.6, 0.35, -0.55)).normalized().to_track_quat('-Z', 'Y'); G.link(rim)
    fill_d = bpy.data.lights.new("GB_fill", 'SUN'); fill_d.color = G.hexcol("#7FA8C8")[:3]; fill_d.energy = 1.5; fill_d.use_shadow = False
    fill = bpy.data.objects.new("GB_fill", fill_d); fill.rotation_mode = 'QUATERNION'; fill.rotation_quaternion = Vector((0.1, 0.8, -0.3)).normalized().to_track_quat('-Z', 'Y'); G.link(fill)
    fill2_d = bpy.data.lights.new("GB_fill2", 'SUN'); fill2_d.color = G.hexcol("#8A86D8")[:3]; fill2_d.energy = 0.9; fill2_d.use_shadow = False
    fill2 = bpy.data.objects.new("GB_fill2", fill2_d); fill2.rotation_mode = 'QUATERNION'; fill2.rotation_quaternion = Vector((-0.4, -0.6, 0.5)).normalized().to_track_quat('-Z', 'Y'); G.link(fill2)
    cd = bpy.data.cameras.new("GB_cam"); cam = bpy.data.objects.new("GB_cam", cd); G.link(cam); sc.camera = cam
    for m in bpy.data.materials:                                         # emissive meshes must not act as thousands of noisy light sources
        try: m.cycles.emission_sampling = 'NONE'
        except Exception: pass
    jl_d = bpy.data.lights.new("GB_jelly_glow", 'POINT'); jl_d.energy = 160; jl_d.color = G.hexcol("#C9B4FF")[:3]; jl_d.shadow_soft_size = 0.8; jl_d.use_shadow = False
    jl = bpy.data.objects.new("GB_jelly_glow", jl_d); jl.parent = jelly; jl.location = (0, 0, 0.1); G.link(jl)
    if '--no-jglow' in sys.argv: jl_d.energy = 0
    gb = bpy.data.collections["GB"]
    for ob in list(sc.collection.objects): gb.objects.link(ob); sc.collection.objects.unlink(ob)
    sc.render.film_transparent = True; sc.view_layers[0].layer_collection.children["GB_shafts"].exclude = True
    vs = sc.view_layers.new("Shafts"); vs.layer_collection.children["GB"].holdout = True
    aspect = G.RES[0] / G.RES[1]
    for p in G.P_LIST:
        dw, fog, vis, expo = G.light_at(p); boost = G.ss(0.90, 0.97, p)           # the final illumination: everything before it is genuinely dark
        sun_d.energy = 3.5 * dw; key_d.energy = 0.12 + 5.0 * dw + 0.5 * boost; rim_d.energy = 0.10 + 1.2 * dw + 0.25 * boost; fill_d.energy = 0.05 + 1.4 * dw + 0.10 * boost; fill2_d.energy = 0.04 + 0.9 * dw + 0.10 * boost
        for sh in G.SHAFTS: sh.hide_render = dw < 0.05
        shaft_m.node_tree.nodes["Math.001"].inputs[1].default_value = 0.28 * dw
        G.setup_render(fog, vis, expo * (1.0 - 0.32 * boost))                      # lower overall exposure for the illumination
        sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.18 + 0.4 * dw + 0.05 * boost                       # low world ambient (noisy); shadowless fills carry the form instead
        cy = sc.cycles; cy.sample_clamp_direct = 6.0; cy.sample_clamp_indirect = 1.0; cy.use_light_tree = ('--notree' not in sys.argv); cy.max_bounces = 1; cy.diffuse_bounces = 1; cy.glossy_bounces = 1; cy.adaptive_threshold = 0.02
        nt = sc.node_tree; comp = next(n for n in nt.nodes if n.bl_idname == 'CompositorNodeComposite'); from_sock = comp.inputs[0].links[0].from_socket
        ds = nt.nodes.new("CompositorNodeDespeckle"); ds.threshold = 0.35; ds.threshold_neighbor = 0.35
        nt.links.new(from_sock, ds.inputs[1]); nt.links.new(ds.outputs[0], comp.inputs[0])
        c = G.place_camera(p, aspect); c.data.dof.use_dof = True; c.data.dof.aperture_blades = 0; c.data.dof.aperture_fstop = 2.0; c.data.dof.focus_distance = G.N.jelly_frame_at(p)[2]
        jelly.location = G.jelly_world(p, aspect)
        jf = 1.0 + 1.7 * boost                                                       # the jellyfish glows much harder during the illumination
        for mname, mat in JELLY_MATS.items():
            for n in mat.node_tree.nodes:
                if n.bl_idname == 'ShaderNodeEmission':
                    if "base" not in n: n["base"] = n.inputs[1].default_value
                    n.inputs[1].default_value = n["base"] * jf
        jl_d.energy = 160 + 9000 * boost; jl_d.shadow_soft_size = 0.8 + 1.4 * boost; jl_d.color = G.hexcol("#C9B4FF" if boost < 0.05 else "#B8C8FF")[:3]
        bpy.context.view_layer.update()
        made = build_instances(src, c); lights = []
        near = sorted(((Vector(e["p"]) - c.location).length, i) for i, e in enumerate(MAN["emitters"]))
        for d, i in ([] if '--no-emit' in sys.argv else [t for t in near if t[0] < 45][:32]):                     # nearest 32, like the runtime glow field
            e = MAN["emitters"][i]; ep = Vector(e["p"])
            ld = bpy.data.lights.new("e", 'POINT'); ld.energy = e["s"] * 16.0 * (1.0 + 0.3 * boost); ld.color = GLOW[e["c"]][:3]
            ld.shadow_soft_size = max(1.0, e["r"] * 8); ld.use_shadow = ('--shadow' in sys.argv)                   # soft, shadowless glow -> no noisy speckle
            lo = bpy.data.objects.new("e", ld); lo.location = ep; G.link(lo); lights.append(lo)
        pulse = None
        if p >= 0.93:
            gz = [i for i in MAN["instances"] if i["a"] == "gate"][0]["p"][2]
            pd = bpy.data.lights.new("pulse", 'POINT'); pd.energy = 4.0e3; pd.color = G.hexcol("#A6FFF4")[:3]; pd.shadow_soft_size = 6.0
            pulse = bpy.data.objects.new("pulse", pd); pulse.location = (0, 142, gz + 8); G.link(pulse)
        sc.render.filepath = os.path.join(G.OUT, f"world_{G.TAG}_p{p:.2f}.png"); bpy.ops.render.render(write_still=True)
        print("RENDERED", p, sc.render.filepath, "instances", len(made), "lights", len(lights))
        for o in made + lights + ([pulse] if pulse else []): bpy.data.objects.remove(o)

if __name__ == "__main__":
    main()
