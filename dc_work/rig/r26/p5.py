import sys; sys.path.insert(0, r"D:/MTLiveMap/dc_work/rig/r26")
from common import *
from mathutils.bvhtree import BVHTree
o=load_rig(); b=bmesh.new(); b.from_mesh(o.data); T=BVHTree.FromBMesh(b)
r=lambda p,d:(lambda h:tuple(round(c,2) for c in h[0]) if h[0] else None)(T.ray_cast(Vector(p),Vector(d)))
for z in [x/2 for x in range(140,178)]: print("Z",z,r((0,-3.6,z),(1,0,0)),r((0,-3.6,z),(-1,0,0)),r((0,-3.6,z),(0,-1,0)))
def bx(x0,x1,y0,y1,z0,z1): return BVHTree.FromPolygons([(x,y,z) for z in (z0,z1) for x,y in ((x0,y0),(x1,y0),(x1,y1),(x0,y1))],[[0,1,2,3],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]])
for y0,y1 in ((-4.7,-3.0),(-4.6,-2.9),(-4.4,-2.7)):
  for z in range(41,86): 
    h=bx(-.8,.8,y0,y1,z,z+.99).overlap(T)
    if h: print("BOX",y0,z,len(h),[round(c,2) for c in b.faces[h[0][1]].calc_center_median()] if not b.faces.ensure_lookup_table() else 0)
print("---")
fs={f for _,f in bx(-.8,.8,-4.6,-2.9,50,52).overlap(T)}
c=[v.co for i in fs for v in b.faces[i].verts]; print("OBST",[round(min(p[k] for p in c),2) for k in range(3)],[round(max(p[k] for p in c),2) for k in range(3)])
def free(x,y,w=.8,d=.85): return [z for z in range(41,79) if bx(x-w,x+w,y-d,y+d,z,z+.99).overlap(T)]
for x in (-3,-2,-1,0,1,2,3):
  for y in (-3.3,-3.5,-3.7,-4.0): print("FREE",x,y,free(x,y))
for x in (3.3,3.5,3.7,4): print("FREE+x",x,[ (y,free(x,y,.85,.8)) for y in (-2,-1,0,1,2)])
for z in (78.6,78.7,78.8,78.9,79.0,79.1,79.2): print("BEAM",z,r((0,-3.6,z),(1,0,0)),r((3.5,0,z),(0,1,0)),r((3.5,0,z),(0,-1,0)))
