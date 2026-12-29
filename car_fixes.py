"""27 Dec 2026: what the user's test drive of every dealership car asked for, as the LAST steps of each car's entry.

kit_cars.vehicles() calls strip() on the loaded config and apply() just before it is written. Every modification made here is
tagged "_r3", so a rerun (and the kept Biceps entry) never stacks. Lamp spots come measured from dc_work/carsr3/spots.json.

    python car_fixes.py      self-check on the written vehicles_biceps.json"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(HERE, "dc_work", "carsr3")
sys.path.insert(0, os.path.join(HERE, "vehicle_mod"))
import race_drive

# Suspension steps the user fitted until the car looked right, front / rear (1 step = 1 cm of ride height): now the stock ride
HEIGHTS = {"CrimsonBolt": (-9, -9), "BlazeCoupe": (-4, -4), "CrimsonStrike": (-6, -6), "DrakeGTS": (-7, -9), "CobaltBlade": (-6, -7), "AzureEdge": (-4, -5),
           "HarborBrute": (-9, -8), "Sedan": (-9, -8), "SedanPolice": (-9, -8), "GravelStorm": (-10, -10), "Exotic": (-8, -9), "ApexGT3": (-5, -7),
           "LumenLMP": (-10, -10), "Brooklands30": (-10, -10), "VortexFormula": (-10, -10), "OvalKing": (-7, -6), "SableGTX": (-5, -5), "HarborSport": (-5, -5), "SunRoadster": (-2, -2), "ZenkiTourer": (-5, -5), "OnyxRacer": (-5, -5), "ShaleCoupe": (-5, -5),
           "FrostCoupe": (-8, -8), "EmeraldRush": (-5, -6)}      # 29 Dec
RACE = ("LumenLMP", "VortexFormula", "OvalKing", "GravelStorm", "ApexGT3", "SprintKart", "Brooklands30")
BUMP = {"GravelStorm": 14.0}                         # cm of travel up from rest before the bump stop: 6 race, 8 road, the rally car its long ones
# driver's seat + eye, cm (x forward, y right, z up); the passenger follows in z only. Measured roof clearance over the eye: seat.py
SEAT = {"CrimsonBolt": (0, 0, 9), "HarborBrute": (0, 0, 4), "Exotic": (0, 0, 8)}
# 28 Dec: driver's seat, eye (cm, body) and body scale, measured with the game's own sitting body so the soles rest on the floor and the road
# shows over the dash (dc_work/cars_m5/feet.py). A low car sits a smaller driver, as vanilla's sports cars do.
POSE = {
        "Sedan": ((2.1, -43.2, 49.9), (-7.9, -43.2, 123.1), 1),
        "SedanPolice": ((2.1, -43.2, 49.9), (-7.9, -43.2, 123.1), 1),
        "CrewHauler": ((69.8, -49, 108), (59.8, -49, 181.2), 1),
        "BlazeCoupe": ((-26.1, -43.5, 38.7), (-36.1, -43.5, 105.8), 0.85),
        "DrakeGTS": ((-69.2, -39.4, 29.2), (-79.2, -39.4, 97.3), 0.85),
        "SableGTX": ((-8.8, -36.8, 39.7), (-18.8, -36.8, 107.8), 0.9),
        "CrimsonStrike": ((-44.1, -42.2, 33.9), (-54.1, -42.2, 101), 0.85),
        "CobaltBlade": ((7.4, -43.8, 24.9), (-2.6, -43.8, 92), 0.85),
        "AzureEdge": ((1.3, -32, 24.9), (-8.7, -32, 87), 0.78),
        "GravelStorm": ((4.8, -49.9, 59.8), (-5.2, -49.9, 126), 0.95),
        "LumenLMP": ((39, -26.8, 40.8), (29, -26.8, 113), 0.9),
        "VortexFormula": ((22, 0.8, 44.8), (12, 0.8, 115), 0.95),
        "SprintKart": ((-15.7, 0, 32.4), (-25.7, 0, 102.5), 1),
        "Brooklands30": ((-1.5, 0, 25.4), (-11.5, 0, 100.5), 0.85),
        "ApexGT3": ((-16.1, -44.6, 37.1), (-26.1, -44.6, 106.2), 0.85),
        # placed by dc_work/cars_m5/fit.py: the eye was in the roof or in the seat
        "NimbusGT": ((-16.4, -39.6, 43.5), (-26.4, -39.6, 104.3), 0.77),
        "WaspCoupe": ((-15.3, -46.6, 40.6), (-25.3, -46.6, 101.4), 0.77),
        "Abyssal": ((22.5, -32.3, 27.1), (12.5, -32.3, 87.9), 0.77),
        "Thornback": ((0.9, -43.6, 73.8), (-9.1, -43.6, 140.9), 0.85),
        "Bigwood": ((14.7, -45.6, 75.5), (4.7, -45.6, 142.6), 0.85),
        "SlateHammer": ((-20.2, -49.8, 41.2), (-30.2, -49.8, 108.3), 0.85),
        "HornetSpeedster": ((18, -34.5, 27), (8, -34.5, 90.2), 0.8),
        "OnyxRacer": ((-23.4, -34.6, 35.6), (-32.9, -34.6, 109), 0.95),
        "GullSport": ((-26.3, -44.1, 33.9), (-36.3, -44.1, 94.7), 0.77),
        "MossFury": ((11.9, -42.4, 30.4), (1.9, -42.4, 91.2), 0.77),
        "NightEmber": ((-3.6, -42.5, 27.9), (-13.6, -42.5, 88.7), 0.77),
        "ObsidianRay": ((-40.1, -31.5, 41.2), (-50.1, -31.5, 102), 0.77),
        "SaffronBlade": ((-17.2, -42.5, 41.9), (-27.2, -42.5, 109), 0.85),
        "ScarletRush": ((2, -34, 27.9), (-8, -34, 88.7), 0.77),
        "ShadowWedge": ((-12.1, -38.5, 24.2), (-22.1, -38.5, 85), 0.77),
        "StormHawk": ((5.8, -44.4, 27.9), (-4.2, -44.4, 88.7), 0.77),
        "AkitaSport": ((-18.9, -36.8, 46.6), (-28.9, -36.8, 117.7), 0.9),
        "ApexHatch": ((-20.6, -36.1, 42.2), (-30.6, -36.1, 117.2), 0.95),
        "AuroraGT": ((-3.1, -36.4, 35.5), (-13.1, -36.4, 96.3), 0.77),
        "CinderCoupe": ((-20.8, -36.4, 39.7), (-30.8, -36.4, 110.8), 0.9),
        "CoralSpear": ((16.3, -37, 35.4), (6.3, -37, 98.6), 0.8),
        "CragCoupe": ((-3.7, -42, 64.8), (-13.7, -42, 139.8), 0.95),
        "CycloneST": ((-29.9, -42.7, 39.2), (-39.9, -42.7, 102.4), 0.8),
        "EmberRacer": ((-13.7, -39, 28.9), (-23.7, -39, 92.1), 0.8),
        "EmberRally": ((12, -40.9, 45.2), (2, -40.9, 116.3), 0.9),
        "GaleStrike": ((0.6, -39.9, 25.3), (-9.4, -39.9, 88.5), 0.8),
        "IronMule": ((5.7, -45, 72.8), (-4.3, -45, 147.8), 0.95),
        "KestrelSport": ((-8.1, -39, 39.9), (-18.1, -39, 111), 0.9),
        "MonarchGT": ((-48.8, -44.1, 37.9), (-58.8, -44.1, 105), 0.85),
        "NightSprint": ((-5.2, -38.5, 39.2), (-15.2, -38.5, 110.3), 0.9),
        "Obsidian": ((13.2, -39.7, 23.7), (3.2, -39.7, 86.9), 0.8),
        "RedlineCoupe": ((-43.4, -37.6, 38.9), (-53.4, -37.6, 106), 0.85),
        "RegalCoupe": ((-22.8, -37.4, 45.1), (-32.8, -37.4, 120.2), 0.95),
        "Stiletto": ((-22.1, -40.2, 42.1), (-32.1, -40.2, 105.3), 0.8),
        "VesperGT": ((4.6, -34.4, 28.7), (-5.4, -34.4, 91.9), 0.8),
        "EmberCoupe": ((-8.5, -43.3, 39.6), (-18.5, -43.3, 106.8), 0.85),
        "GoldHornet": ((18.3, -34, 25.9), (8.3, -34, 89.1), 0.8),
        "SolarGT": ((-29, -39.5, 38.5), (-39, -39.5, 101.7), 0.8),
        "GlacierGT": ((20, -41.4, 37.1), (10, -41.4, 100.3), 0.8),
        "StealthBlaze": ((10.1, -38.2, 27.9), (0.1, -38.2, 91.1), 0.8),
        "NightfallRS": ((-14.4, -32.6, 40.2), (-24.4, -32.6, 107.3), 0.85),
        "Razorback": ((23.2, -35.5, 23.4), (13.2, -35.5, 84.2), 0.77),
        "Trailhawk": ((-6, -42.2, 72.2), (-16, -42.2, 147.3), 1),
        "KestrelHatch": ((-5.7, -40.6, 45.3), (-15.7, -40.6, 120.3), 0.95),
        "GaleStorm": ((-4.9, -38, 53.3), (-14.9, -38, 124.4), 0.9),
        "IvoryCoach": ((-24.6, -44.5, 57.4), (-34.6, -44.5, 128.5), 0.9),
        "MidnightAce": ((-3.1, -43.6, 45.9), (-13.1, -43.6, 113), 0.85),
        "DuneRunner": ((11.8, -47.2, 89), (1.8, -47.2, 164.1), 1),
        "SummitTurbo": ((10.7, -37.6, 40.7), (0.7, -37.6, 115.8), 0.95),
        "ToraSport": ((-0.6, -39.8, 55.6), (-10.6, -39.8, 122.8), 0.85),
        "TsunamiGT": ((-47, -39, 43.7), (-57, -39, 110.8), 0.85),
        "HaulmasterCX": ((99, -55, 178), (89, -55, 253.1), 1),
        "LonghaulSleeper": ((19, -44.5, 190), (9, -44.5, 265.1), 1),
        "QuarryDumper": ((191, -49.7, 130), (181, -49.7, 205.1), 1),
        "MetroBoxVan": ((191, -49.7, 130), (181, -49.7, 205.1), 1),
        "PitlaneHauler": ((266.6, -58.2, 166.8), (256.6, -58.2, 241.9), 1),
        "PitlaneTractor": ((266.6, -58.2, 166.8), (256.6, -58.2, 241.9), 1),
        "StationPumper": ((264.5, -65.8, 134.7), (254.5, -65.8, 209.8), 1),
        "CargoVan": ((74.2, -43.1, 94.9), (64.2, -43.1, 166), 0.9),
        "HightopVan": ((121, -53.5, 98), (111, -53.5, 173.1), 1),
        "RollbackFlatbed": ((73.4, -54.3, 108.5), (63.4, -54.3, 183.6), 1),
        "HighlinerSleeper": ((276.2, -77.6, 172.4), (266.2, -77.6, 247.5), 1),
        "FullSizeSUV": ((31.3, -45.5, 83.6), (21.3, -45.5, 158.7), 1),
        "StepsidePickup": ((23.8, -35.9, 85.4), (13.8, -35.9, 160.5), 1),
        "GrandTourer": ((-58.5, -45.8, 58), (-68.5, -45.8, 133.1), 0.95),
        "WedgeSupercar": ((-11.8, -45.2, 44.3), (-21.8, -45.2, 111.4), 0.85),
        "Peakline": ((3, -49.8, 74.6), (-7, -49.8, 148), 0.95),
        }
HEAD = 15.5                                          # roof over the eye below which the head pokes through (the game's head tops out 13 cm over it)
DASH = {"GravelStorm": ((-1, 0, 3), 0), "OvalKing": ((6.1, 0, 17.1), -6), "AzureEdge": ((7.5, 0, 7.8), 0), "CobaltBlade": ((7, 0, 9.1), 0), "DrakeGTS": ((9.6, 0, 7.8), -14), "Biceps": ((4, 0, 5), None), "Exotic": ((2, 0, 3), 0),
        "NimbusGT": ((4, 0, 1.6), None), "Peakline": ((4, 0, -2.3), None), "WaspCoupe": ((4, 0, 5.5), None), "Razorback": ((4, 0, 0.2), None), "Abyssal": ((4, 0, 1.1), None), "Bigwood": ((4, 0, 2.9), None), "SlateHammer": ((4, 0, 0.5), None), "Trailhawk": ((4, 0, 2.4), None), "HighlinerSleeper": ((4, 0, 6.7), None), "GullSport": ((4, 0, 6.1), None), "MossFury": ((4, 0, 4), None), "NightEmber": ((4, 0, 3.1), None), "ObsidianRay": ((4, 0, 5.3), None), "SaffronBlade": ((4, 0, 6.8), None), "ScarletRush": ((4, 0, 1.5), None), "ShadowWedge": ((4, 0, -0.2), None), "StormHawk": ((4, 0, -0.3), None), "AuroraGT": ((4, 0, 0.8), None), "CoralSpear": ((4, 0, -1), None), "CycloneST": ((4, 0, 2.6), None), "EmberRacer": ((4, 0, 2.9), None), "GaleStrike": ((4, 0, 1.1), None), "KestrelSport": ((4, 0, 6.1), None), "MonarchGT": ((4, 0, 4.6), None), "NightSprint": ((4, 0, 6.7), None), "Obsidian": ((4, 0, -3), None), "RedlineCoupe": ((4, 0, 1.1), None), "RegalCoupe": ((4, 0, 7), None), "Stiletto": ((4, 0, -1), None), "VesperGT": ((4, 0, -0.1), None), "GoldHornet": ((4, 0, 5.4), None), "SolarGT": ((4, 0, 4.9), None), "GlacierGT": ((4, 0, 2.6), None), "NightfallRS": ((4, 0, 4.9), None), "SummitTurbo": ((4, 0, 7.4), None), "TsunamiGT": ((4, 0, 2.4), None)}      # dials: cm in the wheel's frame, pitch
MID = ("AzureEdge", "CobaltBlade", "Exotic", "LumenLMP", "VortexFormula", "SprintKart", "StaticBolt")        # engine behind the driver: a nose hit must not wreck it
AERO = {"VortexFormula": (-4000, -5500, 2359), "LumenLMP": (-5000, -7000, 2359), "ApexGT3": (-2500, -4000, 2359), "OvalKing": (-2500, -2500, 2359),      # front, rear (minus = down), pitch part
        **{c: (-300, -300, 10000) for c in ("CrimsonBolt", "CrimsonStrike", "DrakeGTS", "CobaltBlade", "AzureEdge", "HarborBrute", "SableGTX", "Bastion", "SherpaSix", "ShaleCoupe", "OnyxRacer", "SteelWedge", "StaticBolt", "ZenkiTourer", "SunRoadster", "EmeraldRush", "FrostCoupe", "HarborSport")}, "Exotic": (-500, -600, 5000),
        "SprintKart": (-120, 0, 0)}                 # vanilla kart: none of Stinger's 47000 pitch part and lift, made for a 1.1 t car, on 134 kg
STRONG = ("Biceps", "LumenLMP", "VortexFormula", "OvalKing", "BlazeCoupe", "CrimsonBolt", "CrimsonStrike", "DrakeGTS", "ApexGT3", "AzureEdge", "CobaltBlade", "Exotic", "SedanPolice", "HarborBrute", "SableGTX", "ShaleCoupe", "OnyxRacer", "StaticBolt", "ZenkiTourer", "SunRoadster", "EmeraldRush", "FrostCoupe", "HarborSport")
# factory tyres (29 Dec b, the user's list): track cars KM2-10 (DragTire), super cars and the heavy fast ones KM2-15, sports cars KM4-25 (PerformanceTire_25; all three are More Tuning's, copied into
# our own table by biceps_parts.py), ordinary cars vanilla's KM2-45 (PerformanceTire_46). Trucks, 6x6, rally car and kart keep their own. Tip check: dc_work/cars_hood/tyres.py
TYRE = {**{c: "DragTire" for c in ("VortexFormula", "LumenLMP", "OvalKing", "ApexGT3", "Brooklands30")},
        **{c: "PerformanceTire_15" for c in ("HarborBrute", "CrimsonBolt", "DrakeGTS", "AzureEdge", "CobaltBlade", "Exotic", "StaticBolt", "EmeraldRush", "Bastion", "SteelWedge", "KestrelSport", "QuasarHybrid")},
        **{c: "PerformanceTire_25" for c in ("Biceps", "HarborSport", "BlazeCoupe", "CrimsonStrike", "SableGTX", "ShaleCoupe", "OnyxRacer", "ZenkiTourer", "FrostCoupe", "NightSprint", "EmberRally")},
        **{c: "PerformanceTire_46" for c in ("SunRoadster", "Sedan", "SedanPolice")}}
BRAKE = {"BlazeCoupe": 150, "Biceps": 150, "SedanPolice": 150, "GravelStorm": 150, "SprintKart": 130, "Bastion": 200, "SherpaSix": 200, "SteelWedge": 200, "StaticBolt": 200, "EmeraldRush": 200, "FrostCoupe": 200}      # the rest of STRONG 200
NAMES = {"Biceps": "Cheverell Biceps", "CrimsonBolt": "Dodson Crimson Bolt", "BlazeCoupe": "Cheverell Blaze Coupe", "CrimsonStrike": "Cheverell Crimson Strike", "DrakeGTS": "Dodson Drake GTS",
         "ApexGT3": "Bavaro Apex GT3", "SableGTX": "Bavaro Sable GTX", "HarborSport": "Bavaro Harbor Sport", "SunRoadster": "Quicksilver Sun Roadster", "ZenkiTourer": "Mikado Zenki Tourer", "OnyxRacer": "Bavaro Onyx Racer", "ShaleCoupe": "Bavaro Shale Coupe", "AzureEdge": "Fordane Azure Edge", "CobaltBlade": "Fordane Cobalt Blade", "Exotic": "Lamborani Exotic", "Sedan": "Dodson Marshal",
         "SedanPolice": "Dodson Marshal Police", "HarborBrute": "Dodson Brute Widebody", "CrewHauler": "Fordane Crew Hauler", "OvalKing": "Cheverell Oval King", "GravelStorm": "Kitsune Gravel Storm",
         "LumenLMP": "Aurelio Lumen LMP", "VortexFormula": "Ferrano Vortex Formula", "SprintKart": "Tonero Sprint Kart", "Brooklands30": "Bentham Brooklands 30", "PaddockHauler": "Trailmark Paddock Hauler", "Bastion": 'Stellmar Bastion', "SherpaSix": 'Stellmar Sherpa Six', "SteelWedge": 'Voltara Steel Wedge', "StaticBolt": 'Voltara Static Bolt', "EmeraldRush": 'Stellmar Emerald Rush', "FrostCoupe": 'Stellmar Frost Coupe'}
# 29 Dec: the right rear indicator lens, cm (x of its face, y, z), of every car whose own tail lamps do not flash and that had no light there; the left one mirrors it
TURN_REAR = {"GravelStorm": (-234, 82, 111.5), "SableGTX": (-228, 62, 87), "Bastion": (-222, 71, 77), "SherpaSix": (-253.8, 78, 98.5), "ShaleCoupe": (-213, 64, 82), "OnyxRacer": (-209, 62, 82), "SteelWedge": (-284.6, 75, 124.9),
             "StaticBolt": (-192, 60, 72.5), "ZenkiTourer": (-223, 69, 75.5), "EmeraldRush": (-203, 75, 72), "FrostCoupe": (-226, 67, 82), "HarborSport": (-240, 67, 95.5)}
def beams(two):
    """29 Dec ("way too much range on the top"): the game widens the cone by 1.2 and the reach by 2.5 for high beam, so the light's upper edge is pitch + 1.2 x cone. Vanilla: +13 / +18 degrees; ours stood at +21..+31. Now +6, the reach forward as before"""
    a = lambda n, pitch, out, inn: P(f"{n}_GEN_VARIABLE", "--rotator", f"RelativeRotation={pitch}:0:0", "--float", f"OuterConeAngle={out},InnerConeAngle={inn}")
    return [a(f"HeadLight_{q}", *((-22, 24, 8) if two else (-18, 20, 12))) for q in ("Left", "Right")] + ([a(f"HighBeam_{q}", -6.5, 10, 5) for q in ("Left", "Right")] if two else [])
