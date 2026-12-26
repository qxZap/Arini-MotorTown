"""render_crane7.py (25 Dec 2026): look previews of the crane7 end gear, from hook_check.py's simulated poses.

    python dc_work/fishing/hook_check.py
    blender -b --python dc_work/fishing/render_crane7.py -- <png dir>

Every piece is placed with the transforms the plugin gives it (poses.json): the arm (S3 from the sim, S1/S2/slew by the same
chain), the new gear SM_BT_NetHookRing (hook_ring.py), the whip and both net lines as the exact cylinders the plugin draws,
the bundle on the hook / lowered, the net v2 at its morph scale. Writes BT_crane7_<case>_t<t>.png (close on the crane end)
and BT_crane7_end_before_after.png (old block and the missing whip vs. the new ring gear, same pose).
"""
import json, math, os, sys
import bpy
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fish_models as fm, hook_ring as hr
OUT = sys.argv[sys.argv.index("--") + 1]
os.makedirs(OUT, exist_ok=True)
POSES = json.load(open(os.path.join(HERE, "work", "crane7", "poses.json")))
Sm = Matrix.Diagonal((1, -1, 1, 1))
COL = {"Paint": (0.035, 0.035, 0.04, 1), "Steel": (0.40, 0.42, 0.44, 1), "Rubber": (0.05, 0.05, 0.05, 1), "Rope": (0.50, 0.40, 0.24, 1),
       "Net": (0.10, 0.30, 0.20, 1), "Float": (0.95, 0.35, 0.05, 1), "Strap": (0.85, 0.75, 0.10, 1)}


def M_ue(loc, axes, scale=(1, 1, 1)):
    """UE transform (cm, axes as columns) -> Blender world matrix (m, y flipped)."""
    m = Matrix(((axes[0][0] * scale[0], axes[1][0] * scale[1], axes[2][0] * scale[2], loc[0] / 100),
                (axes[0][1] * scale[0], axes[1][1] * scale[1], axes[2][1] * scale[2], loc[1] / 100),
                (axes[0][2] * scale[0], axes[1][2] * scale[1], axes[2][2] * scale[2], loc[2] / 100), (0, 0, 0, 1)))
    return Sm @ m @ Sm


def rot_axes(P, Y, R):
    k = math.pi / 180; SP, CP, SY, CY, SR, CR = math.sin(P * k), math.cos(P * k), math.sin(Y * k), math.cos(Y * k), math.sin(R * k), math.cos(R * k)
    return ((CP * CY, CP * SY, SP), (SR * SP * CY - CR * SY, SR * SP * SY + CR * CY, -SR * CP), (-(CR * SP * CY + SR * SY), CY * SR - CR * SP * SY, CR * CP))


def child(parent, loc, P=0, Y=0, R=0):
    """the UE component chain (uniform scale): parent = (loc, axes, s)"""
    pl, pa, ps = parent
    w = [pl[i] + (pa[0][i] * loc[0] + pa[1][i] * loc[1] + pa[2][i] * loc[2]) * ps for i in range(3)]
    a = rot_axes(P, Y, R)
    ax = tuple(tuple(pa[0][i] * v[0] + pa[1][i] * v[1] + pa[2][i] * v[2] for i in range(3)) for v in a)
    return (w, ax, ps)


def mats(o):
    for i, m in enumerate(o.data.materials):
        name = m.name.split(".")[0]
        nm = bpy.data.materials.get("R_" + name) or bpy.data.materials.new("R_" + name)
        nm.use_nodes = True; b = next(n for n in nm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Base Color"].default_value = COL.get(name, (0.5, 0.5, 0.5, 1)); b.inputs["Roughness"].default_value = 0.9
        b.inputs["Metallic"].default_value = 0.0
        o.data.materials[i] = nm


TEMPL = {}
def piece(key, maker):
    if key not in TEMPL:
        o = maker().finish(); mats(o); o.hide_render = True; o.hide_viewport = True; TEMPL[key] = o
    c = TEMPL[key].copy(); c.hide_render = False; c.hide_viewport = False; bpy.context.scene.collection.objects.link(c); return c


def rope(a, b, r, mat="Rope"):
    """the plugin's cylinder: wire mesh 1 m along -Z, from a to b (UE cm)"""
    d = [b[i] - a[i] for i in range(3)]; L = math.sqrt(sum(x * x for x in d)); dg = 180 / math.pi
    P, Y = math.atan2(math.hypot(d[0], d[1]), -d[2]) * dg, math.atan2(d[1], d[0]) * dg
    o = piece("wire", fm.wire)
    o.matrix_world = M_ue(a, rot_axes(P, Y, 0), (r / 50, r / 50, L / 100)); return o


def clear():
    for o in list(bpy.context.scene.collection.objects):
        if not o.hide_viewport: bpy.data.objects.remove(o)


def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in eng else "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 1400, 1000
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.65, 0.75, 1)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sun.data.energy = 4; sun.rotation_euler = (math.radians(40), 0, math.radians(30))
    sc.collection.objects.link(sun); sun.hide_viewport = True   # kept by clear()
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.hide_viewport = True
    return sc, cam


