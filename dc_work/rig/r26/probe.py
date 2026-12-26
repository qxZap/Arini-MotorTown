"""Read-only: what stands in the derrick, on the helideck, the flare tip and the crane tips."""
import sys, os; sys.path.insert(0, r"D:/MTLiveMap/dc_work/rig/r26")
from common import *
import numpy as np
o = load_rig(); me = o.data
co = np.empty(len(me.vertices)*3); me.vertices.foreach_get("co", co); co = co.reshape(-1,3)
def rng(m, n): 
    p = co[m]; print(n, len(p), p.min(0).round(1) if len(p) else "", p.max(0).round(1) if len(p) else "")
for z in range(28, 106, 4):
    m=(abs(co[:,0])<14)&(abs(co[:,1])<14)&(co[:,2]>=z)&(co[:,2]<z+4); rng(m, f"derrick z{z}")
    m=(abs(co[:,0])<4)&(abs(co[:,1])<4)&(co[:,2]>=z)&(co[:,2]<z+4); rng(m, f"   core z{z}")
i=np.argsort(-co[:,2])[:5]; print("TOP", co[i].round(1))
i=np.argsort(-co[:,0])[:5]; print("MAXX", co[i].round(1))
m=(co[:,2]>75)&(abs(co[:,0])>20); 
from collections import Counter
print(Counter(map(tuple,(co[m][:,:2]//6*6).astype(int))).most_common(12))
me.calc_loop_triangles()
O=os.environ["OUT"]
img = bpy.data.images.load(r"D:/MTLiveMap/dc_work/rig/T_BT_OilRig_Palette.png")
for mt in me.materials:
    mt.use_nodes=True; nt=mt.node_tree; t=nt.nodes.new("ShaderNodeTexImage"); t.image=img; nt.nodes.active=t
sc = bpy.context.scene; sc.render.engine = "BLENDER_WORKBENCH"; s = sc.display.shading; s.light="STUDIO"; s.color_type="TEXTURE"; s.show_cavity=True
for n,e,a,l in (("heli",(-75,-75,85),(-62,-40,45),28),("derrick",(-30,-32,50),(0,0,45),28),("derrick2",(9,-26,40),(0,0,38),24),("flare",(120,30,110),(88,0,95),50),("life",(-100,10,35),(-60,5,35),30),("eacc",(-20,-90,62),(-45,-40,45),30)):
    shoot(f"{O}/p_{n}.png", e, a, l, (960,640))
shoot(f"{O}/p_top.png",(0,-0.01,400),(0,0,0),60,(1600,1600))