REAR_CAM = {"CrimsonStrike": "-231:0:92", "StaticBolt": "-214:0:62"}
REAR_SCREEN = {"StaticBolt": ("32.05:5.4:74", "1:.146:.091"), "SteelWedge": ("97.15:8.7:120.5", "1:.255:.159")}
P = lambda comp, *a: ["set-component-props", "--export", comp, *a]
CDO = lambda *a: ["set-component-props", "--owns", "AeroLiftCoeff", *a]
vec = lambda q: ":".join(f"{round(x, 2):g}" for x in q)
_load = lambda n: json.load(open(os.path.join(W, n))) if os.path.exists(os.path.join(W, n)) else {}


def strip(cfg):
    for e in cfg["vehicles"]:
        e["modifications"] = [m for m in e["modifications"] if not m.get("_r3")]
        if any(p.get("_r3") for p in e.get("part_values", [])): del e["part_values"]


def _loc(e, comp):
    """where the entry's own steps leave a component"""
    p = None
    for m in e["modifications"]:
        for o in m.get("ops", []) if m["type"] == "injector_ops" else []:
            if o[0] == "set-component-props" and o[1:3] == ["--export", comp] and "--vec" in o:
                for q in o[o.index("--vec") + 1].split(","):
                    if q.startswith("RelativeLocation="): p = [float(t) for t in q.split("=")[1].split(":")]
    return p


