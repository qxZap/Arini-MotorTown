#!/usr/bin/env python3
"""Kit cars beyond Biceps: from kit output to a drivable car in the Biceps mod, the Biceps way.

    python kit_cars.py ue-job      write the editor import job (then run import_kitcars.py in UE)
    python kit_cars.py vehicles    add/refresh the cars' entries in vehicles_biceps.json
    python kit_cars.py bays        write biceps_bays.json and rebuild the Heavy Duty cell
    python kit_cars.py demo        self-check of the placement maths

Every placement comes from the kit's info.json (wheels, lamps, steering centre, driver cushion),
turned into the base class's (Stinger) components with the offsets that were tuned by hand on
Biceps -- which these formulas reproduce exactly (wheel z 29.76/32.36, track 98, seat 10/49.85).
Parts rows come from biceps_parts.CARS; the mod's tables, pak and cell are Biceps'.
"""
import copy
import json
import math
import os
import subprocess
import sys

import lampset
import race_drive

HERE = os.path.dirname(os.path.abspath(__file__))
SCRATCH = r"D:\MTLiveMap\dc_work"
KIT = os.path.join(SCRATCH, "factory", "kit")
JOB = r"D:\MTLiveMap\dc_work\editor\kitcars_job.json"
CONFIG = os.path.join(HERE, "vehicles_biceps.json")
BAYS = os.path.join(HERE, "biceps_bays.json")
BAYS_MAIN = os.path.join(HERE, "boat_bays_main.json")   # 24 Dec 2026: open-sea boat bays, persistent level (import_meshes)
CELL = "MotorTown/Content/Maps/Jeju/Jeju_World/_Generated_/2FDNMCAFPUS3ZKEERFVDNPYA7.umap"

# The new cars (Biceps itself keeps its hand-tuned entry). Base "2" = Stinger: every component name
# the placement uses is Stinger's, proven on Biceps; per-car driving feel is a later pass.
CARS = {
    "Exotic": {"new_id": "C0101_Exotic", "display": "Exotic", "cost": 150000, "spot": "between", "engine_pos": "mid", "paint": [240, 120, 10], "accent": [22, 22, 24],
               "exhaust_at": [[-251.13, -68.92, 46.92, 180], [-251.13, 68.92, 46.92, -180], [-248.86, -82.16, 47.02, 180], [-248.86, 82.16, 47.02, -180]], "row": {"FinalDriveRatio": "105"},      # 26 Dec 2026: V10, mid-engined
               "drive": "rwd", "ride_adj": [-4, 0], "seat_adj": {"driver": [3, 0, 2], "passenger": [3, 0, 2]},
               "no_paint": ["Dashboard_01"]},     # user 13 Nov: "for this car specifically, it makes no sense to color the dash"      # user 13 Nov: Huracan-like -> AWD; sits 4 cm high at the front
    "Sedan": {"new_id": "C0102_Sedan", "display": "Marshal", "cost": 38000, "spot": "front1", "paint": [172, 174, 178], "accent": [26, 27, 30],
              "exhaust_at": [[-276.5, -53.5, 33.5, 180], [-276.5, 53.5, 33.5, -180]], "row": {"FinalDriveRatio": "105"}},      # 26 Dec 2026
    # the pack's police preset on vanilla Zydro_Police: same component names as Stinger, plus
    # MTPoliceVehicle, which flashes the EmergencyRed/Blue slots. Zydro paints Body_01, so the kit's
    # Body_0/Body_1 get their own entries cloned from it.
    "SedanPolice": {"new_id": "C0104_SedanPolice", "display": "Marshal Police", "cost": 52000, "spot": "front2",
                    "base": "Zydro_Police", "folder": "Zydro", "slot_from": "Body_01",
                    "paint": [17, 18, 21], "accent": [236, 236, 238], "exhaust_at": [[-276.5, -53.5, 33.5, 180], [-276.5, 53.5, 33.5, -180]],
                    # Zydro's Mesh carries 16 OverrideMaterials: by slot index they repainted our body as a
                    # Zydro (user: "just a Zydro body"). Its row's FD_10.65 is electric gearing.
                    "pre_ops": [["set-component-props", "--export", "Mesh", "--drop", "OverrideMaterials"]],
                    "row": {"FinalDriveRatio": "105"}},
}
# Real-world references (user, 4 Nov 2026): curb weight, front share of the weight, drivetrain from
# the game's own parts. Root mass = curb - default parts (drivetrain, wheels, tyres, preset-1 kit).
PHYSICS = {
    "C0100_Biceps":   {"ref": "1968-70 Dodge Charger R/T", "curb": 1700, "front": 0.55, "kit": "Muscle",
                       "engine": "BT_Hemi_425HP", "transmission": "301", "parts_kg": 493 + 105},
    "C0101_Exotic":   {"ref": "mid-engine Italian V10 supercar, AWD", "curb": 1550, "front": 0.43, "kit": "Exotic",
                       "engine": "BT_V10_610HP", "transmission": "BT_V10DCT7", "parts_kg": 563 + 111},
    "C0102_Sedan":    {"ref": "full-size American rear-drive sedan", "curb": 1820, "front": 0.53, "kit": "Sedan",
                       "engine": "BT_V6_300HP", "transmission": "BT_SedanAuto8", "parts_kg": 433 + 80},
    "C0104_SedanPolice": {"ref": "police-package full-size sedan (+ gear)", "curb": 2050, "front": 0.53,
                          "kit": "SedanPolice", "engine": "BT_PursuitV8_370HP", "transmission": "BT_PoliceAuto8", "parts_kg": 463 + 110},
}
def _register_singles():
    sys.path.insert(0, HERE)
    import biceps_parts
    free = iter([k for k in SPOTS if k.startswith("g")])
    lpr = iter(k for k in SPOTS if k.startswith("lpr"))
    trk = iter(k for k in SPOTS if k.startswith("trk"))
    for key, c in biceps_parts.SINGLES.items():
        if c["ref"].get("truck"):     # every truck, the freeform cabover too: a semi does not fit a car slot
            spot = next(trk)
        else:
        # freeform cars (FX_) park in the street row too: the platform's "g" bays ran out at the first one
            spot = next(lpr) if c["source"].startswith(("LP_Veh_", "FX_")) else next(free)
        r = c["ref"]
        # refs "label": the in-game name only; "display" also names the row id, which saves key by
        CARS[key] = {"new_id": c["vehicle"], "display": r.get("label", r["display"]), "spot": spot, "awd": r["awd"], "offroad": r.get("offroad", False), "engine_pos": r.get("engine_pos"), "popup_lamps": r.get("popup_lamps"), "steer": r.get("steer"), "paint": r.get("paint"), "accent": r.get("accent"), "seat": r.get("seat"), "exhaust_at": r.get("exhaust_at"), "part_sockets": r.get("part_sockets"), **({"row": r["row"]} if r.get("row") else {}), "lamps": r.get("lamps"), "no_lights": r.get("no_lights", []), "drive": r.get("drive"), "ride_adj": r.get("ride_adj"), "seat_adj": r.get("seat_adj"), "steer_adj": r.get("steer_adj"), "no_paint": r.get("no_paint"), "pre_ops": r.get("pre_ops", []), "storage": r.get("storage"), "room_mirror": r.get("room_mirror", True), "interior_light": r.get("interior_light"), "tail_light": r.get("tail_light"), "side_mirrors": r.get("side_mirrors"), "ev": r.get("ev"), "race": r.get("race", False), "optional": r.get("optional"), "winch_socket": r.get("winch_socket"), "cut": bool(r.get("cut")), "ladder_crane": r.get("ladder_crane"), "ladder_ops": r.get("ladder_ops", []), "doors": r.get("doors", []) + (r.get("ladder_doors", []) if r.get("ladder_crane") else []),
                     **({"base": r["base"], "base_bp": r.get("base_bp", r["base"]), "folder": r["folder"], "truck": True, "fifth_wheel": r.get("fifth_wheel"),
                         "rig": r.get("rig") or {}, "steer": r.get("steer"), "slot_from": "Body_01"} if r.get("truck") else {}),   # Atlas names its paint slots Body_01/02
                     # refs "cost" (25 Dec 2026, race cars for the new tracks): a hand price over the curb/engine formula
                     "cost": r.get("cost") or int(round((r["curb"] * 8 + ENGINE_KG[r["engine"]] * 60) / 1000.0)) * 1000}
        if r.get("police"):     # a cop car: the Sedan Police recipe (Zydro_Police base, whose police
            # component flashes the EmergencyRed/Blue slots kit.py gives the pack's light bar)
            CARS[key].update({k: CARS["SedanPolice"][k] for k in ("base", "folder", "slot_from", "pre_ops")},
                             colors="Body_0=Body=20:22:26;Body_1=Roof=240:240:242",
                             # Zydro's FD_10.65 is EV gearing: behind a petrol gearbox the AI could not stop or reverse
                             row={**CARS["SedanPolice"]["row"], **CARS[key].get("row", {})})
        PHYSICS[c["vehicle"]] = {"ref": r["ref"], "curb": r["curb"], "front": r["front"], "kit": key,
                                 "engine": r["engine"], "transmission": r.get("transmission", "302"),
                                 "parts_kg": ENGINE_KG[r["engine"]] + 100 + 13 + 100}




# 26 Dec 2026: the police base has a second signal pair and a second reverse lamp; its own list, as other police cars copy pre_ops
CARS["SedanPolice"]["pre_ops"] = CARS["SedanPolice"]["pre_ops"] + [["set-component-props", "--export", e + "_GEN_VARIABLE", "--vec", "RelativeLocation=" + p] for e, p in (
    ("BlinkerLight_04", "-245:93:96"), ("BlinkerLight_05", "-245:-93:96"), ("ReverseLight_03", "-262:38:112.6"))]


# centre-of-mass height above the ground, cm, by kind (real cars: a race car ~35, a saloon ~52, a pickup ~70)
COM_HEIGHT = {"race": 35, "sports": 45, "street": 52, "truck": 70, "offroad": 75}


def physics_ops(new_id):
    """[injector op] the car's weight and centre of mass, and the {slot: part} drivetrain.

    Where vanilla puts it: Stinger's weight is on its MESH component (MassInKgOverride 1100, COMNudge 45:0:-34,
    InertiaTensorScale), not the root. Every kit car is a Stinger with its body mesh swapped, so it inherited 1100 kg
    and a centre of mass 45 cm ahead of OUR collision's centre: front-heavy (slammed), and with a second weight on the
    root, double-heavy (user, 6 Nov night). Now the Mesh carries the real weight (curb minus the fitted parts) and a
    nudge from our hulls' volume centroid (factory hull_centroid.py) to the real split at a real height. None if the
    car has no measured hulls (bikes on Zero keep their base)."""
    p = PHYSICS[new_id]
    car = p["kit"] if p["kit"] in CARS else "Biceps"
    hj = os.path.join(KIT, f"{frame_of(car)}_{preset_of(car)}", "hull.json")
    if not os.path.exists(hj): return None, {"Engine": p["engine"], "Transmission": p["transmission"]}
    i = info(car)
    hc = json.load(open(hj))["centroid"]                       # kit metres
    fx, rx = i["wheels"]["wheel_fl"][0], i["wheels"]["wheel_rl"][0]
    _, _, wz, d, _ = i["wheels"]["wheel_fl"]
    com_x = rx + p["front"] * (fx - rx)                       # where the real split puts it (UE cm)
    c = CARS.get(car, {})
    kind = arch_kind(car, c)
    com_z = (wz - d / 2) + COM_HEIGHT[kind]
    # never below 40% of curb (60 kg minimum): a 170 kg kart minus its 323 kg of default parts authored a
    # NEGATIVE mass and the game refused to load the world ("invalid authored mass", 6 Nov 2026)
    mass = max(p["curb"] - p["parts_kg"], 0.4 * p["curb"], 60)
    op = ["set-body-mass", "--export", "Mesh", "--mass", f"{mass:g}",
          "--com", v(round(com_x - hc[0] * 100, 1), 0, round(com_z - hc[2] * 100, 1))]
    return op, {"Engine": p["engine"], "Transmission": p["transmission"]}


SPOTS = {"between": (227789.6, -183958.1), "front1": (228538.6, -184381.2),
         "front2": (228834.5, -185015.6), "front3": (229130.3, -185650.0)}
# More bays on the same platform, laid out the way the user described it (4 Nov 2026): cars face
# yaw -65; columns step 5 m sideways (+ away from the Stinger truck bay, - toward and past it), rows
# step 7 m forward. Right side: two columns + one bay; the Biceps and Exotic columns get a 5th row;
# the left, past the Stinger, takes a row of six. The old bike column stood in the street.
_B, _S, _F = (228242.8, -183746.8), (0.906308, 0.422618), (0.422618, -0.906308)
def _spot(col, row):
    return (round(_B[0] + col * _S[0] + row * 700 * _F[0], 1), round(_B[1] + col * _S[1] + row * 700 * _F[1], 1))
GRID = [(-500, 1), (-500, 2), (-500, 3), (-500, 4), (0, 4),
        (500, 0), (500, 1), (500, 2), (500, 3), (1000, 0), (1000, 1), (1000, 2), (1000, 3), (1500, 0),
        (-1500, 0), (-2000, 0), (-2500, 0), (-3000, 0), (-3500, 0), (-4000, 0),
        # 8 Nov 2026 (user): g500r1 / g1000r1 / g500r2 sit on obstacles between the Wedge Supercar and the Trail
        # Wagon, nothing spawns there; the free ground between Brooklands 30 and the Pony Coupe takes them
        (-3000, 1), (-2500, 1), (-2000, 1),
        (-1000, 2)]          # 13 Nov: the Apex GT3, beside the Sun Roadster (g1000r2 never spawned it)
# cars moved off a blocked bay, by vehicle id -> spot (appended spots above, so no other car's bay shifts)
MOVED = {"C0127_StepsidePickup": "g-3000r1", "C0128_FullSizeSUV": "g-2500r1", "C0131_HightopVan": "g-2000r1",
         # 13 Nov (user via moretuning-d8): the Apex GT3 never spawned at g1000r2 -- beside the Sun Roadster, Vortex side
         "C0400_ApexGT3": "g-1000r2",
         # 22 Nov 2026: AusV's runtime dealers (Overlord HX8, Firebird x2) stand on the old Biceps, Exotic and control Stinger
         # bays; ours took the spots of dropped cars (lpr9 / lpr17 / lpr11), so those cars need new spots if they return
         "C0101_Exotic": "lpr17"}
for _col, _row in GRID:
    SPOTS[f"g{_col}r{_row}"] = _spot(_col, _row)
