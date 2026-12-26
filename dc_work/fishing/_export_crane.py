# one-off (crane2 round 3): export only the crane meshes whose hoses were removed, the fish_export.py way
import sys, os, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
import fish_export as fe, fish_models as fm, crane_big
objs = [f().finish() for f in (fm.crane_base, fm.crane_s1, fm.crane_s2, fm.crane_s3)]
objs += [o for o in crane_big.parts(fm) if o.name == "SM_BT_NetCraneBaseBig"]
for o in objs:
    if not o.data.color_attributes: fe.bake_colours(o)
    fe.uv_all(o); fe.export([o], o.name)
    print("CRANEEXPORT", o.name, fm.stats(o))
