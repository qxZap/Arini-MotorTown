"""preview_meshes.py (23 Dec 2026): one shop / held preview mesh per net item -- the user: "the small and the big net crane
show the same preview model" (every row used the vanilla plastic crate).

blender -b --python dc_work/fishing/preview_meshes.py -- dc_work/fishing/fbx_game
  SM_BT_NetCranePreview     the folded crane as sold, its net bundle on the hook (render_items.py's pose)
  SM_BT_NetCraneBigPreview  the same arm in the trawler's red-orange (its icon's colour) with the x4 bundle (relative x1.6)
  SM_BT_RollNetPreview      the drum with its wound net
Material slots keep the parts' role names, so w_crane_mats.py dresses them like the crane itself.
"""
import os, sys
import bpy
from mathutils import Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fish_models as fm
import sim_plugin as sp
import fish_export as fx   # bake_colours / uv_all / export (its own main does not run on import)

OUT = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
Sm = Matrix.Diagonal((1, -1, 1, 1))
def ue(M): m = Matrix(M); m[0][3] /= 100; m[1][3] /= 100; m[2][3] /= 100; return Sm @ m @ Sm
def xf3(loc, P, Y, R):
    X, Yx, Z = sp.rot_axes(P, Y, R)
    return [[X[0], Yx[0], Z[0], loc[0]], [X[1], Yx[1], Z[1], loc[1]], [X[2], Yx[2], Z[2], loc[2]], [0, 0, 0, 1]]
def sc(M, k): return [[M[i][j] * (k if j < 3 else 1) for j in range(4)] for i in range(3)] + [M[3]]
BIG_PAINT = (0.70, 0.18, 0.06, 1)


def placed(parts):
    """[(object, UE matrix)] -> one joined object named after the first."""
    objs = []
    for o, M in parts:
        o.matrix_world = ue(M); objs.append(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return objs[0]


def crane(name, bag_scale):
    o = {k: f().finish() for k, f in {"Base": fm.crane_base, "Slew": fm.crane_slew, "S1": fm.crane_s1, "S2": fm.crane_s2,
                                      "S3": fm.crane_s3, "Hook": lambda: fm.hook_block(ring=False), "Bag": fm.bag_stowed,
                                      "Gauge": fm.gauge_needle}.items()}
    phi = sp.P["FOLD"]                                             # render_items.crane at (0,0,0), scale 1
    base = sp.xf((0, 0, 0), 0, 0, (1, 1, 1)); jp = [phi[0], phi[1] + 180 - phi[0], phi[2] - phi[1] - 180]
    slew = sp.mul(base, sp.xf((0, 0, 100), 0, 0))
    s1 = sp.mul(slew, sp.xf((0, 0, 25), -jp[0])); s2 = sp.mul(s1, sp.xf((0, 0, 220), -jp[1])); s3 = sp.mul(s2, sp.xf((0, 0, -200), -jp[2]))
    tip = sp.apply(s3, (0, 90, 171))
    M = {"Base": base, "Slew": slew, "S1": s1, "S2": s2, "S3": s3,
         "Hook": xf3([tip[0], tip[1], tip[2] - 35], 0, 0, 0),
         "Bag": sc(xf3([tip[0], tip[1], tip[2] - 115], 0, 0, 0), bag_scale),
         "Gauge": sp.mul(base, xf3([c * 100 for c in fm.GAUGE_C], 0, 0, fm.gauge_angle(0.62)))}
    ob = placed([(o[k], M[k]) for k in ("Base", "Slew", "S1", "S2", "S3", "Hook", "Bag", "Gauge")])
    ob.name = ob.data.name = name
    return ob


def roll(name):
    B = sp.xf((0, 0, 0), 0, 0, (1, 1, 1))
    ob = placed([(fm.roll_drum().finish(), B), (fm.roll_wrap().finish(), B),
                 (fm.gauge_needle().finish(), sp.mul(B, xf3([c * 100 for c in fm.ROLL_GAUGE], 0, 0, fm.gauge_angle(0.62))))])
    ob.name = ob.data.name = name
    return ob


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for ob, paint in ((crane("SM_BT_NetCranePreview", 1.0), None), (crane("SM_BT_NetCraneBigPreview", 1.6), BIG_PAINT),
                      (roll("SM_BT_RollNetPreview"), None)):
        fx.bake_colours(ob)
        if paint:   # the big crane in its icon's red-orange: every Paint face
            ca = ob.data.color_attributes["Col"]
            for p in ob.data.polygons:
                m = ob.data.materials[p.material_index]
                if m and m.name.split(".")[0].startswith("Paint"):
                    for li in p.loop_indices: ca.data[li].color = paint
        fx.uv_all(ob)
        fx.export([ob], ob.name)
        d = [max(v.co[i] for v in ob.data.vertices) - min(v.co[i] for v in ob.data.vertices) for i in range(3)]
        assert all(x > 0.3 for x in d), (ob.name, d)
        print("PREVIEW", ob.name, "%.2f x %.2f x %.2f m" % tuple(d), len(ob.data.polygons), "faces", [m.name for m in ob.data.materials])
