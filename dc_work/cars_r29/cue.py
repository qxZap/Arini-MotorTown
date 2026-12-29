import json,sys;sys.path.insert(0,'dc_work/cars_hood');from lights import name
def sv(d,q):
    v=q.get("Value")
    if "ObjectPropertyData" in q["$type"].split(",")[0] and isinstance(v,int): return name(d,v)
    if isinstance(v,list): return [sv(d,x) if isinstance(x,dict) else x for x in v] if q["$type"].split(",")[0].endswith("ArrayPropertyData") else {x["Name"]:sv(d,x) for x in v if isinstance(x,dict)}
    if isinstance(v,dict): return v.get("AssetPath",{}).get("AssetName",str(v)[:80])
    return v
for n in sys.argv[1:]:
    d=json.load(open(f"dc_work/cars_r29/bp/{n}.json",encoding="utf-8-sig")); print("##",n)
    for e in d["Exports"]:
        D=e.get("Data"); print("  ",name(d,e["ClassIndex"]),e["ObjectName"],json.dumps({q["Name"]:sv(d,q) for q in D if isinstance(q,dict)},default=str)[:900] if isinstance(D,list) else "RAW")
