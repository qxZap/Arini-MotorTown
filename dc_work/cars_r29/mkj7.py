import json
D="D:/MTLiveMap/dc_work/"; K=D+"factory/kit/"
J=sum((json.loads(json.dumps(json.load(open(D+f"cars_r29/{j}.json"))).replace(D+"cars_r29/kit/",K)) for j in ("j4","j5","j6")),[])
def rm(j,t,old): 
    x=next(x for x in j if x["out"].endswith(f"{t}_st_rm.png"))
    if old: x=json.loads(json.dumps(x).replace(K,D+"cars_r29/live_before/"))
    J.append(dict(x,out=D+f"cars_r29/out/{t}_st_rmo.png",cam=[330,-90,230],at=[70,0,165],lens=70,wheels=None))
rm(list(J),"a",0); rm(json.load(open(D+"cars_r29/j2.json")),"b",1)
from lib import *
for c,z0,z1 in (("FrostCoupe",[-5.1,-5.1],[2.9,2.9]),("EmeraldRush",[-5.2,-5.3],[-.2,.7])):
    e=dict(CARS)[c]; d=kitdir(c).replace("\\","/"); b=f"{k.frame_of(c)}_{k.preset_of(c)}"
    fs=[[f"{d}SM_{b}_Body.fbx",[0,0,0],0]]+[[f"{d}parts/SM_{b}_{v[len(c)+1:]}.fbx",[0,0,0],0] for v in parts(e).values() if isinstance(v,str) and v.startswith(c+"_") and os.path.exists(f"{d}parts/SM_{b}_{v[len(c)+1:]}.fbx")]
    for t,z in(("b",z0),("a",z1)): J.append(dict(out=D+f"cars_r29/out/{t}_ride_{c}.png",f=fs,cam=[0,-900,60],at=[0,0,60],ortho=5.6,wheels=d+"info.json",dz=z))
json.dump(J,open(D+"cars_r29/j7.json","w")); print(len(J))
e=dict(CARS)["Biceps"]; T,S,W=load("Biceps",e); m=(abs(T.mean(1)-[272,69.8,46.6]).max(1)<8); from collections import Counter; print(Counter(zip(S[m],W[m])))
