import sys, os; sys.path.insert(0, r"D:/MTLiveMap/dc_work/rig/r26")
from common import *
import numpy as np
from mathutils.bvhtree import BVHTree
o = load_rig(); me = o.data
bm = bmesh.new(); bm.from_mesh(me); T = BVHTree.FromBMesh(bm)
D=Vector((0,0,-1))
def hits(x,y,z0=130,n=30):
    out=[];z=z0
    for _ in range(n):
        h=T.ray_cast(Vector((x,y,z)),D)
        if not h[0] or h[0].z<25: break
        if abs(h[1].z)>.5: out.append((round(h[0].z,2),'+' if h[1].z>0 else '-'))
        z=h[0].z-0.005
    return out
for p in ((1.2,-1.2),(-1.2,1.2),(1.2,1.2),(-1.2,-1.2),(3.5,-3.5),(0,-1.2)): print("D",p,hits(*p))
# radius of the axis pipe
for z in (35,48,56,64,70,76): 
    print("PIPE",z,[round(h[3],3) if (h:=T.ray_cast(Vector((3,.01,z)),Vector((-1,0,0))))[0] else None],[round(h[3],3) if (h:=T.ray_cast(Vector((.01,-3,z)),Vector((0,1,0))))[0] else None])
# connected component extents near the axis
bm.verts.ensure_lookup_table(); seen=set()
for v in bm.verts:
    if v.index in seen: continue
    st=[v];seen.add(v.index);c=[]
    while st:
        a=st.pop();c.append(a.co)
        for e in a.link_edges:
            b=e.other_vert(a)
            if b.index not in seen: seen.add(b.index);st.append(b)
    lo=[min(p[i] for p in c) for i in range(3)];hi=[max(p[i] for p in c) for i in range(3)]
    if lo[0]>-4.5 and hi[0]<4.5 and lo[1]>-4.5 and hi[1]<4.5 and hi[2]>30 and max(h-l for l,h in zip(lo,hi))>1.5: print("CMP",len(c),[round(x,2) for x in lo],[round(x,2) for x in hi])

def top(x,y): 
    h=T.ray_cast(Vector((x,y,130)),D); return round(h[0].z,1) if h[0] else 0
print("TOPMAP x40..62 step2 / y-56..-28 step 2")
for y in range(-28,-58,-2): print(y,[top(x,y) for x in range(40,64,2)])
print("roof x-60..-44"); 
for y in range(-12,-48,-3): print(y,[top(x,y) for x in range(-62,-40,2)])
print("wdeck"); 
for y in range(22,-28,-4): print(y,[top(x,y) for x in range(-50,-15,3)])
print("sdeck"); 
for y in range(-18,-44,-3): print(y,[top(x,y) for x in range(-18,30,3)])
print("landing/bridge");
for y in range(-52,-62,-1): print(y,[top(x,y) for x in range(-26,-12,1)])
# helideck outline
hv=[v.co for v in bm.verts if 55<v.co.z<56.4 and v.co.x<-50 and v.co.y<-5 and v.co.y>-50]
from collections import Counter
print(Counter(tuple(round(c,2) for c in v) for v in hv).most_common(40))
hv={tuple(round(c,2) for c in v.co) for v in bm.verts if 56.05<v.co.z<56.2 and v.co.x<-50 and v.co.y<-5 and v.co.y>-50}
print("PLATE",sorted(hv))
print("bldg roof");
for y in range(12,-18,-2): print(y,[top(x,y) for x in range(28,60,2)])
print("CRANES", [ (round(v.co.x),round(v.co.y),round(v.co.z,1)) for v in sorted(bm.verts,key=lambda v:-v.co.z) if v.co.x<-15 or v.co.y>25 or v.co.y<-25][:400:40])
for n,(cx,cy) in dict(w=(-34,-18),n=(-20,68),s=(-34,-72)).items():
    c=[v.co for v in bm.verts if abs(v.co.x-cx)<14 and abs(v.co.y-cy)<14 and v.co.z>60]
    if c: m=max(c,key=lambda p:p.z); print("TIP",n,[round(k,2) for k in m])
