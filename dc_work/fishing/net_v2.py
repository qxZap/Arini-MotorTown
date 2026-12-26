"""The trawl net v2 (24 Dec 2026, crane2 round; approved the same evening, fish_models.net_deployed() returns it).

User: "the net mesh is a bulb with a net at the bottom and no ring at the mouth -- design a proper trawl/cage net with a
visible mouth ring/frame". This keeps SM_BT_TrawlNet's frame of reference (UE metres, origin = the headline's middle at the
surface, mouth +X, cod end 7 m aft along -X, the otter boards at fish_models.DOORS, the floats on the mouth's top edge where
fishing.hpp kFloatP puts them), so the plugin needs no change when it replaces fish_models.net_deployed():

  mouth frame   a steel hoop round the mouth ellipse (the headline is its top: the floats ride on it), bobbins on its
                bottom arc (the ground rope), the bridles from the otter boards to its sides
  body          a straight-sided funnel (no bulb) tapering to the cod end, four lengthwise selvedge ropes, rope hoops
  cod end       a constant tube over the last 1.5 m with a steel ring at its throat and a tied purse at the end

blender -b --python net_v2.py -- <png dir>       renders BT_net_*.png (preview only: no FBX, nothing imported)
Every piece is a closed solid (fish_models.Part.finish asserts it).
"""
import bpy, sys, os, math
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fish_models as fm
from fish_models import U, Part

NET_LEN = fm.NET_LEN                      # 7 m
TOP = fm.NET_TOP                          # the netting's top, just under the headline
FR_RY, FR_RZ = 2.10, 1.30                 # the mouth frame's ellipse (half width, half height)
FR_CZ = TOP - FR_RZ                       # its centre: the top of the frame is the headline
FR_BAR = 0.07                             # the frame tube's radius
COD_R, COD_T = 0.42, 0.78                 # cod-end radius, and where the funnel becomes the cod end


def body_ring(t):
    """centre x, ry, rz, centre z of the netting at t (0 mouth .. 1 cod end): a straight cone to the cod end, then a tube.
    The netting's top stays level under the headline for the first half, then the cod end drops to hang 1 m lower."""
    if t <= COD_T:
        u = t / COD_T
        e = u ** 1.15                                  # nearly straight sides: a cone, not a bulb
        ry = (FR_RY - FR_BAR) * (1 - e) + COD_R * e
        rz = (FR_RZ - FR_BAR) * (1 - e) + COD_R * e
    else:
        ry = rz = COD_R
    drop = 1.0 * max(0.0, (t - 0.45) / 0.55) ** 1.5    # the cod end sags
    return -NET_LEN * t, ry, rz, TOP - rz - drop


def ell(cx, ry, rz, cz, a):
    return U(cx, math.cos(a) * ry, cz + math.sin(a) * rz)


def net_v2():
    p = Part("SM_BT_TrawlNet")
    ts = [k / 12 for k in range(13)]
    p.loft([(U(x, 0, cz), ry, rz) for x, ry, rz, cz in map(body_ring, ts)], "Net", 0.03)   # the netting shell (masked in game)
    # the mouth frame: one closed steel hoop, just outside the netting's lip
    N = 56
    p.sweep([ell(0.04, FR_RY, FR_RZ, FR_CZ, 2 * math.pi * k / N) for k in range(N)], FR_BAR, "Paint", seg=10, closed=True)
    # bobbins on the frame's bottom arc (the ground rope): rubber discs threaded on it, 1 cm proud of the bar all round
    for k in range(7):
        a = math.radians(-90 + (k - 3) * 17)
        c = ell(0.04, FR_RY, FR_RZ, FR_CZ, a)
        tang = Vector((0, -math.sin(a) * FR_RY, math.cos(a) * FR_RZ)); tang.y = -tang.y; tang.normalize()
        p.cyl(c - tang * 0.07, c + tang * 0.07, FR_BAR + 0.09, "Rubber", seg=14)
    # rope hoops round the body, 1 cm off the netting; a steel ring at the cod end's throat
    for t, r, m in ((0.22, 0.025, "Rope"), (0.44, 0.025, "Rope"), (0.62, 0.025, "Rope"), (COD_T, 0.04, "Steel")):
        x, ry, rz, cz = body_ring(t)
        p.sweep([ell(x, ry + r + 0.04, rz + r + 0.04, cz, 2 * math.pi * k / 40) for k in range(40)], r, m, seg=8, closed=True)
    # four selvedge ropes from the frame to the cod end, along the netting (2 cm off it)
    for a in (math.pi / 2, -math.pi / 2, 0.0, math.pi):
        pts = []
        for k in range(25):
            t = 0.01 + 0.98 * k / 24
            x, ry, rz, cz = body_ring(t)
            pts.append(ell(x, ry + 0.045, rz + 0.045, cz, a))
        p.sweep(pts, 0.02, "Rope", seg=6)
    # the cod end tied off: a purse knot and its strap
    x, ry, rz, cz = body_ring(1.0)
    p.sphere(U(x - 0.18, 0, cz), (0.22, 0.22, 0.22), "Rope", seg=10)
    p.cyl(U(x + 0.10, 0, cz), U(x - 0.02, 0, cz), COD_R + 0.04, "Strap", seg=20)
    # otter boards and bridles (to the frame's sides, upper and lower)
    for d, y in zip(fm.DOORS, (-2.4, 2.4)):
        p.box(d, (0.9, 0.10, 0.65), "Paint", rot=Matrix.Rotation(math.radians(-18 if y < 0 else 18), 4, "Z"))
        s = 1 if y > 0 else -1
        up = ell(0.04, FR_RY, FR_RZ, FR_CZ, math.radians(90 - s * 55))      # frame points on that side
        lo = ell(0.04, FR_RY, FR_RZ, FR_CZ, math.radians(-90 + s * 55))
        p.cyl(d + Vector((0, 0, 0.2)), up, 0.02, "Rope", seg=6)
        p.cyl(d + Vector((0, 0, -0.2)), lo, 0.02, "Rope", seg=7)
    return p