def shoot(sc, cam, at_ue, eye_off_m, lens, path):
    at = Vector((at_ue[0] / 100, -at_ue[1] / 100, at_ue[2] / 100)); eye = at + Vector(eye_off_m)
    cam.location = eye; cam.rotation_euler = (at - eye).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)


def build(p, gear="ring"):
    big = p["case"].endswith("big")
    if big:
        import crane_big
        fns = crane_big.build_fns(fm)
        mk = {"Base": fns[0], "Slew": fns[1], "S1": fns[2], "S2": fns[3], "S3": fns[4]}
    else:
        mk = {"Base": fm.crane_base, "Slew": fm.crane_slew, "S1": fm.crane_s1, "S2": fm.crane_s2, "S3": fm.crane_s3}
    s = p["s"]; F = (p["F"][0], p["F"][1], s)
    phi, psi = p["phi"], p["psi"]
    a2 = phi[1] + 180; th = (phi[0], a2 - phi[0], phi[2] - a2)
    slew = child(F, (0, 0, 100), 0, psi, 0); s1 = child(slew, (0, 0, 25), -th[0]); s2 = child(s1, (0, 0, 220), -th[1]); s3 = child(s2, (0, 0, -200), -th[2])
    for name, x in (("Base", F), ("Slew", slew), ("S1", s1), ("S2", s2), ("S3", s3)):
        o = piece(("big" if big else "small") + name, mk[name]); o.matrix_world = M_ue(x[0], x[1], (s, s, s))
    S3loc = p["S3"][0]
    assert max(abs(S3loc[i] - s3[0][i]) for i in range(3)) < 0.01, "the arm chain disagrees with the sim"
    hd = p["hd"]
    if gear == "ring":
        g = piece("ring", hr.hook_ring); g.matrix_world = M_ue(p["gear"][0], p["gear"][1], (s, s, s))
        rope(p["whip"][0], p["whip"][1], 1.6 * s)
        for a, b in p["lines"]: rope(a, b, 2.2 if s < 2 else 3.0)
    else:   # the old block as the game shows it today: the hook block at 35 cm, no whip
        tip = [p["whip"][0][i] for i in range(3)]
        T = [p["gear"][0][i] - hd[i] * 60 * s for i in range(3)]
        g = piece("old", fm.hook_block); g.matrix_world = M_ue([T[i] + hd[i] * 35 * s for i in range(3)], p["gear"][1], (s, s, s))
    if p["net"] is None:                                           # the bundle on the hook
        thr = p["throat"] if gear == "ring" else [p["gear"][0][i] - hd[i] * 60 * s + hd[i] * 115 * s for i in range(3)]
        b = piece("bag", fm.bag_stowed); b.matrix_world = M_ue(thr, p["gear"][1], (s, s, s))
    elif p["open"] <= 0:                                           # lowered on the two net lines
        b = piece("bag", fm.bag_stowed); b.matrix_world = M_ue(p["net"][0], p["F"][1], (p["size"],) * 3)
    else:
        n = piece("net", fm.net_deployed); n.matrix_world = M_ue(p["net"][0], p["net"][1], p["net"][2])


sc, cam = setup()
files = []
for p in POSES:
    clear(); build(p)
    s = p["s"]; J = p["gear"][0]
    look = [J[i] * 0.6 + p["whip"][0][i] * 0.4 for i in range(3)]
    f = os.path.join(OUT, f"BT_crane7_{p['case']}_t{int(p['t']):02d}.png")
    shoot(sc, cam, look, (2.2 * s, -3.0 * s, 0.9 * s) if p["open"] < 0.5 else (4.5 * s, -6.5 * s, 2.5 * s), 35, f)
    files.append(f)
# the end, old vs new, same pose (trawler, arm out, bundle on the hook)
p = next(q for q in POSES if q["case"] == "trawler_small_x2.5" and q["t"] == 7.0)
for g in ("old", "ring"):
    clear(); build(p, g)
    J = p["gear"][0]; look = [J[i] * 0.55 + p["whip"][0][i] * 0.45 for i in range(3)]
    shoot(sc, cam, look, (2.4 * p["s"], -2.6 * p["s"], 0.4 * p["s"]), 40, os.path.join(OUT, f"_crane7_end_{g}.png"))
print("RENDERED", len(files))
