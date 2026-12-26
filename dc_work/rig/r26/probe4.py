import sys, os; sys.path.insert(0, r"D:/MTLiveMap/dc_work/rig/r26")
from common import *
from collections import defaultdict,Counter
o = load_rig(); me = o.data
bm = bmesh.new(); bm.from_mesh(me); uv=bm.loops.layers.uv.active; seen=set(); G=defaultdict(list); cells=[]
for v in bm.verts:
    if v.index in seen: continue
    st=[v];seen.add(v.index);c=[]
    while st:
        a=st.pop();c.append(a)
        for e in a.link_edges:
            b=e.other_vert(a)
            if b.index not in seen: seen.add(b.index);st.append(b)
    lo=[min(p.co[i] for p in c) for i in range(3)];hi=[max(p.co[i] for p in c) for i in range(3)]
    d=sorted((round(hi[0]-lo[0],1),round(hi[1]-lo[1],1))); f=c[0].link_faces
    k=(len(c),*d,round(hi[2]-lo[2],1)); G[k].append([round((l+h)/2,1) for l,h in zip(lo,hi)])
    if f:
        u=f[0].loops[0][uv].uv
        if (int(u.x*8),int(u.y*8))==(0,4): cells.append((len(c),[round(x) for x in lo],[round(x) for x in hi]))
print("CELL04",len(cells)); [print("  ",c) for c in cells[:40]]
for k,L in sorted(G.items()):
    if len(L)>=6 and max(k[1:])<4 and k[0]>=16 and k[3]>0.05: print("REP",k,len(L),L[:6])