def net_grid_v2(name="NetGridV2", seg=48):
    """Preview only: the netting as diamond cords along the same profile (the game draws the shell with the masked net)."""
    n = 40
    me = bpy.data.meshes.new(name); verts, faces = [], []
    for j in range(n):
        x, ry, rz, cz = body_ring(j / (n - 1))
        for k in range(seg):
            verts.append(ell(x, ry, rz, cz, 2 * math.pi * (k + 0.5 * (j % 2)) / seg))
    for j in range(n - 1):
        for k in range(seg):
            a, b = j * seg + k, j * seg + (k + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    me.from_pydata(verts, [], faces)
    me.materials.append(fm.mat("Net"))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    w = o.modifiers.new("W", "WIREFRAME"); w.thickness = 0.014
    return o


def render(out):
    sc = bpy.context.scene
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    new = net_v2().finish()
    shell_mi = [i for i, m in enumerate(new.data.materials) if m.name.startswith("Net")]
    import bmesh                                                       # preview: the shell's faces go, the cords show
    bm = bmesh.new(); bm.from_mesh(new.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in shell_mi], context="FACES_ONLY")
    bm.to_mesh(new.data); bm.free()
    net_grid_v2()
    # the old net beside it for the comparison shot (moved 7 m to +Y)
    old = fm.net_deployed_v1().finish(); old.location = (0, -7.5, 0)
    oldg = fm.net_grid("OldGrid"); oldg.location = (0, -7.5, 0)
    for o in (old,):
        bm = bmesh.new(); bm.from_mesh(o.data)
        mi = [i for i, m in enumerate(o.data.materials) if m.name.startswith("Net")]
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in mi], context="FACES_ONLY")
        bm.to_mesh(o.data); bm.free()
    wo = oldg.modifiers.new("W", "WIREFRAME"); wo.thickness = 0.014
    # floats where fishing.hpp puts them (kFloatP: radii 190 x 110 cm, centre -110 cm, net space)
    fl = fm.net_float().finish()
    for i in range(11):
        a = math.pi * (0.15 + 0.7 * i / 10)
        c = fl.copy(); c.data = fl.data; bpy.context.scene.collection.objects.link(c)
        c.location = U(0.04, math.cos(a) * 1.9, -1.1 + math.sin(a) * 1.1)
        c2 = fl.copy(); c2.data = fl.data; bpy.context.scene.collection.objects.link(c2)
        c2.location = c.location + Vector((0, -7.5, 0)); c2["old"] = 1
    bpy.data.objects.remove(fl)
    # sea surface hint: a thin translucent plane at z 0
    bpy.ops.mesh.primitive_plane_add(size=60, location=(-3, -4, 0.0))
    sea = bpy.context.active_object
    ms = bpy.data.materials.new("Sea"); ms.use_nodes = True
    b = next(n for n in ms.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (0.05, 0.25, 0.35, 1); b.inputs["Alpha"].default_value = 0.18
    try: ms.surface_render_method = "BLENDED"
    except Exception: ms.blend_method = "BLEND"
    sea.data.materials.append(ms)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(40), 0, math.radians(30)); sun.data.energy = 3.5
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.68, 0.80, 1)
    eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in eng else "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    shots = {"front": (U(6.5, -5.5, 1.2), U(-2.5, 0, -1.3), 32), "side": (U(-3.5, -11, -0.6), U(-3.5, 0, -1.4), 35),
             "back": (U(-12, 4.5, 0.8), U(-3, 0, -1.4), 35), "above": (U(-3.2, -1, 10), U(-3.2, 0, -1.2), 30),
             "compare": (U(13, 3.75, 4.5), U(-3.5, 3.75, -1.5), 24)}
    for name, (eye, at, lens) in shots.items():
        cam.location = eye; cam.rotation_euler = (at - eye).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens
        sea.hide_render = name in ("side", "front", "back", "compare")
        for o in (old, oldg, *[o for o in bpy.data.objects if o.get("old")]): o.hide_render = name != "compare"
        sc.render.filepath = os.path.join(out, f"BT_net_{name}.png"); bpy.ops.render.render(write_still=True)
    print("NETV2 rendered", list(shots))


if __name__ == "__main__":
    render(sys.argv[-1])