# Low Poly Racing cars (user, 4 Nov 2026): the street the ZapBike stands in, running west-northwest
# (-S) from the platform. Row 3 is its right lane, row 4 the left lane; bays 3.5 m apart, alternating
# lanes, from just past the cars already on rows 3/4 (column -500).
for _i in range(120):
    SPOTS[f"lpr{_i}"] = _spot(-1000 - 350 * (_i // 2), 3 + _i % 2)
# trucks and trailers (7 Nov 2026): single file along the street, each FACING along it (TRUCK_YAW, the street's
# own heading) so a 12 m trailer's length runs down the road, not into the next lane; 25 m each, starting 30 m past
# the last car slot, in the middle of the road ("trucks are longer than a car, one per row", user)
TRUCK_YAW = -155.0
for _i in range(40):
    SPOTS[f"trk{_i}"] = _spot(-1000 - 350 * 60 - 3000 - 2500 * _i, 3.5)
# bikes (7 Nov 2026): the g grid ran out after the Chopper, so 6 bikes had no bay; their own row in the gap between the
# last car slot (column -21650) and the first truck (-25000), facing across the street like the cars
for _i in range(12):
    SPOTS[f"bike{_i}"] = _spot(-22000 - 220 * _i, 3.5)
# Assetsville motorcycles (moto.py), all on vanilla Zero with Zero's slot names. Engines from the
# game's own bike parts by type; the Bobbers (one merged mesh) and the Cross (posed front wheel) wait.
MOTOS = {
    "Chopper":    ("Moto_Chopper_01", "C0140_Chopper", "Chopper", "Bike_I2_100HP", "Bike6Speed", 14000),
    "Cruiser":    ("Moto_Cruiser_01", "C0142_Cruiser", "Cruiser", "Bike_I2_100HP", "Bike6Speed", 15000),
    "Sportbike":  ("Moto_Sport_01", "C0145_Sportbike", "Sportbike", "Bike_I4_160HP", "Bike6SpeedSport", 22000),
    "SportbikeII": ("Moto_Sport_02", "C0146_SportbikeII", "Sportbike II", "Bike_I4_100HP", "Bike6SpeedSport", 17000),
    # 7 Nov 2026: the Cross with its fork-empty hub (moto.py), the Bobbers split from one merged mesh (bobber_split.py)
    "Cross":      ("Moto_Cross", "C0147_DirtBike", "Dirt Bike", "Bike_I2_100HP", "Bike6Speed", 9000),
    "Bobber":     ("Moto_Bobber_01", "C0148_Bobber", "Bobber", "Bike_I2_100HP", "Bike6Speed", 13000),
}
# dropped (user, 7 Nov 2026 evening): Chopper II, Cruiser II and Bobber II are their firsts with other parts, the
# Scooter is the game's own Scooty. Listed so their rows leave the config.
MOTO_DROPPED = {"C0141_ChopperII", "C0143_CruiserII", "C0144_Scooter", "C0149_BobberII"}
# dropped (user, 21 Nov 2026): the same real cars ship in another modder's NFS car pack (350Z, R34, Challenger R/T,
# Chevelle SS 454, RX-7 Spirit R, F40, 993 widebody, Diablo). FlareRotary (the Veilside RX-7) stays.
CARS_DROPPED = {"C0347_JadeSport", "C0342_KaijuTurbo", "C0311_PlumBrawler", "C0309_RivetCoupe", "C0348_CrimsonRotor",
                "C0360_VelocityR", "C0387_Verdant", "C0378_SunriseGT",
                # the Mustangs are R-Twin's now (user, 21 Nov 2026): not shipped by us
                "C0315_NitroCoupe", "C0316_Ridgeback", "C0317_DuskFastback", "C0318_FrostHunter", "C0319_SentinelGT", "C0324_WardenPursuit", "C0398_WardenGT"}
BIKE = os.path.join(SCRATCH, "factory", "bike")


def moto_info(key):
    return json.load(open(os.path.join(BIKE, MOTOS[key][0], "info.json")))


def moto_job():
    out = []
    for key, (src, *_rest) in MOTOS.items():
        i = moto_info(key)
        bmin = i["body_min"]
        out.append({"car": key, "pack": "assetsville", "dest": f"/Game/DC/Vehicles/{key}", "body_name": f"SM_{key}_Body",
                    "body_fbx": os.path.join(BIKE, src, f"SM_{src}_Body.fbx"),
                    "sockets": {"SteeringWheel": (i["steering"]["pivot"], [i["steering"]["pitch"], 0, 0]),
                                "Exhaust_Right": ([bmin[0] + 8, 12, 40], [20, 175, 0])},
                    "parts": [], "extra": [{"fbx": os.path.join(BIKE, src, f"SM_{src}_Handlebar.fbx"), "name": f"SM_{key}_Handlebar",
                                            "sockets": {"Handle_L": (i["grip_l"], i.get("hand_rot_l", [0, 0, -90])), "Handle_R": (i["grip_r"], i.get("hand_rot_r", [0, 0, -90]))}}]})
    return out


# How far behind the grips each pose sits its rider: Zero's sport pose is 75 cm (seat -31.7, grips 43.4).
# Ours sat 15-40 cm behind: "the player is way too far forward" (user, 5 Nov 2026). Move back toward the
# pose's reach, at most 15 cm behind the pack's cushion per step.
ZERO_GRIP_MID = (43.39, 0.0, 94.41)      # Zero's Handle_L/R sockets (body space)
POSE_REACH = {"BikeDriverSport": 75, "BikeDriverUpright": 55, "ScooterDriver": 55}


def seat_x(key, i, sx):
    reach = POSE_REACH[SEAT_POSE.get(key, "BikeDriverSport")]
    old = sx - 8
    return round(min(old, max(i["grip_l"][0] - reach, old - 15)), 1)   # only ever back (the scooter sits far back already)


SEAT_POSE = {"Chopper": "BikeDriverUpright", "ChopperII": "BikeDriverUpright", "Cruiser": "BikeDriverUpright",
             "CruiserII": "BikeDriverUpright", "Scooter": "ScooterDriver"}


# Where the rider and the gauges go is authored as DC_ sockets on each bike's body mesh, in the editor
# (dc_work/editor/bike_sockets.py seeds missing ones and dumps all of them here). The user moves them by
# hand; nothing below guesses from the mesh any more (user, 5 Nov 2026).
BIKE_SOCKETS = os.path.join(SCRATCH, "bike_sockets.json")
SEAT_ABOVE_HIP = 5.0          # seat component above the DC_Hip point on the cushion, cm (Zero: comp 89.5)
NECK_REF = 60.0               # hip->neck length the rider's default size (seat scale 1.1, Zero's) is drawn at
NEEDLE_LEN = 4.4              # Muscle_01's Niddle at scale 1, pivot to tip


def bike_sockets(key):
    return json.load(open(BIKE_SOCKETS))[key]


def rider_ops(key):
    """Seat, pose and rider size from DC_Hip / DC_Neck: the hip->neck lean picks the game's pose (it is
    fixed per SeatPositionType), the neck's distance scales the rider like Zero's 1.1 seat scale."""
    s = bike_sockets(key); h, n = s["DC_Hip"]["loc"], s["DC_Neck"]["loc"]
    lean = math.degrees(math.atan2(n[0] - h[0], n[2] - h[2]))
    pose = "ScooterDriver" if key == "Scooter" else ("BikeDriverSport" if lean > 22 else "BikeDriverUpright")
    size = round(1.1 * math.dist(h, n) / NECK_REF, 3)
    return [["set-component-props", "--export", "DriverSeat_GEN_VARIABLE", "--vec",
             f"RelativeLocation={h[0]:g}:0:{h[2] + SEAT_ABOVE_HIP:g},RelativeScale3D={size:g}:{size:g}:{size:g}"],
            ["set-component-props", "--export", "DriverSeat_GEN_VARIABLE", "--enum", "SeatPositionType=" + pose]]


def dash_ops(key):
    """The bike's own clocks (SM_<key>_Dashboard, factory/bike_dash.py) instead of Zero's pod: Zero's
    tacho for RPM, Ambi's speedometer for Speed, needles sized to each dial."""
    g = {n[len("DC_Gauge_"):]: v for n, v in bike_sockets(key).items() if n.startswith("DC_Gauge_")}
    ops = [["set-component-props", "--export", "Dashboard", "--object", f"DashboardMesh=/Game/DC/Vehicles/{key}/SM_{key}_Dashboard",
            "--vec", "DashboardMeshLocation=0:0:0"]]
    sys.path.insert(0, os.path.join(SCRATCH, "factory"))
    import dash_frames            # bar-mounted clocks: their mesh is built in the steering socket's frame
    if key in dash_frames.BAR_MOUNT:
        ops.append(["set-component-props", "--export", "Dashboard", "--bool", "bAttachDashboardMeshToSteeringWheel=1"])
    gauge = ["vehicle-gauges", "--export", "Dashboard", "--keep", "RPM",
             "--needle-scale", ",".join(f"{k}={round(0.8 * v['scale'] / NEEDLE_LEN, 3)}" for k, v in g.items())]
    if "Speed" in g: gauge += ["--donor", "{vanilla}/Cars/Models/Ambi/Ambi.uasset", "--from-donor", "Speed"]
    return ops + [gauge]


SINGLE_SEAT = {"CruiserII"}


def moto_entries():
    hide = lambda e: ["set-component-props", "--export", e, "--bool", "bHiddenInGame=1,bVisible=0"]
    vec = lambda e, x, y, z: ["set-component-props", "--export", e, "--vec", f"RelativeLocation={x:g}:{y:g}:{z:g}"]
    zw = lambda w: round(34.3 + (w[2] - w[3] / 2), 1)          # Zero's hub height + the model's ground offset
    out = []
    for key, (src, new_id, display, engine, trans, cost) in MOTOS.items():
        i = moto_info(key); wf, wr = i["wheel_front"], i["wheel_rear"]; sx, sy, sz = i["seat"]
        ops = [["set-component-props", "--export", "Mesh", "--object", f"StaticMesh=/Game/DC/Vehicles/{key}/SM_{key}_Body"],
               ["set-component-props", "--export", "SteeringWheel", "--object", f"StaticMesh=/Game/DC/Vehicles/{key}/SM_{key}_Handlebar"],
               hide("FrontArmStaticMesh_GEN_VARIABLE"), hide("Suspension_GEN_VARIABLE"),
               # Zero has no RoomMirror: hiding it failed the step and every bike shipped as a bare Zero (7 Nov 2026)
               hide("LeftSideMirror_GEN_VARIABLE"), hide("RightSideMirror_GEN_VARIABLE"),
               vec("Wheel0", wf[0], 0, zw(wf)), vec("Wheel1", wr[0], 0, zw(wr)),
               # the front wheel steers about the bike's own fork rake, not Zero's 28 deg: on a raked fork it leaned
               # left and right against the bars (Cruiser II, user 6 Nov evening)
               ["set-component-props", "--export", "Wheel0", "--float", f"CasterDegree={round(90 + i['steering']['pitch'], 1)}"],
               *rider_ops(key), *dash_ops(key)]
        if key in SINGLE_SEAT:      # a solo saddle: nowhere to climb on behind (Cruiser II, user 6 Nov 2026)
            # shrinking the sphere did nothing (user could still climb on): move it, and the interactable riding on
            # it, 50 m underground
            ops.append(["set-component-props", "--export", "PassengerSeatInteractionSphere", "--vec", "RelativeLocation=-84.5:0:-5000"])
        if i["lights"].get("HeadLight"):
            hx, hy, hz = i["lights"]["HeadLight"]
            ops += [vec("HeadLight_GEN_VARIABLE", hx, 8, hz), vec("HeadLight1_GEN_VARIABLE", hx, -8, hz)]
        out.append({"base": "Zero", "new_id": new_id, "display_name": display, "table": "/Game/DataAsset/Vehicles/Vehicles_ZapBikes",
                    "_": f"Assetsville motorcycle {src} (moto.py) on vanilla Zero",
                    "modifications": [{"type": "row_field", "field": "Cost", "value": cost},
                                      {"type": "ship_assets", "assets": [f"/Game/DC/Vehicles/{key}/SM_{key}_Body",
                                                                         f"/Game/DC/Vehicles/{key}/SM_{key}_Handlebar",
                                                                         f"/Game/DC/Vehicles/{key}/SM_{key}_Dashboard"]},
                                      {"type": "injector_ops", "ops": ops},
                                      {"type": "row_parts", "parts": {"Engine": engine, "Transmission": trans}, "remove": ["RearBumper"]}]})
    return out


ENGINE_KG = {"SmallBlock_90HP": 150, "SmallBlock_140HP": 200, "I4_150HP": 180, "SmallBlock_180HP": 220,
             "I6Sport_200HP": 215, "V6Sport_200HP": 215, "SmallBlock_240HP": 250, "SmallBlock_320HP": 280,
             "V6Sport_400HP": 310, "V12_400HP": 320, "I4_50HP": 110,
             # electric motors: motor + inverter; the battery is the body's weight (vanilla Pulse/EVan, 11 Nov 2026)
             "Electric_130HP": 90, "Electric_300HP": 120, "Electric_670HP": 160,
             **{n: e[7] for n, e in race_drive.ENGINES.items()}, **{n: e[4] for n, e in race_drive.EV.items()}}
BAY_Z, BAY_YAW = -21929.7, -65.0

# Stinger values and the Biceps-tuned offsets (Unreal cm)
STINGER_TYRE_R = (30.46, 33.06)             # front, rear: Stinger radius at scale 0.72 / 0.78
WHEEL_MESH_R = 42.35                        # a wheel's radius at scale 1 (STINGER_TYRE_R / scale)
SEAT_FROM_CUSHION = (-4.2, -1.95)           # Stinger seat minus the Muscle driver cushion (x, z)
CAMERA_FROM_SEAT = (-10.0, 75.15)           # Stinger camera minus Stinger seat (x, z)
WHEEL_FROM_STEER = (3.55, -9.15)            # Biceps' tuned SteeringWheel socket minus the pack wheel (x, z)
DASHBOARD = "4:0:8"                         # Biceps' tuned DashboardMeshLocation


def frame_of(car):
    sys.path.insert(0, HERE)
    import biceps_parts
    return biceps_parts.CARS[car]["frame"]


def preset_no(car):
    """The preset number for part names; a source named by a word (SK_TruckTrailer_Flatbed) is preset 1."""
    p = preset_of(car)
    return int(p) if p.isdigit() else 1


def preset_of(car):
    import biceps_parts
    return biceps_parts.CARS[car]["presets"][0]


def info(car):
    i = json.load(open(os.path.join(KIT, f"{frame_of(car)}_{preset_of(car)}", "info.json")))
    # Simple models (Assetsville, Polygon City) carry no seat pieces and often no steering wheel:
    # place both from body proportions, fitted on Biceps (steering 59/102.5 vs its 52.5/103.1).
    bmin, bmax = i["body_min"], i["body_max"]
    H = bmax[2] - bmin[2]
    fx, rx = i["wheels"]["wheel_fl"][0], i["wheels"]["wheel_rl"][0]
    if (CARS.get(car) or {}).get("steer"):    # refs "steer" [x, y, z] UE cm: the truck's real wheel, from its windscreen
        i["steering"] = {"centre": CARS[car]["steer"], "tilt_deg": -20.0}   # (the car rule put the dumper's driver behind the cab)
    if not i.get("steering"):
        i["steering"] = {"centre": [round(fx - 0.36 * (fx - rx), 1), -46.0, round(bmin[2] + 0.64 * H, 1)], "tilt_deg": -20.0}
    if (CARS.get(car) or {}).get("steer_adj"):     # refs [dx, dz] cm (user's review 13 Nov: "steering wheel should be raised")
        dx, dz = CARS[car]["steer_adj"]; c0 = i["steering"]["centre"]
        i["steering"] = dict(i["steering"], centre=[round(c0[0] + dx, 1), c0[1], round(c0[2] + dz, 1)])
    pj = os.path.join(KIT, f"{frame_of(car)}_{preset_of(car)}", "popup", "popup.json")
    if os.path.exists(pj):     # pop-up headlights: the beams come from the raised lamps, not the bumper
        pl = {k: v for k, v in json.load(open(pj)).items() if k.startswith("HeadLight") and v}
        if CARS.get(car, {}).get("popup_lamps") == "highbeam":
            i["highbeam"] = pl         # pop-ups are the high beams; the low beams stay on the fixed lamps below
        else:
            i["lights"] = {**i["lights"], **pl}
        i["popup"] = True
    if CARS.get(car, {}).get("winch_socket"): i["winch_socket"] = CARS[car]["winch_socket"]
    if CARS.get(car, {}).get("exhaust_at"): i["exhaust_at"] = CARS[car]["exhaust_at"]
    if (CARS.get(car, {}).get("rig") or {}).get("hook"): i["hook"] = CARS[car]["rig"]["hook"]
    if not i.get("seat_driver"):
        sc = i["steering"]["centre"]
        i["seat_driver"] = [round(sc[0] - 38, 1), sc[1], round(bmin[2] + 0.265 * H, 1)]
    return i


def v(*a):
    return ":".join(f"{x:g}" for x in a)


# Stinger's springs on Biceps (1700 kg, 55% front), which the user signed off: the per-corner reference
STINGER_SPRING = {0: {"SpringK": 35000, "SpringBoundDamping": 500, "SpringReboundDamping": 4000},
                  1: {"SpringK": 20000, "SpringBoundDamping": 400, "SpringReboundDamping": 3000}}
REF_CORNER_KG = (1700 * 0.55 / 2, 1700 * 0.45 / 2)


# Stinger's static compression (cm) on its own springs: corner load / SpringK. kit cars keep it (springs
# scale with corner load), so every car rested 0.2-2 cm off its bump stop with Stinger's SpringLength
# 15/19: no travel left, the body bottomed on every bump (user, 6 Nov 2026: "not offering the right
# ground clearance, the weight is fully simulated"). The wheel's mount is the TOP of its travel.
STINGER_SAG = (1700 * 0.55 / 2 * 9.81 / 35000 * 100, 1700 * 0.45 / 2 * 9.81 / 20000 * 100)


def ride(car, i, offroad=False):
    """Lift to a per-type ground clearance and the travel up into the arch, from factory arch_find.py."""
    a = os.path.join(KIT, f"{frame_of(car)}_{preset_of(car)}", "arch.json")
    if not os.path.exists(a): return None
    a = json.load(open(a)); f = frame_of(car).lower()
    race = CARS.get(car, {}).get("race")
    target = 26 if offroad else 8 if race else 22 if any(k in f for k in ("suv", "pickup", "offroad")) else 18 if "van" in f         else 12 if any(k in f for k in ("sports", "sk_sport", "exotic")) else 15
    lift = min(8.0, max(0.0, target - (a["clearance"] or target)))
    travel = lambda g: min(12.0, max(7.0, (g if g is not None else 2.0) + lift + 4))   # 7 cm minimum: 5 bottomed over bumps
    return {"lift": round(lift, 1), "travel": (round(travel(a["gap_f"]), 1), round(travel(a["gap_r"]), 1)), "gap": (a["gap_f"], a["gap_r"])}


ARCH_GAP = 4.0      # cm from tyre top to arch at rest, a real car's (2.5 sat everything too low, user 6 Nov night)
# The wheel mesh's outer face sits 8.5 cm (at scale 1) outboard of its mount (wheel.py, as vanilla Stinger_FL)
WHEEL_FACE = 8.5
# Tyre sidewall inboard of the arch lip, cm, as real cars sit (user, 6 Nov night: fit each wheel in its arch
# like the real car): race cars fill the arch, sports cars ~1 cm in, saloons ~1.5, SUVs/pickups/vans ~2
# (OEM offsets leave room for snow chains); off-roaders sit flush with their flares.
STIFF = {"race": 1.5, "sports": 1.25}      # spring/damper multipliers by kind (user 13 Nov: sports stiffer, race cars stiff)
ARCH_INSET = {"race": 0.5, "offroad": 0.0, "sports": 1.0, "truck": 2.0, "street": 1.5}


def arch_kind(car, c):
    f = frame_of(car).lower()
    return ("race" if c.get("race") else "offroad" if c.get("offroad")
            else "truck" if any(k in f for k in ("suv", "pickup", "van", "truck"))
            else "sports" if any(k in f for k in ("sports", "sk_sport", "exotic")) else "street")


def arch_inset(car, c):
    return ARCH_INSET[arch_kind(car, c)]


def outer_face(i, key, inset):
    """|y| (cm) of the tyre's outer face: the arch lip minus the inset when kit.py measured the arch and the lip is
    within 8 cm of the modelled tyre (a wild reading, a flare part or an open wheel, keeps the pack's own fit)."""
    _, y, _, _, w = i["wheels"][key]
    model = abs(y) + w / 2
    lip = i.get("arch", {}).get(key)
    return lip - inset if lip is not None and inset is not None and abs(lip - inset - model) < 8 else model


def wheel_ops(i, phys=None, rd=None, inset=None, mesh_r=WHEEL_MESH_R, adj=(0.0, 0.0), stiff=1.0):
    """Wheels at the model's own size, on springs for the car's own weight.

    Size: the visible wheel is a 1 m mesh, so scale = tyre diameter / 100 cm; the physics radius is
    42.35 cm x scale (Stinger 0.72/0.78 = STINGER_TYRE_R), so the wheel sits that high. Scaling the
    PHYSICS radius to the tyre drew every wheel 18% oversized (user, 5 Nov 2026).
    Springs: Stinger's rates scaled by corner load, so a 2.6 t SUV is not on its bump stops."""
    out = []
    def place(comp, x, y, z, d, w, axle):
        k = round(d / 100, 3)
        # with rd: the mount (top of travel) sits rd travel above the rest pose, which is lift below the
        # modelled wheel; SpringLength = sag + travel puts the rest pose exactly there
        # the mount at the modelled wheel: raised by the travel (to rest the car at its modelled height) the springs
        # in game compressed further and the bodies sat on their hulls, front slammed, no clearance (user, 6 Nov
        # night). Here full compression is the modelled height; the rest pose rides the travel higher.
        # at rest the wheel hangs the travel below its mount: with the mount at the modelled wheel every car rode 5-12 cm
        # high, a gap over every tyre (user, 6 Nov night: "not fitting the wheels within the arches"). The mount rises
        # so the tyre rests ARCH_GAP under its arch, never so far that the body loses its minimum ground clearance (lift)
        up = 0
        if rd and rd.get("gap") and rd["gap"][axle] is not None:
            up = round(max(0.0, min(rd["travel"][axle] - rd["lift"], rd["gap"][axle] + rd["travel"][axle] - ARCH_GAP)), 1)
        # refs "ride_adj" [front, rear] cm (user's review, 13 Nov 2026: the in-game suspension offsets that made the car look
        # right, "+6 front -3 back"): the body rides that much higher, so the wheel's mount drops by it
        up -= adj[axle]
        props = ["RelativeLocation=" + v(x, round(y, 1), round(z - d / 2 + mesh_r * k + up, 2)), "RelativeScale3D=" + v(k, k, k)]
        out.append(["set-component-props", "--export", comp, "--vec", ",".join(props)])
        if rd:
            out.append(["set-component-props", "--export", comp, "--float", f"SpringLength={round(STINGER_SAG[axle] + rd['travel'][axle], 1)}"])
        if phys:
            # each axle sprung for at least half the car: the game spread the weight ~50/50 whatever centre of mass we
            # wrote, so the light front of a mid/rear-engined car (Razorback, Velocity R, Vortex Formula) sat on its
            # bump stops and ride height could not lift it (user, 6 Nov night); front-engined cars never were short
            # an even split: with no mass override (below) the game centres the weight in the body's collision, and the
            # slam probe sat level in front but high at the back on the old max(0.5, share) rear (user, 6 Nov night)
            # the real split: with the true weight back (mass override, no COM nudge) the game puts the engine's weight
            # where the engine is, and even springs tipped every front-engined car forward (Ironpress, Dune Runner)
            corner = phys["curb"] * (phys["front"] if axle == 0 else 1 - phys["front"]) / 2
            r = corner / REF_CORNER_KG[axle] * stiff      # sports/race cars sprung stiffer (user 13 Nov: "sport cars should have a stiffer suspension")
            out.append(["set-component-props", "--export", comp, "--float",
                        ",".join(f"{n}={round(val * r)}" for n, val in STINGER_SPRING[axle].items())])
    for comp, key, sign, axle in (("Wheel0", "wheel_fl", 1, 0), ("Wheel1", "wheel_fl", -1, 0),
                                  ("Wheel2", "wheel_rl", 1, 1), ("Wheel3", "wheel_rl", -1, 1)):
        x, y, z, d, w = i["wheels"][key]
        place(comp, x, sign * (outer_face(i, key, inset) - WHEEL_FACE * d / 100), z, d, w, axle)
    # a middle axle (the G63 6x6) becomes Wheel4.. as vanilla CheetahMk1 does it, a copy of the rear
    # wheel (made after the rear wheel is placed, so it inherits its scale and springs)
    _, _, _, d, w = i["wheels"]["wheel_rl"]
    up_r = round(max(0.0, min(rd["travel"][1] - rd["lift"], rd["gap"][1] + rd["travel"][1] - ARCH_GAP)), 1) if rd and rd.get("gap") and rd["gap"][1] is not None else 0
    up_r -= adj[1]
    for n, (x, y, z) in enumerate(sorted(i.get("wheels_extra", []), key=lambda c: (-c[0], -c[1])), 4):
        out.append(["vehicle-add-wheel", "--from", "Wheel2" if y > 0 else "Wheel3", "--name", f"Wheel{n}", "--slot", str(n),
                    "--loc", ",".join(f"{c:g}" for c in (x, round((outer_face(i, "wheel_rl", inset) - WHEEL_FACE * d / 100) * (1 if y > 0 else -1), 1),
                                                         round(z - d / 2 + mesh_r * d / 100 + up_r, 2)))])
    return out


def race_springs(car, i):
    """(axles, body kg, front share) of a race car sprung for its TRUE weight (race_drive.SUSP). The kit cars inherit Stinger's
    1100 kg body: the 170 kg kart weighed 1.4 t on springs for 170 kg and lay on its bump stops (user: "no suspension")."""
    s, p = race_drive.SUSP[car], PHYSICS[CARS[car]["new_id"]]
    hc = json.load(open(os.path.join(KIT, f"{frame_of(car)}_{preset_of(car)}", "hull.json")))["centroid"]
    fx, rx = i["wheels"]["wheel_fl"][0], i["wheels"]["wheel_rl"][0]
    if i.get("wheels_extra"): rx = (rx + i["wheels_extra"][0][0]) / 2          # the middle of the two rear axles
    share = (hc[0] * 100 + s["com"][0] - rx) / (fx - rx)
    fitted = ENGINE_KG[p["engine"]] + (race_drive.GEARBOXES.get(p["transmission"]) or (0, 0, 0, 60))[3] + s["parts"]
    r = race_drive.susp(car, share, ride(car, i, CARS[car].get("offroad", False))["travel"], fitted)
    return r["axles"], r["body"], share


def race_ops(car, i, inset):
    """The race car's wheels, springs, anti-roll bars. The body's weight goes in with apply_physics."""
    axles = race_springs(car, i)[0]
    rd = ride(car, i, CARS[car].get("offroad", False))
    # wheel_ops' own mount shift, replaced by ours
    up = [max(0.0, min(rd["travel"][a] - rd["lift"], rd["gap"][a] + rd["travel"][a] - ARCH_GAP)) if rd["gap"][a] is not None else 0.0 for a in (0, 1)]
    out = wheel_ops(i, None, rd, inset, adj=tuple(up[a] - axles[a][4] for a in (0, 1)))
    out += [["set-component-props", "--export", f"Wheel{n}", "--float",
             "SpringK={},SpringBoundDamping={},SpringReboundDamping={},SpringLength={}".format(*axles[n // 2][:4])] for n in range(4)]
    if i.get("wheels_extra"):          # each rear wheel carries half: half the spring, the same height
        K_, b_, rb_, L_ = axles[1][:4]; half = (round(K_ / 2), round(b_ / 2), round(rb_ / 2), L_); out += [["set-component-props", "--export", f"Wheel{n}", "--float", "SpringK={},SpringBoundDamping={},SpringReboundDamping={},SpringLength={}".format(*half)] for n in (2, 3)]
    out.append(["set-component-props", "--owns", "AntiRollBars", "--float",
                ",".join(f"AntiRollBars.{a}.SpringK={race_drive.SUSP[car]['arb'][a]}" for a in (0, 1))])
    return out


def tailgate_ops(car, i):
    """A pickup's tailgate door and cargo box, both from vanilla Dabo (kit.py cuts the tailgate and measures
    the bed). Our pickups are Stinger clones: no door, no cargo space (user, 6 Nov 2026)."""
    doors = [["vehicle-donor-component", "--donor", "{vanilla}/Cars/Models/Tavan/Tavan.uasset", "--donor-component", d["donor"],
              "--name", f"Door{n}", "--mesh", f"/Game/DC/Vehicles/{car}/SM_{car}_{n}"] for n, d in i.get("doors", {}).items() if not d.get("into")]
    # a door that IS one of the base's own (a dump truck's Dump bed): only its mesh changes
    doors += [["set-component-props", "--export", d["into"], "--object", f"StaticMesh=/Game/DC/Vehicles/{car}/SM_{car}_{n}"]
              for n, d in i.get("doors", {}).items() if d.get("into")]
    # refs door "props": extra set-component-props args for its door component (Steel Wedge's sliding tonneau and
    # drop-down tailgate, user 13 Nov 2026)
    doors += [["set-component-props", "--export", f"Door{x['name']}_GEN_VARIABLE", *x["props"]]
              for x in CARS.get(car, {}).get("doors", []) if x.get("props") and x["name"] in i.get("doors", {}) and not i["doors"][x["name"]].get("into")]
    tg = i.get("tailgate")
    if not tg: return doors
    c = tg["cargo"]
    return doors + [["vehicle-donor-component", "--donor", "{vanilla}/Cars/Models/Dabo/Dabo.uasset", "--donor-component", "Tailgate",
             "--name", "Tailgate", "--mesh", f"/Game/DC/Vehicles/{car}/SM_{car}_Tailgate"],
            # Dabo's tailgate swings 170 degrees and hangs; a pickup's lies flat (user, 6 Nov 2026)
            ["set-component-props", "--export", "Tailgate_GEN_VARIABLE", "--float", f"DoorMaxAngleDegree={tg.get('angle', -90)}"] + (["--int", f"DoorId={tg['id']}"] if tg.get("id") else []),
            ["vehicle-donor-component", "--donor", "{vanilla}/Cars/Models/Dabo/Dabo.uasset", "--donor-component", "MTVehicleCargoSpace",
             "--name", "MTVehicleCargoSpace"],
            ["set-component-props", "--export", "MTVehicleCargoSpace_GEN_VARIABLE", "--vec",
             "RelativeLocation=" + v(*c["centre"]) + ",RelativeScale3D=" + v(*c["scale"])] + (["--bool", "bUnlimitedHeight=0"] if c.get("closed") else [])] + [["move-scs-node", "--name", n, "--parent-node", "Tailgate"] for n in tg.get("lamps", [])]


def engine_ops(i, pos):
    """The engine component where the real car has its engine, so crash damage and engine sound come from
    there (user, 5 Nov 2026): over the front axle, ahead of the rear axle (mid), or behind it (rear)."""
    fx, rx = i["wheels"]["wheel_fl"][0], i["wheels"]["wheel_rl"][0]
    z = i["wheels"]["wheel_fl"][2] + 25
    x = {"front": fx - 15, "mid": rx + 0.3 * (fx - rx), "rear": rx - 25}[pos or "front"]
    return [["set-component-props", "--export", "Engine", "--vec", "RelativeLocation=" + v(round(x, 1), 0, round(z, 1))]]


CAR_WHEELS = os.path.join(SCRATCH, "wheels", "src_kit", "car_wheels.json")
def own_wheels(car, i):
    """The car's own pack wheel as its stock rim (user, 6 Nov night: "all of the wheels from the packs, fully
    usable"): PackWheels rows made from each kit car's modelled front and rear wheel (dc_work/wheels, the wheel
    session). Wheel0/1 front, Wheel2.. rear (a 6x6's middle axle too). The tyre part (grip) is untouched; a
    source whose wheel came out rimless (row null) keeps what it had."""
    if not os.path.exists(CAR_WHEELS): return {}
    w = json.load(open(CAR_WHEELS)).get(f"{frame_of(car)}_{preset_of(car)}")
    if not w or not w.get("F") or not w.get("R") or not w["F"][2] or not w["R"][2]: return {}
    n = 4 + len(i.get("wheels_extra", []))
    from pack_wheels import kept_row      # duplicate wheels were folded into one row (8 Nov 2026)
    return {f"Wheel{k}": kept_row(w["F"][2] if k < 2 else w["R"][2]) for k in range(n)}


def extra_wheel_parts(i, offroad=False):
    """Tyre/rim/brake row parts: the extra wheels' slots (Wheel4.. on a 6x6) get the rear axle's, and an
    off-roader (refs "offroad") runs the game's Offroad tyre on OffroadWheel_01 rims on every wheel."""
    n = 4 + len(i.get("wheels_extra", []))
    tyre, rim = ("Offroad", "OffroadWheel_01") if offroad else ("BasicTire_45", "StingerR")
    return {f"{s}{k}": p for k in range(0 if offroad else 4, n)
            for s, p in (("Tire", tyre), ("Wheel", rim), ("BrakePad", "BrakePad_Small_01"))}


def light_ops(i):
    L = i["lights"]
    # pop-up high beams (F40, Countach, Diablo): a second headlight pair, bHighBeamOnly, on the raised pods
    hb = [["vehicle-clone-component", "--from", f"HeadLight_{s}_GEN_VARIABLE", "--name", f"HighBeam_{s}",
           "--loc", ",".join(f"{c:g}" for c in i["highbeam"][f"HeadLight_{s}"]), "--bool", "bHighBeamOnly=1"]
          for s in ("Left", "Right") if i.get("highbeam", {}).get(f"HeadLight_{s}")]
    pairs = [("HeadLight_Left_GEN_VARIABLE", "HeadLight_Left"), ("HeadLight_Right_GEN_VARIABLE", "HeadLight_Right"),
             ("BlinkerLight_01_GEN_VARIABLE", "Blinker_FrontRight"), ("BlinkerLight_02_GEN_VARIABLE", "Blinker_FrontLeft"),
             ("TaliLight_01_GEN_VARIABLE", "Tail_Left"), ("TaliLight_02_GEN_VARIABLE", "Tail_Right")]
    ops = hb + [["set-component-props", "--export", comp, "--vec", "RelativeLocation=" + v(*L[key])]
                for comp, key in pairs if L.get(key)]   # a lamp the pack lacks keeps the base position
    # signals face where their lens faces (a wrap-around marker points sideways): yaw from kit.py's lens normal.
    # Headlights keep the game's aim, as a raked lens normal would point them at the sky.
    for comp, key in pairs:
        n = i.get("light_aim", {}).get(key, {}).get("normal")
        if n and key.startswith("Blinker") and L.get(key):
            ops.append(["set-component-props", "--export", comp, "--rotator",
                        f"RelativeRotation=0:{round(math.degrees(math.atan2(n[1], n[0])), 1):g}:0"])
    # Stinger's two reverse lights carry no position (they sat at the car's origin, glowing through the body:
    # Thunder Coupe's "octagon", Kaiju's "shaky white thing", user 6 Nov 2026): on the car's reverse lamps,
    # else in the tail lamps
    R, TL, TR = L.get("Reverse"), L.get("Tail_Left"), L.get("Tail_Right")
    if TL and TR:
        half = abs(TL[1]) * 0.5
        for comp, sgn, tail in (("ReverseLight_01_GEN_VARIABLE", -1, TL), ("ReverseLight_02_GEN_VARIABLE", 1, TR)):
            loc = (R[0], sgn * half, R[2]) if R else tail
            ops.append(["set-component-props", "--export", comp, "--vec", "RelativeLocation=" + v(*loc)])
    # European cars have their own amber blinkers, so the tail lamps stop flashing (Stinger's tail
    # lights are TailLightType Left/RightBlinker: the American way, kept where the pack has no amber)
    c = i.get("counts", {})
    # kit.py's euro_tail: amber signals at the REAR. Front amber alone (the old count test) is no reason
    if i.get("euro_tail", min(c.get("LeftSignalLight", 0), c.get("RightSignalLight", 0)) >= 8):
        ops += [["set-component-props", "--export", t, "--enum", "TailLightType=None"]
                for t in ("TaliLight_01_GEN_VARIABLE", "TaliLight_02_GEN_VARIABLE")]
    return ops


RACE_ROW = [{"type": "row_field", "field": f, "value": v_} for f, v_ in
            (("bIsTaxiable", "false"), ("bIsLimoable", "false"), ("bIsBusable", "false"), ("bIsRaceCar", "true"))] +            [{"type": "part_slots", "field": "NotSupportedPartTypes",
             "add": [f"EMTVehiclePartType::{t}" for t in ("TaxiLicense", "BusLicense", "EscortLicense", "TrailerHitch", "Winch",
                                                          "Utility", "RoofRack", "CargoBed", "CargoBedAttachment", "Bullbar")]}]
LIGHT_COMPS = ["HeadLight_Left_GEN_VARIABLE", "HeadLight_Right_GEN_VARIABLE", "BlinkerLight_01_GEN_VARIABLE", "BlinkerLight_02_GEN_VARIABLE",
               "ReverseLight_01_GEN_VARIABLE", "ReverseLight_02_GEN_VARIABLE"]
LIGHT_GROUPS = {"signals": ["BlinkerLight_01_GEN_VARIABLE", "BlinkerLight_02_GEN_VARIABLE"],
                "front_signals": ["BlinkerLight_01_GEN_VARIABLE", "BlinkerLight_02_GEN_VARIABLE"],      # the tail lamps keep flashing
                "reverse": ["ReverseLight_01_GEN_VARIABLE", "ReverseLight_02_GEN_VARIABLE"],
                "head": ["HeadLight_Left_GEN_VARIABLE", "HeadLight_Right_GEN_VARIABLE"]}


CABIN = os.path.join(SCRATCH, "cabin.json")


def cabin_ops(car, c):
    """Interior light(s) and the rear-view mirror from the car's measured cabin (factory/cabin.py; user's review 13 Nov
    2026): one dome light centred under the roof over the front seats, a second only over a real rear row; on an open car
    none; with a removable roof on the windshield header. The mirror hangs from the header, never on the glass. Race cars
    lose their dome lights in bare_ops (refs interior_light false)."""
    m = (json.load(open(CABIN)) if os.path.exists(CABIN) else {}).get(car)
    if not m or c.get("truck"): return []
    out = []
    if m.get("mirror") and c.get("room_mirror", True):
        out.append(["set-component-props", "--export", "RoomMirror_GEN_VARIABLE", "--vec", "RelativeLocation=" + v(*m["mirror"])])
    d = m.get("dome") or []
    if d:
        out.append(["set-component-props", "--export", "FrontDomeLightSlot_GEN_VARIABLE", "--vec", "RelativeLocation=" + v(*d[0][:3])]
                   + (["--rotator", f"RelativeRotation={d[0][3]:g}:0:0"] if len(d[0]) > 3 else []))       # 4th = pitch: -90 plus the headliner's slope (audit31/ceil.py)
    if len(d) > 1:
        out.append(["set-component-props", "--export", "CabinDomeLightSlot_GEN_VARIABLE", "--vec", "RelativeLocation=" + v(*d[1][:3])]
                   + (["--rotator", f"RelativeRotation={d[1][3]:g}:0:0"] if len(d[1]) > 3 else []))       # 4th = pitch: -90 plus the headliner's slope (audit31/ceil.py)
    if c.get("interior_light") is not False:      # (bare_ops removes both for race cars)
        out += [["remove-scs-node", "--name", n] for n in (("FrontDomeLightSlot",) if not d else ()) + (("CabinDomeLightSlot",) if len(d) < 2 else ())]
    return out


PAINT_USED = os.path.join(SCRATCH, "paint_used.json")
WINDOW_TINT = "Windows=Window Tint=101:158:150:63+Windshield+Windshield_In"      # r:g:b:a of vanilla's own; the windscreen is tinted with the rest (27 Dec 2026, user: window colour on every car)


def paint_only_ops(car, c):
    """The paint menu lists a channel only if painting it changes something (user's review 13 Nov 2026, a general rule):
    factory/paint_used.py counts each slot's real faces over the body and every part preset. The window trim is never a
    channel (kit.py makes it body paint); refs "no_paint" drops more (the Exotic's dash). Last colour op, --only 1."""
    used = (json.load(open(PAINT_USED)) if os.path.exists(PAINT_USED) else {}).get(car)
    tint = WINDOW_TINT if used is None or used.get("Windows", 0) + used.get("Windshield", 0) >= 2 else ""
    if used is None or c.get("colors"): return [["add-color-slot", "--from", c.get("slot_from", "Body_1"), "--add", tint]] if tint else []
    p = c.get("paint") or (200, 200, 200)
    want = [("Body_0", "Body", p), ("Body_1", "Accent", c.get("accent") or p), ("Seat_01", "Front Seats", c.get("seat") or (45, 45, 48)), ("Seat_02", "Rear Seats", c.get("seat") or (45, 45, 48)),
            ("Dashboard_01", "Dashboard", (40, 40, 42)), ("RollCage_01", "Roll Cage", (40, 40, 42))]
    spec = ";".join(f"{k}={lab}={r}:{g}:{b}" for k, lab, (r, g, b) in want if used.get(k, 0) >= 2 and k not in (c.get("no_paint") or []))
    spec = ";".join(x for x in (spec, tint) if x)
    return [["add-color-slot", "--from", c.get("slot_from", "Body_1"), "--add", spec or "-", "--only", "1"]]


NO_WIPERS = ["set-component-props", "--owns", "WiperDefinition", "--drop", "WiperDefinition"]
FITTED_WIPERS = ("GravelStorm", "LumenLMP", "Biceps", "BlazeCoupe", "CrimsonBolt", "CrimsonStrike", "DrakeGTS", "ApexGT3", "AzureEdge", "CobaltBlade", "Exotic", "Sedan", "SedanPolice", "HarborBrute", "CrewHauler", "SableGTX", "Bastion", "SherpaSix", "ShaleCoupe", "OnyxRacer", "SteelWedge", "StaticBolt", "ZenkiTourer", "SunRoadster", "EmeraldRush", "FrostCoupe", "HarborSport")        # baked for their own glass by dc_work/cars_1225/wipers/car_wipers.py
wiper_assets = lambda car: [f"/Game/DC/Vehicles/{car}/Wipers/{k}_Wipers_{car}" for k in ("DA", "Bake")]


def wiper_op(car):
    if car not in FITTED_WIPERS: return list(NO_WIPERS)
    return ["set-component-props", "--owns", "WiperDefinition", "--object", f"WiperDefinition={wiper_assets(car)[0]}@MotorTown.MTWiperDefinition"]


def bare_ops(car, c):
    """What the real car does not have (refs, user 6 Nov night): no interior mirror on an LMP, F1, kart or 1930s
    racer ("room_mirror": false); no lamps on Brooklands 30 / Sprint Kart ("lamps": "none"), only the rear
    rain light on the F1 ("brake": its tail lights stay, the rest go). Hidden, never removed (fit_base drops
    components the base lacks)."""
    hide = lambda e: ["set-component-props", "--export", e, "--bool", "bHiddenInGame=1,bVisible=0"]
    out = [] if c.get("room_mirror", True) else [hide("RoomMirror_GEN_VARIABLE")]
    # refs "interior_light": false (user 13 Nov: race cars, kart, Brooklands): the base's dome lights go
    if c.get("tail_light"):        # refs [x, y, z] UE cm: one brake light where the real car has it (the F1 rain light, 13 Nov:
        out += [["set-component-props", "--export", "TaliLight_01_GEN_VARIABLE", "--vec", "RelativeLocation=" + v(*c["tail_light"])],   # the base's
                hide("TaliLight_02_GEN_VARIABLE")]          # lamps sat inside the body and lit the blue paint purple)
    if c.get("interior_light") is False:
        out += [["remove-scs-node", "--name", n] for n in ("FrontDomeLightSlot", "CabinDomeLightSlot")]
    # lights a car must not have are REMOVED, not hidden: the game shows a light component when its lights switch on, so
    # the kart, Brooklands and the F1 still lit every spotlight (user's review, 13 Nov 2026). refs "no_lights": groups
    # to drop besides "lamps" (Le Mans: signals; NASCAR: reverse)
    gone = set()
    if c.get("lamps") in ("none", "brake"):
        gone |= set(LIGHT_COMPS)
        if c["lamps"] == "none": gone |= {"TaliLight_01_GEN_VARIABLE", "TaliLight_02_GEN_VARIABLE"}
    for g in c.get("no_lights") or []:
        gone |= set(LIGHT_GROUPS[g])
    out += [["remove-scs-node", "--name", e.replace("_GEN_VARIABLE", "")] for e in sorted(gone)]
    # a car without turn signals: the base's tail lights are TailLightType Left/RightBlinker, so the brake lights flashed (26 Dec 2026)
    if "signals" in (c.get("no_lights") or []) or c.get("lamps") == "brake":
        out += [["set-component-props", "--export", t, "--enum", "TailLightType=None"]
                for t in ("TaliLight_01_GEN_VARIABLE", "TaliLight_02_GEN_VARIABLE") if t not in gone]
    # 0.7.21's Stinger brings windshield wipers (WiperDefinition on its defaults) and every kit car on it inherits them: a race car
    # has none, and the blades are baked for the Stinger's own glass (20-80 cm off the LMP's and the Biceps'). The definition also
    # turns body slot 10 to rain glass, which on our bodies is Seat_01 (user, 26 Dec 2026). FITTED_WIPERS carry their own.
    if c.get("base", "2") == "2" or car in FITTED_WIPERS:
        out.append(wiper_op(car))
    return out


def mirror_assets(i): return [g["mesh"] for g in (i.get("mirror_glass_l"), i.get("mirror_glass_r")) if g and g.get("mesh")]


def mirror_ops(i):
    """Side mirrors (user's review 13 Nov 2026): the car keeps its own mirror; kit.py measured each glass (mirror_glass_l/r:
    centre 3 mm proud, normal, width/height cm) and the game's reflecting quad (Stinger's SideMirror, 17.79 x 11.61 cm, its
    mirror side facing local -X) goes onto it: turned so -X is the glass normal, scaled to the glass. No glass found: hidden.
    The room mirror: kit's cut position, then cabin_ops moves it under the windshield header."""
    out = []
    if i.get("mirror_room"):
        out.append(["set-component-props", "--export", "RoomMirror_GEN_VARIABLE", "--vec", "RelativeLocation=" + v(*i["mirror_room"])])
    for side, comp in (("l", "LeftSideMirror_GEN_VARIABLE"), ("r", "RightSideMirror_GEN_VARIABLE")):
        g = i.get("mirror_glass_" + side)
        if g:
            F = [-c for c in g["n"]]
            yaw, pitch = math.degrees(math.atan2(F[1], F[0])), math.degrees(math.asin(max(-1.0, min(1.0, F[2]))))
            out += [["set-component-props", "--export", comp, "--bool", "bHiddenInGame=0,bVisible=1"],
                    ["set-component-props", "--export", comp, "--vec",
                     f"RelativeLocation={v(*g['c'])},RelativeScale3D={v(1, 1, 1) if g.get('mesh') else v(1, round(g['w'] / 17.79, 3), round(g['h'] / 11.61, 3))}",
                     "--rotator", f"RelativeRotation={round(pitch, 2):g}:{round(yaw, 2):g}:0"]]
            if g.get("mesh"):     # 26 Dec 2026: the glass is cut to the housing's own opening (audit30/edit30.py), 5-10 mm inside its rim
                out.append(["set-component-props", "--export", comp, "--object", "StaticMesh=" + g["mesh"], "--float", f"MirrorSize={g['size']:g}"])
        else:
            out.append(["set-component-props", "--export", comp, "--bool", "bHiddenInGame=1,bVisible=0"])
    return out


CAR_SOCKETS = os.path.join(SCRATCH, "car_sockets.json")
# The user's socket template (8 Nov 2026): DC_ sockets on every car body, seeded from our guesses, edited by hand in the
# static mesh editor, read back here. Lamp names keep the user's spelling (*_Tail_N for every lamp). _1 = left (UE -Y).
LAMP_SOCKETS = {"HeadLight_Left": "DC_HeadLight_Tail_1", "HeadLight_Right": "DC_HeadLight_Tail_2",
                "Blinker_FrontLeft": "DC_LeftIndicatorLight_Tail_1", "Blinker_FrontRight": "DC_RightIndicatorLight_Tail_1",
                "Tail_Left": "DC_BrakeLight_Tail_1", "Tail_Right": "DC_BrakeLight_Tail_2", "Reverse": "DC_ReverseLight_Tail_1"}
WHEEL_SOCKETS = {"wheel_fl": "DC_Wheel_1", "wheel_fr": "DC_Wheel_2", "wheel_rl": "DC_Wheel_3", "wheel_rr": "DC_Wheel_4"}


def panel_ops(car):
    """[(component, [x, y, z])] of the control panels the refs rig places (UE cm, body mesh = vehicle origin)."""
    out = []
    for op in (CARS.get(car, {}).get("rig") or {}).get("ops", []):
        if op[0] == "set-component-props" and "Panel" in op[2] and "--vec" in op:
            for kv in op[op.index("--vec") + 1].split(","):
                if kv.startswith("RelativeLocation="): out.append((op[2], [float(a) for a in kv.split("=")[1].split(":")]))
    return out


def panel_socket(n):
    """DC_ControlPanel, DC_ControlPanel_2, ... (user 8 Nov 2026: "a specific socket for a control panel")."""
    return "DC_ControlPanel" if n == 0 else f"DC_ControlPanel_{n + 1}"


def dc_guesses(car, i):
    """Seed positions (UE cm) for the car socket template, from what the build guesses today."""
    sx, sy, sz = i["seat_driver"]; bmax = i["body_max"]; sc = i["steering"]["centre"]
    g = {"DC_Driver_Bum": [sx, sy, sz], "DC_Driver_Neck": [sx - 8, sy, sz + 62],
         "DC_Driver_Knee": [sx + 45, sy - 12, sz + 12], "DC_Driver_Knee_2": [sx + 45, sy + 12, sz + 12],
         "DC_Driver_Foot": [sx + 85, sy, sz - 22],
         "DC_Driver_POV": [sx + SEAT_FROM_CUSHION[0] + CAMERA_FROM_SEAT[0], sy, sz + SEAT_FROM_CUSHION[1] + CAMERA_FROM_SEAT[1]],
         "DC_Passenger_1_Bum": [sx, -sy, sz], "DC_Dashboard": [sc[0] + 25, 0.0, sc[2] + 5],
         "DC_InteriorLight": [sx + 20, 0.0, bmax[2] - 15], "DC_RearViewMirror": [sc[0] + 35, 0.0, sc[2] + 55]}
    for key, name in WHEEL_SOCKETS.items():
        if i["wheels"].get(key): g[name] = i["wheels"][key][:3]
    for n, (x, y, z) in enumerate(i.get("wheels_extra", []), 5): g[f"DC_Wheel_{n}"] = [x, y, z]
    for key, name in LAMP_SOCKETS.items():
        if i["lights"].get(key): g[name] = list(i["lights"][key])
    if i["lights"].get("Tail_Left"): g["DC_LeftIndicatorLight_Tail_2"] = list(i["lights"]["Tail_Left"])
    if i["lights"].get("Tail_Right"): g["DC_RightIndicatorLight_Tail_2"] = list(i["lights"]["Tail_Right"])
    for s_, n in (("Left", 1), ("Right", 2)):
        hb = i.get("highbeam", {}).get(f"HeadLight_{s_}") or i["lights"].get(f"HeadLight_{s_}")
        if hb: g[f"DC_HighBeamLight_Tail_{n}"] = list(hb)
    for n, (_, loc) in enumerate(panel_ops(car)): g[panel_socket(n)] = loc
    out = {k: [round(c, 1) for c in v_] for k, v_ in g.items()}
    for k, (loc, rot) in utility_ops(car).items(): out[f"DC_Utility_{k}"] = {"loc": loc, "rot": rot}
    return out


def utility_ops(car):
    """{slot number: ([x, y, z], [pitch, yaw, roll])} the refs rig's vehicle-utility-slot op places (UE cm)."""
    out = {}
    for op in (CARS.get(car, {}).get("rig") or {}).get("ops", []):
        if op[0] == "vehicle-utility-slot":
            for spec in op[op.index("--add") + 1].split(";"):
                name, loc, *rot = spec.split(":")
                out[int(name[len("Utility"):])] = ([float(a) for a in loc.split(",")], [float(a) for a in (rot[0] if rot else "0,0,0").split(",")])
    return out


def utility_spec(slots):
    """vehicle-utility-slot --add string from {n: (loc, rot)}."""
    return ";".join(f"Utility{n}:{','.join(f'{a:g}' for a in loc)}:{','.join(f'{a:g}' for a in rot)}" for n, (loc, rot) in sorted(slots.items()))


def apply_sockets(car, i):
    """The user's sockets win over our guesses: seat, camera, passenger, lamps and wheel hubs."""
    try: socks = json.load(open(CAR_SOCKETS)).get(car, {})
    except (OSError, ValueError): return i
    loc = lambda n: socks[n]["loc"] if n in socks else None
    if loc("DC_Driver_Bum"): i["seat_driver"] = loc("DC_Driver_Bum")
    if loc("DC_Driver_POV"): i["pov"] = loc("DC_Driver_POV")
    if loc("DC_Passenger_1_Bum"): i["seat_passenger"] = loc("DC_Passenger_1_Bum")
    # rear seats (13 Nov 2026 seat pass): DC_Passenger_2_Bum / _3_Bum place PassengerSeat2 / 3
    i["seat_rear"] = {n: loc(f"DC_Passenger_{n}_Bum") for n in (2, 3) if loc(f"DC_Passenger_{n}_Bum")}
    lights = dict(i["lights"])
    # the lamp sockets were seeded from early guesses and never moved with the kit's measurements; the measured lamp
    # (kit.py: the lit faces' centre pushed out past the lens) wins (user's review 13 Nov 2026: every light "in front of the
    # targeted part"; Grand Tourer's reverse light sat on the roof). A socket only fills a lamp the kit did not find, and
    # never the reverse light: with no reverse lamp light_ops puts the reverse lights in the tail lamps.
    for key, name in LAMP_SOCKETS.items():
        if loc(name) and not lights.get(key) and key != "Reverse": lights[key] = loc(name)
    i["lights"] = lights
    wheels = dict(i["wheels"])
    for key, name in WHEEL_SOCKETS.items():
        if loc(name) and wheels.get(key): wheels[key] = [*loc(name), *wheels[key][3:]]
    i["wheels"] = wheels
    i["panels"] = {n: loc(n) for n in socks if n.startswith("DC_ControlPanel")}
    # DC_Utility_N (user 8 Nov 2026: "standardised utility sockets I can place"): one utility slot per socket, at the
    # socket's location and rotation. A socket the user adds in the editor makes a new slot (Utility0..9 exist).
    i["utility_socks"] = {int(n[len("DC_Utility_"):]): (socks[n]["loc"], socks[n]["rot"]) for n in socks
                          if n.startswith("DC_Utility_") and n[len("DC_Utility_"):].isdigit() and int(n[len("DC_Utility_"):]) <= 9}
    # refs "seat_adj" {driver|passenger|rear: [dx, dy, dz]} cm (user's review 13 Nov 2026: "seating too low", "driver too
    # inside the seat", "sitting in the steering wheel"): on top of the sockets; the driver's camera moves with the driver
    adj = (CARS.get(car) or {}).get("seat_adj") or {}
    add = lambda p, d: [round(a + b, 1) for a, b in zip(p, d)]
    if adj.get("driver"):
        i["seat_driver"] = add(i["seat_driver"], adj["driver"])
        if i.get("pov"): i["pov"] = add(i["pov"], adj["driver"])
    if adj.get("passenger") and i.get("seat_passenger"): i["seat_passenger"] = add(i["seat_passenger"], adj["passenger"])
    if adj.get("rear"): i["seat_rear"] = {n: add(p, adj["rear"]) for n, p in (i.get("seat_rear") or {}).items()}
    return workbench_seats(car, i)


def workbench_seats(car, i):
    """Car mode of the Vehicle Workbench (25 Dec 2026): a SAVED workbench/vehicles/<car>.json wins for the seats and the
    driver's eye -- what the user placed there, absolute (after sockets and refs seat_adj). Unsaved cars build as before."""
    p = os.path.join(HERE, "workbench", "vehicles", f"{car}.json")
    try: doc = json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError): return i
    if doc.get("kind") == "boat": return i
    for s in doc.get("seats") or []:
        n, bum = s.get("name", ""), s.get("bum")
        if not bum: continue
        if n == "driver":
            i["seat_driver"] = list(bum)
            if s.get("pov"): i["pov"] = list(s["pov"])
        elif n == "passenger_1": i["seat_passenger"] = list(bum)
        elif n.startswith("passenger_") and n[len("passenger_"):].isdigit():
            i.setdefault("seat_rear", {})[int(n[len("passenger_"):])] = list(bum)
    i["workbench"] = os.path.basename(p)
    return i


# cars built outside the kit (their entries are kept, not regenerated): socket -> the component it places
KEPT_SOCKETS = {"C0100_Biceps": "Biceps"}
_KEPT_MAP = {"DC_Driver_POV": "CockpitCamera", "DC_HeadLight_Tail_1": "HeadLight_Left_GEN_VARIABLE",
             "DC_HeadLight_Tail_2": "HeadLight_Right_GEN_VARIABLE", "DC_LeftIndicatorLight_Tail_1": "BlinkerLight_02_GEN_VARIABLE",
             "DC_RightIndicatorLight_Tail_1": "BlinkerLight_01_GEN_VARIABLE", "DC_BrakeLight_Tail_1": "TaliLight_01_GEN_VARIABLE",
             "DC_BrakeLight_Tail_2": "TaliLight_02_GEN_VARIABLE", "DC_ReverseLight_Tail_1": "ReverseLight_01_GEN_VARIABLE",
             "DC_Wheel_1": "Wheel1", "DC_Wheel_2": "Wheel0", "DC_Wheel_3": "Wheel3", "DC_Wheel_4": "Wheel2"}


def patch_kept(entry):
    """A kept entry (Biceps' hand-tuned numbers) follows its DC_ sockets once they exist."""
    chain = next((m["ops"] for m in entry["modifications"] if m["type"] == "injector_ops"), None)
    car = KEPT_SOCKETS.get(entry["new_id"])
    if entry["base"] == "2" and chain is not None:                                          # as bare_ops
        chain[:] = [o for o in chain if o[1:3] != ["--owns", "WiperDefinition"]] + [wiper_op(car)]
        ship = next(m for m in entry["modifications"] if m["type"] == "ship_assets")["assets"]
        if car in FITTED_WIPERS: ship += [a for a in wiper_assets(car) if a not in ship]
    try: socks = json.load(open(CAR_SOCKETS)).get(car, {}) if car else {}
    except (OSError, ValueError): socks = {}
    if not socks: return entry
    prev = entry.pop("_kept_final", [])                         # last run's KEPT_FINAL ops go first: shifts never stack
    for m in entry["modifications"]:
        if m["type"] == "injector_ops": m["ops"] = [o for o in m["ops"] if o not in prev]
    want = {comp: socks[n]["loc"] for n, comp in _KEPT_MAP.items() if n in socks}
    if "DC_Driver_Bum" in socks:
        bx, by, bz = socks["DC_Driver_Bum"]["loc"]
        want["DriverSeat_GEN_VARIABLE"] = [round(bx + SEAT_FROM_CUSHION[0], 1), by, round(bz + SEAT_FROM_CUSHION[1], 1)]
    if "DC_Passenger_1_Bum" in socks:
        px, py, pz = socks["DC_Passenger_1_Bum"]["loc"]
        want["PassengerSeat1_GEN_VARIABLE"] = [round(px + SEAT_FROM_CUSHION[0], 1), py, round(pz + SEAT_FROM_CUSHION[1], 1)]
    for m in entry["modifications"]:
        if m["type"] != "injector_ops": continue
        for o in m["ops"]:
            if o[0] == "set-component-props" and len(o) > 4 and o[2] in want and "--vec" in o:
                k = o.index("--vec") + 1
                o[k] = ",".join("RelativeLocation=" + v(*want[o[2]]) if part.startswith("RelativeLocation=") else part
                                for part in o[k].split(","))
    # the user's review (13 Nov 2026) on Biceps: everyone sits 3 cm higher, it rides 2 cm lower (the wheels' mounts go up 2),
    # the rear-view mirror hangs from the windshield frame (cabin.py: glass top 152 at x 52), and no interior light ("only with
    # the hardtop ... if you cannot make it dependent on that, fully drop it"). Appended last, so they win; never doubled.
    fin = KEPT_FINAL.get(car)
    if fin:
        chains = [m for m in entry["modifications"] if m["type"] == "injector_ops"]
        loc = {}
        for m in chains:
            for o in m["ops"]:
                if o[0] == "set-component-props" and len(o) > 4 and "--vec" in o:
                    for part in o[o.index("--vec") + 1].split(","):
                        if part.startswith("RelativeLocation="): loc[o[2]] = [float(t) for t in part[len("RelativeLocation="):].split(":")]
        adds = []
        for comp, d in fin.get("shift", {}).items():
            if comp in loc: adds.append(["set-component-props", "--export", comp, "--vec", "RelativeLocation=" + v(*[round(a + b, 2) for a, b in zip(loc[comp], d)])])
        for comp, p in fin.get("at", {}).items():
            adds.append(["set-component-props", "--export", comp, "--vec", "RelativeLocation=" + v(*p)])
        adds += [["remove-scs-node", "--name", n] for n in fin.get("remove", [])]
        if fin.get("mirror_kit"):     # side mirrors on the car's own glass, as mirror_ops does for kit cars (review, 14 Nov)
            ki = json.load(open(os.path.join(KIT, fin["mirror_kit"], "info.json")))
            adds += [o for o in mirror_ops({k: ki[k] for k in ("mirror_glass_l", "mirror_glass_r") if k in ki}) if "RoomMirror" not in o[2]]
            ship = next(m for m in entry["modifications"] if m["type"] == "ship_assets")["assets"]
            ship += [p for p in mirror_assets(ki) if p not in ship]
            if ki.get("pipe_soot"):   # 26 Dec 2026: dark cups inside its two pipes, an own mesh (this body is never re-imported)
                adds += [["vehicle-mesh-component", "--name", "PipeSoot", "--mesh", ki["pipe_soot"], "--parent", "Mesh", "--loc", "0,0,0", "--rot", "0,0,0",
                          "--sample", "UnHookLever_GEN_VARIABLE", "--sample-from", "{vanilla}/Cars/Models/Golima/Golima_Semi.uasset"],
                         ["set-collision", "--export", "PipeSoot_GEN_VARIABLE", "--enabled", "NoCollision", "--profile", "NoCollision"]]
                ship = next(m for m in entry["modifications"] if m["type"] == "ship_assets")["assets"]
                ship += [p for p in (ki["pipe_soot"], "/Game/DC/Materials/M_DC_DashSoot") if p not in ship]
        last = chains[-1]
        last["ops"] = [o for o in last["ops"] if o not in adds and not (o[0] == "remove-scs-node" and o[2] in fin.get("remove", []))] + adds
        entry["_kept_final"] = copy.deepcopy(adds)
    return entry


KEPT_FINAL = {"Biceps": {
    "shift": {"DriverSeat_GEN_VARIABLE": [0, 0, 3], "CockpitCamera": [0, 0, 3], "Wheel0": [0, 0, 2], "Wheel1": [0, 0, 2], "Wheel2": [0, 0, 2], "Wheel3": [0, 0, 2]},
    "at": {"PassengerSeat1_GEN_VARIABLE": [16.0, 46.6, 56.0], "PassengerSeat2_GEN_VARIABLE": [-71.2, 40.7, 56.5],
           "PassengerSeat3_GEN_VARIABLE": [-71.2, -40.7, 56.5], "RoomMirror_GEN_VARIABLE": [48.4, 0.0, 148.0],
           "FrontDomeLightSlot_GEN_VARIABLE": [50.0, 0.0, 67.1]},      # 26 Dec 2026: no roof, so a courtesy lamp flush under the dash
    "remove": ["CabinDomeLightSlot"], "mirror_kit": "SK_Veh_Preset_Muscle_01"}}


# cm the wheel comes out along its column, toward the driver: these two turned through the display / the column shifter
# (dc_work/steer_1226/clear.py measures every car, 26 Dec 2026)
WHEEL_BACK = {"VortexFormula": 3, "CrewHauler": 5.5, "CrimsonBolt": 3.5, "BlazeCoupe": 4, "DrakeGTS": 2, "CrimsonStrike": 2, "AzureEdge": 3, "CobaltBlade": 4, "OnyxRacer": 5}


def cockpit_ops(i):
    sx, sy, sz = i["seat_driver"]
    seat = (round(sx + SEAT_FROM_CUSHION[0], 1), sy, round(sz + SEAT_FROM_CUSHION[1], 1))
    cam = tuple(i["pov"]) if i.get("pov") else (round(seat[0] + CAMERA_FROM_SEAT[0], 1), sy, round(seat[2] + CAMERA_FROM_SEAT[1], 1))
    px, py, pz = i.get("seat_passenger") or (sx, -sy, sz)
    pseat = (round(px + SEAT_FROM_CUSHION[0], 1), py, round(pz + SEAT_FROM_CUSHION[1], 1))
    return [["set-component-props", "--export", "DriverSeat_GEN_VARIABLE", "--vec", "RelativeLocation=" + v(*seat)],
            ["set-component-props", "--export", "PassengerSeat1_GEN_VARIABLE", "--vec",
             "RelativeLocation=" + v(*pseat)],
            ["set-component-props", "--export", "CockpitCamera", "--vec", "RelativeLocation=" + v(*cam)],
            *[["set-component-props", "--export", f"PassengerSeat{n}_GEN_VARIABLE", "--vec",
               "RelativeLocation=" + v(round(b[0] + SEAT_FROM_CUSHION[0], 1), b[1], round(b[2] + SEAT_FROM_CUSHION[1], 1))]
              for n, b in sorted(i.get("seat_rear", {}).items())],
            ["set-component-props", "--export", "SteeringWheel", "--vec", "RelativeLocation=0:0:0"],
            ["set-component-props", "--export", "Dashboard", "--vec", "DashboardMeshLocation=" + DASHBOARD]]


SEAT_FIX = os.path.join(SCRATCH, "seat_fix.json")


def seat_fix_ops(car):
    """dc_work/seat_fix.json (the seat audit, 11 Nov 2026): rear seats the base left where the base had them."""
    fx = (json.load(open(SEAT_FIX)) if os.path.exists(SEAT_FIX) else {}).get(car, {})
    return ([["set-component-props", "--export", s if s == "CockpitCamera" else f"{s}_GEN_VARIABLE", "--vec", "RelativeLocation=" + v(*p[:3]) + (",RelativeScale3D=" + v(*p[3:] * 3) if len(p) > 3 else "")]
             for s, p in fx.get("move", {}).items()]
            + [["remove-scs-node", "--name", s] for s in fx.get("remove", [])]
            # single-seaters (user's review 13 Nov: "a seat interaction even though there is no seat"): the base's passenger
            # interaction sphere stays when the seat goes; parked 50 m under the car as the bikes do
            + ([["set-component-props", "--export", "PassengerSeatInteractionSphere", "--vec", "RelativeLocation=-84.5:0:-5000"]]
               if "PassengerSeat1" in fx.get("remove", []) else []))


def sockets(i):
    sc, tilt = i["steering"]["centre"], i["steering"]["tilt_deg"]
    # the car's own wheel mesh (kit.py SM_*_SteeringWheel, pivot at its centre) goes exactly where it was modelled;
    # the vanilla wheel it replaces needed Biceps' tuned offset
    off = (0, 0) if i.get("steering_wheel_mesh") else WHEEL_FROM_STEER
    out = {"SteeringWheel": ([round(sc[0] + off[0], 1), sc[1], round(sc[2] + off[1], 1)], [tilt, 0, 0])}
    for k, loc in i["sockets"].items():
        out[k] = (loc, [0, 0, 0])
    if i.get("_tablet"):          # the dash's own frame for a centre tablet: the steering centre, unrotated
        out["DC_Dash"] = (list(sc), [0, 0, 0])
    if i.get("winch_socket"):     # refs "winch_socket" (UE cm): a front winch mount where the pack's own winch was
        out["Winch0"] = (i["winch_socket"], [0, 0, 0])
    if i.get("hook"):             # a trailer's kingpin: the base's Trailer component attaches to the body's "Hook"
        out["Hook"] = (i["hook"], [0, 0, 0])
    bmin, bmax = i["body_min"], i["body_max"]
    half_w = (bmax[1] - bmin[1]) / 2
    out["Exhaust_Left"] = ([bmin[0] + 4, -round(half_w * 0.45, 1), bmin[2] + 14], [0, 180, 0])
    out["Exhaust_Right"] = ([bmin[0] + 4, round(half_w * 0.45, 1), bmin[2] + 14], [0, 180, 0])
    if i.get("exhaust_at"):       # refs: the car's real pipe mouths, UE cm + yaw. The game smokes at EVERY body socket named Exhaust* (26 Dec 2026)
        del out["Exhaust_Left"], out["Exhaust_Right"]
        for side, e in zip(("Left", "Right", "Left2", "Right2"), i["exhaust_at"], strict=False):
            a = math.radians(e[3]); out["Exhaust_" + side] = ([round(e[0] - 4 * math.cos(a), 2), round(e[1] - 4 * math.sin(a), 2), e[2]], [0, e[3], 0])   # 4 cm inside the mouth (user, 26 Dec 2026)
    return out


POPUP_JOB = os.path.join(os.path.dirname(JOB), "popup_job.json")
TRIM_LPR = "/Game/Cars/Materials/Body/MI_TexturedBody_Sketchfab_LPCars"


def popup_assets(car):
    """What a pop-up car ships: the rig's skeletal mesh, skeleton and LightOn animation (factory popup.py)."""
    d = f"/Game/DC/Vehicles/{car}/Popup"
    return [f"{d}/SK_{car}_Popup", f"{d}/SK_{car}_Popup_Skeleton", f"{d}/SK_{car}_Popup_Anim"]


def popup_job():
    job = []
    for car in CARS:
        k = os.path.join(KIT, f"{frame_of(car)}_{preset_of(car)}", "popup")
        f = os.path.join(k, f"SK_{frame_of(car)}_{preset_of(car)}_Popup.fbx")
        if os.path.exists(f):
            job.append({"car": car, "fbx": f, "trim": f"/Game/DC/Vehicles/{car}/MI_{car}_Livery" if car in LIVERY else TRIM_LPR})
    json.dump(job, open(POPUP_JOB, "w"), indent=1)
    print("  popup job:", [j["car"] for j in job])


def _tablets():
    """cars whose dash is pinned to the body's DC_Dash socket: the tablet cars, and car_dash.json "pin" entries
    (dials set into the car's own pods, given in body space; 13 Nov 2026)"""
    p = os.path.join(SCRATCH, "dash_facts", "tablet.json")
    pins = {k for k, v in (json.load(open(CAR_DASH)) if os.path.exists(CAR_DASH) else {}).items() if isinstance(v, dict) and (v.get("pin") or v.get("tablet"))}          # a tablet pins the dash too (apply_car_dash): without the socket Harbor Sport's whole dash hung at the car's origin
    return {k for k in (json.load(open(p)) if os.path.exists(p) else {}) if not k.startswith("_")} | pins


def ue_job():
    import biceps_parts
    job = []
    tabs = _tablets()
    for car in CARS:
        fr = frame_of(car)
        parts = [(biceps_parts.part_file(car, s, p), f"SM_{car}_{s}_{p}") for s, p in biceps_parts.kit_parts(car=car)]
        job.append({"car": car, "pack": info(car)["pack"], "dest": f"/Game/DC/Vehicles/{car}", "body_name": f"SM_{car}_Body",
                    "body_fbx": os.path.join(KIT, f"{fr}_{preset_of(car)}", f"SM_{fr}_{preset_of(car)}_Body.fbx"),
                    "sockets": sockets(dict(info(car), _tablet=car in tabs)), "dc_sockets": dc_guesses(car, info(car)), "parts": parts,
                    # 28 Dec 2026: pipe mouths on a part (refs part_sockets, [x, y, z, yaw]): the game reads only the body's, the plugin (exhaust_follow.hpp) these
                    "part_sockets": {f"SM_{car}_{n}": {f"ExhaustPart_{j + 1}": [[round(x - 4 * math.cos(math.radians(yaw)), 2), round(y - 4 * math.sin(math.radians(yaw)), 2), z], [0, yaw, 0]]
                                                       for j, (x, y, z, yaw) in enumerate(q)} for n, q in (CARS[car].get("part_sockets") or {}).items()},
                    # a pickup's tailgate: its own mesh, hinged by the DoorHinge_Tailgate socket ON it (vanilla Dabo)
                    "extra": ([{"fbx": os.path.join(KIT, f"{fr}_{preset_of(car)}", f"SM_{fr}_{preset_of(car)}_SteeringWheel.fbx"),
                                "name": f"SM_{car}_SteeringWheel"}] if info(car).get("steering_wheel_mesh") else [])
                             + ([{"fbx": os.path.join(KIT, f"{fr}_{preset_of(car)}", f"SM_{fr}_{preset_of(car)}_Tailgate.fbx"),
                               "name": f"SM_{car}_Tailgate", "collision": "parts",
                               "sockets": {"DoorHinge_Tailgate": [tg["hinge"], tg["rot"]]}}] if (tg := info(car).get("tailgate")) else [])
                             # a van's doors (kit.py DOORS): each its own mesh with a DoorHinge_<name> socket (vanilla Tavan)
                             + [{"fbx": os.path.join(KIT, f"{fr}_{preset_of(car)}", f"SM_{fr}_{preset_of(car)}_{n}.fbx"),
                                 "name": f"SM_{car}_{n}", "collision": "parts", "sockets": {f"DoorHinge_{n}": [d["hinge"], d["rot"]],
                                 # refs door "sockets" {name: [[x,y,z] cm UE, [p,y,r]]}: e.g. the rollback bed's Winch0, the
                                 # socket vanilla Kira's bed mesh carries (user 9 Nov 2026: winch at the cab end of the ramp)
                                 **next((x.get("sockets", {}) for x in CARS.get(car, {}).get("doors", []) if x.get("name") == n), {})}}
                                for n, d in info(car).get("doors", {}).items()]})
    job += moto_job()
    json.dump(job, open(JOB, "w"), indent=1)
    print("  job:", JOB, [(j["car"], len(j["parts"])) for j in job])


CAR_DASH = os.path.join(SCRATCH, "car_dash.json")
DASH_MATS = ["/Game/DC/Materials/M_DC_DashTrim", "/Game/DC/Materials/M_DC_DashChrome", "/Game/DC/Materials/M_DC_DashGlass"]
# digital: Zero's W_TachoWithDigitalSpeed2 (numbered dial + digital speed); Kuda's plain one read as "a counter on a
# screen" (user, 11 Nov 2026)
DASH_DONOR = {"car": "{vanilla}/Cars/Models/Muscle_01/Stinger.uasset", "truck": "{vanilla}/Cars/Models/Atlas/Atlas_6x4_Semi.uasset",
              "digital": "{vanilla}/Cars/Models/Bike/Zero/Zero.uasset"}
# the dash's screens, copied from vanilla dashboards: telltale strip (Ambi) and the MFD (Civo W_MFD_03, Atlas W_MFD_01,
# Pulse W_MFD_EV1)
DASH_UPPER = "{vanilla}/Cars/Models/Ambi/Ambi.uasset"
DASH_MFD = {"car": "{vanilla}/Cars/Models/Civo/Civo.uasset", "truck": "{vanilla}/Cars/Models/Atlas/Atlas_6x4_Semi.uasset",
            "ev": "{vanilla}/Cars/Models/Pulse/Pulse.uasset"}
DASH_TILT = 15     # degrees the cluster leans back (pitch); per car "tilt" in car_dash.json


def apply_car_dash(cfg):
    """A car with an entry in dc_work/car_dash.json gets its own cluster (factory/car_dash.py ->
    editor/import_car_dash.py): the Dashboard shows SM_<key>_Dash, with each gauge's range and needle set to the real
    car's. Re-applied every run, so a car's old dash ops never pile up."""
    spec = json.load(open(CAR_DASH)) if os.path.exists(CAR_DASH) else {}
    key_of = {c["new_id"]: k for k, c in CARS.items()} | KEPT_SOCKETS
    for e in cfg["vehicles"]:
        key = key_of.get(e["new_id"]); s = spec.get(key)
        if not s: continue
        mesh = f"/Game/DC/Vehicles/{key}/SM_{key}_Dash"
        themed = sorted({f"/Game/DC/Materials/M_DC_{n}" for n in [*(s.get("mats") or {}).values(), *(q["slot"] for q in s.get("solids", []))]} - set(DASH_MATS))     # 26 Dec 2026
        # every gauge from one known donor, so the dial style and ValueScale never depend on the base:
        # Stinger (tach x1000) for cars, Atlas (x100, prints 0-35) for trucks, Kuda's tach-with-digital-speed for screens
        want = sorted(s["gauges"]); kept = ",".join(want)
        analog = [g for g in want if not (s.get("digital") and g == "RPM")]
        donor = DASH_DONOR["truck" if s.get("kind") == "truck" else "car"]
        gauges = [["vehicle-gauges", "--export", "Dashboard", "--keep", "NONE"] + (["--donor", donor, "--from-donor", ",".join(analog)] if analog else [])]
        if s.get("digital") and "RPM" in want:
            gauges.append(["vehicle-gauges", "--export", "Dashboard", "--keep", ",".join(analog) or "NONE", "--donor", DASH_DONOR["digital"], "--from-donor", "RPM"])
        scr = s.get("screens", {})
        if "upper" in scr:
            gauges.append(["vehicle-gauges", "--export", "Dashboard", "--keep", kept or "NONE", "--copy-props", "UpperMFDWidgetClass", "--props-from", DASH_UPPER])
        if "mfd" in scr:
            gauges.append(["vehicle-gauges", "--export", "Dashboard", "--keep", kept or "NONE", "--copy-props", "MFDParams", "--props-from", DASH_MFD[s.get("mfd_widget", "car")]])
        last = ["vehicle-gauges", "--export", "Dashboard", "--keep", kept or "NONE"]
        if s.get("needle_scale"): last += ["--needle-scale", ",".join(f"{k}={v}" for k, v in s["needle_scale"].items())]
        if s.get("cfg"): last += ["--float", ",".join(f"{k}={v}" for k, v in s["cfg"].items())]
        # tipped back so the dials face the driver's eye over the wheel rim (user, 10 Nov 2026)
        ops = [["set-component-props", "--export", "Dashboard", "--object", f"DashboardMesh={mesh}",
                "--rotator", f"DashboardMeshRotation={-s.get('tilt', DASH_TILT)}:0:0"]] + gauges + [last]
        if s.get("loc"):    # car_dash "loc" [x, y, z] cm from the wheel: the car's own instrument face (Wedge Supercar, user's
            # review 13 Nov 2026: "dashboard not in the car's dash, instead too close to the wheel"; measured by ray)
            ops.append(["set-component-props", "--export", "Dashboard", "--vec", "DashboardMeshLocation=" + v(*s["loc"])])
        if s.get("pin") and not s.get("tablet"):     # dials in the car's own pods: the same pin, no map screen
            ops.append(["set-component-props", "--export", "Dashboard", "--fname", "DashboardAttachSocketName=DC_Dash"])
        if s.get("tablet"):      # a centre tablet: dash pinned to the body's DC_Dash socket; the Upper screen shows the map
            t = s["tablet"]
            ops.append(["set-component-props", "--export", "Dashboard", "--fname", "DashboardAttachSocketName=DC_Dash",
                        "--object", f"UpperMFDWidgetClass={t['widget']}@UMG.WidgetBlueprintGeneratedClass",
                        "--vec2", f"UpperMFDSize={t['size'][0]}:{t['size'][1]}"])
        inj = [m for m in e["modifications"] if m["type"] == "injector_ops"]
        home = next((m for m in inj if any("Dashboard" in o for o in m["ops"])), inj[0] if inj else None)
        for m in inj:      # ops go in once, into the chain that already edits the Dashboard
            m["ops"] = [o for o in m["ops"] if not (o[0] == "vehicle-gauges" or (o[0] == "set-component-props"
                        and "--object" in o and o[o.index("--object") + 1].startswith("DashboardMesh=")))] + (ops if m is home else [])
        for m in e["modifications"]:
            if m["type"] == "ship_assets":
                m["assets"] = [a for a in m["assets"] if a != mesh and a not in DASH_MATS + themed] + [mesh] + DASH_MATS + themed
        e["_dash"] = s.get("ref", key)


# reverse camera (13 Nov 2026, user via moretuning-d8): both components from a donor blueprint built by
# dc_work/editor/import_rearcam.py (cooked to dc_work/cook_rearcam). d8's plugin turns QX_RearCam's capture on and shows
# QX_RearCamScreen (over the tablet's map glass) in reverse gear. Re-applied every run.
REAR_CAM = {"SteelWedge", "StaticBolt", "CrimsonStrike"}
REAR_CAM_DONOR = os.path.join(SCRATCH, "cook_rearcam", "MTMapAddon", "Content", "DC", "RearCam", "BP_DC_RearCamDonor_{}.uasset")
REAR_CAM_ASSETS = ["/Game/DC/RearCam/M_DC_RearCam", "/Game/DC/RearCam/SM_DC_RearCamScreen"]


def apply_rear_cam(cfg):
    key_of = {c["new_id"]: k for k, c in CARS.items()}
    for e in cfg["vehicles"]:
        key = key_of.get(e["new_id"])
        if key not in REAR_CAM: continue
        mine = [f"/Game/DC/RearCam/RT_DC_RearCam_{key}", f"/Game/DC/RearCam/MI_DC_RearCam_{key}"] + REAR_CAM_ASSETS
        ops = [["vehicle-donor-component", "--donor", REAR_CAM_DONOR.format(key), "--donor-component", n, "--name", n]
               for n in ("QX_RearCam", "QX_RearCamScreen")]
        inj = [m for m in e["modifications"] if m["type"] == "injector_ops"]
        for m in inj:
            m["ops"] = [o for o in m["ops"] if not (o[0] == "vehicle-donor-component" and o[o.index("--name") + 1].startswith("QX_RearCam"))]
        inj[0]["ops"] += ops
        for m in e["modifications"]:
            if m["type"] == "ship_assets":
                m["assets"] = [a for a in m["assets"] if a not in mine] + mine


def apply_physics(cfg):
    for e in cfg["vehicles"]:
        if e["new_id"] not in PHYSICS or any(cc.get("truck") for cc in CARS.values() if cc["new_id"] == e["new_id"]):
            continue                      # a truck keeps its base's weight, gearbox and final drive
        op, drive = physics_ops(e["new_id"])
        # kit cars: NO mass override. It is what slams the front (dealer probe, 6 Nov 2026: the copy without it sat
        # level); it had crept back and the user saw it again on the Speedster and Zenki (8 Nov). The four hand-built
        # cars keep theirs (Biceps is the reference and sits right).
        if e["new_id"] not in {"C0100_Biceps", "C0101_Exotic", "C0102_Sedan", "C0104_SedanPolice"}: op = None
        car = PHYSICS[e["new_id"]]["kit"]
        if car in race_drive.SUSP:      # its true weight, with springs made for it (26 Dec 2026)
            com = race_drive.SUSP[car]["com"]
            op = ["set-body-mass", "--export", "Mesh", "--mass", str(race_springs(car, info(car))[1]), "--com", v(com[0], 0, com[1])]
        for m in e["modifications"]:
            if m["type"] == "injector_ops":
                m["ops"] = [o for o in m["ops"] if o[0] != "set-body-mass"] + ([op] if op else [])
            if m["type"] == "row_parts":
                m["parts"] = {**m["parts"], **drive}
        e["_physics"] = PHYSICS[e["new_id"]]["ref"]


# livery cars (factory import_livery.py): their own texture + MI on the Trim slot, shipped with the car
_LJ = os.path.join(os.path.dirname(KIT), "livery_job.json")
LIVERY = {c["car"] for c in json.load(open(_LJ))} if os.path.exists(_LJ) else set()
# the Paddock Hauler's new doors (26 Dec 2026) are configured only once its new meshes are in the editor project (import_livery.py
# makes the MI first): a boats build before that keeps the old door's angle, which would swing the old mesh into the trailer
if not os.path.exists(os.path.expanduser("~/Documents/Unreal Projects/MTMapAddon/Content/DC/Vehicles/PaddockHauler/MI_PaddockHauler_Livery.uasset")):
    LIVERY.discard("PaddockHauler")


_BASE_EXPORTS = {}


def fit_base(car, c, ops):
    """Drop component edits the base blueprint cannot take. One missing component aborts the whole
    injector chain and ships the bare base: Warden Pursuit went out as a stock Zydro because Zydro has no
    ReverseLight_02 (6 Nov 2026), Sedan Police before that over the doors."""
    # refs "base_bp": the blueprint when the row is named otherwise (row Kira_RollbackTow, blueprint Kira_Rollback)
    base = {"2": "Stinger"}.get(c.get("base", "2"), c.get("base_bp", c.get("base")))
    path = os.path.join(HERE, "vanilla_extract", "MotorTown", "Content", "Cars", "Models", c.get("folder", "Muscle_01"), base + ".uasset")
    if path not in _BASE_EXPORTS:
        import mt_paths
        out = subprocess.run([os.path.join(HERE, "MTBPInjector", "bin", "Release", "net8.0", "MTBPInjector.exe"), "inspect-export",
                              "--cell", path, "--mappings", str(mt_paths.MAPPINGS), "--limit", "9999"], capture_output=True, text=True).stdout
        _BASE_EXPORTS[path] = {l.split(": ", 1)[1].split(" (")[0] for l in out.splitlines() if l.startswith("=== Export ")}
        assert "Mesh" in _BASE_EXPORTS[path], f"cannot read {path}"
    have, keep = set(_BASE_EXPORTS[path]), []
    for o in ops:
        if o[0] in ("vehicle-donor-component", "vehicle-clone-component", "vehicle-mesh-component"):    # the chain adds these as it goes
            n = o[o.index("--name") + 1]
            have |= {n, n + "_GEN_VARIABLE"}
        if o[0] == "remove-scs-node" and o[o.index("--name") + 1] + "_GEN_VARIABLE" not in have:
            print(f"  {car}: base {base} has no {o[o.index('--name') + 1]}, removal skipped", file=sys.stderr)
        elif o[0] == "set-component-props" and "--export" in o and o[o.index("--export") + 1] not in have:
            print(f"  {car}: base {base} has no {o[o.index('--export') + 1]}, edit skipped", file=sys.stderr)
        else:
            keep.append(o)
    return keep


# Slam probe (user, 6 Nov night: "most of the cars are still slammed, their front stuck to the ground"): copies of
# one slammed car at the dealer, each changing ONE thing, to find in game which setting does it.
PROBE_CAR = "Razorback"
PROBES = [("B", "no mass override"), ("C", "Stinger springs"), ("D", "stiff springs")]
PROBE_IDS = [f"C05{n:02d}_RBProbe{t}" for n, (t, _) in enumerate(PROBES)]


def probe_entries(src):
    import copy
    mass, drive = physics_ops(src["new_id"])
    out = []
    for nid, (tag, label) in zip(PROBE_IDS, PROBES):
        e = copy.deepcopy(src); e["new_id"] = nid; e["display_name"] = f"Razorback {tag} ({label})"
        e["_"] = f"slam probe {tag}: {label}"
        for m in e["modifications"]:
            if m["type"] == "row_parts": m["parts"] = {**m["parts"], **drive}
            if m["type"] != "injector_ops": continue
            ops = [o for o in m["ops"] if o[0] != "set-body-mass"]
            if tag == "C":     # no SpringK/damping/SpringLength edits: the base Stinger's own suspension
                ops = [o for o in ops if not (o[0] == "set-component-props" and "--float" in o and o[o.index("--float") + 1].startswith("Spring"))]
            if tag == "D":     # every SpringK 2.5x: a quarter of the sag, same SpringLength
                ops = [o[:-1] + [",".join(f"{kv.split('=')[0]}={round(float(kv.split('=')[1]) * 2.5)}" if kv.startswith("SpringK=") else kv
                                          for kv in o[-1].split(","))] if "--float" in o and o[-1].startswith("SpringK=") else o for o in ops]
            if tag != "B": ops.append(mass)
            m["ops"] = ops
        out.append(e)
    return out


# Trucks (refs "truck": a vanilla semi base, user 7 Nov 2026 "the fifth wheel and everything"): the body is ours, the
# chassis behaviour is the base's. Atlas heavy tyres sit 53.56 cm up at scale 1.07: 50.06 per unit of scale.
TRUCK_MESH_R = 53.56 / 1.07
ATLAS_HOOK = (-60.91, 0.0, 120.0)        # Atlas 6x4_Semi_Frame's Hook_6x4 socket: the fifth wheel the hitch sits on


def truck_ops(car, i, c):
    """Wheels on the base's own suspension; Wheel4/5 (the base's second rear axle) placed directly, the base's sides
    kept (Wheel4 at -Y); the base's frame hidden and moved so its Hook_6x4 socket, and the fifth wheel, hitch and
    unhook lever hanging from it, land on OUR fifth wheel (refs "fifth_wheel", UE cm)."""
    rig = c.get("rig") or {}
    if rig.get("lift"):     # the body rides this much higher on the same wheels (the low-floor race trailer, user 7 Nov)
        i = dict(i, wheels={k: [w[0], w[1], round(w[2] - rig["lift"], 1), *w[3:]] for k, w in i["wheels"].items()})
    ops = [o for o in wheel_ops(i, None, None, arch_inset(car, c), mesh_r=rig.get("wheel_r", TRUCK_MESH_R)) if o[0] != "vehicle-add-wheel"]
    # refs "rig": the base's own body pieces our mesh replaces, hidden with no collision ("hide": the Kuda's bed,
    # sidewalls and box, a trailer's landing gear); the base's cargo volume on our deck ("cargo_comp", "cargo"
    # [cx, cy, cz, L, W, H] cm, "cargo_type"); a trailer couples by the body mesh's own "Hook" socket ("hook", sockets())
    for comp in rig.get("hide_only", []):    # no BodyInstance to switch off (a trailer's landing gear): hidden only
        ops.append(["set-component-props", "--export", comp, "--bool", "bVisible=0,bHiddenInGame=1"])
    for comp in rig.get("hide", []):
        ops.append(["set-component-props", "--export", comp, "--bool", "bVisible=0,bHiddenInGame=1",
                    "--fname", "BodyInstance.CollisionProfileName=NoCollision"])
    if rig.get("cargo"):
        cx, cy, cz, L, W, H = rig["cargo"]
        op = ["set-component-props", "--export", rig.get("cargo_comp", "MTVehicleCargoSpace_GEN_VARIABLE"), "--vec",
              f"RelativeLocation={v(cx, cy, cz)},RelativeScale3D={v(L / 100, W / 100, H / 100)}"]
        if rig.get("cargo_type"): op += ["--enum", f"CargoSpaceType={rig['cargo_type']}"]
        if rig.get("cargo_float"): op += ["--float", rig["cargo_float"]]          # a dump bed's DumpVolume
        ops.append(op)
    _, _, _, d, w = i["wheels"]["wheel_rl"]; k = round(d / 100, 3)
    extra = [rig["w45_at"]] if rig.get("w45_at") else i.get("wheels_extra", [])[:1]
    if not extra and rig.get("w45_at_front"):     # a 3-axle base under our 2-axle trailer: its third axle on our front one
        fx, fy, fz = i["wheels"]["wheel_fl"][:3]; extra = [[fx, fy, fz]]
    for x, y, z in extra:
        s4, s5 = rig.get("w45_sign", (-1, 1))     # which side the base keeps Wheel4 on (Atlas -Y, Jemusi +Y)
        for name, sign in (("Wheel4_GEN_VARIABLE", s4), ("Wheel5_GEN_VARIABLE", s5)):
            ops.append(["set-component-props", "--export", name, "--vec",
                        "RelativeLocation=" + v(x, round(sign * (outer_face(i, "wheel_rl", arch_inset(car, c)) - WHEEL_FACE * k), 1),
                                                round(z - d / 2 + TRUCK_MESH_R * k, 2)) + ",RelativeScale3D=" + v(k, k, k)])
    fw = c.get("fifth_wheel")
    if fw:
        # the frame carries 4700 kg of the Atlas and its collision: hidden and moved back it would leave an invisible
        # 1.7 m block behind the cab, so it collides with nothing and weighs nothing; its weight goes onto our body mesh
        # beside the Atlas's own 1200 kg, keeping the Atlas's low centre of mass (COMNudge Z -65)
        ops.append(["set-component-props", "--export", "6x4_Semi_GEN_VARIABLE", "--vec",
                    "RelativeLocation=" + v(*(round(a - b, 1) for a, b in zip(fw, rig.get("frame_hook", ATLAS_HOOK)))), "--bool", "bVisible=0,bHiddenInGame=1",
                    "--fname", "BodyInstance.CollisionProfileName=NoCollision", "--float", "BodyInstance.MassInKgOverride=1"])
        # refs rig "frame_hook": the base frame's own hook socket (Atlas 4x2: Hook_4x2 at -8), "body_mass" its weight here
        ops.append(["set-body-mass", "--export", "Mesh", "--mass", str(rig.get("body_mass", 5900))])
    # control panels follow their DC_ControlPanel socket when the user has moved it (rig ops are only the seed)
    moved = {comp: i.get("panels", {}).get(panel_socket(n)) for n, (comp, _) in enumerate(panel_ops(car))}
    def follow(op):
        p = moved.get(op[2]) if op[0] == "set-component-props" and "--vec" in op else None
        if not p: return op
        k = op.index("--vec") + 1
        return op[:k] + [",".join(f"RelativeLocation={':'.join(str(round(a, 1)) for a in p)}" if kv.startswith("RelativeLocation=")
                                  else kv for kv in op[k].split(","))] + op[k + 1:]
    us = {} if rig.get("no_utility") else i.get("utility_socks") or {}     # refs rig "no_utility": no cabinets (26 Dec 2026, user: they come as attachments now); the mesh may still carry DC_Utility sockets
    def follow_util(op):
        if op[0] != "vehicle-utility-slot" or not us: return op
        k = op.index("--add") + 1
        return op[:k] + [utility_spec({**utility_ops(car), **us})] + op[k + 1:]
    # refs "ladder_crane" (pumper, user 8 Nov 2026: "ladder crane: yes"): the ladder pieces kit.py cuts (refs "ladder_doors")
    # become physics bodies jointed like Crany's crane (refs "ladder_ops"); off, the ladder stays part of the body
    _lops = c.get("ladder_ops", []) if c.get("ladder_crane") else []
    out = [follow_util(follow(o)) for o in rig.get("ops", []) + _lops]
    if us and not utility_ops(car):     # sockets placed on a truck the refs give no slots
        out.append(["vehicle-utility-slot", "--parent", "Body", "--add", utility_spec(us)])
    return ops + out     # refs rig "ops": raw injector steps for this base (a camper's gear, panel, feet)


def drive(car, c):
    """awd / rwd / 4x4 from refs "drive", else the old rule: AWD cars always driven, utility vehicles Duro's 4 modes"""
    d = c.get("drive")
    if d: return d
    return "modes" if utility(car, c) else "awd" if c.get("awd") else "rwd"


def utility(car, c):
    """Pickups, SUVs and off-roaders: the vehicles that get Duro's selectable drive."""
    return bool(c.get("offroad")) or any(k in frame_of(car).lower() for k in ("pickup", "suv", "offroad"))


def vehicles():
    import biceps_parts
    import car_fixes
    cfg = json.load(open(CONFIG, encoding="utf-8")); car_fixes.strip(cfg)
    old = {e["new_id"]: e for e in cfg["vehicles"]}
    keep = [patch_kept(e) for e in cfg["vehicles"] if e["new_id"] not in {c["new_id"] for c in CARS.values()} | biceps_parts.DROPPED]
    table = keep[0]["table"]
    for car, c in CARS.items():
        i = apply_sockets(car, info(car))      # the user's DC_ sockets win over our guesses
        if c.get("side_mirrors"):              # refs [[left xyz], [right xyz]] UE cm: mirrors the pack never modelled (Lumen LMP, 13 Nov)
            i = dict(i, mirror_l=c["side_mirrors"][0], mirror_r=c["side_mirrors"][1])
        # refs door "vanilla_mesh": the cut only opens the body; the base's own door mesh (with its handles) stays in the
        # component and none of ours ships (box van, user 8 Nov 2026: "the doors you put before, on the outer part")
        _vd = {d["name"] for d in c.get("doors", []) if d.get("vanilla_mesh")}
        if _vd: i = dict(i, doors={n: d for n, d in i.get("doors", {}).items() if n not in _vd})
        _pc = {d["name"] for d in c.get("doors", []) if d.get("piece")}     # a crane piece: shipped, placed by ladder_ops
        parts = biceps_parts.kit_parts(car=car)
        ops = (c.get("pre_ops", [])
               + [["set-component-props", "--export", "Mesh", "--object", f"StaticMesh=/Game/DC/Vehicles/{car}/SM_{car}_Body"]]
               + (truck_ops(car, i, c) if c.get("truck") else race_ops(car, i, arch_inset(car, c)) if car in race_drive.SUSP else
                  wheel_ops(i, PHYSICS.get(c["new_id"]), ride(car, i, c.get("offroad", False)) if car in biceps_parts.SINGLES else None, arch_inset(car, c),
                            adj=tuple(c.get("ride_adj") or (0.0, 0.0)), stiff=STIFF.get(arch_kind(car, c), 1.0)))
               # a truck base's or the Zydro police car's tail lamps carry no TailLightType to edit: that step failed their whole chain
               + [o for o in light_ops(i) if not ((c.get("truck") or c.get("base", "2") != "2") and "--enum" in o)]
               + (engine_ops(i, c.get("engine_pos")) if c.get("base", "2") == "2" else [])
               + [["set-component-props", "--export", e, "--bool", "bHiddenInGame=1,bVisible=0"]
                  for e in ("LeftDoor_GEN_VARIABLE", "RightDoor_GEN_VARIABLE") if c.get("base", "2") == "2"]   # Zydro has no doors: the op failed and the police car shipped as a vanilla Zydro
               + mirror_ops(i) + cabin_ops(car, c) + bare_ops(car, c)
               + cockpit_ops(i)
               + ([["set-component-props", "--export", "SteeringWheel", "--vec", f"RelativeLocation={-WHEEL_BACK[car]}:0:0"]] if car in WHEEL_BACK else [])
               + seat_fix_ops(car)
               + ([["copy-cdo-prop", "--donor", "{vanilla}/Cars/Models/Pulse/Pulse.uasset", "--prop", "FuelTankCapacityInLiter"],
                   ["set-component-props", "--owns", "FuelTankCapacityInLiter", "--float",
                    f"FuelTankCapacityInLiter={c['ev'].get('battery', 60)}"]] if c.get("ev") else [])
               # the car's own steering wheel, cut from its model (user 11 Nov 2026: the model's AND the game's showed)
               + ([["set-component-props", "--export", "SteeringWheel", "--object",
                    f"StaticMesh=/Game/DC/Vehicles/{car}/SM_{car}_SteeringWheel"]] if i.get("steering_wheel_mesh") else [])
               + tailgate_ops(car, dict(i, doors={n: d for n, d in i.get("doors", {}).items() if n not in _pc}))
               + [o for m in old.get(c["new_id"], {}).get("modifications", []) if m["type"] == "injector_ops"
                  for o in m["ops"] if o[0] == "add-color-slot" and o[o.index("--from") + 1] == "Body_0"]
               + ([["add-color-slot", "--from", c["slot_from"], "--add", c["colors"]]] if c.get("colors") else [])
               # the real car's factory colour on both channels: Stinger's own two defaults read as a
               # random two-tone on every kit car (user, 6 Nov 2026)
               + ([["add-color-slot", "--from", c.get("slot_from", "Body_1"), "--add", "Body_0=Body={0}:{1}:{2};Body_1=Accent={3}:{4}:{5}".format(*c["paint"], *(c.get("accent") or c["paint"]))]]
                  if c.get("paint") and not c.get("colors") else [])
               + [["add-color-slot", "--from", c.get("slot_from", "Body_1"), "--add",
                   "Seat_01=Front Seats=45:45:48;Seat_02=Rear Seats=45:45:48;Dashboard_01=Dashboard=40:40:42;"
                   "WindowTrim_01=Window Trim=180:182:186"]]
               + paint_only_ops(car, c)
               # refs "storage" (user's review 13 Nov: Trail Wagon's tailgate as a small storage box): a utility slot in the
               # cargo area, the crate (biceps_parts CAR_STORAGE) factory-fitted below in row_parts
               + ([["vehicle-utility-slot", "--parent", "Mesh", "--add", "{0}:{1}:{2}".format(
                    c["storage"]["slot"], ",".join(f"{a:g}" for a in c["storage"]["at"]), ",".join(f"{a:g}" for a in c["storage"]["rot"]))]]
                  if c.get("storage") else []))
        ops = fit_base(car, c, ops)
        keep.append({
            "base": c.get("base", "2"), "new_id": c["new_id"], "display_name": c["display"], "table": table,
            "_": f"kit car {car} (kit_cars.py): {frame_of(car)}, placement from the kit",
            "modifications": [
                {"type": "row_field", "field": "Cost", "value": c["cost"]},
                # refs "ev" {"battery": litres-equivalent}: an electric car as vanilla builds one (Pulse, EVan) --
                # Electric_* motor + Electric1Speed_01 (refs engine/transmission), the Vehicle.EV row tag, a battery
                *([{"type": "row_field", "field": "GameplayTags", "value": "+Vehicle.EV"}] if c.get("ev") else []),
                {"type": "ship_assets", "assets": [f"/Game/DC/Vehicles/{car}/SM_{car}_Body"]
                    + ([f"/Game/DC/Vehicles/{car}/MI_{car}_Livery", f"/Game/DC/Vehicles/{car}/T_{car}_Livery"] if car in LIVERY else [])
                    + [f"/Game/DC/Vehicles/{car}/Parts/SM_{car}_{s}_{p}" for s, p in parts]
                    + (popup_assets(car) if i.get("popup") else [])
                    + ([f"/Game/DC/Vehicles/{car}/SM_{car}_Tailgate"] if i.get("tailgate") else [])
                    + ([f"/Game/DC/Vehicles/{car}/SM_{car}_SteeringWheel"] if i.get("steering_wheel_mesh") else [])
                    + [f"/Game/DC/Vehicles/{car}/SM_{car}_{n}" for n in i.get("doors", {})]
                    + (wiper_assets(car) if car in FITTED_WIPERS else [])
                    + [lampset.turn(car), lampset.TAIL, lampset.REVERSE]
                    + mirror_assets(i) + (["/Game/DC/Materials/M_DC_DashSoot"] if mirror_assets(i) or car in ("SprintKart",) else []) + ([f"/Game/DC/Materials/M_DC_Dash{q}" for q in ("Carbon", "Chrome", "Alu", "Glass")] if car in ("SableGTX", "Bastion", "SherpaSix", "ShaleCoupe", "OnyxRacer", "SteelWedge", "StaticBolt", "ZenkiTourer", "SunRoadster", "EmeraldRush", "FrostCoupe", "HarborSport") else []) + (["/Game/DC/Materials/M_DC_BrushedSteel"] if car == "SteelWedge" else [])},
                {"type": "injector_ops", "ops": ops},
                # all-wheel drive AFTER the ops (a 6x6's middle axle must exist first): front and rear differentials
                # on the gearbox, an added axle its own, the way vanilla AWD cars are built (one spool for every wheel
                # pulled the Crew Hauler and the 6x6 right). Utility vehicles get Duro's modes too, 2WD / 4H / 4L /
                # 4L-Lock, so a pickup drives rear-wheel or all-wheel with low range (user, 6 Nov night)
                # refs "drive" (user 13 Nov review): "awd" = always all-wheel, no modes (rally car, Huracan); "rwd" = plain rear-
                # wheel drive (a default pickup); "4x4" = an off-roader's 4H / 4L / 4L-Lock without 2WD. Absent: as before.
                *([{"type": "all_wheel_drive", "each_set_awd": True}] if drive(car, c) in ("awd", "4x4", "modes") else []),
                *([{"type": "injector_ops", "ops": [["copy-cdo-prop", "--donor", "{vanilla}/Cars/Models/Duro/Duro.uasset",
                    "--prop", "DiffLockings", "--rename", "DiffFront=DifferentialF,Differential=DifferentialR"]
                    + (["--clone-key", "DifferentialR>DifferentialM"] if info(car).get("wheels_extra") else [])
                    + (["--drop-first", "1"] if drive(car, c) == "4x4" else [])]}]
                  if drive(car, c) in ("4x4", "modes") else []),
                {"type": "row_parts", "parts": {biceps_parts.GAME_SLOT.get(s_, s_): f"{car}_{s_}_{p}" for s_, p in biceps_parts.stock_parts(car, parts)}
                                  # a truck keeps its base's heavy-duty wheels, tyres and brakes
                                  | ({} if c.get("truck") else extra_wheel_parts(i, c.get("offroad", False)) | own_wheels(car, i))
                                  | ({"Headlight": f"{car}_Headlight_P1"} if i.get("popup") else {}) | c.get("row", {}),
                 # refs rig "row_remove": base parts our body replaces (Atlas fits Atlas_FrontBumper_01 on its own row,
                 # which sat on our cabs, user 7 Nov 2026 evening)
                 **({"remove": (c.get("rig") or {})["row_remove"]} if (c.get("rig") or {}).get("row_remove") else {})},
                # race cars (refs "race", user 6 Nov night): no taxi/bus/limo work, no licences, hitch, winch, utility
                # mounts, roof rack, cargo bed or bull bar; flagged as race cars like vanilla Formula SCM and the karts
                *(RACE_ROW if c.get("race") else []),
                # refs rig "row_fields": the camper's VehicleType=Motorhome (map icon, teleport); rig "post_ops" after the chain
                *[{"type": "row_field", "field": f, "value": v_} for f, v_ in (c.get("rig") or {}).get("row_fields", {}).items()],
                *([{"type": "injector_ops", "ops": c["rig"]["post_ops"]}] if (c.get("rig") or {}).get("post_ops") else []),
                # which fitted parts can come off: all that Vehicle Labs allows, car_fixes.py
            ]})
    keep = [e for e in keep if e["new_id"] not in {m[1] for m in MOTOS.values()} | set(PROBE_IDS) | MOTO_DROPPED | CARS_DROPPED] + moto_entries()
    cfg["vehicles"] = keep
    apply_physics(cfg)
    apply_car_dash(cfg)
    apply_rear_cam(cfg)
    car_fixes.apply(cfg)          # last: measured lamp spots, ride heights, seats, dials (user's test drive, 27 Dec 2026)
    json.dump(cfg, open(CONFIG, "w", encoding="utf-8"), indent=2)
    print("  vehicles:", [e["new_id"] for e in keep])


# The street past the Chaser, from the game's road graph (MotorTownNavigation nodes, T6): metres along it from the
# Hornet's bay (lpr100) -> (sideways offset m, road height cm). Its nodes sit only at junctions, so it is straight
# between them; it bends ~24 m sideways by 250 m and drops ~2 m, which put the old straight truck row up to 47 m
# off the road and 2 m in the air: the trucks "were nowhere" (user, 7 Nov 2026 evening)
STREET = [(-16, 2.0, -21930), (43, 0.0, -22010), (73, 0.0, -22010), (250, 24.0, -22134), (294, 23.0, -22092)]
_S_DIR = (0.906308, 0.422618)               # the bay grid's sideways axis; the street runs along -S


def street_at(t):
    """(x, y, z, yaw) on the street's centre, t metres past the Hornet's bay."""
    import bisect
    ts = [a[0] for a in STREET]; i = min(max(bisect.bisect(ts, t), 1), len(STREET) - 1)
    (t0, s0, z0), (t1, s1, z1) = STREET[i - 1], STREET[i]; f = (t - t0) / (t1 - t0)
    side, z = s0 + (s1 - s0) * f, z0 + (z1 - z0) * f
    hx, hy = SPOTS["lpr100"]
    x = hx - _S_DIR[0] * t * 100 + _S_DIR[1] * side * 100
    y = hy - _S_DIR[1] * t * 100 - _S_DIR[0] * side * 100
    return round(x, 1), round(y, 1), round(z + 100, 1), round(TRUCK_YAW + math.degrees(math.atan2(s1 - s0, t1 - t0)), 1)


# hand-built vehicles (their vehicles_biceps.json entry is written by hand and kept by vehicles()).
# Boats (11 Nov 2026, with moretuning-d8's Boats plugin): sold IN THE WATER at Daza, at the user's own Ctrl+F11 spots
# (a Hana floated there), both bow west (yaw 180) as the user asked; the spots are 137 m apart in Y, clear of each other.
# Z: lowest hull point 1 m ABOVE the surface (-22374): at the waterline the boats never spawned (11 Nov), probably the
# dealer spawn colliding with the seabed / water body. Tug bottom -485, ship -818 below origin; the plugin drops them in.
# from Biceps' own copy of vanilla cell D0R9WELTOASY4I7AD3AJ8H2IA (MainGrid L7, covers Daza, shipped by no other pak).
# "at" = world X, Y, Z, yaw: Z puts the waterline on the measured surface (-22374): tug waterline at its origin, ship +121.
# A display only simulates once a player is near, and the plugin floats it then, so no height margin.
BOAT_CELL = "MotorTown/Content/Maps/Jeju/Jeju_World/_Generated_/CQEVWFV7PXDQKV0TEMMD7GXNJ.umap"  # MainGrid L3 on 0.7.20: D0R9WE (L7) never spawned the bays (11 Nov). Since 0.7.21 only a marker: _bay_cells resolves the real cell per bay
HAND_BAYS = {"Tugboat": {"new_id": "C0700_Tugboat", "class": "Tugboat_DC_Kuda1", "folder": "Kuda", "cell": BOAT_CELL, "pak": "BoaterTown_P",
                         "at": (-829807.0, 1145943.0, -22453.0, 180.0)},
             "ContainerShip": {"new_id": "C0701_ContainerShip", "class": "Ship_Container01", "folder": "Kuda", "cell": BOAT_CELL, "pak": "BoaterTown_P",
                               # 25 Nov 2026 (user: the big ships would not spawn): the bay Z was the KEEL-on-the-sea rule, but a
                               # 145 m freighter draws 5.85 m, so the ship spawned 5.2 m high -- out of the water, its whole
                               # bottom in the air (the Sea log: "0% under", "its body is not simulating physics (the game
                               # holds it)"). The bay Z is now the ship's own float height: sea (-22374) + 1297 = the
                               # waterline (boat.waterline -1297) on the surface. The small boats keep their own rule (they
                               # are light enough to fall the rest of the way).
                               "at": (-828265.0, 1159627.0, -21176.0, 180.0)},   # 15 Nov: + yaw180 * the origin shift (-5500,0,900), so the hull spawns where it did
             # 12 Nov 2026 round 3: three small boats between the tug and the ship, 30 m apart, keel 1 m above the sea (-22374)
             "TenderBoat": {"new_id": "C0702_TenderBoat", "class": "Boat_Tender_Kd01", "folder": "Kuda", "cell": BOAT_CELL, "pak": "BoaterTown_P",
                            "at": (-829807.0, 1149443.0, -22367.5, 180.0)},
             "FishingBoat": {"new_id": "C0703_FishingBoat", "class": "Boat_Fisher_Kd01", "folder": "Kuda", "cell": BOAT_CELL, "pak": "BoaterTown_P",
                             "at": (-829807.0, 1152443.0, -22363.4, 180.0)},
             "SpeedBoat": {"new_id": "C0704_SpeedBoat", "class": "Boat_Speedy_Kd01", "folder": "Kuda", "cell": BOAT_CELL, "pak": "BoaterTown_P",
                           "at": (-829807.0, 1155443.0, -22409.0, 180.0)},
             # 20 Nov 2026: the explorer submersible, next in the small-boat row (it sinks to the seabed: probe 1, no boat physics)
             "Submarine": {"new_id": "C0711_Submarine", "class": "Sub_Explorer_Kd1", "folder": "Kuda", "cell": BOAT_CELL, "pak": "BoaterTown_P",
                           "at": (-828607.0, 1155443.0, -22624.0, 180.0)},   # r2: 12 m behind the speedboat; 25 Nov: the sub's origin floats 250 cm under the sea (the row's waterline) (it was under the big ship)
             # 16 Nov 2026 (user: build the ships): the three container-ship variants WEST of it (open sea). A hull spans 145 m
             # in X (origin -72.5/+72.2 m), so 120 m apart overlapped and the tanker + ore carrier never spawned (spot taken);
             # the user: the third one south, between the two -> those two in a 2nd row 60 m south (+Y), 120 m apart from it
             "OilTanker": {"new_id": "C0705_OilTanker", "class": "Ship_OilTanker01", "folder": "Kuda", "cell": BOAT_CELL, "pak": "BoaterTown_P",
                   "at": (-840265.0, 1165627.0, -21141.0, 180.0)},
             # GrainCarrier bay dropped 16 Nov (user: one Dump Carrier carries ores AND grain); back 24 Dec 2026 (user: a grain carrier near the
             # island bridge, BoatBay_C0706_GrainCarrier in the editor): the "at" is that arrow's spot
             "GrainCarrier": {"new_id": "C0706_GrainCarrier", "class": "Ship_GrainBulk01", "folder": "Kuda", "cell": BOAT_CELL, "pak": "BoaterTown_P",
                   "at": (-681267.0, -675379.3, -21077.0, -0.4)},
             # OreCarrier (C0707): no bay since 28 Dec 2026 (user); its row stays, so owned ones keep working
             # 20 Dec 2026: the fishing trawler (factory/trawler), 30 m on the tug's RIGHT (bow west -> starboard = -Y), same row:
             # same X and yaw, Z = sea (-22374) - its waterline 0 (boat-spawn-waterline rule)
             "Trawler": {"new_id": "C0712_Trawler", "class": "Boat_Trawler_Kd1", "folder": "Kuda", "cell": BOAT_CELL, "pak": "BoaterTown_P",
                         "at": (-829807.0, 1142943.0, -22374.0, 180.0)},
             # 15 Nov 2026 (user: a helicopter beside the boats): first on the quay at spot7, but the POIs there are solid and it
             # never spawned; now on the Harbor Depot pontoon (boat_dps.py: deck top SEA+100 = -22274), 2 m off its centreline
             # away from the +Y mooring edge, nose along the deck, 20 cm over it. Origin = the gear's bottom.
             # 19 Nov 2026: the superyacht, a third row 95 m south of the tanker row (hull 120 x 26 m, origin 46.5 m from the
             # stern; bow west), waterline (-170 under its origin) on the surface + 1 m
             "SuperYacht": {"new_id": "C0708_SuperYacht", "class": "Boat_SuperYacht1", "folder": "Kuda", "cell": BOAT_CELL, "pak": "BoaterTown_P",
                            "at": (-852265.0, 1175000.0, -22540.0, 180.0)},
             # 23 Nov 2026: the catamaran car ferry (factory/ferry), stern-to the Dasa harbour quay south of the yacht's row
             # (left of it seen from the quay), in the bay where the vanilla quay walls meet: stern 3.8 m off the wall's
             # bollard line, so the 8 m stern ramp lands 4 m onto the quay; heading 28 deg = out of the bay. Origin 3 m inside
             # this cell (its edge is x -819200). Waterline at the origin, 1 m over the surface.
             "CarFerry": {"new_id": "C0715_CarFerry", "class": "Ferry_Catamaran1", "folder": "Kuda", "cell": BOAT_CELL, "pak": "BoaterTown_P",
                          "at": (-817268.5, 1189197.2, -22437.0, 28.0)},   # 23 Nov night: + yaw28 * the origin shift (2250,0,0) (boat_interaction.py); 24 Nov: + 3 m more along the heading (user: spawned into the dock) -- the stern ramp now ~6 m off the quay wall at the apex corner, ~4 m off the diagonal wall to starboard
             # 23 Nov 2026: the Harbor Coaster's two variants (factory/cargoship), LEFT of the yacht = south (+Y) seen from the quay
             # and from its helm (bows west): two more rows, 25 m clear of the yacht and of each other (hull 72 x 16 m, origin =
             # the waterline, 34 m from the stern), centred on the yacht's hull in X; waterline 1 m over the surface
             # 23 Nov night: x + 1800 = yaw180 * the origin shift (-1800,0,0) (boat_interaction.py), so the hulls spawn where they did
             "CoasterCargo": {"new_id": "C0720_CoasterCargo", "class": "Ship_CoasterBox1", "folder": "Kuda", "cell": BOAT_CELL, "pak": "BoaterTown_P",
                              "at": (-850800.0, 1179000.0, -22407.0, 180.0)},
             "CoasterContainer": {"new_id": "C0721_CoasterContainer", "class": "Ship_CoasterCtr1", "folder": "Kuda", "cell": BOAT_CELL, "pak": "BoaterTown_P",
                                  "at": (-850800.0, 1183100.0, -22407.0, 180.0)},
             # shelved 23 Nov 2026, user: the helicopter is out of this release -- no bay; the row and class still ship so a save
             # holding one still loads (restore = drop "shelved")
             "Helicopter": {"new_id": "C0710_Helicopter", "class": "Helicopter_Mi8Kd", "folder": "Kuda", "cell": BOAT_CELL, "pak": "BoaterTown_P", "shelved": True,
                            "at": (-843765.0, 1152585.0, -22254.0, 0.0)}}


def moor(h):
    """A boat moored at a quay spot the user marked in game (Coordinates plugin, Ctrl+F11: x, y, z, yaw facing the WATER):
    its get-in side (local -Y) against the quay, the hull centre half its width + a 1 m gap out over the water, its
    origin at h["water_z"] (waterline on the surface). h["along"] slides it along the quay edge (cm)."""
    qx, qy, _, qyaw = h["quay"]
    f = math.radians(qyaw); out = h["half_width"] + 100.0
    yaw = qyaw - 90.0                     # local +Y = yaw + 90 = toward the water
    a = math.radians(yaw)
    return (round(qx + math.cos(f) * out + math.cos(a) * h.get("along", 0.0), 1),
            round(qy + math.sin(f) * out + math.sin(a) * h.get("along", 0.0), 1), h["water_z"], round(yaw, 1))


def street_bays(entries):
    """Bikes side by side, then every truck and trailer single file, each straddling BOTH lanes so it has the room in
    front and behind (user, 7 Nov 2026 evening: "the big vehicle using both lines"), its own length plus 2 m apart."""
    out, t = {}, 4.0
    for car, c in entries.items():
        if str(c.get("spot") or "").startswith("bike"):
            x, y, z, _ = street_at(t); out[car] = (x, y, z, BAY_YAW); t += 1.4
    t += 4.0
    for car, c in sorted(entries.items(), key=lambda kv: int(kv[1]["spot"][3:]) if str(kv[1].get("spot") or "").startswith("trk") else -1):
        if not str(c.get("spot") or "").startswith("trk"): continue
        i = info(car); L = (i["body_max"][0] - i["body_min"][0]) / 100
        mid = (i["body_max"][0] + i["body_min"][0]) / 200          # the body's centre, ahead of its origin
        x, y, z, yaw = street_at(t + L / 2)
        r = math.radians(yaw)       # the origin sits mid metres behind the body centre along the heading
        out[car] = (round(x - math.cos(r) * mid * 100, 1), round(y - math.sin(r) * mid * 100, 1), z, yaw)
        t += L + 2.0
    for car, h in HAND_BAYS.items():          # hand-built vehicles without a spot of their own: after the trucks
        if h.get("at"): continue
        x, y, z, yaw = street_at(t + h["L"] / 2)
        r = math.radians(yaw)
        out[car] = (round(x - math.cos(r) * h["mid"] * 100, 1), round(y - math.sin(r) * h["mid"] * 100, 1), round(z + h["dz"], 1), yaw)
        t += h["L"] + 2.0
    return out


def editor_bays():
    """17 Nov 2026 (user: spawn arrows in the editor, "so I can edit myself"): BoatBay_<vehicle_key> arrows placed by
    dc_work/editor/spawn_arrows.py, read from the editor export (editor coords + .env offset) -> {key: (x, y, z, yaw)}.
    A bay with no arrow keeps its HAND_BAYS spot."""
    import glob, mt_paths
    off = [mt_paths._cfgf(f"MTMI_OFFSET_{a}", 0.0) for a in "XYZ"]
    out = {}
    for p in glob.glob(os.path.join(HERE, "static_meshes_parts", "sm_*.jsonl")):
        for l in open(p, encoding="utf-8"):
            if '"actor_label": "BoatBay_' not in l: continue
            e = json.loads(l)
            out[e["actor_label"][len("BoatBay_"):]] = (round(e["X"] + off[0], 1), round(e["Y"] + off[1], 1), round(e["Z"] + off[2], 1), round(e.get("Yaw", 0.0), 1))
    return out


def _bay_cells(hand, eb, place, pak):
    """22 Dec 2026 (0.7.21): vanilla cell NAMES are reshuffled by every game update, so a bay whose cell is BOAT_CELL
    gets the vanilla cell that holds it NOW: the lowest MainGrid level 1-3 cell containing it (0.7.20's CQEVWF was
    L3; an L7 cell never spawned the bays, 11 Nov), else the lowest level up to 5. One find-cells-batch on the vanilla
    map. -> {car: cell path}"""
    import tempfile, mt_paths
    cars = [c for c, h in hand.items() if h.get("cell") == BOAT_CELL and h.get("pak", "Biceps_P") == pak and not h.get("shelved")]
    if not cars: return {}
    pts = []
    for c in cars:
        h = hand[c]
        x, y = (eb.get(h["new_id"]) or (moor(h) if h.get("quay") else (h.get("at") or place[c])))[:2]
        pts.append({"x": x, "y": y})
    with tempfile.TemporaryDirectory() as td:
        spec, out = os.path.join(td, "p.json"), os.path.join(td, "h.json")
        json.dump(pts, open(spec, "w"))
        subprocess.run([os.path.join(HERE, "MTBPInjector", "bin", "Release", "net8.0", "MTBPInjector.exe"), "find-cells-batch",
                        "--main", os.path.join(HERE, "vanilla_extract", "MotorTown/Content/Maps/Jeju/Jeju_World.umap"),
                        "--mappings", str(mt_paths.MAPPINGS), "--spec", spec, "--output", out], check=True, capture_output=True)
        hits = json.load(open(out))
    res = {}
    for c, h in zip(cars, hits):
        mg = sorted((int(x["level"]), x["owner"]) for x in h["containing"] if x["grid"] == "MainGrid" and 1 <= int(x["level"]) <= 5)
        pick = next((o for l, o in mg if l <= 3), mg[0][1] if mg else None)
        if not pick:      # 24 Dec 2026: open-sea ship bays (no level 1-5 cell) go to the island's persistent level instead
            print(f"  bay {c}: no MainGrid level 1-5 cell holds it -> persistent level ({os.path.basename(BAYS_MAIN)})"); continue
        res[c] = f"MotorTown/Content/Maps/Jeju/Jeju_World/_Generated_/{pick}.umap"
    print("  bay cells:", {c: os.path.basename(v)[:6] for c, v in res.items()})
    return res


def bays():
    bays_cfg = {"dealerships": {
        "biceps": [{"vehicle_path": "/Game/Cars/Models/Muscle_01/V519CD4", "vehicle_key": "C0100_Biceps",
                    "X": SPOTS["lpr9"][0], "Y": SPOTS["lpr9"][1], "Z": BAY_Z, "Pitch": 0.0, "Yaw": BAY_YAW, "Roll": 0.0}],
        "control": [{"vehicle_path": "/Game/Cars/Models/Muscle_01/Stinger", "vehicle_key": "Stinger",
                     "X": SPOTS["lpr11"][0], "Y": SPOTS["lpr11"][1], "Z": BAY_Z, "Pitch": 0.0, "Yaw": BAY_YAW, "Roll": 0.0}]}}
    sys.path.insert(0, HERE)
    from build_vehicles import same_length_name
    extra = {"ZapBike": {"new_id": "C0110_ZapBike", "spot": "front3", "base": "Zero", "folder": "Bike/Zero"}}
    used = {c["spot"] for c in CARS.values()}
    for (key, m), spot in zip(MOTOS.items(), [k for k in SPOTS if k.startswith("bike")]):
        extra[key] = {"new_id": m[1], "spot": spot, "base": "Zero", "folder": "Bike/Zero"}
    free = [k for k in SPOTS if k.startswith("lpr") and k not in used]
    place = street_bays({**CARS, **extra})
    for car, c in {**CARS, **extra}.items():
        if c["spot"] is None or c["new_id"] in CARS_DROPPED: continue          # built and sold, no bay yet / dropped
        x, y = SPOTS[MOVED.get(c["new_id"], c["spot"])]
        z, yaw = BAY_Z, (TRUCK_YAW if c["spot"].startswith("trk") else BAY_YAW)
        if car in place: x, y, z, yaw = place[car]
        base_cls = {"2": "Stinger", "Zydro_Police": "Zydro_Police"}.get(c.get("base", "2"), c.get("base_bp", c.get("base", "Stinger")))
        cls = same_length_name(c["new_id"], base_cls)
        bays_cfg["dealerships"][car.lower()] = [{"vehicle_path": f"/Game/Cars/Models/{c.get('folder', 'Muscle_01')}/{cls}",
                                                  "vehicle_key": c["new_id"], "X": x, "Y": y, "Z": z,
                                                  "Pitch": 0.0, "Yaw": yaw, "Roll": 0.0}]
    by_cell = {}        # other cells (the boats' Daza cell): their own bay config, injected into Biceps' copy of that cell
    # 25 Dec 2026: Boater Town's bays ALL go to the persistent level (a rented boat vanished ~300 m out when its bay's streamed
    # cell unloaded): no cell lookup for them. Biceps keeps its cells.
    _pak = os.environ.get("MTMI_MOD_NAME", "Biceps_P")
    auto = {} if _pak != "Biceps_P" else _bay_cells(HAND_BAYS, editor_bays(), place, _pak)
    DRY = os.environ.get("KIT_BAYS_DRY") == "1"      # print what would be written/removed, touch nothing
    # MTMI_MOD_NAME picks the pak: a HAND_BAYS entry with "pak" ships only there (the boats: Boater Town, 13 Nov 2026)
    PAK = os.environ.get("MTMI_MOD_NAME", "Biceps_P")
    eb = editor_bays()
    main = []           # Boater Town: every bay (25 Dec 2026) -> MTDealerVehicleSpawnPoints in Jeju_World's persistent level (import_meshes reads BAYS_MAIN)
    for car, h in HAND_BAYS.items():
        if h.get("pak", "Biceps_P") != PAK or h.get("shelved"): continue
        x, y, z, yaw = eb.get(h["new_id"]) or (moor(h) if h.get("quay") else (h.get("at") or place[car]))
        if h.get("cell") == BOAT_CELL and car not in auto and PAK != "Biceps_P":
            main.append({"vehicle_path": f"/Game/Cars/Models/{h['folder']}/{h['class']}", "vehicle_key": h["new_id"], "world_coords": True,
                         "X": x, "Y": y, "Z": z, "Pitch": 0.0, "Yaw": yaw, "Roll": 0.0}); continue
        cell = auto.get(car, h.get("cell", CELL))
        cfg = by_cell.setdefault(cell, {"dealerships": {}})["dealerships"] if cell != CELL else bays_cfg["dealerships"]
        cfg[car.lower()] = [{"vehicle_path": f"/Game/Cars/Models/{h['folder']}/{h['class']}", "vehicle_key": h["new_id"],
                             "X": x, "Y": y, "Z": z, "Pitch": 0.0, "Yaw": yaw, "Roll": 0.0}]
    import mt_paths
    if PAK == "Biceps_P":
      json.dump(bays_cfg, open(BAYS, "w"), indent=1)
      r = subprocess.run([os.path.join(HERE, "MTBPInjector", "bin", "Release", "net8.0", "MTBPInjector.exe"), "inject-static",
                        "--main", os.path.join(HERE, "vanilla_extract", CELL), "--output", os.path.join(HERE, "Biceps_P", CELL),
                        "--config", BAYS, "--mappings", str(mt_paths.MAPPINGS)], capture_output=True, text=True)
      print("  bays:", [l for l in r.stdout.splitlines() if "Injected" in l or "Done" in l], r.stderr[-300:])
    if PAK != "Biceps_P":
        for e in main: print("  bay", e["vehicle_key"], e["X"], e["Y"], e["Z"], e["Yaw"])
        if not DRY: json.dump({"dealerships": {"boater_town_open_sea": main}}, open(BAYS_MAIN, "w"), indent=1)
        print(f"  bays: {len(main)} in the persistent level -> {BAYS_MAIN}{' (DRY: not written)' if DRY else ''} (shipped by the island build)")
        import harbour_level
        if not harbour_level.editor_owns():
            print("  bays: WARNING the depot pontoon shards rode in the bay cells; with no bay cells they no longer ship")
        # cells written by an earlier run whose bays moved away would still ship the OLD bays: keep only this run's cells
        gen = os.path.join(HERE, PAK, "MotorTown/Content/Maps/Jeju/Jeju_World/_Generated_")
        keep = {os.path.basename(c).split(".")[0] for c in by_cell}
        for f in (os.listdir(gen) if os.path.isdir(gen) else []):
            if f.split(".")[0] not in keep:
                if not DRY: os.remove(os.path.join(gen, f))
                print("  bays:", "would remove" if DRY else "removed", "stale cell", f)
    for cell, cfg in by_cell.items():
        # static meshes for this cell (Boater Town's pontoon, boat_dps.py): dc_work/<pak>_cell_meshes/<cell6>/*.jsonl
        shards = os.path.join(HERE, "dc_work", PAK.lower() + "_cell_meshes", os.path.basename(cell).split(".")[0][:6])
        import harbour_level   # 17 Nov: the depot pontoon + test oil rig are in the editor level once it carries Harbour_*
        if os.path.isdir(shards) and not harbour_level.editor_owns(): cfg["static_meshes"] = {"_imported_shards": {"dir": shards}}
        path = BAYS.replace(".json", "_" + os.path.basename(cell).split(".")[0][:6] + ".json")
        json.dump(cfg, open(path, "w"), indent=1)
        r = subprocess.run([os.path.join(HERE, "MTBPInjector", "bin", "Release", "net8.0", "MTBPInjector.exe"), "inject-static",
                            "--main", os.path.join(HERE, "vanilla_extract", cell), "--output", os.path.join(HERE, PAK, cell),
                            "--config", path, "--mappings", str(mt_paths.MAPPINGS)], capture_output=True, text=True)
        print("  bays", os.path.basename(cell), [l for l in r.stdout.splitlines() if "Injected" in l or "Done" in l], r.stderr[-300:])


def demo():
    # Biceps' hand-tuned numbers from its own kit data
    i = {"wheels": {"wheel_fl": [177.2, -86.7, 35.0, 71.4, 28.6], "wheel_rl": [-150.9, -86.7, 35.0, 71.4, 28.6]}}
    w = wheel_ops(i)
    # 71.4 cm tyres: visible wheel 0.714 (1 m mesh), physics radius 30.24 cm on the ground
    assert w[0][-1] == "RelativeLocation=177.2:94.9:29.54,RelativeScale3D=0.714:0.714:0.714", w[0]
    assert w[2][-1] == "RelativeLocation=-150.9:94.9:29.54,RelativeScale3D=0.714:0.714:0.714", w[2]
    e = wheel_ops({**i, "wheels_extra": [[-60.0, -86.7, 35.0], [-60.0, 86.7, 35.0]]})
    assert [o[4] for o in e[4:]] == ["Wheel4", "Wheel5"] and e[4][-1] == "-60,94.9,29.54" and e[5][2] == "Wheel3", e[4:]
    # arch fit: lip at 102 cm, saloon inset 1.5 -> tyre face 100.5, mount 8.5 x 0.714 inboard; a lip 20 cm out is ignored
    a = wheel_ops({**i, "arch": {"wheel_fl": 102.0, "wheel_rl": 130.0}}, inset=1.5)
    assert a[0][-1].startswith("RelativeLocation=177.2:94.4:") and a[2][-1].startswith("RelativeLocation=-150.9:94.9:"), a
    # springs follow the corner load at the real split: Biceps' own weight gives Stinger's rates
    sp = wheel_ops(i, {"curb": 1700, "front": 0.55})
    assert sp[1][-1] == "SpringK=35000,SpringBoundDamping=500,SpringReboundDamping=4000", sp[1]
    assert engine_ops(i, "mid")[0][-1] == "RelativeLocation=-52.5:0:60" and engine_ops(i, None)[0][-1] == "RelativeLocation=162.2:0:60"
    big = wheel_ops(i, {"curb": 2600, "front": 0.52})[1][-1]
    assert big.startswith("SpringK=50610"), big
    # ride: 4 cm lift, 8/6 cm travel -> mounts 4/2 cm above the modelled wheel, SpringLength = sag + travel
    rw = wheel_ops(i, {"curb": 1700, "front": 0.55}, {"lift": 4.0, "travel": (8.0, 6.0)})
    assert rw[0][-1].startswith("RelativeLocation=177.2:94.9:29.54") and rw[1][-1] == "SpringLength=21.1", rw[:3]
    assert rw[6][-1].startswith("RelativeLocation=-150.9:94.9:29.54") and rw[7][-1] == "SpringLength=24.8", rw[6:9]
    # arch gap 0.6 cm modelled, 5 cm travel: the mount rises 1.6 so the tyre rests 4 cm under the arch; a 3.9 cm lift caps it
    g = wheel_ops(i, {"curb": 1700, "front": 0.55}, {"lift": 0.0, "travel": (5.0, 5.0), "gap": (0.6, None)})
    assert g[0][-1].startswith("RelativeLocation=177.2:94.9:31.14") and g[6][-1].startswith("RelativeLocation=-150.9:94.9:29.54"), g[0]
    g = wheel_ops(i, {"curb": 1700, "front": 0.55}, {"lift": 3.9, "travel": (5.0, 5.0), "gap": (0.6, None)})
    assert g[0][-1].startswith("RelativeLocation=177.2:94.9:30.64"), g[0]
    assert abs(14.2 + SEAT_FROM_CUSHION[0] - 10) < 0.01 and abs(51.8 + SEAT_FROM_CUSHION[1] - 49.85) < 0.01
    print("ok")


_register_singles()
if "PaddockHauler" in CARS and "PaddockHauler" not in LIVERY:   # see LIVERY: the old door mesh keeps its old angle
    _rig = CARS["PaddockHauler"]["rig"]; _rig["ops"] = [o for o in _rig["ops"] if o[2] != "Sidegate_R_GEN_VARIABLE"]

if __name__ == "__main__":
    {"ue-job": ue_job, "popup-job": popup_job, "vehicles": vehicles, "bays": bays, "demo": demo}[sys.argv[1]]()
