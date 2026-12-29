"""differentials of the built blueprints: python diffs.py V07296B ... (json dumps in bp/)"""
import json,sys;sys.path.insert(0,'dc_work/cars_hood');from lights import name
def sv(d,q):
    v=q.get("Value")
    if "ObjectPropertyData" in q["$type"].split(",")[0] and isinstance(v,int): return name(d,v)
    return {x.get("Name"):sv(d,x) for x in v if isinstance(x,dict)} if isinstance(v,list) and v and isinstance(v[0],dict) else v
for n in sys.argv[1:]:
    d=json.load(open(f"dc_work/cars_r29/bp/{n}.json",encoding="utf-8-sig")); print("##",n)
    for e in d["Exports"]:
        c=name(d,e["ClassIndex"]) or ""; o=e["ObjectName"]; D=e.get("Data")
        if not isinstance(D,list): 
            if "Diff" in o or "Wheel" in o: print("  RAW",c,o)
            continue
        P={q["Name"]:q for q in D if isinstance(q,dict)}
        if c=="MTDifferentialComponent": print("  ",c,o,{a:sv(d,b) for a,b in P.items()})
        elif o.startswith("Wheel"): print("  ",o,"->",*[sv(d,P[a]) for a in("DifferentialComponentName",) if a in P])
        if "DiffLockings" in P: print("  DiffLockings",len(P["DiffLockings"]["Value"]),json.dumps(sv(d,P["DiffLockings"]),default=str)[:700])
