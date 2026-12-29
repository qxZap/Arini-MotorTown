"""The race cars' own engines and gearboxes, and their springs (26 Dec 2026, user: "create or use engines ... set right
stiffness and all that").

Own rows + own data assets under /Game/DC/BoaterTown/Drive, cloned from VANILLA engines (sound, torque curve), so nothing
needs another mod. biceps_parts.py adds the rows and writes the assets; kit_cars.py takes the weight and springs.

    python race_drive.py          # the checks: springs, damping, travel, gearing per car
"""
import copy
import json
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = "/Game/DC/BoaterTown/Drive"
HP_COST = 125
# name: label, car, vanilla row and its HP / max RPM, our HP / max RPM / kg / flywheel inertia
ENGINES = {
    "BT_Hemi_425HP": ("Street Hemi V8 425HP", "C0100_Biceps", "SmallBlock_320HP", 320, 6500, 425, 6000, 300, 5500),
    "BT_RallyTurbo_380HP": ("Rally 1.6 Turbo 380HP", "C0401_GravelStorm", "I4_150HP", 150, 6700, 380, 7500, 150, 1800),
    "BT_LMPV8_600HP": ("Prototype V8 600HP", "C0402_LumenLMP", "SmallBlock_320HP", 320, 6500, 600, 8750, 150, 2200),
    "BT_FormulaV10_850HP": ("Formula V10 900HP", "C0403_VortexFormula", "V12_400HP", 400, 6300, 900, 12500, 110, 900),
    "BT_StockV8_670HP": ("Stock Car V8 670HP", "C0404_OvalKing", "SmallBlock_320HP", 320, 6500, 670, 9000, 260, 3500),
    "BT_Kart_30HP": ("125cc Kart 30HP", "C0405_SprintKart", "KartEngine_20HP", 20, 9000, 30, 11500, 12, 80),
    "BT_Straight8_300HP": ("Supercharged Straight-8 300HP", "C0406_Brooklands30", "SmallBlock_140HP", 140, None, 300, 6000, 240, 5000),
}
# What each engine sounds and pulls like (26 Dec 2026, user: "match the real car in behaviour and sound"). sound = a vanilla
# cue and how fast to run it: our own copy of the cue reads RPM x that factor, so an engine that fires 5 times a turn takes
# the V12's (6) recording at 5/6 and gives the right note at every speed. None = the vanilla cue as it is.
#   Hemi, stock car: cross-plane V8, the vanilla hot-rod V8. LMP: flat-plane V8 (even firing, 4 a turn) = the 1000 cc
#   four's scream at x2. V10 = V12 at 5/6. Straight-eight (even, 4 a turn) = V12 at 4/6. Kart: the two-stroke single,
#   slowed so its note still climbs at 11,500 (the cue stops at 10,000). Rally: the sport four, plus the car's turbo part.
# curve = where the torque peaks (vanilla curves: SmallBlock 40 %, SOHC 45 %, V12 54 %, Bike_i4 67 % of max RPM);
# boost = the factory turbo's own torque multiplier, taken out of the engine so engine + turbo make the named power.
V8, V12, I4, BIKE, SAW = ("Sound/V8/SC_V8Engine", "Sound/v12/SC_V12Engine", "Sound/I4Sport/SC_I4SportEngine", "Sound/Bike/I4_1000",
                          "Sound/2Stroke/SC_2StrokeEngine_Chainsaw")
VOICE = {
    "BT_Hemi_425HP": {"sound": (V8, None), "curve": "V12", "bang": 0.6},
    "BT_RallyTurbo_380HP": {"sound": (I4, None), "curve": "SOHC", "bang": 1.0, "boost": 1.2},
    "BT_LMPV8_600HP": {"sound": (BIKE, 2.0), "curve": "Bike_i4", "bang": 0.6},
    "BT_FormulaV10_850HP": {"sound": (V12, 5 / 6), "curve": "Bike_i4", "bang": 0.5},
    "BT_StockV8_670HP": {"sound": (V8, None), "curve": "Bike_i4", "bang": 1.0},
    "BT_Kart_30HP": {"sound": (SAW, 0.87), "curve": "Bike_i4", "bang": 0.2},
    "BT_Straight8_300HP": {"sound": (V12, 4 / 6), "curve": "SmallBlock", "bang": 0.4},
}
CURVE_END = {"SmallBlock": 0.7, "SOHC": 0.7, "V12": 0.7, "Bike_i4": 0.823}     # torque left at max RPM
# name: label, car, vanilla gearbox asset it is cloned from, kg, cost, forward ratios (first .. top), auto shift RPM
GEARBOXES = {
    "BT_Rally5": ("Rally 5-Speed Sequential", "C0401_GravelStorm", "Bike_6SpeedSport", 60, 12000, (2.9, 2.05, 1.55, 1.2, 0.93), 4500),
    "BT_LMP6": ("Prototype 6-Speed Sequential", "C0402_LumenLMP", "Bike_6SpeedSport", 50, 20000, (2.9, 2.15, 1.75, 1.5, 1.3, 1.16), 5500),
    "BT_Formula7": ("Formula 7-Speed Sequential", "C0403_VortexFormula", "Bike_6SpeedSport", 40, 25000, (3.9, 2.9, 2.25, 1.82, 1.52, 1.3, 1.14), 7500),
    "BT_Stock5": ("Stock Car 5-Speed Sequential", "C0404_OvalKing", "Bike_6SpeedSport", 60, 15000, (2.6, 1.9, 1.5, 1.25, 1.06), 5500),
    "BT_Kart2": ("Kart 4-Speed", "C0405_SprintKart", "Kart2Speed", 5, 1500, (3.0, 2.2, 1.65, 1.285), 9000),
    "BT_Vintage4": ("Brooklands 4-Speed", "C0406_Brooklands30", "Bike_6SpeedSport", 70, 4000, (2.8, 1.8, 1.3, 1.0), 3500),
}
# car: total kg with driver-less running weight, load share on the front axle, spring rate as the body's bounce frequency
# (Hz, front/rear: a road car ~1.4, vanilla's FormulaSCM ~2.6), rebound / bound damping ratio (vanilla: Stinger 0.49/0.06,
# FormulaSCM 0.72/0.18), anti-roll bars, body lift over the modelled pose (cm, front/rear: the heights the user set in game
# on 13 Nov, recomputed for the true weight), centre-of-mass nudge (cm from the hulls' centroid; Stinger's own is 45:0:-34),
# and what its other fitted parts weigh (tyres, wheels, bumpers, radiator, LSD)
SUSP = {
    "GravelStorm":   {"mass": 1260, "hz": (1.8, 1.9), "zeta": (0.60, 0.20), "arb": (6000, 3000), "lift": (10.7, 11.2), "parts": 264, "com": (45, -34)},
    "LumenLMP":      {"mass": 950, "hz": (2.7, 2.8), "zeta": (0.65, 0.22), "arb": (9000, 6000), "lift": (2.8, 5.2), "parts": 199, "com": (0, -34)},
    "VortexFormula": {"mass": 640, "hz": (3.55, 3.55), "zeta": (0.70, 0.25), "arb": (12000, 8000), "lift": (6.4, 12.0), "parts": 214, "com": (5, -30)},
    "OvalKing":      {"mass": 1550, "hz": (2.1, 2.0), "zeta": (0.60, 0.20), "arb": (9000, 3000), "lift": (2.8, 1.5), "parts": 133, "com": (40, -28)},
    "SprintKart":    {"mass": 134, "hz": (3.3, 3.3), "zeta": (0.78, 0.28), "arb": (2000, 2000), "lift": (6.0, 6.5), "parts": 77, "com": (-8, -3)},
    "Brooklands30":  {"mass": 900, "hz": (1.8, 1.8), "zeta": (0.45, 0.15), "arb": (2000, 500), "lift": (7.7, 3.5), "parts": 168, "com": (35, -6)},
}
FINAL_DRIVE = {"GravelStorm": ("110", 5.86), "LumenLMP": ("105", 4.0), "VortexFormula": ("110", 5.86), "OvalKing": ("105", 4.0),
               "SprintKart": ("110", 5.86), "Brooklands30": ("112", 4.11)}
G = 981.0


def susp(car, front, travel, fitted_kg):
    """{"body": kg, "axles": [(SpringK, bound, rebound, SpringLength, mount shift)]} for the car's true weight.

    At rest the wheel hangs `travel` below its mount, so SpringLength = static compression + travel; the mount then sits
    where the body rides `lift` over its modelled pose."""
    s = SUSP[car]
    ax = []
    for a in (0, 1):
        m = s["mass"] * (front if a == 0 else 1 - front) / 2
        w = 2 * math.pi * s["hz"][a]
        k, crit = m * w * w, 2 * m * w
        ax.append((round(k), round(crit * s["zeta"][1]), round(crit * s["zeta"][0]), round(G / (w * w) + travel[a], 1), round(travel[a] - s["lift"][a], 2)))
    return {"body": max(round(s["mass"] - fitted_kg), 40), "axles": ax}


def rows(channels, framework, src, text, prop, cars=None):
    """(rows, names) for the part table: vanilla engine / gearbox rows re-pointed at our assets, for their one car."""
    out, names = [], []
    def clone(table, base, name, label, car, kg, cost, field):
        t = channels.vanilla(table)
        r = copy.deepcopy(next(x for x in channels.rows_of(t) if x["Name"] == base))
        r["Name"] = name
        r["Value"] = [text(label) if q["Name"] == "Name" else q for q in r["Value"]]
        channels.removereq.strip_row(r)
        key = next(prop(x, "VehicleKeys")["Value"][0] for x in channels.rows_of(src) if prop(x, "VehicleKeys")["Value"])
        prop(r, "VehicleKeys")["Value"] = [dict(key, Value=car)]
        prop(r, "MassKg")["Value"], prop(r, "Cost")["Value"] = float(kg), int(cost)
        path = prop(r, field)["Value"]["AssetPath"]
        path["PackageName"], path["AssetName"] = f"{PKG}/{name}", name
        names.extend([f"{PKG}/{name}", name, car])
        for q in r["Value"]:          # no other object reference may survive: its import belongs to the vanilla table
            assert not (q.get("$type", "").startswith("UAssetAPI.PropertyTypes.Objects.ObjectPropertyData") and q.get("Value")), (name, q["Name"])
        out.append(r)
    for n, (label, car, base, _, _, hp, _, kg, _) in ENGINES.items():
        clone("Engines", base, n, label, car, kg, hp * HP_COST, "EngineAsset")
    for n, (label, car, _, kg, cost, _, _) in GEARBOXES.items():
        clone("Transmissions", "5SpeedSports", n, label, car, kg, cost, "TransmissionAsset")
    return out, names


