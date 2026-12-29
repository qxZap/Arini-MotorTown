import os; os.environ['OMP_NUM_THREADS']='1'
import sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from mine_fit import *
EARTH=('_Pad','_Edge','_Corner','_Ramp','_Spoil','_Ore_','_OreHeap','_Apron')
def shoot(O,D,T):        # first hit: index, t, sign(front +1). O,D (n,3)
    A=T[:,0]; E1=T[:,1]-A; E2=T[:,2]-A; N=np.cross(E1,E2); best=np.full(len(O),1e9); idx=np.full(len(O),-1)
    for s in range(0,len(O),512):
        o,d=O[s:s+512,None],D[s:s+512,None]; det=-(d*N[None]).sum(2); ao=o-A[None]; dao=np.cross(ao,d)
        with np.errstate(divide='ignore',invalid='ignore'):
            u=(E2[None]*dao).sum(2)/det; v=-(E1[None]*dao).sum(2)/det; t=(ao*N[None]).sum(2)/det
        t=np.where((abs(det)>1e-12)&(u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)&(t>.05),t,1e9); i=t.argmin(1); best[s:s+512]=t[np.arange(len(i)),i]; idx[s:s+512]=i
    sg=-np.sign((D*N[idx]).sum(1)); return idx,best,sg
def scene(s,me,G):
    tr=[G]; own=[np.full(len(G),-1)]
    for k,r in enumerate(me):
        v,t,_=geo(r['asset_path'][6:].split('.')[0]); x=xf(r,v)[t]; tr.append(x); own.append(np.full(len(x),k))
    return np.concatenate(tr),np.concatenate(own)
def rays(c,G,T,n_az=36,seed=1):      # no eye inside a heap or under a ramp
    rng=np.random.default_rng(seed); O=[];D=[]
    for a in np.arange(n_az)*2*np.pi/n_az:
        for R_ in (22,34,50):
            p=np.array([[c[0]+R_*np.cos(a),c[1]+R_*np.sin(a)]]); z=height(G,p)[0]
            if z<-1e8 or height(T,p)[0]>z+.1: continue
            for eye in (1.0,1.8):
                o=np.array([p[0,0],p[0,1],z+eye]); q=np.array(c)+rng.uniform(-30,30,(70,2)); zz=height(G,q); zz=np.where(zz<-1e8,z,zz)+rng.uniform(-.5,5,70)
                t=np.c_[q,zz]; d=t-o; d/=np.linalg.norm(d,axis=1)[:,None]; O.append(np.repeat(o[None],70,0)); D.append(d)
    return np.concatenate(O),np.concatenate(D)
def check(s,me,G,verbose=True,**k):
    T,own=scene(s,me,G); c=SITES[s]; O,D=rays(c,G,T,**k); i,t,sg=shoot(O,D,T); pad=next(j for j,r in enumerate(me) if r['actor_label'].endswith('_Pad'))
    # which sign is a front face: the pad's top seen from above
    pt=T[own==pad]; n=np.cross(pt[:,1]-pt[:,0],pt[:,2]-pt[:,0]); up=np.sign(n[np.abs(n[:,2]).argmax()][2]); FR=1
    ti,tt,ts=shoot(np.array([[c[0]+.3,c[1]+.2,1e4]]),np.array([[0,0,-1.]]),pt); FR=ts[0]
    hit=t<1e8; back=hit&(sg!=FR)&(own[i]>=0); C_=Counter(); 
    for j,q in zip(own[i][back],(O+D*t[:,None])[back]): C_[me[j]['actor_label'][9:]]+=1
    if verbose: print(s,'rays that hit our pieces',int((hit&(own[i]>=0)).sum()),'see an underside/back',int(back.sum()),C_.most_common(14))
    gb=hit&(sg!=FR)&(own[i]<0); 
    if verbose: print('   ground back faces',int(gb.sum()))
    return back.sum(),(O+D*t[:,None])[back],own[i][back]
if __name__=='__main__':
    for s in SITES:
        me=[r for r in rows if r['actor_label'].startswith(f'Highland_{s}_') and any(k in r['actor_label'] for k in EARTH)]
        n,P,o=check(s,me,T0[s])
        for q,j in list(zip(P,o))[:0]: print(q.round(1),me[j]['actor_label'])
