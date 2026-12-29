"""the config side, once: car_fixes.py, kit_cars_refs.json, cabin.json, info.json, live kit fbx. Run under BUILD_LOCK"""
import json, re, shutil, os, glob
R = "D:/MTLiveMap/"; B = ".bak_2026-12-29_review2"
def bak(f):
    if not os.path.exists(f + B): shutil.copy2(f, f + B)
f = R + "car_fixes.py"; bak(f); s = open(f, encoding="utf-8").read()
def sub(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:60]); s = s.replace(a, b)
if "TURN_REAR" not in s:
    sub('"ShaleCoupe": (-5, -5)}\nRACE', '"ShaleCoupe": (-5, -5),\n           "FrostCoupe": (-8, -8), "EmeraldRush": (-5, -6)}      # 29 Dec\nRACE')
    sub('P = lambda comp, *a:', '''# 29 Dec: the right rear indicator lens, cm (x of its face, y, z), of every car whose own tail lamps do not flash and that had no light there; the left one mirrors it
TURN_REAR = {"GravelStorm": (-234, 82, 111.5), "SableGTX": (-228, 62, 87), "Bastion": (-222, 71, 77), "SherpaSix": (-253.8, 78, 98.5), "ShaleCoupe": (-213, 64, 82), "OnyxRacer": (-209, 62, 82), "SteelWedge": (-284.6, 75, 124.9),
             "StaticBolt": (-192, 60, 72.5), "ZenkiTourer": (-223, 69, 75.5), "EmeraldRush": (-203, 75, 72), "FrostCoupe": (-226, 67, 82), "HarborSport": (-240, 67, 95.5)}
def beams(ops_of, two):
    """29 Dec ("way too much range on the top"): the game widens the cone by 1.2 and the reach by 2.5 for high beam, so the light's upper edge is pitch + 1.2 x cone. Vanilla: +13 / +18 degrees; ours stood at +21..+31. Now +6, the reach forward as before"""
    a = lambda n, pitch, out, inn: P(f"{n}_GEN_VARIABLE", "--rotator", f"RelativeRotation={pitch}:0:0", "--float", f"OuterConeAngle={out},InnerConeAngle={inn}")
    return [a(f"HeadLight_{q}", *((-22, 24, 8) if two else (-18, 20, 12))) for q in ("Left", "Right")] + ([a(f"HighBeam_{q}", -6.5, 10, 5) for q in ("Left", "Right")] if two else [])
P = lambda comp, *a:''')
    s = s.replace("def beams(ops_of, two):", "def beams(two):")
    sub('        ops += spots.get(car, [])\n', '''        ops += spots.get(car, [])
        have = {o[o.index("--name") + 1] for m in e["modifications"] if m["type"] == "injector_ops" for o in m["ops"] if o[0] == "vehicle-clone-component"}
        if car in NAMES and any(o[2] == "HeadLight_Left_GEN_VARIABLE" for o in ops): ops += beams("HighBeam_Left" in have)
        if car in TURN_REAR:
            x, y, z = TURN_REAR[car]
            for n, g in ((3, 1), (4, -1)):
                ops += [["vehicle-clone-component", "--from", f"BlinkerLight_0{n - 2}_GEN_VARIABLE", "--name", f"BlinkerLight_0{n}", "--loc", f"{x - 5:g},{g * y:g},{z:g}"],
                        P(f"BlinkerLight_0{n}_GEN_VARIABLE", "--rotator", f"RelativeRotation={-.185 * z:.1f}:{g * 150}:0", "--float", "OuterConeAngle=34,AttenuationRadius=500")]
                if car == "SteelWedge": ops.append(["move-scs-node", "--name", f"BlinkerLight_0{n}", "--parent-node", "Tailgate"])
        if car == "SherpaSix":       # the indicators lie on top of the wings: a wide light over each, looking down and out, reaches the ground all round it
            ops += [P(f"BlinkerLight_0{n}_GEN_VARIABLE", "--vec", f"RelativeLocation=293:{g * 73}:152", "--rotator", f"RelativeRotation=-65:{g * 35}:0", "--float", "OuterConeAngle=78,InnerConeAngle=40,AttenuationRadius=500") for n, g in ((1, 1), (2, -1))]
''')
    open(f, "w", encoding="utf-8").write(s)
f = R + "kit_cars_refs.json"; bak(f); t = open(f, encoding="utf-8").read(); d = json.loads(t); K = ["LP_Veh_Pickup_03", "LP_Veh_Suv_06", "FX_Pickup_Cybertruck_01"]
def find(o, p=()):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "drive" and v == "4x4": yield p, o
            yield from find(v, p + (k,))
for p, o in list(find(d)):
    if p[-1] in K: o["drive"] = "awd"; print("awd", p)
    else: print("stays 4x4", p)
nl = json.dumps(d, indent=1, ensure_ascii=False); same = json.dumps(json.loads(t), indent=1, ensure_ascii=False); print("refs keeps its layout", same.strip() == t.strip()); open(f, "w", encoding="utf-8", newline="\n").write(nl) if same.strip() == t.strip() else None
f = R + "dc_work/cabin.json"; bak(f); t = open(f).read(); c = json.loads(t); c["SteelWedge"]["mirror"] = [62.0, 0.0, 169.5]; ind = next((i for i in (None, 0, 1, 2) if json.dumps(json.loads(t), indent=i).strip() == t.strip()), 1); open(f, "w").write(json.dumps(c, indent=ind))
D = R + "dc_work/factory/kit/"
for g in glob.glob(R + "dc_work/cars_r29/kit/*/*.fbx"):
    o = D + "/".join(g.replace("\\", "/").split("/")[-2:]); bak(o); shutil.copy2(g, o); print("live", o)
f = D + "LP_Veh_Pickup_03/info.json"; bak(f); t = open(f).read(); i = json.loads(t); i["tailgate"]["hinge"] = [-250.0, -74.4, 104.9]; ind = next((q for q in (None, 0, 1, 2) if json.dumps(json.loads(t), indent=q).strip() == t.strip()), 1); open(f, "w").write(json.dumps(i, indent=ind))