def _rename(d, old, new):
    """A vanilla data asset's JSON under our package: name map, folder name, export."""
    leaf, nleaf = old.rsplit("/", 1)[1], new.rsplit("/", 1)[1]
    d["NameMap"] = [new if n == old else nleaf if n == leaf else n for n in d["NameMap"]]
    d["FolderName"] = new
    hits = [e for e in d["Exports"] if e["ObjectName"] == leaf]
    assert len(hits) == 1, (old, [e["ObjectName"] for e in d["Exports"]])
    hits[0]["ObjectName"] = nleaf
    for n in (new, nleaf):
        if n not in d["NameMap"]: d["NameMap"].append(n)


def _point(d, i, pkg):
    """Import i (an object) and the package around it now name /Game/.../X."""
    o = d["Imports"][-i - 1]; k = d["Imports"][-o["OuterIndex"] - 1]
    o["ObjectName"], k["ObjectName"] = pkg.rsplit("/", 1)[1], pkg
    d["NameMap"] += [n for n in (pkg, o["ObjectName"]) if n not in d["NameMap"]]


def _tune_cue(d, f):
    """A sound cue that hears the engine at RPM x f: every RPM threshold and modulator range divided by f."""
    n = 0
    def walk(props, rpm):
        nonlocal n
        names = {p["Name"]: p for p in props if isinstance(p, dict)}
        k = names.get("ParameterName") or names.get("ParamName")
        rpm = rpm or bool(k and k["Value"] == "RPM")
        for p in props:
            if not isinstance(p, dict): continue
            if rpm and p["Name"] in ("MinInput", "MaxInput", "Default", "FadeInDistanceStart", "FadeInDistanceEnd", "FadeOutDistanceStart",
                                     "FadeOutDistanceEnd") and isinstance(p["Value"], float) and p["Value"]:
                p["Value"] /= f; n += 1
            elif isinstance(p.get("Value"), list): walk(p["Value"], rpm)
    for e in d["Exports"]: walk(e["Data"], False)
    assert n > 20, n


def write_assets(dest):
    """Our engine / gearbox data assets into <dest>/DC/BoaterTown/Drive, cloned from the extracted vanilla ones."""
    import mt_paths
    inj = os.path.join(HERE, "MTBPInjector", "bin", "Release", "net8.0", "MTBPInjector.exe")
    van = os.path.join(HERE, "vanilla_extract", "MotorTown", "Content", "Cars", "Parts")
    out = os.path.join(dest, *PKG.split("/")[2:])
    tmp = os.path.join(os.environ.get("TEMP", HERE), "bt_drive"); os.makedirs(tmp, exist_ok=True); os.makedirs(out, exist_ok=True)
    asset_of = {"SmallBlock_320HP": "FordSmalBlock302_V8_5L_320HP", "SmallBlock_140HP": "FordSmalBlock302_V8_5L_140HP",
                "V12_400HP": "Ferrari_275_V12_400HP", "I4_150HP": "I4Sport_150HP", "KartEngine_20HP": "Kart_20HP"}
    run = lambda *a: subprocess.run([inj, "uasset-json", *a, "--mappings", str(mt_paths.MAPPINGS)], check=True, stdout=subprocess.DEVNULL)
    def load(sub, asset):
        j = os.path.join(tmp, asset + ".json")
        run("--to", os.path.join(van, sub, asset + ".uasset"), "--out", j)
        return json.load(open(j, encoding="utf-8-sig"))
    def save(d, name):
        j = os.path.join(tmp, name + ".json"); json.dump(d, open(j, "w", encoding="utf-8"))
        run("--from", j, "--out", os.path.join(out, name + ".uasset"))
    f = lambda props, n: next(p for p in props if p["Name"] == n)
    eng = "/Game/Cars/Parts/Engine/"
    for n, (_, _, base, hp0, rpm0, hp, rpm, _, inertia) in ENGINES.items():
        d = load("Engine", asset_of[base]); _rename(d, f"/Game/Cars/Parts/Engine/{asset_of[base]}", f"{PKG}/{n}")
        p = f(d["Exports"][0]["Data"], "EngineProperty")["Value"]
        w = VOICE[n]; props = d["Exports"][0]["Data"]; curve = f(p, "TorqueCurve"); cue, speed = w["sound"]
        old = d["Imports"][-curve["Value"] - 1]["ObjectName"].split("_", 1)[1]
        _point(d, curve["Value"], f"{eng}TorqueCurve/TorqueCurve_{w['curve']}")
        if speed:
            c = load(os.path.dirname("Engine/" + cue), cue.rsplit("/", 1)[1]); _tune_cue(c, speed)
            _rename(c, eng + cue, f"{PKG}/SC_{n}"); save(c, f"SC_{n}")
        _point(d, f(props, "EnginesSound")["Value"], f"{PKG}/SC_{n}" if speed else eng + cue)
        f(p, "AfterFireProbability")["Value"] = w["bang"]
        # power ~ torque x speed x what the curve leaves at max RPM
        k = hp / hp0 * f(p, "MaxRPM")["Value"] / rpm * CURVE_END[old] / CURVE_END[w["curve"]] / w.get("boost", 1)
        for q in ("MaxTorque", "FrictionCoulombCoeff"): f(p, q)["Value"] = float(round(f(p, q)["Value"] * k))
        fr = f(p, "FrictionViscosityCoeff"); fr["Value"] = float(round(fr["Value"] * k * f(p, "MaxRPM")["Value"] / rpm))
        f(p, "MaxRPM")["Value"], f(p, "Inertia")["Value"] = float(rpm), float(inertia)
        fc = f(p, "FuelConsumption"); fc["Value"] = float(round(fc["Value"] * hp / hp0))
        if n == "BT_Kart_30HP":       # vanilla's small engines drag 1.6x their own torque at the red line: anything short of full throttle is no power. A car engine's share
            T = f(p, "MaxTorque")["Value"]; f(p, "FrictionCoulombCoeff")["Value"], fr["Value"], f(p, "IdleThrottle")["Value"] = float(round(T * .1)), float(round(T * .15 / (rpm * math.pi / 30), 1)), .002
        save(d, n)
    for n, (_, _, base, _, _, ratios, auto) in GEARBOXES.items():
        d = load("Transmission", base); _rename(d, f"/Game/Cars/Parts/Transmission/{base}", f"{PKG}/{n}")
        p = f(d["Exports"][0]["Data"], "TransmissionProperty")["Value"]
        g = f(p, "Gears"); rev, neutral, fwd = g["Value"][0], g["Value"][1], g["Value"][2]
        gears = [rev, neutral]
        for i, r in enumerate(ratios, 1):
            x = copy.deepcopy(fwd); x["Name"] = str(i + 1)
            f(x["Value"], "GearRatio")["Value"], f(x["Value"], "Name")["Value"] = r, str(i); gears.append(x)
            for s in (str(i), str(i + 1)):
                if s not in d["NameMap"]: d["NameMap"].append(s)
        g["Value"] = gears
        f(rev["Value"], "GearRatio")["Value"] = -ratios[0]
        if base.startswith("Bike"):
            for x in gears: f(x["Value"], "Inertia")["Value"] = 60.0
        if auto:
            if not any(q["Name"] == "AutoShiftComportRPM_Gasoline" for q in p):       # Kart2Speed leaves it at the default
                i = next(i for i, q in enumerate(p) if q["Name"] == "AutoShiftComportRPM_Diesel"); p.insert(i, dict(p[i], Name="AutoShiftComportRPM_Gasoline"))
                if "AutoShiftComportRPM_Gasoline" not in d["NameMap"]: d["NameMap"].append("AutoShiftComportRPM_Gasoline")
            f(p, "AutoShiftComportRPM_Gasoline")["Value"] = float(auto)
        save(d, n)
    return sorted(os.listdir(out))


# --- cars_1226n/A: Blaze Coupe, Crimson Bolt, Crimson Strike, Drake GTS (26 Dec 2026) ----------------------------------------
# Ratios are the real gearbox's x its final / 4.0: the row fits final "105".
_ga = lambda final, *r: tuple(round(x * final / 4.0, 3) for x in r)
ENGINES.update({
    "BT_BigBlock_375HP": ("Big-Block 6.5 V8 375HP", "C0306_BlazeCoupe", "SmallBlock_320HP", 320, 6500, 375, 6000, 310, 5500),
    "BT_BlownV8_717HP": ("Supercharged 6.2 V8 717HP", "C0322_CrimsonBolt", "SmallBlock_320HP", 320, 6500, 717, 6200, 300, 5200),
    "BT_BlownV8_650HP": ("Supercharged 6.2 V8 650HP", "C0357_CrimsonStrike", "SmallBlock_320HP", 320, 6500, 650, 6500, 240, 4500),
    "BT_V10_645HP": ("8.4 V10 645HP", "C0325_DrakeGTS", "V12_400HP", 400, 6300, 645, 6400, 290, 4500),
})
VOICE.update({
    "BT_BigBlock_375HP": {"sound": (V8, None), "curve": "Bike_i4", "bang": 0.5},
    "BT_BlownV8_717HP": {"sound": (V8, 0.95), "curve": "Bike_i4", "bang": 0.7},
    "BT_BlownV8_650HP": {"sound": (V8, 1.06), "curve": "Bike_i4", "bang": 0.7},
    "BT_V10_645HP": {"sound": (V12, 5 / 6), "curve": "Bike_i4", "bang": 0.4},
})
GEARBOXES.update({
    "BT_Muscle4": ("Close-Ratio 4-Speed Manual", "C0306_BlazeCoupe", "Manual4Speed_Daffy", 60, 2500, _ga(3.55, 2.52, 1.88, 1.46, 1.0), None),
    "BT_Auto8": ("8-Speed Automatic", "C0322_CrimsonBolt", "TQ6Speed_Hydra-Matic_6L80", 95, 9000, _ga(2.62, 4.71, 3.14, 2.10, 1.67, 1.29, 1.0, .84, .67), None),
    "BT_Manual7": ("7-Speed Manual", "C0357_CrimsonStrike", "Manual6SpeedSports_LP670", 65, 9000, _ga(3.42, 2.29, 1.61, 1.21, 1.0, .82, .68, .55), None),
    "BT_Manual6": ("6-Speed Manual", "C0325_DrakeGTS", "Manual6SpeedSports_LP670", 65, 9000, _ga(3.55, 2.26, 1.58, 1.19, 1.0, .77, .63), None),
})
SUSP.update({
    "BlazeCoupe":    {"mass": 1480, "hz": (1.5, 1.6), "zeta": (0.45, 0.15), "arb": (3000, 1000), "lift": (2.3, 1.9), "parts": 213, "com": (29, -30)},
    "CrimsonBolt":   {"mass": 2020, "hz": (1.6, 1.7), "zeta": (0.50, 0.18), "arb": (6000, 3000), "lift": (3.4, 2.5), "parts": 213, "com": (36, -34)},
    "CrimsonStrike": {"mass": 1600, "hz": (1.9, 2.0), "zeta": (0.55, 0.18), "arb": (6000, 4000), "lift": (1.6, 1.5), "parts": 213, "com": (20, -30)},
    "DrakeGTS":      {"mass": 1530, "hz": (1.9, 2.0), "zeta": (0.55, 0.18), "arb": (6000, 3500), "lift": (4.0, 3.0), "parts": 213, "com": (22, -26)},
})
FINAL_DRIVE.update({c: ("105", 4.0) for c in ("BlazeCoupe", "CrimsonBolt", "CrimsonStrike", "DrakeGTS")})
# --- cars_1226n/A end ----------------------------------------------------------------------------------------------------


