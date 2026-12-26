import sys; sys.path.insert(0, r"D:/MTLiveMap/dc_work/rig/r26")
from common import *
import os
o = load_rig(); me = o.data
print("RIG", len(me.polygons), [m.name for m in me.materials], [min(v.co[i] for v in me.vertices) for i in range(3)], [max(v.co[i] for v in me.vertices) for i in range(3)])
img = bpy.data.images.load(r"D:/MTLiveMap/dc_work/rig/T_BT_OilRig_Palette.png")
for m in me.materials:
    m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; nt.links.new(t.outputs[0], b.inputs[0]); nt.nodes.active = t
sc = bpy.context.scene; sc.render.engine = "BLENDER_WORKBENCH"; s = sc.display.shading; s.light = "STUDIO"; s.color_type = "TEXTURE"; s.show_cavity = True; s.show_shadows = True
s.background_type = "VIEWPORT"; s.background_color = (.6, .75, .85)
O = os.environ["OUT"]
for n, e, a, l in (("sw", (-130, -150, 80), (0, 0, 40), 40), ("ne", (130, 150, 80), (0, 0, 40), 40), ("se", (130, -140, 70), (0, 0, 40), 40), ("nw", (-130, 140, 70), (0, 0, 40), 40), ("top", (0, -1, 260), (0, 0, 30), 60)):
    shoot(f"{O}/look_{n}.png", e, a, l)
