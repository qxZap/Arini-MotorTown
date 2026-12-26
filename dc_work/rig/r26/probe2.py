import sys, os; sys.path.insert(0, r"D:/MTLiveMap/dc_work/rig/r26")
from common import *
import numpy as np
from mathutils.bvhtree import BVHTree
from collections import Counter
o = load_rig(); me = o.data
bm = bmesh.new(); bm.from_mesh(me); T = BVHTree.FromBMesh(bm); uv = bm.loops.layers.uv.active
D=Vector((0,0,-1))
# clear radius of vertical columns round the derrick axis
for x,y in ((0,0),(1,0),(0,-1),(1,-1),(2,-2),(-1,-1),(0,-2)):
    r=[]
    for z in range(20,104,2):
        h=T.find_nearest(Vector((x,y,z)),10); r.append((z,round(h[3],1) if h[0] else 99))
    print("COL",x,y,r)
def hits(x,y,z0=130,n=8):
    out=[];z=z0
    for _ in range(n):
        h=T.ray_cast(Vector((x,y,z)),D)
        if not h[0]: break
        out.append((round(h[0].z,3),round(h[1].z,1))); z=h[0].z-0.01
    return out
for n,p in dict(heli=(-68,-27),heliedge=(-60,-20),helirim=(-78.5,-27),flare=(90,0),flare2=(88,0),axis=(0,0),roofA=(-40,-35),roofA2=(-45,-15),wdeck=(-35,8),wdeck2=(-28,20),sdeck=(8,-30),sdeck2=(20,-20),se=(50,-50),se2=(53,-35),land=(-20,-67),bld=(38,-8),ant=(-22,-30)).items(): print("HIT",n,p,hits(*p))
# glass
g=[f for f in bm.faces if f.material_index==1]; seen=set(); wins=[]
gs=set(g)
for f in g:
    if f in seen: continue
    st=[f]; seen.add(f); c=[]
    while st:
        a=st.pop(); c.append(a)
        for e in a.edges:
            for b in e.link_faces:
                if b in gs and b not in seen: seen.add(b); st.append(b)
    v=[w.co for q in c for w in q.verts]; lo=[min(p[i] for p in v) for i in range(3)]; hi=[max(p[i] for p in v) for i in range(3)]
    wins.append((lo,hi,len(c),tuple(round(k,1) for k in c[0].normal)))
print("WINS",len(wins)); print(Counter((tuple(round(h-l,2) for l,h in zip(a,b)),n) for a,b,n,_ in wins).most_common(12))
for w in wins[:3]: print(w)
# palette cells at lifeboats, helideck
def cell(p,r=2.5):
    c=Counter()
    for f in bm.faces:
        if (f.calc_center_median()-Vector(p)).length<r: u=f.loops[0][uv].uv; c[(int(u.x*8),int(u.y*8))]+=round(f.calc_area(),2)
    return c.most_common(4)
allc=Counter()
for f in bm.faces: u=f.loops[0][uv].uv; allc[(int(u.x*8),int(u.y*8))]+=f.calc_area()
print("CELLS",[(k,round(v)) for k,v in allc.most_common()])
for y in (18,12,6,0,-6): 
    for x in (-60,-56): print("BOAT",x,y,hits(x,y)[:4], cell((x,y,hits(x,y)[0][0]) if hits(x,y) else (x,y,35)))
# windowless accommodation: faces like windows on x=-61 wall
m=[f for f in bm.faces if -64<f.calc_center_median().x<-44 and -46<f.calc_center_median().y<-10 and 30<f.calc_center_median().z<48 and abs(f.normal.z)<.1]
print("ACC", Counter((round(f.calc_area(),2),tuple(round(k) for k in f.normal)) for f in m).most_common(14))