# --- cars_1226n/B: Apex GT3, Azure Edge, Cobalt Blade, Exotic (26 Dec 2026) ---------------------------------------------------
# Same scheme as the race cars, vanilla recordings only (user, 26 Dec 2026: no sound whose origin we cannot name): the straight-six
# is the V12 (two sixes) at half speed, the V10 the V12 at 5/6, the cross-plane V8 the game's V8, the V6 the game's own sport V6.
ENGINES.update({
    "BT_GT3I6_550HP": ("GT3 Twin-Turbo Straight-6 550HP", "C0400_ApexGT3", "SmallBlock_320HP", 334, 6500, 550, 7200, 220, 2600),
    "BT_EcoV6_647HP": ("3.5 Twin-Turbo V6 647HP", "C0366_AzureEdge", "SmallBlock_320HP", 334, 6500, 647, 7000, 200, 2800),
    "BT_BlownV8_550HP": ("5.4 Supercharged V8 550HP", "C0365_CobaltBlade", "SmallBlock_320HP", 334, 6500, 550, 6700, 270, 4200),
    "BT_V10_610HP": ("5.2 V10 610HP", "C0101_Exotic", "SmallBlock_320HP", 334, 6500, 610, 8500, 220, 2600),
})
VOICE.update({
    "BT_GT3I6_550HP": {"sound": (V12, 3 / 6), "curve": "Bike_i4", "bang": 0.8, "boost": 1.2},
    "BT_EcoV6_647HP": {"sound": (V12, None), "curve": "Bike_i4", "bang": 0.5, "boost": 1.2},      # write_assets below gives it the game's V6
    "BT_BlownV8_550HP": {"sound": (V8, None), "curve": "Bike_i4", "bang": 0.4},
    "BT_V10_610HP": {"sound": (V12, 5 / 6), "curve": "Bike_i4", "bang": 0.6},
})
_B_CURVE = ((0, .6), (.297, .82), (.668, 1), (.96, .83), (1, .823))       # vanilla's Bike_i4
GEARBOXES.update({
    "BT_GT3Seq6": ("GT3 6-Speed Sequential", "C0400_ApexGT3", "Bike_6SpeedSport", 55, 18000, (2.3, 1.75, 1.42, 1.18, 1.0, .87), 5000),
    "BT_DCT7": ("7-Speed Dual-Clutch", "C0366_AzureEdge", "Bike_6SpeedSport", 90, 16000, (2.9, 2.0, 1.5, 1.18, .97, .81, .69), 4000),
    "BT_Blade6": ("6-Speed Transaxle", "C0365_CobaltBlade", "Bike_6SpeedSport", 80, 11000, (2.45, 1.6, 1.2, .95, .79, .69), 3800),
    "BT_V10DCT7": ("V10 7-Speed Dual-Clutch", "C0101_Exotic", "Bike_6SpeedSport", 90, 16000, (3.4, 2.45, 1.85, 1.47, 1.22, 1.07, .96), 5000),
})
SUSP.update({
    "ApexGT3":     {"mass": 1300, "hz": (2.5, 2.6), "zeta": (.65, .22), "arb": (9000, 5000), "lift": (2.0, 3.0), "parts": 214, "com": (16, -34)},
    "AzureEdge":   {"mass": 1500, "hz": (1.9, 2.0), "zeta": (.60, .20), "arb": (6000, 4000), "lift": (1.5, 2.0), "parts": 210, "com": (-10, -10)},
    "CobaltBlade": {"mass": 1600, "hz": (1.7, 1.8), "zeta": (.55, .18), "arb": (5000, 3000), "lift": (2.0, 2.5), "parts": 210, "com": (-14, -10)},
    "Exotic":      {"mass": 1550, "hz": (1.8, 1.9), "zeta": (.60, .20), "arb": (6000, 4500), "lift": (1.0, 2.5), "parts": 230, "com": (-10, -22)},
})
FINAL_DRIVE.update({c: ("105", 4.0) for c in ("ApexGT3", "AzureEdge", "CobaltBlade", "Exotic")})


def _b_curve(x):
    p = _B_CURVE; i = next(j for j in range(len(p) - 1) if x <= p[j + 1][0]); (a, u), (b, w) = p[i], p[i + 1]; return u + (w - u) * (x - a) / (b - a)


_write_assets_b0 = write_assets
def write_assets(dest):
    """the usual assets; then the V6 again from the vanilla V6, whose sound is an EngineSoundData, not a cue"""
    _write_assets_b0(dest)
    import mt_paths
    n, base = "BT_EcoV6_647HP", "V6Sport_400HP"; hp, rpm, _, inertia = ENGINES[n][5:]; f = lambda props, k: next(p for p in props if p["Name"] == k)
    inj = os.environ.get("BT_INJ") or os.path.join(HERE, "MTBPInjector", "bin", "Release", "net8.0", "MTBPInjector.exe"); out = os.path.join(dest, *PKG.split("/")[2:]); j = os.path.join(out, n + ".json")
    run = lambda *a: subprocess.run([inj, "uasset-json", *a, "--mappings", str(mt_paths.MAPPINGS)], check=True, stdout=subprocess.DEVNULL)
    run("--to", os.path.join(HERE, "vanilla_extract", "MotorTown", "Content", "Cars", "Parts", "Engine", base + ".uasset"), "--out", j)
    d = json.load(open(j, encoding="utf-8-sig")); _rename(d, f"/Game/Cars/Parts/Engine/{base}", f"{PKG}/{n}"); p = f(d["Exports"][0]["Data"], "EngineProperty")["Value"]
    _point(d, f(p, "TorqueCurve")["Value"], f"/Game/Cars/Parts/Engine/TorqueCurve/TorqueCurve_{VOICE[n]['curve']}")
    k = hp * 7127 / rpm / _b_curve(1) * 9560 / VOICE[n]["boost"] / f(p, "MaxTorque")["Value"]
    for q in ("MaxTorque", "FrictionCoulombCoeff"): f(p, q)["Value"] = float(round(f(p, q)["Value"] * k))
    fr = f(p, "FrictionViscosityCoeff"); fr["Value"] = float(round(fr["Value"] * k * f(p, "MaxRPM")["Value"] / rpm))
    fc = f(p, "FuelConsumption"); fc["Value"] = float(round(fc["Value"] * hp / 400))
    f(p, "MaxRPM")["Value"], f(p, "Inertia")["Value"], f(p, "AfterFireProbability")["Value"] = float(rpm), float(inertia), VOICE[n]["bang"]
    json.dump(d, open(j, "w", encoding="utf-8")); run("--from", j, "--out", os.path.join(out, n + ".uasset")); os.remove(j)
    return sorted(os.listdir(out))


def check_b():
    """0-100 and top speed on paper (tyres 1.15-1.4 g, 4 % rolling and drivetrain loss, frontal drag)"""
    import kit_cars as k
    for car, (cda, grip, awd, t0, v0) in {"ApexGT3": (1.05, 1.4, 0, (2.8, 4.2), (260, 300)), "AzureEdge": (.72, 1.25, 0, (2.7, 3.7), (320, 360)), "CobaltBlade": (.72, 1.15, 0, (3.0, 4.4), (300, 345)), "Exotic": (.74, 1.15, 1, (2.6, 3.7), (310, 340))}.items():
        s = SUSP[car]; vid = k.CARS[car]["new_id"]; n = next(q for q, e in ENGINES.items() if e[1] == vid); rat = next(g[5] for g in GEARBOXES.values() if g[1] == vid); r = k.info(car)["wheels"]["wheel_rl"][3] / 200; hp, red = ENGINES[n][5:7]; T = hp * 7127 / red / _b_curve(1)
        share = k.race_springs(car, k.info(car))[2]; v = t = 0.0; t100 = None; g = 0; m = s["mass"] * 1.04
        while t < 90:
            rp = lambda q: max(v / r * 9.549 * rat[q] * 4.0, 2500)
            while g < len(rat) - 1 and rp(g) > red * .97: g += 1; t += .08
            F = T * _b_curve(min(1, rp(g) / red)) * rat[g] * 4.0 / r * .9 if rp(g) <= red else 0
            a_ = min(F, m * 9.81 * grip * (1 if awd else 1 - share + .13)) / m - .6 * cda * v * v / m - .12; v += a_ * .01; t += .01
            if t100 is None and v >= 27.78: t100 = t
            if a_ < .005 and v > 30: break
        print(f"{car}: {hp} hp, {T:.0f} Nm, 0-100 {t100:.1f} s, top {v * 3.6:.0f} km/h"); assert t0[0] <= t100 <= t0[1] and v0[0] <= v * 3.6 <= v0[1], (car, t100, v * 3.6)
# --- cars_1226n/B end ---------------------------------------------------------------------------------------------------------


