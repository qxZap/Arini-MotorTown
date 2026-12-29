import json,re; from lib import *
def lamps(cfg,row):
    e=next(x for x in json.load(open(cfg,encoding="utf8"))["vehicles"] if x["new_id"]==row); L={}
    for m in e["modifications"]:
        for o in m.get("ops") or []:
            s=" ".join(map(str,o)); s=s.split("--name ")[-1] if o[0]=="vehicle-clone-component" else s; q=re.search(r"((?:Blinker|HeadLight|HighBeam)\w*?)(?:_GEN|$| )",s)
            if not q: continue
            if o[0]=="vehicle-clone-component": L[q[1]]=dict(L.get(o[2].replace("_GEN_VARIABLE",""),{}))
            w=L.setdefault(q[1],{})
            if a:=re.search(r"(?:RelativeLocation=|--loc )([-\d.:,]+)",s): w["at"]=[float(v) for v in re.split("[:,]",a[1])]
            if a:=re.search(r"RelativeRotation=([-\d.:]+)",s): w["r"]=[float(v) for v in a[1].split(":")]
            if a:=re.search(r"OuterConeAngle=([\d.]+)",s): w["c"]=float(a[1])
    return L
N=R+"vehicles_boats_0721.json"; O=N+".bak_2026-12-29_review2"; J=[]; am=[1,.55,.05]; wh=[1,.95,.85]
for c,row in (("FrostCoupe","C0335_FrostCoupe"),("SherpaSix","C0329_SherpaSix"),("SteelWedge","C0502_SteelWedge"),("Bastion","C0394_Bastion"),("EmeraldRush","C0381_EmeraldRush"),("ZenkiTourer","C0500_ZenkiTourer")):
    d=kitdir(c).replace("\\","/"); b=f"{d}SM_{k.frame_of(c)}_{k.preset_of(c)}"; f=[b+"_Body.fbx"]+([b+"_Tailgate.fbx"] if os.path.exists(b+"_Tailgate.fbx") else [])
    for t,p in(("b",O),("a",N)):
        L=lamps(p,row); bl=[[*w["at"],*(w.get("r") or [0,0])[:2],w.get("c",70),am,60] for n,w in L.items() if n.startswith("Blinker") and "at" in w]
        J.append([f"D:/MTLiveMap/dc_work/cars_r29/out/{t}_nr_{c}.png",f,bl,[-900,-420,330],[-250,0,30],38,0])
        if c in("FrostCoupe","SherpaSix"):
            J.append([f"D:/MTLiveMap/dc_work/cars_r29/out/{t}_nf_{c}.png",f,bl,[900,-420,330],[250,0,30],38,0])
        if c=="FrostCoupe":
            hb=[[*w["at"],*(w.get("r") or [-22.6,0])[:2],w.get("c",30)*1.2,wh,9000] for n,w in L.items() if n[:4] in("Head","High") and "at" in w]; print(t,hb)
            J.append([f"D:/MTLiveMap/dc_work/cars_r29/out/{t}_nh_{c}.png",f,hb,[-1300,-900,700],[1300,0,250],30,20])
json.dump(J,open("D:/MTLiveMap/dc_work/cars_r29/nj.json","w")); print(len(J))
