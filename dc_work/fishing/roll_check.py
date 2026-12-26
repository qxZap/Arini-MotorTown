"""roll_check.py (22 Dec 2026, AP): the Roll Net's parts keep >= 5 mm apart: drum vs the wound net (wrap) and vs the
gauge needle over its whole range. blender -b --python dc_work/fishing/roll_check.py"""
import math, os, sys
import bpy
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fish_models as fm
import sim_plugin as sp
bpy.ops.wm.read_factory_settings(use_empty=True)
drum, wrap = fm.roll_drum().finish(), fm.roll_wrap().finish()
Sm = Matrix.Diagonal((1, -1, 1, 1))
def tree(o): return BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [p.vertices for p in o.data.polygons])
def gap(a, b):
    ta, tb = tree(a), tree(b)
    if ta.overlap(tb): return -1
    return min(min(tb.find_nearest(a.matrix_world @ v.co)[3] for v in a.data.vertices), min(ta.find_nearest(b.matrix_world @ v.co)[3] for v in b.data.vertices))
worst = [("wrap", gap(drum, wrap))]
for k in range(11):
    n = fm.gauge_needle().finish()
    X, Y, Z = sp.rot_axes(0, 0, fm.gauge_angle(k / 10)); C = fm.ROLL_GAUGE
    n.matrix_world = Sm @ Matrix([[X[0], Y[0], Z[0], C[0]], [X[1], Y[1], Z[1], C[1]], [X[2], Y[2], Z[2], C[2]], [0, 0, 0, 1]]) @ Sm
    worst.append((f"needle {k * 10}%", gap(drum, n))); bpy.data.objects.remove(n)
for name, d in worst: print(f"ROLLCHECK drum-{name}: {d * 1000:.0f} mm")
bad = [w for w in worst if w[1] < 0.005]
print("ROLLCHECK " + ("FAILED " + str(bad) if bad else "OK"))
sys.exit(1 if bad else 0)