# --- cars_1226n/C: Marshal, Marshal Police, Charger, Crew Hauler (26 Dec 2026) -------------------------------------------------
# Same scheme as the race cars. hp = the peak of torque curve x speed, a factory turbo's 1.2 taken out of the engine. Sounds: the
# user's own MoreTuning recordings copied into our package (no other mod needed); None = the vanilla V6.
_C = {
    # name: label, vehicle, hp, max RPM, kg, inertia, base asset, curve, sound, turbo factor, after-fire, fuel
    "BT_V6_300HP": ("3.6 V6 300HP", "C0102_Sedan", 300, 6700, 170, 3600, "V6Sport_400HP", "Bike_i4", None, 1.0, .1, None),
    "BT_PursuitV8_370HP": ("5.7 Pursuit V8 370HP", "C0104_SedanPolice", 370, 6000, 250, 4600, "FordSmalBlock302_V8_5L_320HP", "Bike_i4", "392/SC_V8Engine", 1.0, .2, None),
    "BT_WideV8_717HP": ("6.2 Supercharged V8 717HP", "C0312_HarborBrute", 717, 6400, 290, 5000, "FordSmalBlock302_V8_5L_320HP", "Bike_i4", "707/SC_V8Engine", 1.0, .8, None),
    "BT_TurboDiesel_250HP": ("7.3 Turbo Diesel V8 250HP", "C0125_CrewHauler", 250, 3600, 420, 9000, "MediumDuty_330HP", "SmallBlock", None, 1.2, 0, "Diesel"),
}
_C_CURVE = {"SmallBlock": ((0, .6), (.1, .8), (.4, 1), (1, .7)), "Bike_i4": ((0, .6), (.297, .82), (.668, 1), (.964, .83), (1, .826))}
assert not set(_C) & set(ENGINES)      # group A has a 717 hp V8 of its own
ENGINES.update({n: (e[0], e[1], "SmallBlock_320HP", 320, 6500, e[2], e[3], e[4], e[5]) for n, e in _C.items()})
VOICE.update({n: {"sound": (V8, None), "curve": "V12", "bang": e[10]} for n, e in _C.items()})      # write_assets below replaces these four
assert not {"BT_SedanAuto8", "BT_PoliceAuto8", "BT_HDAuto8", "BT_TruckAuto5"} & set(GEARBOXES)
GEARBOXES.update({
    "BT_SedanAuto8": ("8-Speed Automatic", "C0102_Sedan", "TQ6Speed_Hydra-Matic_6L80", 90, 9000, (3.4, 2.27, 1.52, 1.2, .93, .72, .6, .48), None),
    "BT_PoliceAuto8": ("8-Speed Pursuit Automatic", "C0104_SedanPolice", "TQ6Speed_Hydra-Matic_6L80", 92, 10000, (3.4, 2.27, 1.52, 1.2, .93, .74, .62, .5), None),
    "BT_HDAuto8": ("8-Speed Heavy-Duty Automatic", "C0312_HarborBrute", "TQ6Speed_Hydra-Matic_6L80", 100, 14000, (3.1, 2.07, 1.38, 1.1, .85, .68, .58, .5), None),
    "BT_TruckAuto5": ("5-Speed Truck Automatic", "C0125_CrewHauler", "TQ6Speed_Hydra-Matic_6L80", 130, 9000, (4.2, 2.6, 1.6, 1.0, .71), None),
})
SUSP.update({
    "Sedan":       {"mass": 1820, "hz": (1.45, 1.5), "zeta": (.50, .17), "arb": (4000, 2000), "lift": (2.0, 2.0), "parts": 293, "com": (31, -27)},
    "SedanPolice": {"mass": 2050, "hz": (1.6, 1.7), "zeta": (.55, .18), "arb": (6000, 3000), "lift": (2.0, 2.0), "parts": 323, "com": (33, -27)},
    "HarborBrute": {"mass": 2075, "hz": (1.6, 1.7), "zeta": (.58, .20), "arb": (7000, 4000), "lift": (3.0, 2.0), "parts": 213, "com": (38, -22)},
    "CrewHauler":  {"mass": 3150, "hz": (1.5, 1.8), "zeta": (.50, .18), "arb": (4000, 1500), "lift": (2.0, 1.0), "parts": 260, "com": (22, -32)},
})
FINAL_DRIVE.update({"Sedan": ("105", 4.0), "SedanPolice": ("105", 4.0), "HarborBrute": ("105", 4.0), "CrewHauler": ("112", 4.11)})
_C_SOUND = r"D:\MT\MoreTuning\qxZap_MoreTuning_P\MotorTown\Content\Cars\Parts\Engine\Sound"


def _c_curve(n, x):
    p = _C_CURVE[_C[n][7]]; i = min(max(j for j in range(len(p)) if p[j][0] <= x), len(p) - 2)
    (a, u), (b, w) = p[i], p[i + 1]; return u + (w - u) * (x - a) / (b - a)


def _c_torque(n):
    """peak torque (Nm) with which the curve reaches the engine's hp"""
    hp, rpm = _C[n][2:4]; return hp * 7127 / max(_c_curve(n, x / 100) * x / 100 * rpm for x in range(1, 101))


_write_assets_c0 = write_assets
def write_assets(dest):
    """the assets written so far, then group C's: engines cloned from the vanilla asset of the right kind, sounds copied in"""
    _write_assets_c0(dest)
    import mt_paths
    inj = os.environ.get("BT_INJ") or os.path.join(HERE, "MTBPInjector", "bin", "Release", "net8.0", "MTBPInjector.exe")
    out = os.path.join(dest, *PKG.split("/")[2:]); tmp = os.path.join(os.environ.get("TEMP", HERE), "bt_drive_c"); os.makedirs(tmp, exist_ok=True)
    run = lambda *a: subprocess.run([inj, "uasset-json", *a, "--mappings", str(mt_paths.MAPPINGS)], check=True, stdout=subprocess.DEVNULL)
    f = lambda props, k: next(p for p in props if p["Name"] == k); s0, s1 = b"/Game/Cars/Parts/Engine/Sound/", b"/Game/DC/BoaterTown/Drive/Snd/"; assert len(s0) == len(s1)
    for n, (_, _, hp, rpm, _, inertia, base, curve, sound, turbo, bang, fuel) in _C.items():
        j = os.path.join(tmp, n + ".json"); run("--to", os.path.join(HERE, "vanilla_extract", "MotorTown", "Content", "Cars", "Parts", "Engine", base + ".uasset"), "--out", j)
        d = json.load(open(j, encoding="utf-8-sig")); _rename(d, f"/Game/Cars/Parts/Engine/{base}", f"{PKG}/{n}"); props = d["Exports"][0]["Data"]; p = f(props, "EngineProperty")["Value"]; has = {q["Name"] for q in p}
        _point(d, f(p, "TorqueCurve")["Value"], f"/Game/Cars/Parts/Engine/TorqueCurve/TorqueCurve_{curve}")
        k = _c_torque(n) * 9560 / turbo / f(p, "MaxTorque")["Value"]
        for q in ("MaxTorque", "FrictionCoulombCoeff"): f(p, q)["Value"] = float(round(f(p, q)["Value"] * k))
        fr = f(p, "FrictionViscosityCoeff"); fr["Value"] = float(round(fr["Value"] * k * f(p, "MaxRPM")["Value"] / rpm))
        f(p, "MaxRPM")["Value"], f(p, "Inertia")["Value"] = float(rpm), float(inertia)
        if "AfterFireProbability" in has: f(p, "AfterFireProbability")["Value"] = bang
        assert not fuel or f(p, "FuelType")["Value"].endswith(fuel), (n, f(p, "FuelType"))
        if fuel == "Diesel":        # a pickup's V8, not a bus engine: light starter, no blip of a 40 t truck
            f(p, "StarterTorque")["Value"], f(p, "StarterRPM")["Value"] = 400000.0, 1000.0
        fc = f(p, "FuelConsumption"); fc["Value"] = float(round(fc["Value"] * hp / {"V6": 400, "Fo": 320, "Me": 330}[base[:2]]))
        if sound:       # the sound folder under our package: same-length path swap, so every offset in the cooked files stays right
            folder = sound.split("/")[0]; to = os.path.join(out, "Snd", folder); os.makedirs(to, exist_ok=True); m = 0
            for x in os.listdir(os.path.join(_C_SOUND, folder)):
                b = open(os.path.join(_C_SOUND, folder, x), "rb").read()
                if x.endswith(".uasset"): m += b.count(s0 + folder.encode() + b"/"); b = b.replace(s0 + folder.encode() + b"/", s1 + folder.encode() + b"/")
                open(os.path.join(to, x), "wb").write(b)
            assert m, sound
            slot = next(q for q in props if q["Name"] in ("EnginesSound", "EngineSoundData") and "Backfire" not in d["Imports"][-q["Value"] - 1]["ObjectName"]); _point(d, slot["Value"], f"{PKG}/Snd/{sound}")
        json.dump(d, open(j, "w", encoding="utf-8")); run("--from", j, "--out", os.path.join(out, n + ".uasset"))
    return sorted(os.listdir(out))


def check_c():
    """0-100 and top speed on paper (4 % rolling and drivetrain loss, frontal drag, tyre grip by the driven axle's load)"""
    import kit_cars as k
    for car, (cda, grip, awd, t0, v0) in {"Sedan": (.72, .95, 0, (6.0, 7.6), (210, 265)), "SedanPolice": (.80, 1.0, 0, (5.0, 6.6), (225, 285)), "HarborBrute": (.80, 1.05, 0, (3.6, 5.3), (290, 340)), "CrewHauler": (1.7, .9, 1, (9.5, 13.5), (150, 178))}.items():
        s = SUSP[car]; vid = k.CARS[car]["new_id"]; n = next(q for q, e in _C.items() if e[1] == vid); rat = next(g[5] for g in GEARBOXES.values() if g[1] == vid); r = k.info(car)["wheels"]["wheel_rl"][3] / 200; T, red, fd = _c_torque(n), _C[n][3], FINAL_DRIVE[car][1]
        share = k.race_springs(car, k.info(car))[2]; v = t = 0.0; t100 = None; g = 0; m = s["mass"] * 1.04
        while t < 120:
            rp = lambda q: max(v / r * 9.549 * rat[q] * fd, .35 * red)
            while g < len(rat) - 1 and rp(g) > red * .97: g += 1; t += .15
            F = T * _c_curve(n, min(1, rp(g) / red)) * rat[g] * fd / r * .86 if rp(g) <= red else 0
            a_ = min(F, m * 9.81 * grip * (1 if awd else 1 - share + .12)) / m - .6 * cda * v * v / m - .15; v += a_ * .01; t += .01
            if t100 is None and v >= 27.78: t100 = t
            if a_ < .005 and v > 30: break
        print(f"{car}: {_C[n][2]} hp, {T:.0f} Nm, front {share:.2f}, 0-100 {t100:.1f} s, top {v * 3.6:.0f} km/h"); assert t0[0] <= t100 <= t0[1] and v0[0] <= v * 3.6 <= v0[1], (car, t100, v * 3.6)
