# one-off: export only SM_BT_TrawlNet the fish_export.py way (bake colours, UVs, FBX). blender -b --python _export_net.py -- <out>
import sys, os, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
import fish_export as fe, fish_models as fm
o = fm.net_deployed().finish()
if not o.data.color_attributes: fe.bake_colours(o)
fe.uv_all(o); fe.export([o], o.name)
print("NETEXPORT", o.name, fm.stats(o))
