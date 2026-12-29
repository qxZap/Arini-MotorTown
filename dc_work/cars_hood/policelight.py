"""policelight.py [out Content dir]: the light the police car's roof bar throws. Same-length copies of vanilla Light_11_Blinker (the ambulance's flasher), one red, one blue, that flash in turn: mesh hidden, no
collision, a wide 25 m beam straight ahead of the actor. Default out: dc_work/fishing/stage/Content (fish_stage.py ships it); item rows in fish_items.py CAR_ITEMS, places in car_fixes.py."""
import os, struct, subprocess, sys
R = "D:/MTLiveMap/"; sys.path[:0] = [R, R + "dc_work/cars_hood"]; import mt_paths, lights
SRC = "/Game/Objects/VehicleAttachment/Light_11_Blinker"; V = R + "dc_work/cars_r29b/van/MotorTown/Content/Objects/VehicleAttachment/"; O = sys.argv[1] if len(sys.argv) > 1 else R + "dc_work/fishing/stage/Content"
P = .6      # s, one red and one blue flash
def inj(verb, a, b, *x):
    r = subprocess.run([lights.I, verb, "--uasset", a, "--output", b, "--mappings", str(mt_paths.MAPPINGS), *x], capture_output=True, text=True); assert r.returncode == 0, (r.stdout[-500:], r.stderr[-500:])
for n, rgb, off in (("BTPoliceLightRed", (1, 0, 0), 0), ("BTPoliceLightBlu", (0, .06, 1), P / 2)):
    new = "/Game/DC/BoaterTown/CarSearchlt/" + n; assert len(new) == len(SRC); t = V + n
    for x in (".uasset", ".uexp"):
        b = open(V + "Light_11_Blinker" + x, "rb").read().replace(SRC.encode(), new.encode()).replace(b"Light_11_Blinker", n.encode())
        if x == ".uexp":
            for a, c in ((struct.pack("<4f", 0, 0, 1, 1), struct.pack("<4f", *rgb, 1)), (b"\x00\xa6\xff", bytes(round(255 * v) for v in rgb[::-1]))): assert b.count(a) == 1, (n, a, b.count(a)); b = b.replace(a, c)
        open(t + x, "wb").write(b)
    inj("set-component-props", t + ".uasset", t + "_1.uasset", "--export", "MTLightControl_01_GEN_VARIABLE", "--float", ",".join(f"Blinks.{i}.Period={P},Blinks.{i}.OnDuration={P / 2},Blinks.{i}.Offset={off}" for i in (0, 1)))
    inj("set-component-props", t + "_1.uasset", t + "_2.uasset", "--export", "Light_01A_GEN_VARIABLE", "--float", "Intensity=25,OuterConeAngle=75,InnerConeAngle=30,AttenuationRadius=2500", "--enum", "IntensityUnits=ELightUnits::Candelas",
        "--bool", "bUseTemperature=0", "--rotator", "RelativeRotation=0:0:0", "--vec", "RelativeLocation=0:0:0")
    inj("set-component-props", t + "_2.uasset", t + "_3.uasset", "--export", "Light_GEN_VARIABLE", "--bool", "bHiddenInGame=1", "--enum", "BodyInstance.CollisionEnabled=ECollisionEnabled::NoCollision")
    os.makedirs(os.path.dirname(O + new[5:]), exist_ok=True)
    for x in (".uasset", ".uexp"): os.replace(t + "_3" + x, O + new[5:] + x); [os.remove(t + s + x) for s in ("", "_1", "_2")]
    b = open(O + new[5:] + ".uasset", "rb").read(); assert b"Light_11" not in b and new.encode() in b
    d = lights.js(O + new[5:] + ".uasset"); q = {e["ObjectName"]: {q["Name"]: lights.val(d, q) for q in e["Data"]} for e in d["Exports"] if e["ObjectName"] in ("MTLightControl_01_GEN_VARIABLE", "Light_01A_GEN_VARIABLE", "Light_GEN_VARIABLE")}
    c, l, m = q["MTLightControl_01_GEN_VARIABLE"], q["Light_01A_GEN_VARIABLE"], q["Light_GEN_VARIABLE"]; print(n, c, l, {k: v for k, v in m.items() if k != "BodyInstance"}, m["BodyInstance"]["CollisionEnabled"])
    assert abs(float(c["Net_LightColor"]["Net_LightColor"]["R"]) - rgb[0]) < 1e-3 and l["AttenuationRadius"] == 2500 and m["bHiddenInGame"] and "NoCollision" in m["BodyInstance"]["CollisionEnabled"]