# --- cars_1226n/C end ---------------------------------------------------------------------------------------------------------


# --- cars_1226n/sounds: MoreTuning's recordings for groups A and B (26 Dec 2026, user: royalty-free or bought) ----------------
# engine: the sound under MoreTuning's Sound folder, copied into our package like group C's (no other mod needed).
_MT_SOUND = {
    "BT_BigBlock_375HP": "GM572/SC_V8Engine", "BT_BlownV8_717HP": "707/SC_V8Engine", "BT_BlownV8_650HP": "LS3/SC_LS9_638HP", "BT_V10_645HP": "acr/SC_V8Engine",
    "BT_GT3I6_550HP": "s58/SC_V8Engine", "BT_BlownV8_550HP": "50coyote/SC_V8Engine", "BT_V10_610HP": "MT_cgtv10/MT_cgtv10_EngineSoundData",
}
assert set(_MT_SOUND) <= set(ENGINES)
_write_assets_s0 = write_assets
def write_assets(dest):
    """the assets written so far, then these engines' sound pointed at the copied recordings (their own SC_ cue goes)"""
    _write_assets_s0(dest)
    import mt_paths
    inj = os.environ.get("BT_INJ") or os.path.join(HERE, "MTBPInjector", "bin", "Release", "net8.0", "MTBPInjector.exe"); out = os.path.join(dest, *PKG.split("/")[2:])
    run = lambda *a: subprocess.run([inj, "uasset-json", *a, "--mappings", str(mt_paths.MAPPINGS)], check=True, stdout=subprocess.DEVNULL)
    for n, sound in _MT_SOUND.items():
        folder = sound.split("/")[0]; to = os.path.join(out, "Snd", folder); os.makedirs(to, exist_ok=True); m = 0
        a, b = (p + folder.encode() + b"/" for p in (b"/Game/Cars/Parts/Engine/Sound/", b"/Game/DC/BoaterTown/Drive/Snd/")); assert len(a) == len(b)      # same length: every offset stays right
        for x in os.listdir(os.path.join(_C_SOUND, folder)):
            d = open(os.path.join(_C_SOUND, folder, x), "rb").read()
            if x.endswith(".uasset"): m += d.count(a); d = d.replace(a, b)
            open(os.path.join(to, x), "wb").write(d)
        assert m and os.path.isfile(os.path.join(out, "Snd", sound + ".uasset")), sound
        j = os.path.join(out, n + ".json"); run("--to", os.path.join(out, n + ".uasset"), "--out", j); d = json.load(open(j, encoding="utf-8-sig"))
        slot = next(p for p in d["Exports"][0]["Data"] if p["Name"] == "EnginesSound"); _point(d, slot["Value"], f"{PKG}/Snd/{sound}")
        if sound.endswith("EngineSoundData"):       # per-RPM loops: another slot and class than a cue
            slot["Name"] = "EngineSoundData"; i = d["Imports"][-slot["Value"] - 1]; i["ClassPackage"], i["ClassName"] = "/Script/MotorTown", "MTEngineSoundDataAsset"
            d["NameMap"] += [x for x in ("EngineSoundData", "MTEngineSoundDataAsset") if x not in d["NameMap"]]
        json.dump(d, open(j, "w", encoding="utf-8")); run("--from", j, "--out", os.path.join(out, n + ".uasset")); os.remove(j)
        for x in (".uasset", ".uexp"):
            if os.path.isfile(os.path.join(out, f"SC_{n}{x}")): os.remove(os.path.join(out, f"SC_{n}{x}"))
    return sorted(os.listdir(out))
# --- cars_1226n/sounds end ----------------------------------------------------------------------------------------------------


# --- cars_m4: Sable GTX (27 Dec 2026) ------------------------------------------------------------------------------
# A rear-driven twin-turbo straight-six and its three stronger builds (stock first: the checks read the first row of a car). Voice: the straight-six recording the user cleared for the Apex GT3. Ratios = the real
# boxes' x the real axle / our 4.0. Curve: a turbo six pulls flat from low down, vanilla's SmallBlock. hp includes the factory turbo part (boost).
ENGINES.update({
    "BT_TwinI6_431HP": ("3.0 Twin-Turbo Straight-6 431HP", "C0330_SableGTX", "SmallBlock_320HP", 334, 6500, 431, 7500, 205, 3000),
    "BT_TwinI6_444HP": ("3.0 Twin-Turbo Straight-6 444HP Comp", "C0330_SableGTX", "SmallBlock_320HP", 334, 6500, 444, 7500, 205, 3000),
    "BT_TwinI6_454HP": ("3.0 Twin-Turbo Straight-6 454HP Club", "C0330_SableGTX", "SmallBlock_320HP", 334, 6500, 454, 7500, 203, 3000),
    "BT_TwinI6_493HP": ("3.0 Twin-Turbo Straight-6 493HP Track, Water Injection", "C0330_SableGTX", "SmallBlock_320HP", 334, 6500, 493, 7200, 208, 3000),
})
VOICE.update({n: {"sound": (V12, 3 / 6), "curve": "SmallBlock", "bang": b, "boost": 1.2} for n, b in (("BT_TwinI6_431HP", .5), ("BT_TwinI6_444HP", .6), ("BT_TwinI6_454HP", .7), ("BT_TwinI6_493HP", .8))})
_MT_SOUND.update({f"BT_TwinI6_{h}HP": "s58/SC_V8Engine" for h in (431, 444, 454, 493)})
GEARBOXES.update({
    "BT_CoupeDCT7": ("Coupe 7-Speed Dual-Clutch", "C0330_SableGTX", "Bike_6SpeedSport", 80, 9000, (4.16, 2.24, 1.47, 1.105, .866, .73, .581), 3800),
})
SUSP.update({
    "SableGTX":    {"mass": 1610, "hz": (1.7, 1.8), "zeta": (.58, .19), "arb": (5500, 3500), "lift": (1.5, 1.5), "parts": 210, "com": (24, -16)},
})
FINAL_DRIVE.update({c: ("105", 4.0) for c in ("SableGTX",)})


def check_m4():
    """as check_b: 0-100 and top speed on paper"""
    import kit_cars as k
    tq = lambda x: next(u + (w - u) * (x - a) / (b - a) for (a, u), (b, w) in zip(_C_CURVE["SmallBlock"], _C_CURVE["SmallBlock"][1:]) if x <= b)
    for car, (cda, grip, t0, v0) in {"SableGTX": (.72, 1.15, (3.7, 4.8), (285, 325))}.items():
        s = SUSP[car]; vid = k.CARS[car]["new_id"]; n = next(q for q, e in ENGINES.items() if e[1] == vid); rat = next(g[5] for g in GEARBOXES.values() if g[1] == vid); r = k.info(car)["wheels"]["wheel_rl"][3] / 200; hp, red = ENGINES[n][5:7]; T = hp * 7127 / red / CURVE_END["SmallBlock"]
        share = k.race_springs(car, k.info(car))[2]; v = t = 0.0; t100 = None; g = 0; m = s["mass"] * 1.04; top = 0
        while t < 90:
            rp = lambda q: max(v / r * 9.549 * rat[q] * 4.0, 2500)
            while g < len(rat) - 1 and rp(g) > red * .97: g += 1; t += .08
            F = T * tq(min(1, rp(g) / red)) * rat[g] * 4.0 / r * .9 if rp(g) <= red else 0
            a_ = min(F, m * 9.81 * grip * (1 - share + .13)) / m - .6 * cda * v * v / m - .12; v += a_ * .01; t += .01; top = max(top, v)
            if t100 is None and v >= 27.78: t100 = t
        print(f"{car}: {hp} hp, {T:.0f} Nm, front {share:.2f}, 0-100 {t100:.1f} s, top {top * 3.6:.0f} km/h"); assert t0[0] <= t100 <= t0[1] and v0[0] <= top * 3.6 <= v0[1], (car, t100, top * 3.6)
# --- cars_m4 end --------------------------------------------------------------------------------------------------------------


# --- cars_bmw ShaleCoupe: 27 Dec 2026 ---
# 3.2 straight-six 321 hp, 6-speed manual, rear drive. Stock engine first (the checks read a car's first row); ratios = the real box's x the real axle / our 4.0.
ENGINES.update({
    "BT_NaI6_321HP": ("3.2 Straight-6 321HP", "C0331_ShaleCoupe", "SmallBlock_320HP", 334, 6500, 321, 7600, 175, 2700),
    "BT_NaI6_340HP": ("3.2 Straight-6 340HP Lightweight", "C0331_ShaleCoupe", "SmallBlock_320HP", 334, 6500, 340, 7800, 170, 2500),
    "BT_NaI6_380HP": ("3.2 Straight-6 380HP Track, Open Intakes", "C0331_ShaleCoupe", "SmallBlock_320HP", 334, 6500, 380, 8300, 165, 2200),
})
VOICE.update({
    "BT_NaI6_321HP": {"sound": (V12, 3 / 6), "curve": "Bike_i4", "bang": 0.35},
    "BT_NaI6_340HP": {"sound": (V12, 3 / 6), "curve": "Bike_i4", "bang": 0.45},
    "BT_NaI6_380HP": {"sound": (V12, 3 / 6), "curve": "Bike_i4", "bang": 0.6},
})
GEARBOXES["BT_Shale6"] = ("Shale 6-Speed Manual", "C0331_ShaleCoupe", "Bike_6SpeedSport", 45, 4500, (3.42, 2.03, 1.36, 1.0, 0.81, 0.68), 3800)
SUSP["ShaleCoupe"] = {"mass": 1460, "hz": (1.6, 1.7), "zeta": (0.55, 0.18), "arb": (4500, 2800), "lift": (1.5, 1.5), "parts": 200, "com": (25, -14)}
FINAL_DRIVE["ShaleCoupe"] = ("105", 4.0)
# --- cars_bmw ShaleCoupe end ---


