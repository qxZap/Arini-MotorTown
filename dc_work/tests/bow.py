import json,numpy as np
def load(f):
    j=json.load(open(f)); V=np.array(j['verts']); return V[np.array(j['tris']).reshape(-1,3)]
def col(T,x,y):
    a,b,c=T[:,0],T[:,1],T[:,2]; d=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(c[:,0]-a[:,0])*(b[:,1]-a[:,1]); d=np.where(abs(d)<1e-9,np.nan,d)
    u=((x-a[:,0])*(c[:,1]-a[:,1])-(c[:,0]-a[:,0])*(y-a[:,1]))/d; v=((b[:,0]-a[:,0])*(y-a[:,1])-(x-a[:,0])*(b[:,1]-a[:,1]))/d
    m=(u>=0)&(v>=0)&(u+v<=1); return sorted((a[m,2]+u[m]*(b[m,2]-a[m,2])+v[m]*(c[m,2]-a[m,2])).round(1))
W=load(r'D:/MTLiveMap/dc_work/boats_r13/hull_tris/SM_Trawler_Walk.json')
for y in (-39,-20,-8,-2,0,2,8,20,39): print(y,col(W,1502,y))
for x in range(1200,2100,60): print(x,col(W,x,0.3)[-4:])
top=lambda p:(80<p[...,0])&(p[...,0]<84)&(abs(p[...,1])<1.5)&(1526<p[...,2])&(p[...,2]<1530)
k=top(W); t=k.any(1); print('selected corners',k.sum(),'in',t.sum(),'triangles; other end',W[t][~k[t]].min(0),W[t][~k[t]].max(0))
R=W[~t]; hit=[(x,y,col(R,x,y)) for x in range(1210,2080,30) for y in np.arange(-30,31,10)+.3]
print('solid over the bow deck after:',[(x,y,c[-1]) for x,y,c in hit if c and c[-1]>450][:5])