# sports cars without a race_drive.SUSP entry (28 Dec, "very stiff"): bounce Hz front, rear; anti-roll front, rear. Same ride height
STIFF = {"Biceps": (2.1, 2.2, 12000, 4500), "NightSprint": (2.25, 2.35, 11500, 5500), "KestrelSport": (2.35, 2.45, 12500, 6500), "EmberRally": (2.4, 2.5, 14000, 8000),
         "QuasarHybrid": (2.4, 2.5, 14000, 9000)}


def _stiff(k, e, car):
    f, r, af, ar = STIFF[car]; p = k.PHYSICS[e["new_id"]]
    now = {0: {"SpringK": 35000.0, "SpringLength": 15.0}, 1: {"SpringK": 20000.0, "SpringLength": 19.0}}      # Stinger's own, until the entry says otherwise
    for m in e["modifications"]:
        for o in m.get("ops", []) if m["type"] == "injector_ops" else []:
            if o[:3] in (["set-component-props", "--export", "Wheel0"], ["set-component-props", "--export", "Wheel2"]) and "--float" in o:
                now[int(o[2][5]) // 2] |= {q: float(v) for q, v in (t.split("=") for t in o[o.index("--float") + 1].split(","))}
    out = []
    for a, hz in enumerate((f, r)):
        load, w = p["curb"] * (p["front"] if a == 0 else 1 - p["front"]) / 2, 2 * 3.141593 * hz; K = load * w * w
        L = now[a]["SpringLength"] + load * race_drive.G * (1 / K - 1 / now[a]["SpringK"])      # sinks less, so it starts shorter: the same height at rest
        out += [P(f"Wheel{n}", "--float", f"SpringK={round(K)},SpringBoundDamping={round(2 * load * w * .28)},SpringReboundDamping={round(2 * load * w * .8)},SpringLength={L:.1f}") for n in (2 * a, 2 * a + 1)]
    return out + [CDO("--float", f"AntiRollBars.0.SpringK={af},AntiRollBars.1.SpringK={ar}")]


def _heights(k, car):
    out = []
    for a, (K, _, _, L, _) in enumerate(k.race_springs(car, k.info(car))[0]):
        s = race_drive.SUSP[car]; adj = HEIGHTS[car][a]; share = k.race_springs(car, k.info(car))[2]; load = s["mass"] * (share if a == 0 else 1 - share) / 2
        rest = L - load * race_drive.G / K + adj                                    # cm the wheel hangs below its mount at rest
        stroke = max(BUMP.get(car, 6.0 if car in RACE else 8.0) - rest, 2.0)
        out += [P(f"Wheel{n}", "--float", f"DefaultRideHeightAdjust={adj},SpringStroke={stroke:.1f}") for n in (2 * a, 2 * a + 1)]
    return out


def apply(cfg):
    import kit_cars as k
    import tables
    spots, roof = _load("spots.json"), _load("seat_roof.json"); key = {c["new_id"]: n for n, c in k.CARS.items()} | k.KEPT_SOCKETS | {m[1]: n for n, m in k.MOTOS.items()} | {"C0110_ZapBike": "ZapBike"}
    for e in cfg["vehicles"]:
        car = key.get(e["new_id"]); c = k.CARS.get(car, {}); ops = []; parts = {}
        # every fitted part can come off, as on the Vehicle Labs cars: their exact OptionalPartTypes, nothing kept on
        e["modifications"] = [m for m in e["modifications"] if not (m["type"] == "part_slots" and m.get("field", "NotOptionalPartSlots") in ("NotOptionalPartSlots", "NotOptionalPartTypes", "OptionalPartTypes"))]
        e["modifications"].append({"type": "part_slots", "field": "OptionalPartTypes", "add": [f"EMTVehiclePartType::{t}" for t in tables.OPTIONAL], "_r3": 1})
        if car is None: continue
        base2 = c.get("base", "2") == "2" and not c.get("truck")
        ops += spots.get(car, [])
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
        gone = {o[2] for m in e["modifications"] if m["type"] == "injector_ops" for o in m["ops"] if o[0] == "remove-scs-node"}
        if c.get("race") and base2: ops += [["remove-scs-node", "--name", q] for q in ("ReverseLight_01", "ReverseLight_02") if q not in gone]
        if car in HEIGHTS: ops += _heights(k, car)
        if car in STIFF: ops += _stiff(k, e, car)
        d = SEAT.get(car) or ((0, 0, -min(6.0, round(HEAD - roof[car], 1))) if car not in NAMES and roof.get(car) and roof[car] < HEAD else None)      # the shop's cars by hand, the others by the measurement
        if d:
            for comp, q in (("DriverSeat_GEN_VARIABLE", d), ("CockpitCamera", d), ("PassengerSeat1_GEN_VARIABLE", (0, 0, d[2]))):
                p = _loc(e, comp)
                if p and comp.replace("_GEN_VARIABLE", "") not in gone:
                    ops.append(P(comp, "--vec", "RelativeLocation=" + vec(a + b for a, b in zip(p, q))))
        if car in POSE:
            seat, eye, s = POSE[car]; size = f",RelativeScale3D={s:g}:{s:g}:{s:g}"
            ops += [P("DriverSeat_GEN_VARIABLE", "--vec", "RelativeLocation=" + vec(seat) + size), P("CockpitCamera", "--vec", "RelativeLocation=" + vec(eye))]
            p = _loc(e, "PassengerSeat1_GEN_VARIABLE")
            if p and "PassengerSeat1" not in gone: ops.append(P("PassengerSeat1_GEN_VARIABLE", "--vec", "RelativeLocation=" + vec((seat[0], abs(seat[1]) if abs(seat[1]) > 5 and p[1] > 5 else p[1], seat[2])) + size))
        if car == "Biceps": ops += [P(f"BlinkerLight_0{n}_GEN_VARIABLE", "--vec", f"RelativeLocation=277:{y}:46.6") for n, y in ((1, 69.8), (2, -69.8))]      # 4 cm in front of the small orange lens, not 33
        if car == "Biceps":       # centre of mass 8 cm lower for the sport tyre, as in race_drive (tyres.py); apply_physics writes the op anew each run
            next(o for m in e["modifications"] if m["type"] == "injector_ops" for o in m["ops"] if o[0] == "set-body-mass")[-1] = "46.8:0:-22.4"
        if car == "CobaltBlade": ops += [P(f"HeadLight_{n}_GEN_VARIABLE", "--vec", f"RelativeLocation=229:{y}:32.6") for n, y in (("Left", -59), ("Right", 59.1))]      # in front of its own lens
        if car == "OvalKing":       # +5/+6 cm of ride by the springs left 17/13 cm of droop that threw the nose up: the same height from lower mounts, 4 cm droop, firmer dampers
            for a, (K_, b_, rb_, L_, _) in enumerate(k.race_springs(car, k.info(car))[0]):
                S_ = race_drive.SUSP[car]; sh = k.race_springs(car, k.info(car))[2]; low = L_ - S_["mass"] * (sh if a == 0 else 1 - sh) / 2 * race_drive.G / K_ + HEIGHTS[car][a] - 4
                for n in (2 * a, 2 * a + 1):
                    p = _loc(e, f"Wheel{n}"); ops.append(P(f"Wheel{n}", "--vec", "RelativeLocation=" + vec((p[0], p[1], p[2] - low)), "--float", f"SpringLength={L_ - low:.1f},SpringStroke=4,SpringBoundDamping={round(b_ * 1.75)},SpringReboundDamping={round(rb_ * 1.5)}"))
        if base2 and car in race_drive.SUSP and k.info(car).get("wheels_extra"):          # the added axle: the springs of the one it was copied from
            K_, b_, rb_, L_ = k.race_springs(car, k.info(car))[0][1][:4]; ops += [P(f"Wheel{n}_GEN_VARIABLE", "--float", f"SpringK={round(K_ / 2)},SpringBoundDamping={round(b_ / 2)},SpringReboundDamping={round(rb_ / 2)},SpringLength={L_}") for n in (4, 5)]
        if car in DASH:
            at, rot = DASH[car]; ops.append(P("Dashboard", "--vec", "DashboardMeshLocation=" + vec(at), *(["--rotator", f"DashboardMeshRotation={rot}:0:0"] if rot is not None else [])))
        if car in AERO:
            f, r, y = AERO[car]; ops.append(CDO("--float", f"AeroLiftCoeff_Front={f},AeroLiftCoeff_Rear={r}")); ops.append(CDO("--vec2", f"AeroLiftCoeff={-380 if car == 'VortexFormula' else 0}:{y}"))
        if car in MID: ops.append(CDO("--bool", "bEngineFrontDamage=0"))
        # the chase camera's arm starts at the car's own middle, not at its origin
        if car in NAMES and base2 and car != "Biceps":
            i = k.info(car); lo, hi = i["body_min"], i["body_max"]
            ops.append(P("CameraSpringArm", "--vec", f"RelativeLocation={round((lo[0] + hi[0]) / 2, 1):g}:0:0,TargetOffset=0:0:{min(100, max(60, round(hi[2] - 35))):g}"))
        if car == "SprintKart":       # Stinger's wheels need 590 kg worth of push to turn on a 0.13 m kart wheel: that was "no power" (vanilla kart: 5000 / 7000, 10)
            ops += [P(f"Wheel{n}", "--float", f"Inertia={2500 if n < 2 else 3500}") for n in range(4)] + [P("Differential_GEN_VARIABLE", "--float", "Inertia=10")]
            # the rest of vanilla's kart set-up: Drift mode (Sport's traction control kept closing the throttle), damped bars, short kingpin
            ops += [CDO("--enum", "DefaultDrivingMode=EMTDriveMode::Drift"), CDO("--float", "AntiRollBars.0.SpringD=20,AntiRollBars.1.SpringD=20")]
            ops += [P(f"Wheel{n}", "--float", "KingpinOffset=10,KingpinAngle=8,CasterDegree=5") for n in (0, 1)]
            parts["LSD0"] = "LSD_Locked"
        if car == "VortexFormula": ops += [P(f"Wheel{n}", "--float", "Inertia=58000") for n in range(4)]        # Inertia: vanilla's formula car carries 24.6 per cm2 of wheel radius, no vanilla car under 16; 8000 on these 97 cm wheels was 3.4 and the tyres slipped (smoked) at rest
        if car == "PaddockHauler":      # legs slide straight up like vanilla Carry's; both axles share the load (the base's third axle sits on the first: 430k against 150k), 1.4x as stiff at the same height
            ops.append(P("LandingGear_GEN_VARIABLE", "--enum", "DoorMoveType=EMTDoorMoveType::Slide", "--vec", "SlidingVector=0:0:1,RelativeLocation=0:0:0,RelativeScale3D=1:1:1", "--float", "SlidingMaxDistance=55,SlidingSpeed=10,DoorMaxAngleDegree=0"))
            ops += [P(f"Wheel{n}" + ("_GEN_VARIABLE" if n > 3 else ""), "--float", f"SpringK={400000 if n in (2, 3) else 200000},SpringLength=5.4,SpringBoundDamping={4000 if n in (2, 3) else 2000},SpringReboundDamping={26000 if n in (2, 3) else 13000}") for n in range(6)]
        if car == "GravelStorm": ops.append(P("SteeringWheel", "--vec", "RelativeLocation=0:0:-3"))      # its hub hid the lower half of the middle dial (view.py)
        # rear camera (cams.py: nothing in front of it, no bumper or wing) and its picture on the tablet as it is since 28 Dec (scr.py: the old place was inside the new one)
        if car in REAR_CAM: ops.append(P("QX_RearCam_GEN_VARIABLE", "--vec", "RelativeLocation=" + REAR_CAM[car]))
        if car in REAR_SCREEN: ops.append(P("QX_RearCamScreen_GEN_VARIABLE", "--vec", "RelativeLocation=%s,RelativeScale3D=%s" % REAR_SCREEN[car], "--rotator", "RelativeRotation=0:0:0"))
        if car == "SedanPolice":        # the pillar lamps are factory-fitted search lamps (dc_work/cars_hood/searchlight.py) set to "with high beam"; NukePolice's siren list
            # no MTVehicleEmergencyLight (28 Dec 2026, read from the 0.7.21 exe): a car that carries one has its whole bar switched on and off together, half a second each; without one (Zydro_Police, Police,
            # PoliceInterceptor1) the lamps' own material flashes red against blue. Six of them here were why the bar did not follow the vanilla pattern
            ops.append(CDO("--objects", "SirenSounds=" + ":".join(f"/Game/Sounds/Vehicle/Siren/{s}@SoundWave" for s in ("PoliceSiren_01", *(f"Siren_0{n}" for n in range(2, 10))))))
            parts |= {"Attachment0": "DefaultAttachment", "Attachment1": "DefaultAttachment"}
            e["part_values"] = [{"slot": f"EMTVehiclePartSlot::Attachment{n}", "int64s": [0, 2], "strings": ["Attachment_BT_Searchlight", "None"], "floats": [0, 0.55],
                                 "vectors": [[77.2, y, 134], [0, -4, 0], [1, 1, 1]], "_r3": 1} for n, y in ((0, -92), (1, 92))]      # int64s: pattern, 2 = with high beam
            # 29 Dec: what the roof bar throws: red and blue flashers (dc_work/cars_hood/policelight.py) set to "with siren" (8), over the bonnet and the boot lid so none of it falls into the cabin
            parts |= {f"Attachment{n}": "DefaultAttachment" for n in range(2, 6)}
            e["part_values"] += [{"slot": f"EMTVehiclePartSlot::Attachment{n}", "int64s": [0, 8], "strings": ["Attachment_BT_PoliceLight" + c, "None"], "vectors": [[x, y, 160], [0, -10, yaw], [1, 1, 1]], "_r3": 1}
                                 for n, c, x, y, yaw in ((2, "Red", 85, -40, -30), (3, "Blue", 85, 40, 30), (4, "Red", -165, -40, -150), (5, "Blue", -165, 40, 150))]
        if car in STRONG:
            parts |= {f"BrakePad{n}": "BrakePad_Small_02" for n in range(4)} | {"CoolantRadiator": "SmallRadiator_110"}
        if car in TYRE or car in STRONG: parts |= {f"Tire{n}": TYRE.get(car, "PerformanceTire_46") for n in range(4)}
        if car in STRONG or car in BRAKE: parts["BrakePower"] = f"BrakePower_{BRAKE.get(car, 200)}"
        if car == "CobaltBlade": parts["RearBumper"] = "CobaltBlade_RearBumper_P1"       # its diffuser came with the body, it stays on from the factory
        if ops: e["modifications"].append({"type": "injector_ops", "_r3": 1, "ops": ops})
        if parts: e["modifications"].append({"type": "row_parts", "_r3": 1, "parts": parts})
        if car in NAMES: e["display_name"] = NAMES[car]


if __name__ == "__main__":
    import kit_cars as k, tables
    cfg = json.load(open(os.path.join(HERE, "vehicles_biceps.json"), encoding="utf-8")); key = {c["new_id"]: n for n, c in k.CARS.items()} | k.KEPT_SOCKETS; seen = set()
    for e in cfg["vehicles"]:
        ms = [m for m in e["modifications"] if m.get("_r3")]; car = key.get(e["new_id"]); seen.add(car)
        assert sum(m["type"] == "part_slots" for m in ms) == 1 and sum(m["type"] == "injector_ops" for m in ms) <= 1, (car, "stacked")
        assert not [m for m in e["modifications"] if m["type"] == "part_slots" and m.get("field", "NotOptionalPartSlots").startswith("NotOptional")], car
        assert car not in NAMES or e["display_name"] == NAMES[car]
    assert set(NAMES) <= seen, set(NAMES) - seen
    print("ok", len(cfg["vehicles"]))