# --- cars_bmw OnyxRacer: 27 Dec 2026 ---
# 3.2 straight-six 343 hp at 7,900, 6-speed manual, rear drive. Stock engine first (the checks read a car's first row); ratios = the real box's x the real axle / our 4.0.
ENGINES.update({
    "BT_NaI6_343HP": ("3.2 Straight-6 343HP", "C0338_OnyxRacer", "SmallBlock_320HP", 334, 6500, 343, 8000, 170, 2500),
    "BT_NaI6_360HP": ("3.2 Straight-6 360HP Lightweight, Carbon Airbox", "C0338_OnyxRacer", "SmallBlock_320HP", 334, 6500, 360, 8000, 165, 2300),
    "BT_NaV8_460HP": ("4.0 V8 460HP Endurance Racer", "C0338_OnyxRacer", "SmallBlock_320HP", 334, 6500, 460, 8000, 180, 2300),
})
VOICE.update({
    "BT_NaI6_343HP": {"sound": (V12, 3 / 6), "curve": "Bike_i4", "bang": 0.35},
    "BT_NaI6_360HP": {"sound": (V12, 3 / 6), "curve": "Bike_i4", "bang": 0.45},
    "BT_NaV8_460HP": {"sound": (BIKE, 2.0), "curve": "Bike_i4", "bang": 0.7},
})
GEARBOXES["BT_Onyx6"] = ("Onyx 6-Speed Manual", "C0338_OnyxRacer", "Bike_6SpeedSport", 45, 6000, (3.83, 2.29, 1.51, 1.11, 0.905, 0.75), 4000)
SUSP["OnyxRacer"] = {"mass": 1570, "hz": (1.65, 1.75), "zeta": (0.56, 0.18), "arb": (5000, 3200), "lift": (1.5, 1.5), "parts": 200, "com": (41, -15)}
FINAL_DRIVE["OnyxRacer"] = ("105", 4.0)
# --- cars_bmw OnyxRacer end ---


# --- cars_bmw ZenkiTourer: 27 Dec 2026 ---
# 2.5 turbo straight-six 276 hp, 5-speed manual, rear drive. Stock engine first (the checks read a car's first row); ratios = the real box's x the real axle / our 4.0.
ENGINES.update({
    "BT_TurboI6_276HP": ("2.5 Turbo Straight-6 276HP", "C0500_ZenkiTourer", "SmallBlock_320HP", 334, 6500, 276, 6800, 200, 2900),
    "BT_TurboI6_340HP": ("2.5 Turbo Straight-6 340HP Street, Open Exhaust", "C0500_ZenkiTourer", "SmallBlock_320HP", 334, 6500, 340, 7000, 200, 2800),
    "BT_TurboI6_520HP": ("2.5 Turbo Straight-6 520HP Drift, Big Single Turbo", "C0500_ZenkiTourer", "SmallBlock_320HP", 334, 6500, 520, 7600, 205, 2600),
})
VOICE.update({
    "BT_TurboI6_276HP": {"sound": (V12, 3 / 6), "curve": "SmallBlock", "bang": 0.4, "boost": 1.2},
    "BT_TurboI6_340HP": {"sound": (V12, 3 / 6), "curve": "SmallBlock", "bang": 0.6, "boost": 1.2},
    "BT_TurboI6_520HP": {"sound": (V12, 3 / 6), "curve": "SmallBlock", "bang": 0.9, "boost": 1.2},
})
_MT_SOUND.update({n: "s58/SC_V8Engine" for n in ('BT_TurboI6_276HP', 'BT_TurboI6_340HP', 'BT_TurboI6_520HP')})
GEARBOXES["BT_Zenki5"] = ("Zenki 5-Speed Manual", "C0500_ZenkiTourer", "Bike_6SpeedSport", 45, 4200, (3.32, 1.93, 1.33, 1.02, 0.78), 3700)
SUSP["ZenkiTourer"] = {"mass": 1490, "hz": (1.5, 1.6), "zeta": (0.55, 0.18), "arb": (4200, 2600), "lift": (1.5, 1.5), "parts": 200, "com": (68, -14)}
FINAL_DRIVE["ZenkiTourer"] = ("105", 4.0)
# --- cars_bmw ZenkiTourer end ---


# --- cars_bmw SunRoadster: 27 Dec 2026 ---
# 6.4 big-block V8 325 hp, 3-speed automatic, rear drive. Stock engine first (the checks read a car's first row); ratios = the real box's x the real axle / our 4.0.
ENGINES.update({
    "BT_BigV8_325HP": ("6.4 V8 325HP", "C0122_SunRoadster", "SmallBlock_320HP", 334, 6500, 325, 5400, 290, 2600),
    "BT_BigV8_390HP": ("7.0 V8 390HP Street, Open Pipes", "C0122_SunRoadster", "SmallBlock_320HP", 334, 6500, 390, 5800, 295, 2700),
    "BT_BigV8_550HP": ("7.0 V8 550HP Pro Street, Tunnel Ram", "C0122_SunRoadster", "SmallBlock_320HP", 334, 6500, 550, 6600, 290, 2800),
})
VOICE.update({
    "BT_BigV8_325HP": {"sound": (V8, None), "curve": "SmallBlock", "bang": 0.35},
    "BT_BigV8_390HP": {"sound": (V8, None), "curve": "SmallBlock", "bang": 0.6},
    "BT_BigV8_550HP": {"sound": (V8, None), "curve": "SmallBlock", "bang": 0.8},
})
GEARBOXES["BT_Sun3"] = ("Sun 3-Speed Automatic", "C0122_SunRoadster", "Bike_6SpeedSport", 70, 2800, (1.9, 1.15, 0.82), 2900)
SUSP["SunRoadster"] = {"mass": 1720, "hz": (1.3, 1.4), "zeta": (0.5, 0.16), "arb": (3200, 1800), "lift": (1.5, 1.5), "parts": 200, "com": (28, -12)}
FINAL_DRIVE["SunRoadster"] = ("105", 4.0)
# --- cars_bmw SunRoadster end ---


# --- cars_bmw HarborSport: 27 Dec 2026 ---
# 4.4 twin-turbo V8 591 hp, 8-speed automatic, all-wheel drive. Stock engine first (the checks read a car's first row); ratios = the real box's x the real axle / our 4.0.
ENGINES.update({
    "BT_TurboV8_591HP": ("4.4 Twin-Turbo V8 591HP", "C0332_HarborSport", "SmallBlock_320HP", 334, 6500, 591, 7000, 230, 3000),
    "BT_TurboV8_617HP": ("4.4 Twin-Turbo V8 617HP Competition", "C0332_HarborSport", "SmallBlock_320HP", 334, 6500, 617, 7000, 230, 2900),
    "BT_TurboV8_627HP": ("4.4 Twin-Turbo V8 627HP Lightweight Special", "C0332_HarborSport", "SmallBlock_320HP", 334, 6500, 627, 7100, 228, 2800),
    "BT_TurboV8_800HP": ("4.4 Twin-Turbo V8 800HP Track, Big Turbos", "C0332_HarborSport", "SmallBlock_320HP", 334, 6500, 800, 7400, 235, 2700),
})
VOICE.update({
    "BT_TurboV8_591HP": {"sound": (V8, None), "curve": "SmallBlock", "bang": 0.4, "boost": 1.3},
    "BT_TurboV8_617HP": {"sound": (V8, None), "curve": "SmallBlock", "bang": 0.5, "boost": 1.3},
    "BT_TurboV8_627HP": {"sound": (V8, None), "curve": "SmallBlock", "bang": 0.6, "boost": 1.3},
    "BT_TurboV8_800HP": {"sound": (V8, None), "curve": "SmallBlock", "bang": 0.8, "boost": 1.3},
})
_MT_SOUND.update({n: "s58/SC_V8Engine" for n in ('BT_TurboV8_591HP', 'BT_TurboV8_617HP', 'BT_TurboV8_627HP', 'BT_TurboV8_800HP')})
GEARBOXES["BT_Harbor8"] = ("Harbor 8-Speed Automatic", "C0332_HarborSport", "Bike_6SpeedSport", 87, 9000, (3.94, 2.52, 1.69, 1.29, 1.05, 0.82, 0.66, 0.52), 6400)
SUSP["HarborSport"] = {"mass": 1930, "hz": (1.6, 1.7), "zeta": (0.56, 0.18), "arb": (5600, 3600), "lift": (1.5, 1.5), "parts": 200, "com": (38, -13)}
FINAL_DRIVE["HarborSport"] = ("105", 4.0)
# --- cars_bmw HarborSport end ---


# --- cars_merc/StaticBolt: from dc_work/cars_merc/specs.py (27 Dec 2026)
SUSP['StaticBolt'] = {'mass': 1990, 'hz': (2.0, 2.15), 'zeta': (0.55, 0.19), 'arb': (14000, 9000), 'lift': (0.0, 0.0), 'parts': 300, 'com': (11.0, -15.4)}
FINAL_DRIVE['StaticBolt'] = ('105', 4.0)
# --- cars_merc/StaticBolt end


# --- cars_merc/SteelWedge: from dc_work/cars_merc/specs.py (27 Dec 2026)
SUSP['SteelWedge'] = {'mass': 3100, 'hz': (1.5, 1.6), 'zeta': (0.55, 0.19), 'arb': (6000, 4000), 'lift': (3.0, 3.0), 'parts': 420, 'com': (24.4, -43.5)}          # 6.6 cm lower for KM2-15
FINAL_DRIVE['SteelWedge'] = ('105', 4.0)
# --- cars_merc/SteelWedge end


# --- cars_merc/electric: from dc_work/cars_merc/ev.py (27 Dec 2026)
EV = {'BT_TriMotor_845HP': ('Tri-Motor 845HP', 'C0502_SteelWedge', 845, 14000, 260), 'BT_TriMotor_960HP': ('Tri-Motor 960HP Street', 'C0502_SteelWedge', 960, 15500, 262), 'BT_TriMotor_1000HP': ('Tri-Motor 1000HP', 'C0388_StaticBolt', 1000, 18500, 230), 'BT_TriMotor_1150HP': ('Tri-Motor 1150HP Thrust', 'C0388_StaticBolt', 1150, 19500, 232)}          # label, car, hp, max RPM, kg
_rows_ev, _write_assets_ev = rows, write_assets
def rows(channels, framework, src, text, prop, cars=None):
    """the rows as before, then the motors': vanilla's Electric_670HP row re-pointed"""
    out, names = _rows_ev(channels, framework, src, text, prop, cars); keep = ENGINES.copy(), GEARBOXES.copy(); ENGINES.clear(); GEARBOXES.clear()
    ENGINES.update({n: (e[0], e[1], "Electric_670HP", 0, 0, e[2], 0, e[4], 0) for n, e in EV.items()})
    try: a, b = _rows_ev(channels, framework, src, text, prop, cars)
    finally: ENGINES.clear(); GEARBOXES.clear(); ENGINES.update(keep[0]); GEARBOXES.update(keep[1])
    return out + a, names + b
