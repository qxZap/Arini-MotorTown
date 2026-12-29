"""mine_fit.py (28 Dec 2026): do the highland mines show an underside? Geometry helpers + a ray test from eye height all round (offline, read-only)."""
import sys,os,json,numpy as np
from collections import Counter
R='D:/MTLiveMap'; sys.path[:0]=[R,R+'/dc_work/explore/sites',R+'/dc_work/farforest',R+'/dc_work/metropolis/airport']
from standins import mesh
C="C:/Users/Milea/Documents/Unreal Projects/MTMapAddon/Saved/Cooked/Windows/MTMapAddon/Content/"; V="D:/MT/Output/Exports/MotorTown/Content/"
W=R+'/dc_work/restaurants/banks/world.npz'
SITES={"Nickel":(-6091,2573),"Tin":(-6595,3317),"Copper":(-4924,1798),"Concentrator":(-5361,613)}
if not os.path.exists(W):
    from find_mines import world
    T=world()[0]; lo,hi=T.min(1),T.max(1); o={}
    for k,c in SITES.items(): o[k]=T[((lo[:,:2]<np.array(c)+75)&(hi[:,:2]>np.array(c)-75)).all(1)]
    np.savez_compressed(W,**o); del T
T0=np.load(W)
g={}
def geo(q):
    if q not in g:
        v,t=mesh(next(b+q+'.uexp' for b in(C,V) if os.path.exists(b+q+'.uexp'))); v=v/100.
        k=np.unique(np.round(v,3),axis=0,return_inverse=True); vv=k[0]; tt=k[1].reshape(-1)[t]; tt=tt[(tt[:,0]!=tt[:,1])&(tt[:,1]!=tt[:,2])&(tt[:,0]!=tt[:,2])]
        e=np.sort(np.concatenate([tt[:,[0,1]],tt[:,[1,2]],tt[:,[2,0]]]),1); u,n=np.unique(e,axis=0,return_counts=True)
        g[q]=(vv,tt,u[n==1])
    return g[q]
def xf(r,v):
    a=np.radians(r['Yaw']); v=v*[r['ScaleX'],r['ScaleY'],r['ScaleZ']]
    return np.stack([v[:,0]*np.cos(a)-v[:,1]*np.sin(a)+r['X']/100,v[:,0]*np.sin(a)+v[:,1]*np.cos(a)+r['Y']/100,v[:,2]+r['Z']/100],1)
def height(tris,P):      # highest surface at each point (exact)
    out=np.full(len(P),-1e9); A,B,D=tris[:,0],tris[:,1],tris[:,2]; det=(B[:,0]-A[:,0])*(D[:,1]-A[:,1])-(D[:,0]-A[:,0])*(B[:,1]-A[:,1]); ok=abs(det)>1e-9
    A,B,D,det=A[ok],B[ok],D[ok],det[ok]; lo=np.minimum(np.minimum(A,B),D); hi=np.maximum(np.maximum(A,B),D)
    for i,p in enumerate(P):
        m=np.nonzero((lo[:,0]<=p[0])&(hi[:,0]>=p[0])&(lo[:,1]<=p[1])&(hi[:,1]>=p[1]))[0]
        a,b,d=A[m],B[m],D[m]; v=((p[0]-a[:,0])*(d[:,1]-a[:,1])-(p[1]-a[:,1])*(d[:,0]-a[:,0]))/det[m]; w=((p[1]-a[:,1])*(b[:,0]-a[:,0])-(p[0]-a[:,0])*(b[:,1]-a[:,1]))/det[m]
        k=(v>=-1e-6)&(w>=-1e-6)&(v+w<=1+1e-6)
        if k.any(): out[i]=(a[:,2]+v*(b[:,2]-a[:,2])+w*(d[:,2]-a[:,2]))[k].max()
    return out
rows=[json.loads(l) for l in open(R+'/static_meshes_parts/smmang_Highland_00000.jsonl',encoding='utf-8') if len(l)>9]
rows=[r for r in rows if r['actor_label'].startswith('Highland_') and '/DC/Actors/' not in r['asset_path']]
def rim(q):
    """points along the open rim (or, on a closed mesh, along the edges of the lowest 6 %)"""
    v,t,e=geo(q)
    if len(e)<3: z=v[:,2]; low=z<z.min()+.06*np.ptp(z); al=np.unique(np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1),axis=0); e=al[low[al].all(1)]; kind='closed'
    else: kind='open'
    f=np.linspace(0,1,5)[:,None,None]; return (v[e[:,0]]*(1-f)+v[e[:,1]]*f).reshape(-1,3),kind
if __name__=='__main__':
    for s in SITES:
        G=T0[s]; me=[r for r in rows if r['actor_label'].startswith(f'Highland_{s}_')]
        pad=next(r for r in me if r['actor_label'].endswith('_Pad')); v,t,_=geo(pad['asset_path'][6:].split('.')[0]); full=np.concatenate([G,xf(pad,v)[t]])
        print('==',s,'ground tris',len(G),'pad z',pad['Z']/100)
        for r in me:
            q=r['asset_path'][6:].split('.')[0]; p,k=rim(q); P=xf(r,p); gap=P[:,2]-height(full if r is not pad else G,P); v=geo(q)[0]
            print(f"{r['actor_label'][9:]:28}{k:7} size {np.round(np.ptp(v*[r['ScaleX'],r['ScaleY'],r['ScaleZ']],axis=0),1)} zmin {v[:,2].min()*r['ScaleZ']:.2f} rim over ground: max {gap.max():+.2f}  p50 {np.median(gap):+.2f}  share out {(gap>.03).mean():.0%}")
