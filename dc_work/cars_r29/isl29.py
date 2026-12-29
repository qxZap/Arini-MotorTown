"""python isl29.py Car x0 x1 y0 y1 z0 z1 : the connected pieces of the car (body + factory parts) in a box: slot, faces, size, place"""
from lib import *; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
c=sys.argv[1]; B=np.array(list(map(float,sys.argv[2:8]))).reshape(3,2); T,S,W=load(c,dict(CARS)[c]); u,ix=np.unique(T.reshape(-1,3).round(2),axis=0,return_inverse=True); ix=ix.reshape(-1,3); n=len(u)
g=coo_matrix((np.ones(len(ix)*2),(np.r_[ix[:,0],ix[:,1]],np.r_[ix[:,1],ix[:,2]])),(n,n)); _,l=cc(g,False); L=l[ix[:,0]]; m=((T.mean(1)>B[:,0])&(T.mean(1)<B[:,1])).all(1)
for q in np.unique(L[m]):
    a=L==q; p=T[a].reshape(-1,3); b=a&m; print(q,dict(__import__("collections").Counter(map(str,S[a]))),set(W[a]),"in box",b.sum(),"min",p.min(0).round(1),"max",p.max(0).round(1))
    if len(sys.argv)>8:
        for t,s in zip(T[b],S[b]):
            if s.startswith(sys.argv[8]): nn=np.cross(t[1]-t[0],t[2]-t[0]); print("     ",s,t.round(1).tolist(),"n",(nn/np.linalg.norm(nn)).round(2))