def write_assets(dest):
    """the assets as before, then vanilla's strongest motor scaled to each power, with its own speed limit"""
    _write_assets_ev(dest); import mt_paths
    inj = os.path.join(HERE, "MTBPInjector", "bin", "Release", "net8.0", "MTBPInjector.exe"); out = os.path.join(dest, *PKG.split("/")[2:]); j = os.path.join(out, "ev.json"); v = os.path.join(HERE, "vanilla_extract", "MotorTown", "Content", "Cars", "Parts", "Engine", "Electric_670HP.uasset")
    run = lambda *a: subprocess.run([inj, "uasset-json", *a, "--mappings", str(mt_paths.MAPPINGS)], check=True, stdout=subprocess.DEVNULL)
    for n, (_, _, hp, rpm, _) in EV.items():
        run("--to", v, "--out", j); d = json.load(open(j, encoding="utf-8-sig")); _rename(d, "/Game/Cars/Parts/Engine/Electric_670HP", f"{PKG}/{n}"); P = {q["Name"]: q for q in d["Exports"][0]["Data"][0]["Value"]}
        for q in ("MaxTorque", "MotorMaxPower", "MotorMaxVoltage", "FuelConsumption"): P[q]["Value"] = float(round(P[q]["Value"] * hp / 670))
        P["MaxRPM"]["Value"] = float(rpm); json.dump(d, open(j, "w", encoding="utf-8")); run("--from", j, "--out", os.path.join(out, n + ".uasset"))
    if os.path.isfile(j): os.remove(j)
    return sorted(os.listdir(out))
# --- cars_merc/electric end


# --- cars_merc/FrostCoupe: from dc_work/cars_merc/specs.py (27 Dec 2026)
ENGINES.update({
    'BT_CoupeV8_503HP': ('4.0 Twin-Turbo V8 503HP', 'C0335_FrostCoupe', 'SmallBlock_320HP', 334, 6500, 503, 7000, 207, 3200),
    'BT_CoupeV8_620HP': ('4.0 Twin-Turbo V8 620HP Track', 'C0335_FrostCoupe', 'SmallBlock_320HP', 334, 6500, 620, 7000, 208, 3100),
})
VOICE.update({'BT_CoupeV8_503HP': {'sound': ('Sound/V8/SC_V8Engine', None), 'curve': 'SmallBlock', 'bang': 0.7, 'boost': 1.2}, 'BT_CoupeV8_620HP': {'sound': ('Sound/V8/SC_V8Engine', None), 'curve': 'SmallBlock', 'bang': 0.9, 'boost': 1.2}})
_MT_SOUND.update({'BT_CoupeV8_503HP': 'amg/SC_V8Engine', 'BT_CoupeV8_620HP': 'amg/SC_V8Engine'})
GEARBOXES.update({'BT_Coupe7': ('7-Speed Sport Automatic', 'C0335_FrostCoupe', 'TQ6Speed_Hydra-Matic_6L80', 95, 11000, (3.154, 2.059, 1.382, 0.986, 0.72, 0.59, 0.526), None)})
SUSP['FrostCoupe'] = {'mass': 1725, 'hz': (1.75, 1.85), 'zeta': (0.54, 0.19), 'arb': (11000, 7000), 'lift': (0.0, 0.0), 'parts': 310, 'com': (32.1, -20.5)}
FINAL_DRIVE['FrostCoupe'] = ('105', 4.0)
# --- cars_merc/FrostCoupe end


# --- cars_merc/EmeraldRush: from dc_work/cars_merc/specs.py (27 Dec 2026)
ENGINES.update({
    'BT_GTV8_577HP': ('4.0 Twin-Turbo V8 577HP GT', 'C0381_EmeraldRush', 'SmallBlock_320HP', 334, 6500, 577, 7000, 205, 3000),
    'BT_GTV8_720HP': ('4.0 Flat-Plane V8 720HP Black', 'C0381_EmeraldRush', 'SmallBlock_320HP', 334, 6500, 720, 7200, 206, 2800),
})
VOICE.update({'BT_GTV8_577HP': {'sound': ('Sound/V8/SC_V8Engine', None), 'curve': 'SmallBlock', 'bang': 0.8, 'boost': 1.2}, 'BT_GTV8_720HP': {'sound': ('Sound/V8/SC_V8Engine', None), 'curve': 'SmallBlock', 'bang': 0.9, 'boost': 1.2}})
_MT_SOUND.update({'BT_GTV8_577HP': 'amg/SC_V8Engine', 'BT_GTV8_720HP': 'amg/SC_V8Engine'})
GEARBOXES.update({'BT_GT7': ('7-Speed Dual-Clutch, rear', 'C0381_EmeraldRush', 'TQ6Speed_Hydra-Matic_6L80', 90, 11000, (2.89, 1.861, 1.385, 1.097, 0.875, 0.714, 0.535), None)})
SUSP['EmeraldRush'] = {'mass': 1630, 'hz': (2.0, 2.15), 'zeta': (0.55, 0.19), 'arb': (14000, 9000), 'lift': (0.0, 0.0), 'parts': 300, 'com': (14.5, -16.4)}
FINAL_DRIVE['EmeraldRush'] = ('105', 4.0)
# --- cars_merc/EmeraldRush end


# --- cars_merc/Bastion: from dc_work/cars_merc/specs.py (27 Dec 2026)
ENGINES.update({
    'BT_BiV8_577HP': ('4.0 Twin-Turbo V8 577HP', 'C0394_Bastion', 'SmallBlock_320HP', 334, 6500, 577, 6500, 209, 3400),
    'BT_BiV8_690HP': ('4.0 Twin-Turbo V8 690HP Wide', 'C0394_Bastion', 'SmallBlock_320HP', 334, 6500, 690, 6500, 212, 3400),
})
VOICE.update({'BT_BiV8_577HP': {'sound': ('Sound/V8/SC_V8Engine', None), 'curve': 'SmallBlock', 'bang': 0.6, 'boost': 1.2}, 'BT_BiV8_690HP': {'sound': ('Sound/V8/SC_V8Engine', None), 'curve': 'SmallBlock', 'bang': 0.8, 'boost': 1.2}})
_MT_SOUND.update({'BT_BiV8_577HP': 'amg/SC_V8Engine', 'BT_BiV8_690HP': 'amg/SC_V8Engine'})
GEARBOXES.update({'BT_Wagon9': ('9-Speed Off-Road Automatic', 'C0394_Bastion', 'TQ6Speed_Hydra-Matic_6L80', 100, 12000, (4.226, 2.56, 1.778, 1.296, 0.956, 0.79, 0.683, 0.566, 0.475), None)})
SUSP['Bastion'] = {'mass': 2560, 'hz': (1.45, 1.55), 'zeta': (0.52, 0.18), 'arb': (5000, 2500), 'lift': (3.0, 3.0), 'parts': 330, 'com': (33.8, -56)}          # 18 cm under the real one: on KM2-15 (grip 1.8) it would roll over (cars_hood/tyres.py)
FINAL_DRIVE['Bastion'] = ('105', 4.0)
# --- cars_merc/Bastion end


# --- cars_merc/SherpaSix: from dc_work/cars_merc/specs.py (27 Dec 2026)
ENGINES.update({
    'BT_BiV8_536HP': ('5.5 Twin-Turbo V8 536HP', 'C0329_SherpaSix', 'SmallBlock_320HP', 334, 6500, 536, 6300, 215, 3600),
    'BT_BiV8_700HP': ('5.5 Twin-Turbo V8 700HP Carbon', 'C0329_SherpaSix', 'SmallBlock_320HP', 334, 6500, 700, 6300, 218, 3600),
})
VOICE.update({'BT_BiV8_536HP': {'sound': ('Sound/V8/SC_V8Engine', None), 'curve': 'SmallBlock', 'bang': 0.5, 'boost': 1.2}, 'BT_BiV8_700HP': {'sound': ('Sound/V8/SC_V8Engine', None), 'curve': 'SmallBlock', 'bang': 0.8, 'boost': 1.2}})
_MT_SOUND.update({'BT_BiV8_536HP': 'amg/SC_V8Engine', 'BT_BiV8_700HP': 'amg/SC_V8Engine'})
GEARBOXES.update({'BT_Wagon7': ('7-Speed Heavy Off-Road Automatic', 'C0329_SherpaSix', 'TQ6Speed_Hydra-Matic_6L80', 115, 14000, (5.913, 3.861, 2.592, 1.85, 1.35, 1.107, 0.986), None)})
SUSP['SherpaSix'] = {'mass': 3850, 'hz': (1.4, 1.5), 'zeta': (0.52, 0.18), 'arb': (5000, 2500), 'lift': (3.0, 3.0), 'parts': 480, 'com': (-17.0, -31.1)}
FINAL_DRIVE['SherpaSix'] = ('105', 4.0)
# --- cars_merc/SherpaSix end

# 28 Dec 2026 (user: "sports cars must not wobble, very stiff"): bounce Hz front, rear; rebound, bound damping; anti-roll front, rear. The ride
# height does not move (it is `lift` + car_fixes.HEIGHTS), the springs only sink less. Oval King's dampers go up in car_fixes instead (its
# backflip fix). The kart keeps vanilla's springs. Vans, trucks, SUVs and the family Sedan are not here on purpose.
STIFF_28 = {
    "GravelStorm": (2.2, 2.3, .75, .27, 10000, 6000), "LumenLMP": (3.2, 3.3, .79, .28, 16000, 11000), "VortexFormula": (3.55, 3.55, .78, .29, 20000, 13500),
    "OvalKing": (2.6, 2.5, .60, .20, 18000, 6500), "SprintKart": (3.3, 3.3, .78, .29, 3500, 3500), "Brooklands30": (2.3, 2.3, .75, .27, 5000, 2000),
    "ApexGT3": (3.1, 3.2, .79, .28, 18000, 10500), "BlazeCoupe": (2.1, 2.2, .78, .28, 11000, 5000), "CrimsonBolt": (2.1, 2.2, .78, .28, 14000, 7500),
    "CrimsonStrike": (2.5, 2.6, .79, .28, 15000, 10000), "DrakeGTS": (2.5, 2.6, .79, .28, 15000, 9000), "AzureEdge": (2.5, 2.6, .79, .28, 15000, 10000),
    "CobaltBlade": (2.35, 2.45, .79, .28, 13500, 8500), "Exotic": (2.5, 2.6, .79, .28, 15000, 11000), "SedanPolice": (2.1, 2.2, .78, .28, 14000, 7500),
    "HarborBrute": (2.2, 2.3, .78, .28, 16000, 9500), "SableGTX": (2.35, 2.45, .79, .28, 14000, 9000), "ShaleCoupe": (2.25, 2.35, .79, .28, 12000, 7500),
    "OnyxRacer": (2.35, 2.45, .79, .28, 13500, 8500), "ZenkiTourer": (2.2, 2.3, .78, .28, 11500, 7000), "SunRoadster": (2.0, 2.1, .75, .27, 9500, 5500),
    "HarborSport": (2.25, 2.35, .78, .28, 15000, 9500), "StaticBolt": (2.6, 2.75, .79, .28, 24000, 15500), "EmeraldRush": (2.6, 2.75, .79, .28, 24000, 15500),
    "FrostCoupe": (2.35, 2.45, .79, .28, 20000, 12500),
}
for _car, (_f, _r, _zr, _zb, _af, _ar) in STIFF_28.items():
    SUSP[_car] |= {"hz": (_f, _r), "zeta": (_zr, _zb), "arb": (_af, _ar)}
