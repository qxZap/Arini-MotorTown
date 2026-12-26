# one-off (25 Dec): export only the three catch sacks (rope structure added), the fish_export.py way
import sys, os, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
import fish_export as fe, fish_models as fm
for r in fm.REGIONS:
    o = fm.sack_cargo(r)
    if not o.data.color_attributes: fe.bake_colours(o)
    fe.uv_all(o); fe.export([o], o.name)
    print("SACKEXPORT", o.name, fm.stats(o))
    bpy.data.objects.remove(o)