# the sport tyre grips 1.8 (it was 1.15): a centre of mass this low tips only at 2 (dc_work/cars_hood/tyres.py). Ride height and springs do not depend on it
for _car, _z in {"OnyxRacer": -32, "ShaleCoupe": -25, "HarborSport": -25, "ZenkiTourer": -20, "FrostCoupe": None, "SableGTX": -19}.items():
    SUSP[_car]["com"] = (SUSP[_car]["com"][0], _z if _z else SUSP[_car]["com"][1] - 6)


# --- 29 Dec 2026 (user: "AMG sound not aggressive enough"): the four V8 biturbo cars' cue, louder (+3 dB), its hard high layer from 900 RPM on instead of 1200, less hushed off the
# throttle, plus vanilla's hot-rod V8 under it as a rough layer; pops every time, from our own louder and deeper copy of vanilla's backfire cue without its two silent picks
AMG = [n for n, q in _MT_SOUND.items() if q.startswith("amg/")]
VOICE.update({n: VOICE[n] | {"bang": 1.0} for n in AMG})
_write_assets_amg = write_assets
def _val(e, name): return next(q for q in e["Data"] if q["Name"] == name)
def _amg_cue(d):
    X = {e["ObjectName"]: e for e in d["Exports"]}; ix = {e["ObjectName"]: n for n, e in enumerate(d["Exports"], 1)}
    _val(X["SC_V8Engine"], "VolumeMultiplier")["Value"] = .7
    def fade(e, a, b): f_ = {q["Name"]: q for q in _val(e, "CrossFadeInput")["Value"][0]["Value"]}; f_["FadeInDistanceStart"]["Value"], f_["FadeInDistanceEnd"]["Value"] = a, b; return f_
    def low(e, v_): next(q for q in _val(e, "VolumeModulationParams")["Value"] if q["Name"] == "MinOutput")["Value"] = v_
    chain = ["SoundNodeParamCrossFade_4", "SoundNodeModulatorContinuous_9", "SoundNodeModulatorContinuous_8", "SoundNodeWavePlayer_2"]
    new = {ix[a]: len(d["Exports"]) + n for n, a in enumerate(chain, 1)}
    for a in chain:
        e = copy.deepcopy(X[a]); e["ObjectName"] = a.rsplit("_", 1)[0] + "_2" + a.rsplit("_", 1)[1]; d["Exports"].append(e); d["DependsMap"].append([])
        for q in e["Data"]:
            if q["Name"] == "ChildNodes":
                for c in q["Value"]: c["Value"] = new.get(c["Value"], c["Value"])
        for q in ("SerializationBeforeSerializationDependencies", "CreateBeforeSerializationDependencies", "SerializationBeforeCreateDependencies", "CreateBeforeCreateDependencies"): e[q] = [new.get(c, c) for c in e[q]]
        X[e["ObjectName"]] = e
    w = "Chevy_V8_hot_rod_car_-_short_looping_sound_of_hot_rod_engine_-_high_speed_-_loop"; _val(X["SoundNodeWavePlayer_22"], "SoundWaveAssetPtr")["Value"]["AssetPath"] |= {"PackageName": "/Game/Cars/Parts/Engine/Sound/V8/" + w, "AssetName": w}
    fade(X["SoundNodeParamCrossFade_24"], 900.0, 2500.0)["Volume"]["Value"] = .45; fade(X["SoundNodeParamCrossFade_4"], 900.0, 3500.0); low(X["SoundNodeModulatorContinuous_9"], .45); low(X["SoundNodeModulatorContinuous_8"], .5); low(X["SoundNodeModulatorContinuous_2"], .65)
    m = X["SoundNodeMixer_1"]
    for q, v_ in (("InputVolume", 1.0), ("ChildNodes", new[ix[chain[0]]])): a = _val(m, q)["Value"]; a.append(copy.deepcopy(a[-1]) | {"Name": str(len(a)), "Value": v_})
    m["CreateBeforeSerializationDependencies"].append(new[ix[chain[0]]]); d["Generations"][0]["ExportCount"] = len(d["Exports"])
def write_assets(dest):
    _write_assets_amg(dest); import mt_paths
    inj = os.environ.get("BT_INJ") or os.path.join(HERE, "MTBPInjector", "bin", "Release", "net8.0", "MTBPInjector.exe"); out = os.path.join(dest, *PKG.split("/")[2:]); j = os.path.join(out, "amg.json")
    run = lambda *a: subprocess.run([inj, "uasset-json", *a, "--mappings", str(mt_paths.MAPPINGS)], check=True, stdout=subprocess.DEVNULL)
    def edit(src, fn, dst=None): run("--to", src, "--out", j); d = json.load(open(j, encoding="utf-8-sig")); fn(d); json.dump(d, open(j, "w", encoding="utf-8")); run("--from", j, "--out", dst or src)
    edit(os.path.join(out, "Snd", "amg", "SC_V8Engine.uasset"), _amg_cue)
    def bang(d):
        _rename(d, "/Game/Cars/Parts/Engine/Sound/Backfire/SC_Backfire", f"{PKG}/SC_BackfireV8"); r = next(e for e in d["Exports"] if e["ObjectName"] == "SoundNodeRandom_0")
        for q in _val(r, "Weights")["Value"][-2:]: q["Value"] = 0.0
        c = next(e for e in d["Exports"] if e["ObjectName"] == "SC_BackfireV8"); t = next(q for e in d["Exports"] for p_ in [e["Data"]] for q in p_ if q["Name"] == "Duration")
        for n, v_ in (("VolumeMultiplier", 1.4), ("PitchMultiplier", .85)): c["Data"].insert(1, copy.deepcopy(t) | {"Name": n, "Value": v_}); n in d["NameMap"] or d["NameMap"].append(n)
    edit(os.path.join(HERE, "vanilla_extract", "MotorTown", "Content", "Cars", "Parts", "Engine", "Sound", "Backfire", "SC_Backfire.uasset"), bang, os.path.join(out, "SC_BackfireV8.uasset"))
    for n in AMG: edit(os.path.join(out, n + ".uasset"), lambda d: _point(d, _val(d["Exports"][0], "BackfireSound")["Value"], f"{PKG}/SC_BackfireV8"))
    os.remove(j); return sorted(os.listdir(out))
# --- 29 Dec end


def check():
    import kit_cars as k
    bad = []
    say = lambda ok, m: bad.append(m) if not ok else None
    kmh = lambda car, eng, gear: ENGINES[eng][6] / 60 * 2 * math.pi * k.info(car)["wheels"]["wheel_rl"][3] / 200 / (gear * FINAL_DRIVE[car][1]) * 3.6
    for car, s in SUSP.items():
        vid = k.CARS[car]["new_id"]; p = k.PHYSICS[vid]
        axles, body, share = k.race_springs(car, k.info(car))
        for a, (K, b, r, L, up) in enumerate(axles):
            m = s["mass"] * (share if a == 0 else 1 - share) / 2
            hz = math.sqrt(K / m) / 2 / math.pi; crit = 2 * math.sqrt(K * m); sag = m * G / K
            ext = L - sag
            # the load share is a model (hull centroid + nudge): 15 % more load on this axle must still leave travel
            worst = L - sag * 1.15
            say(1.3 <= hz <= 3.6, f"{car} axle {a}: {hz:.2f} Hz")
            say(0.4 <= r / crit <= 0.8 and 0.1 <= b / crit <= 0.3, f"{car} axle {a}: damping {r/crit:.2f}/{b/crit:.2f}")
            say(ext >= 6 and worst >= 4, f"{car} axle {a}: travel {ext:.1f} cm, {worst:.1f} overloaded")
            print(f"{car:14s} {'front' if a == 0 else 'rear ':5s} load {m:4.0f} kg  K {K:6d}  {hz:.2f} Hz  damping {r/crit:.2f}/{b/crit:.2f}  sinks {sag:4.1f} cm, {ext:4.1f} cm of travel left")
        say(0.40 <= share <= 0.60, f"{car}: front share {share:.2f}")
        if vid in {e[1] for e in EV.values()}: continue          # an electric: vanilla one-speed, no ratios to check
        eng = next(n for n, e in ENGINES.items() if e[1] == vid); box = next(n for n, e in GEARBOXES.items() if e[1] == vid)
        say(p["engine"] == eng and p["transmission"] == box, f"{car}: refs name {p['engine']} / {p['transmission']}")
        rat = GEARBOXES[box][5]
        say(all(a > b for a, b in zip(rat, rat[1:])), f"{box}: ratios")
        top = kmh(car, eng, rat[-1]); first = kmh(car, eng, rat[0])
        print(f"{'':14s} body {body} kg of {s['mass']}, front share {share:.2f}; {ENGINES[eng][5]} HP = {ENGINES[eng][5]/s['mass']*1000:.0f} HP/t, 1st {first:.0f} km/h, top gear {top:.0f} km/h")
    say(set(VOICE) == set(ENGINES), "VOICE and ENGINES differ")
    refs = json.load(open(os.path.join(HERE, "kit_cars_refs.json"), encoding="utf-8"))
    say(refs["PR_Rally_01"]["row"].get("Turbocharger") == "Turbocharger_Stage1", "the rally engine leaves room for a turbo the car does not have")
    assert not bad, "\n".join(bad)
    print("ok")


if __name__ == "__main__":
    sys.path.insert(0, HERE); check()
