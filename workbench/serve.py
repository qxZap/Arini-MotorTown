#!/usr/bin/env python3
"""Vehicle workbench server (stdlib only).

    python workbench/serve.py [--port 8765]

Serves the workbench folder, lists the kit vehicles, streams their FBX files and loads/saves
workbench/vehicles/<key>.json. It only READS the pipeline's files; the only thing it writes is
workbench/vehicles/*.json (plus a .bak of the previous save).
Frame of every coordinate it returns: Unreal cm, X forward, Y right, Z up (see SCHEMA.md).
"""
import argparse
import copy
import json
import math
import os
import re
import shutil
import sys
import time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import unquote, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                      # D:\MTLiveMap
DC = os.path.join(ROOT, "dc_work")
KIT = os.path.join(DC, "factory", "kit")
OUT = os.path.join(HERE, "vehicles")
FACTORY = os.path.join(DC, "factory")
SCHEMA = 1
BLANK_PNG = bytes.fromhex(  # a 1x1 transparent PNG (what an FBX's missing texture gets)
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000a49444154789c6300010000050001"
    "0d0a2db40000000049454e44ae426082")

# the four cars kit_cars.py / biceps_parts.py name by hand (biceps_parts.CARS); every other car comes from the refs
HAND = {"Biceps": "SK_Veh_Preset_Muscle_01", "Exotic": "SK_Veh_Preset_Exotic_01",
        "Sedan": "SK_Veh_Preset_Sedan_01", "SedanPolice": "SK_Veh_Preset_Sedan_05"}
# kit_cars.py constants the seed reproduces (read-only copies; SCHEMA.md says where each comes from)
SEAT_FROM_CUSHION = (-4.2, -1.95)
CAMERA_FROM_SEAT = (-10.0, 75.15)
WHEEL_FROM_STEER = (3.55, -9.15)
DASH_TILT = 15
DASHBOARD_LOC = [4, 0, 8]
# Boater Town boats (vehicles_boats.json, key = new_id without the C07xx_ prefix, as car_dash.json names them). Read-only
# copies of what the editor import scripts do: hull FBX under dc_work/factory, its import_uniform_scale (raw FBX numbers are cm,
# x1.1 for the round-7 ship hulls: import_ship.py / import_ship_solid.py SCALE, boat_sockets.py BOAT_SCALE), the own wheel FBX,
# the hull's SteeringWheel socket (loc, pitch) and DC_Dash socket (mesh cm) from boat_sockets.py / import_yacht.py / sub_sockets.json.
_SHIP = ("ship/SM_ContainerShip_Hull.fbx", 1.1, None, None, [-5340.5, 0.0, 1925.0])
_SOLID = ("ship/solid/SM_ContainerShip_Hull.fbx", 1.1, None, None, [-5340.5, 0.0, 1925.0])
BOATS = {
    "Tugboat": ("tug/SM_Tugboat_Body.fbx", 1.1, None, None, [277.2, 0.0, 482.9]),
    "ContainerShip": _SHIP, "OilTanker": _SOLID, "GrainCarrier": _SOLID, "OreCarrier": _SOLID,
    "TenderBoat": ("smallboats/SM_TenderBoat.fbx", 1.0, "SM_TenderBoat_SteeringWheel.fbx", ([-39.6, 0.0, 82.9], -43.39), None),
    "FishingBoat": ("smallboats/SM_FishingBoat.fbx", 1.0, "SM_FishingBoat_SteeringWheel.fbx", ([212.2, 59.2, 136.5], -16.81), [270.0, 59.0, 163.7]),
    "SpeedBoat": ("smallboats/SM_SpeedBoat.fbx", 1.0, "SM_SpeedBoat_SteeringWheel.fbx", ([37.5, -42.9, 104.1], -19.89), None),
    "SuperYacht": ("yacht/SM_SuperYacht.fbx", 1.0, None, ([582.0, 6.0, 686.0], -20.0), None),
    "Submarine": ("sub/SM_Sub_Hull.fbx", 1.0, None, "sub/sub_sockets.json", "sub/sub_sockets.json"),
    # 23 Nov 2026: the new boats (Blender FBX, raw cm, imported at 1.0: import_ferry.py / import_coaster.py); DC_Dash from their layout json
    "CarFerry": ("ferry/SM_Ferry.fbx", 1.0, None, None, ("ferry/ferry_layout.json", "dc_dash")),
    "CoasterCargo": ("cargoship/SM_Coaster_Hull.fbx", 1.0, None, None, ("cargoship/coaster_points.json", "sockets", "DC_Dash")),
    "CoasterContainer": ("cargoship/SM_Coaster_Hull.fbx", 1.0, None, None, ("cargoship/coaster_points.json", "sockets", "DC_Dash")),
}
# The hull ASSETS, keyed by the mesh the pipeline gives the boat (the boat LIST comes from vehicles_boats.json, so a
# retired boat disappears and a new one appears without touching this table): (factory FBX, import scale).
HULLS = {"SM_Tugboat_Body": ("tug/SM_Tugboat_Body.fbx", 1.1), "SM_ContainerShip_Hull": ("ship/SM_ContainerShip_Hull.fbx", 1.1),
         "SM_TenderBoat": ("smallboats/SM_TenderBoat.fbx", 1.0), "SM_FishingBoat": ("smallboats/SM_FishingBoat.fbx", 1.0),
         "SM_SpeedBoat": ("smallboats/SM_SpeedBoat.fbx", 1.0), "SM_SuperYacht": ("yacht/SM_SuperYacht.fbx", 1.0),
         "SM_Sub_Hull": ("sub/SM_Sub_Hull.fbx", 1.0), "SM_Coaster_Hull": ("cargoship/SM_Coaster_Hull.fbx", 1.0),
         "SM_Ferry": ("ferry/SM_Ferry.fbx", 1.0)}
_fbx_cache = {}


def find_fbx(name):
    """the factory FBX with that mesh name, anywhere under dc_work/factory (None)"""
    if not name: return None
    if name not in _fbx_cache:
        hit = None
        for root, _, files in os.walk(FACTORY):
            if name + ".fbx" in files: hit = os.path.join(root, name + ".fbx"); break
        _fbx_cache[name] = hit
    return _fbx_cache[name]


def boat_hull(e):
    """(fbx rel, scale, own wheel fbx, steering socket, dash socket) of a boat entry: its OWN hull mesh. A boat the
    table does not know still shows: its FBX is found by the mesh name under dc_work/factory."""
    k = e["new_id"].split("_", 1)[-1]
    if k in BOATS: return BOATS[k]
    mesh = next((o[o.index("--object") + 1].split("=", 1)[1] for m in e.get("modifications", []) if m.get("type") == "injector_ops"
                 for o in m.get("ops", []) if o[:3] == ["set-component-props", "--export", "Mesh"] and "--object" in o
                 and o[o.index("--object") + 1].startswith("StaticMesh=")), None)
    name = (mesh or "").rsplit("/", 1)[-1]
    if name in HULLS: return (HULLS[name][0], HULLS[name][1], None, None, None)
    fb = find_fbx(name)
    return (os.path.relpath(fb, FACTORY).replace("\\", "/") if fb else name + ".fbx", 1.0, None, None, None)
# The boats' base blueprint (Kuda_Flatbed_4x2, vanilla_extract, read with MTBPInjector inspect-export on 23 Nov 2026): the
# rotations its components carry when no op sets one. Without these the seed showed 0,0,0, e.g. the interior dome slot
# pointing forward when the game has it pointing DOWN (pitch -90, like every vanilla car), and a save wrote that 0 back.
BASE_ROT = {"FrontDomeLightSlot_GEN_VARIABLE": [-90, 0, 0], "CabinDomeLightSlot_GEN_VARIABLE": [-90, 0, 0],
            "HeadLight_Left_GEN_VARIABLE": [-22.58, 0, -0.02], "HeadLight_Right_GEN_VARIABLE": [-18.43, 1.03, -0.38],
            "PassengerSeat2_GEN_VARIABLE": [0, -90, 0], "MTVehicleUtilitySlot_GEN_VARIABLE": [0, 90, 0],
            "MTVehicleUtilitySlot1_GEN_VARIABLE": [0, -90, 0], "TaliLight_01_GEN_VARIABLE": [0, 180, 0], "TaliLight_02_GEN_VARIABLE": [0, 180, 0]}


def rot_of(n, c):
    """a component's rotation: the last op's, else what a clone copied, else the base blueprint's"""
    return c.get("RelativeRotation") or BASE_ROT.get(c.get("lineage", "") if c.get("lineage", "").endswith("_GEN_VARIABLE") else "") or BASE_ROT.get(n) or [0, 0, 0]


def rot_apply(rot, v):
    """a UE rotator (pitch, yaw, roll, deg) applied to a vector (UE cm): UE's FRotationMatrix, v' = M^T v"""
    p, y, r = (math.radians(a) for a in list(rot)[:3] + [0, 0, 0][:max(0, 3 - len(rot))])
    cp, sp, cy, sy, cr, sr = math.cos(p), math.sin(p), math.cos(y), math.sin(y), math.cos(r), math.sin(r)
    return [cp * cy * v[0] + (sr * sp * cy - cr * sy) * v[1] - (cr * sp * cy + sr * sy) * v[2],
            cp * sy * v[0] + (sr * sp * sy + cr * cy) * v[1] + (cr * sp * sy - sr * cy) * v[2],
            sp * v[0] - sr * cp * v[1] + cr * cp * v[2]]


# The boats' control panels (dc_work/factory/boat_interaction.py donates the Kira's ControlPanelSeat_R /
# ControlPanel_R / ControlPanelInteraction_R into the ferry and the two coasters). The panel box hangs off the
# operator's stand: PANEL_OFF ahead of it, PANEL_UP above it; the use point sits back at the stand (the Kira's own
# transforms, read from the vanilla blueprint).
PANEL_OFF = 49.474
PANEL_UP = 70.094
# the control box mesh (Cars/Models/Kira/Kira_Truck_Rollback_ControlBox): its ExtendedBounds in the vanilla asset
# (MTBPInjector dump-mesh-bounds: origin 10.4,-2.9,0.3, extent 13.4,11.6,14.2) -> the box in the panel's own frame
PANEL_BOX = ([26.8, 23.2, 28.4], [10.4, -2.9, 0.3])


# Winch holders (vehicle_mod/build.py CARRIERS; the boats inherit WinchMount0..2 from the mounts-mod Kuda_Flatbed_4x2):
# WinchMountN carries the CraneN holder mesh; the rope leaves from its cooked socket at this offset in the holder's own frame,
# so winch point = component location + rotation(socket). size = the holder's bounding box (cm, AGENTS.md), for the marker.
WINCH_HOLDERS = {"0": ("Crane0", "Cars/Models/Brutus/Wrecker_CraneArm", [-341.6, 0.0, 209.6], [147, 19, 19]),
                 "1": ("Crane1", "Vehicles/Drones/Sparrow1/FullSet", [8.1437, -9.4548, 2.1447], [20, 22, 7]),
                 "2": ("Crane2", "Vehicles/Drones/Falcon1/FullSet", [9.8319, -15.0881, 8.3672], [29, 32, 11])}


# Which winch a slot shows (biceps_parts.py, boat rows): the factory-fitted part from the entry's row_parts, else the tug
# tow winch where the boat may buy it (C0700_TugWinch / TugBowWinch keys), else the light boat winch (vanilla Winch_01).
TUG_WINCH_BOATS = {"C0700_Tugboat", "C0701_ContainerShip", "C0705_OilTanker", "C0706_GrainCarrier", "C0707_OreCarrier", "C0715_CarFerry"}
WINCH_FBX = {"tug": ["fit/SM_DC_TugWinch_Body.fbx", "fit/SM_DC_TugWinch_Drum.fbx"]}     # dc_work/factory/winch (tug_winch.py)

# a mesh whose factory FBX has another name (the DC beacon lens: the tug's beacon FBX is the same shape)
MESH_ALIAS = {"SM_DC_Beacon_Red": os.path.join(FACTORY, "lights", "SM_Tugboat_BeaconRed.fbx")}


# a light fixture (a beacon lens, a nav lamp, a flood housing, a projector barrel): listed even when the pipeline left it
# at the origin (the tug's nav lenses) -- the user has to be able to move it where it belongs
FIXTURE = re.compile(r"beacon|lamp|flood|projector|nav", re.I)

# The body a lamp wears: the pipeline's own fixture if it has one, else this stand-in for its role (drawn in the view;
# the build makes it only when the user sets a mesh on that lamp).
LAMP_BODIES = {"deck_flood": "/Game/DC/BoaterTown/Yacht/SM_BT_YachtFlood",
               "flood_housing": "/Game/DC/BoaterTown/Yacht/SM_BT_YachtFlood",
               "projector": "/Game/DC/BoaterTown/Yacht/SM_BT_YachtProjector",
               "nav_red": "/Game/DC/Lights/SM_DC_NavLamp_Red", "nav_green": "/Game/DC/Lights/SM_DC_NavLamp_Green",
               "nav_white": "/Game/DC/Lights/SM_DC_NavLamp_White", "beacon_red": "/Game/DC/Lights/SM_DC_Beacon_Red",
               "beacon_green": "/Game/DC/Lights/SM_DC_Beacon_Red", "interior": "/Game/DC/Lights/SM_DC_NavLamp_White",
               "cabin": "/Game/DC/Lights/SM_DC_NavLamp_White", "spotlight": "/Game/DC/Lights/SM_DC_NavLamp_White",
               "headlight": "/Game/DC/Lights/SM_DC_NavLamp_White", "highbeam": "/Game/DC/Lights/SM_DC_NavLamp_White",
               "tail": "/Game/DC/Lights/SM_DC_NavLamp_Red", "brake": "/Game/DC/Lights/SM_DC_NavLamp_Red",
               "reverse": "/Game/DC/Lights/SM_DC_NavLamp_White", "indicator_l": "/Game/DC/Lights/SM_DC_NavLamp_White",
               "indicator_r": "/Game/DC/Lights/SM_DC_NavLamp_White"}

# The fixture meshes the user can add himself ("+ add" in the Fittings group): the searchlight barrel, the deck flood
# housing, the small nav lenses and the beacon. A "+ mesh" takes any /Game path he types.
FIXTURE_MESHES = [["projector barrel / searchlight", "/Game/DC/BoaterTown/Yacht/SM_BT_YachtProjector", "projector"],
                  ["deck flood housing", "/Game/DC/BoaterTown/Yacht/SM_BT_YachtFlood", "flood_housing"],
                  ["nav lens white", "/Game/DC/Lights/SM_DC_NavLamp_White", "nav_white"],
                  ["nav lens red", "/Game/DC/Lights/SM_DC_NavLamp_Red", "nav_red"],
                  ["nav lens green", "/Game/DC/Lights/SM_DC_NavLamp_Green", "nav_green"],
                  ["beacon (red)", "/Game/DC/Lights/SM_DC_Beacon_Red", "beacon_red"]]

# components the workbench never offers to move (hull, physics, cameras, base parts the boats hide)
NOT_MOVABLE = re.compile(r"^(Mesh|Body|Walk\w*|Wheel\d|CargoSpace_GEN_VARIABLE|CameraSpringArm|CockpitCamera|Dashboard|SteeringWheel|"
                         r"\w*SideMirror\w*|BlinkerLight_\d+|TaliLight_\d+|MTVehicleDoor\d*|Constraint_\w+|BTDetails\w*)(_GEN_VARIABLE)?$")


# Light roles (23 Nov 2026). In this game a light's behaviour comes from its component (cloned with its type) and, for the
# Boater Town lights, from its NAME, which the boats plugin switches by prefix (mt_loader/plugins/boats.cpp): QX_DeckLight*
# follow the headlights, QX_CabinLight* the interior light (L), QX_BeaconLight1..6 flash red and 7..10 green with the engine.
# Car lamp MESHES work by material slot name instead (memory dc-lamp-slots: Left/RightTailLight flash, TailLight does not,
# BrakeLight, SideMarkerLight). role: (label, name prefix, source components by priority, donor (file, component), switch)
_TUG = "D:/MTLiveMap/dc_work/cook_tuglights/MTMapAddon/Content/DC/BoaterTown/BP_DC_TugLightsDonor.uasset"
_SHIP = "D:/MTLiveMap/dc_work/cook_shiplights/MTMapAddon/Content/DC/BoaterTown/BP_DC_ShipLightsDonor.uasset"
LIGHT_ROLES = {
    "headlight": ("headlight: low beam", "HeadLight_WB", [r"HeadLight_(Left|Right)"], None, "headlights (the game keeps it on with high beam)"),
    "highbeam": ("headlight: high beam", "HighBeam_WB", [r"HighBeam\w*", r"HeadLight_(Left|Right)"], None, "high beam"),
    "tail": ("tail light", "TaliLight_WB", [r"Ta(l|i)liLight_\d+"], None, "lights on"),
    "brake": ("brake light", "BrakeLight_WB", [r"BrakeLight\w*"], None, "braking (cars: the BrakeLight mesh slot)"),
    "reverse": ("reverse light", "ReverseLight_WB", [r"ReverseLight_\d+"], None, "reverse gear"),
    "indicator_l": ("indicator left", "BlinkerLight_WBL", [r"BlinkerLight_0[13]"], None, "left indicator / hazards"),
    "indicator_r": ("indicator right", "BlinkerLight_WBR", [r"BlinkerLight_0[24]"], None, "right indicator / hazards"),
    "side_marker": ("side marker", "SideMarker_WB", [], None, "lights on (cars: the SideMarkerLight mesh slot)"),
    "deck_flood": ("deck flood / spotlight", "QX_DeckLight", [r"QX_DeckLight\d+"], (_SHIP, "QX_DeckLight5"), "with the headlights"),
    # a plain work spotlight: a real SpotLight (the tug donor's) named like a deck flood, so the boats plugin switches it
    # with the headlights, plus a visible lamp lens (LIGHT_LENS) at the same spot
    "spotlight": ("spotlight (work lamp)", "QX_DeckLightSpot", [r"QX_DeckLightSpot\d+"], (_TUG, "QX_DeckLight1"), "with the headlights"),
    # the lamps that come WITH a fixture: the barrel / the housing (a mesh) plus a real spot light on it. Their names start
    # with QX_DeckLight, so the boats plugin still switches them with the headlights.
    "projector": ("projector / searchlight", "QX_DeckLightProjector", [r"QX_DeckLightProjector\d+"], (_TUG, "QX_DeckLight1"), "with the headlights"),
    "flood_housing": ("deck flood with housing", "QX_DeckLightFlood", [r"QX_DeckLightFlood\d+"], (_TUG, "QX_DeckLight1"), "with the headlights"),
    "cabin": ("interior / cabin light", "QX_CabinLight", [r"QX_CabinLight\d+", r"(Front|Cabin)DomeLightSlot"], (_SHIP, "QX_CabinLight3"), "interior light (L)"),
    "nav_red": ("nav light red (port, steady)", "QX_DeckLightNavRed", [r"QX_DeckLightNavRed\w*", r"NavGlowRed\w*"], (_TUG, "QX_BeaconLight1"), "with the headlights"),
    "nav_green": ("nav light green (starboard, steady)", "QX_DeckLightNavGreen", [r"QX_DeckLightNavGreen\w*", r"NavGlowGreen\w*"], (_TUG, "QX_BeaconLight7"), "with the headlights"),
    "nav_white": ("nav light white (masthead / stern, steady)", "QX_DeckLightNavWhite", [r"QX_DeckLightNavWhite\w*"], (_SHIP, "QX_CabinLight3"), "with the headlights"),
    "beacon_red": ("beacon red (flashing, engine on)", "QX_BeaconLight", [r"QX_BeaconLight[1-6]"], (_TUG, "QX_BeaconLight1"), "engine on, red phase"),
    "beacon_green": ("beacon green (flashing, engine on)", "QX_BeaconLight", [r"QX_BeaconLight([7-9]|10)"], (_TUG, "QX_BeaconLight7"), "engine on, green phase"),
}
# What each role BUILDS (the "+ light" menu shows it): the fixture meshes and the cone the lamps come with.
ROLE_BUILDS = {
    "projector": "the barrel SM_BT_YachtProjector + a real spot light (narrow cone, long reach)",
    "flood_housing": "the housing SM_BT_YachtFlood + a real spot light (wide cone)",
}
# the fixture a role brings with it: the mesh, the cone (the workbench's full cone degrees) and the reach (cm)
LIGHT_FIXTURE = {"projector": {"mesh": "/Game/DC/BoaterTown/Yacht/SM_BT_YachtProjector", "angle_deg": 36.0, "inner_deg": 12.0, "range": 20000.0},
                 "flood_housing": {"mesh": "/Game/DC/BoaterTown/Yacht/SM_BT_YachtFlood", "angle_deg": 120.0, "inner_deg": 50.0, "range": 8000.0}}
# the visible lamp of a role the build adds (a lens mesh, so the light is a thing you can see on the boat)
LIGHT_LENS = {"spotlight": "/Game/DC/Lights/SM_DC_NavLamp_White"}
# roles one light may combine (multi-select). Beam: a headlight component lights on Low AND High unless bHighBeamOnly=1,
# which the boats plugin shows on High only (boats.cpp beams(), 22 Nov) -- so {low, high} = 0, {high} = 1, and "low only"
# does not exist in this game (it is shown as low + high). Tail + brake: recorded (a car lamp works by its mesh slot).
ROLE_GROUPS = [["headlight", "highbeam"], ["tail", "brake"]]
BEAM = {"headlight", "highbeam"}
SPOT_ROLES = {"headlight", "highbeam", "deck_flood", "spotlight", "projector", "flood_housing"}     # SpotLights (cone); cabin / nav / beacon lights are PointLights
# per-lamp settings the build writes when changed: doc key -> (property, factor); cone keys only on SpotLights
LIGHT_SETTINGS = {"range": ("AttenuationRadius", 1), "angle_deg": ("OuterConeAngle", 0.5), "inner_deg": ("InnerConeAngle", 0.5), "intensity_ue": ("Intensity", 1)}


def roles_of(x):
    """a light's role list (files from before multi-roles carry only "role")"""
    return list(x.get("roles") or ([x["role"]] if x.get("role") else []))


BOAT_ROLES = [k for k in LIGHT_ROLES if k not in ("brake", "side_marker")]
CAR_ROLES = [k for k in LIGHT_ROLES if not k.startswith(("deck_", "cabin", "nav_", "beacon_"))] + ["deck_flood"]


def light_role(name):
    """the role of an existing light from its component / socket name (None = unknown)"""
    n = re.sub(r"_GEN_VARIABLE$", "", name or "")
    if re.match(r"QX_BeaconLight(\d+)$", n): return "beacon_green" if 7 <= int(n[14:]) <= 10 else "beacon_red"
    if re.match(r"Tail_(Left|Right)$", n): return "tail"
    if re.match(r"Blinker_Front(Left)?$", n) and "Left" in n: return "indicator_l"
    if re.match(r"Blinker_FrontRight$", n): return "indicator_r"
    if n.startswith("Reverse"): return "reverse"
    for k, (_, _, pats, _, _) in LIGHT_ROLES.items():
        if any(re.fullmatch(p, n) for p in pats): return k
    if n.startswith("QX_DeckLight"): return "deck_flood"
    return None


def jload(p, default=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def vehicles():
    """{key: {kit, display, pack, ref}} the same way biceps_parts.py names them (key = display without spaces)."""
    refs = jload(os.path.join(ROOT, "kit_cars_refs.json"), {}) or {}
    out = {k: {"kit": f, "display": k, "ref": refs.get(f, {})} for k, f in HAND.items()}
    for name, r in refs.items():
        if not isinstance(r, dict) or r.get("dropped") or "display" not in r: continue
        out[r["display"].replace(" ", "")] = {"kit": name, "display": r.get("label", r["display"]), "ref": r}
    taken = {v["kit"] for v in out.values()}
    if os.path.isdir(KIT):     # kit folders no vehicle maps to (other presets): reachable by folder name
        for d in sorted(os.listdir(KIT)):
            if d not in taken and os.path.isdir(os.path.join(KIT, d)) and os.path.exists(os.path.join(KIT, d, "info.json")):
                out["kit:" + d] = {"kit": d, "display": d + " (kit only)", "ref": {}}
    for e in (jload(os.path.join(ROOT, "vehicles_boats.json"), {}) or {}).get("vehicles", []):
        k = e.get("new_id", "").split("_", 1)[-1]
        if not e.get("boat"): continue                              # the helicopter has no boat block
        fb = boat_hull(e)[0]                                       # the boat LIST is the pipeline's, not a table here
        out[k if k not in out else "boat:" + k] = {"kit": "factory/" + os.path.dirname(fb), "display": e.get("display_name", k),
                                                   "ref": {}, "boat": e, "dir": os.path.join(FACTORY, os.path.dirname(fb))}
    return out


def fit_fbx(v, mesh):
    """the factory FBX of a fitting's /Game mesh (radar pods, the sub's instruments, every part on a boat), searched by
    name: (key, abs path) or None"""
    n = (mesh or "").rsplit("/", 1)[-1].split(".")[0]
    if n in MESH_ALIAS:                       # a mesh whose factory FBX has another name (the DC beacon lens)
        p = MESH_ALIAS[n]
        return ("fit/" + n + ".fbx", p) if os.path.exists(p) else None
    for d in (v.get("dir"), os.path.join(FACTORY, "radar"), os.path.join(FACTORY, "sub"), os.path.join(FACTORY, "winch"),
              os.path.join(FACTORY, "lights"), os.path.join(FACTORY, "details"), os.path.join(FACTORY, "ship"),
              os.path.join(FACTORY, "cargoship"), os.path.join(FACTORY, "ferry"), os.path.join(FACTORY, "yacht"),
              os.path.join(FACTORY, "tug"), os.path.join(FACTORY, "smallboats"), os.path.join(FACTORY, "sub")):
        if n and d and os.path.exists(os.path.join(d, n + ".fbx")): return "fit/" + n + ".fbx", os.path.join(d, n + ".fbx")
    return None


def fit_meshes(v):
    """{key: abs path} for every fitting of a boat whose mesh has a factory FBX (shown in the view)"""
    out = {}
    for n, c in boat_components(v["boat"])[0].items():      # the lamp bodies (the ones a lamp wears)
        if "Light" in (c.get("lineage") or "") or "Lamp" in (c.get("lineage") or ""):
            body = LAMP_BODIES.get(light_role(n))
            if body and (f := fit_fbx(v, body)): out[f[0]] = f[1]
    for n, c in boat_components(v["boat"])[0].items():
        if c.get("mesh") and (f := fit_fbx(v, c["mesh"])): out[f[0]] = f[1]
    for n in ("SM_DC_TugWinch_Body", "SM_DC_TugWinch_Drum"):      # the tug tow winch, drawn at winch slots that take it
        if (f := fit_fbx(v, n)): out[f[0]] = f[1]
    return out


def vdir(v): return v.get("dir") or os.path.join(KIT, v["kit"])


def kit_files(v):
    d = vdir(v)
    if v.get("boat"):
        b = boat_hull(v["boat"])
        out = {n: n for n in (os.path.basename(b[0]), b[2]) if n and os.path.exists(os.path.join(d, n))}
        out.update(fit_meshes(v))                 # radar pods etc.: "fit/<name>.fbx" -> its file under dc_work/factory
        return out
    if not os.path.isdir(d): return {}
    files = {}
    for n in sorted(os.listdir(d)):
        if n.lower().endswith(".fbx"):
            files[n] = n
    pd = os.path.join(d, "parts")
    if os.path.isdir(pd):
        for n in sorted(os.listdir(pd)):
            if n.lower().endswith(".fbx"): files["parts/" + n] = "parts/" + n
    return files


def body_fbx(v, files):
    if v.get("boat"): return os.path.basename(boat_hull(v["boat"])[0])
    return next((f for f in files if f.endswith("_Body.fbx") and "/" not in f), None)


def add(a, b): return [round(x + y, 2) for x, y in zip(a, b)]


def parse_props(s):
    out = {}
    for part in s.split(","):
        if "=" in part:
            k, val = part.split("=", 1)
            try: out[k] = [float(x) for x in val.split(":")] if ":" in val else (float(val) if re.fullmatch(r"-?[\d.]+", val) else val)
            except ValueError: out[k] = val          # an object path with a colon in it
    return out


def written_components(key):
    """What vehicles_biceps.json currently writes per component (set-component-props --vec/--float), last op wins."""
    cfg = jload(os.path.join(ROOT, "vehicles_biceps.json"), {}) or {}
    e = next((v for v in cfg.get("vehicles", []) if v.get("new_id", "").split("_", 1)[-1] == key), None)
    comps = {}
    if not e: return None, comps
    for m in e.get("modifications", []):
        if m.get("type") != "injector_ops": continue
        for o in m.get("ops", []):
            if o and o[0] == "set-component-props" and "--export" in o:
                c = o[o.index("--export") + 1]
                for flag in ("--vec", "--float"):
                    if flag in o: comps.setdefault(c, {}).update(parse_props(o[o.index(flag) + 1]))
    return e.get("new_id"), comps


def rot_from_normal(n):
    """[pitch, yaw, roll] whose X axis is -n (kit_cars.mirror_ops: the game's mirror quad reflects along local -X)."""
    F = [-c for c in n]
    return [round(math.degrees(math.asin(max(-1.0, min(1.0, F[2])))), 2), round(math.degrees(math.atan2(F[1], F[0])), 2), 0]


def seed(key, v):
    """A first document from what the pipeline already knows, effective values (adjustments folded in)."""
    kit, r = v["kit"], v["ref"]
    i = jload(os.path.join(KIT, kit, "info.json"), {}) or {}
    socks = (jload(os.path.join(DC, "car_sockets.json"), {}) or {}).get(key, {})
    cabin = (jload(os.path.join(DC, "cabin.json"), {}) or {}).get(key) or {}
    dash = (jload(os.path.join(DC, "car_dash.json"), {}) or {}).get(key)
    arch = jload(os.path.join(KIT, kit, "arch.json"), {}) or {}
    hull = jload(os.path.join(KIT, kit, "hull.json"), {}) or {}
    new_id, comps = written_components(key)
    S = lambda n: socks[n]["loc"] if n in socks else None
    bmin, bmax = i.get("body_min", [-200, -90, 0]), i.get("body_max", [200, 90, 150])
    H = bmax[2] - bmin[2]
    wheels = dict(i.get("wheels") or {})
    for k, n in {"wheel_fl": "DC_Wheel_1", "wheel_fr": "DC_Wheel_2", "wheel_rl": "DC_Wheel_3", "wheel_rr": "DC_Wheel_4"}.items():
        if S(n) and wheels.get(k): wheels[k] = [*S(n), *wheels[k][3:]]
    fx = (wheels.get("wheel_fl") or [120])[0]; rx = (wheels.get("wheel_rl") or [-120])[0]

    # steering (kit_cars.info): refs steer (trucks) > kit measurement > body proportions; + steer_adj
    st = copy.deepcopy(i.get("steering")) if i.get("steering") else None
    if r.get("steer"): st = {"centre": r["steer"], "tilt_deg": -20.0}
    if not st: st = {"centre": [round(fx - 0.36 * (fx - rx), 1), -46.0, round(bmin[2] + 0.64 * H, 1)], "tilt_deg": -20.0}
    if r.get("steer_adj"): st["centre"] = [round(st["centre"][0] + r["steer_adj"][0], 1), st["centre"][1], round(st["centre"][2] + r["steer_adj"][1], 1)]
    own = bool(i.get("steering_wheel_mesh"))
    off = (0, 0) if own else WHEEL_FROM_STEER
    sw_loc = [round(st["centre"][0] + off[0], 1), st["centre"][1], round(st["centre"][2] + off[1], 1)]
    ring = r.get("steer_ring")

    # seats (kit_cars.apply_sockets): DC_ sockets, + refs seat_adj
    adj = r.get("seat_adj") or {}
    sd = S("DC_Driver_Bum") or i.get("seat_driver") or [round(st["centre"][0] - 38, 1), st["centre"][1], round(bmin[2] + 0.265 * H, 1)]
    joints = {"neck": S("DC_Driver_Neck") or add(sd, [-8, 0, 62]), "knee_l": S("DC_Driver_Knee") or add(sd, [45, -12, 12]),
              "knee_r": S("DC_Driver_Knee_2") or add(sd, [45, 12, 12]), "foot": S("DC_Driver_Foot") or add(sd, [85, 0, -22])}
    rel = {k: [a - b for a, b in zip(p, sd)] for k, p in joints.items()}
    pov = S("DC_Driver_POV") or add(sd, [SEAT_FROM_CUSHION[0] + CAMERA_FROM_SEAT[0], 0, SEAT_FROM_CUSHION[1] + CAMERA_FROM_SEAT[1]])

    def seat(name, socket, bum, d):
        b = add(bum, d or [0, 0, 0])
        s = {"name": name, "socket": socket, "bum": b, "scale": 1.0, "show": True,
             **{k: add(b, rel[k]) for k in rel}}
        kl, kr, ft = s.pop("knee_l"), s.pop("knee_r"), s.pop("foot")
        s.update(knee_l=kl, knee_r=kr, foot_l=[ft[0], kl[1], ft[2]], foot_r=[ft[0], kr[1], ft[2]])
        return s
    seats = [seat("driver", "DC_Driver_Bum", sd, adj.get("driver"))]
    seats[0]["pov"] = add(pov, adj.get("driver") or [0, 0, 0])
    p1 = S("DC_Passenger_1_Bum") or i.get("seat_passenger") or [sd[0], -sd[1], sd[2]]
    seats.append(seat("passenger_1", "DC_Passenger_1_Bum", p1, adj.get("passenger")))
    for n in (2, 3):
        if S(f"DC_Passenger_{n}_Bum"): seats.append(seat(f"passenger_{n}", f"DC_Passenger_{n}_Bum", S(f"DC_Passenger_{n}_Bum"), adj.get("rear")))

    # mirrors
    side = {}
    for s_, n in (("L", "l"), ("R", "r")):
        g = i.get("mirror_glass_" + n)
        loc = (r.get("side_mirrors") or [None, None])[0 if s_ == "L" else 1] or (g or {}).get("c")
        if not loc: continue
        side[s_] = {"enabled": True, "loc": loc, "rot": rot_from_normal(g["n"]) if g else [0, 0, 0],
                    "glass": {"shape": "rect", "w": (g or {}).get("w", 14.0), "h": (g or {}).get("h", 10.0),
                              "segments": 24, "corner": 2.0, "sides": 6, "apex": "top", "points": []},
                    "source": "refs side_mirrors" if r.get("side_mirrors") else "kit mirror_glass_" + n}
    room_loc = cabin.get("mirror") or i.get("mirror_room") or S("DC_RearViewMirror")
    room = {"enabled": r.get("room_mirror", True) is not False and bool(room_loc),
            "loc": room_loc or [round(st["centre"][0] + 35, 1), 0.0, round(st["centre"][2] + 55, 1)], "rot": [0, 0, 0],
            "glass": {"shape": "rounded", "w": 24.0, "h": 7.0, "segments": 24, "corner": 2.5, "sides": 6, "apex": "top", "points": []}}

    # exhausts (kit_cars.sockets) + refs add_exhaust pipes
    half_w = (bmax[1] - bmin[1]) / 2
    ex = [{"name": "Exhaust_Left", "loc": [bmin[0] + 4, -round(half_w * 0.45, 1), bmin[2] + 14], "rot": [0, 180, 0], "r": 4.0, "add_mesh": False},
          {"name": "Exhaust_Right", "loc": [bmin[0] + 4, round(half_w * 0.45, 1), bmin[2] + 14], "rot": [0, 180, 0], "r": 4.0, "add_mesh": False}]
    for n, (x, y, z, rr) in enumerate(r.get("add_exhaust") or []):
        ex.append({"name": f"AddExhaust_{n}", "loc": [x, y, z], "rot": [0, 180, 0], "r": rr, "add_mesh": True})

    # interior lights: cabin.json domes (FrontDomeLightSlot, CabinDomeLightSlot) else the DC_InteriorLight socket
    domes = cabin.get("dome") or ([S("DC_InteriorLight")] if S("DC_InteriorLight") else [])
    lamp = {"colour": "#fff1d6", "emissive": 4.0}
    ilights = [{"name": ("FrontDomeLightSlot", "CabinDomeLightSlot")[k] if k < 2 else f"DomeLight_{k}", "loc": d,
                "enabled": r.get("interior_light") is not False, "colour": "#ffe8c0", "intensity": 1.0, "radius": 120.0,
                "bulb": {"shape": "disc", "size": 6.0}, "material": dict(lamp)} for k, d in enumerate(domes)]

    # the car's own light components (kit info lights + light_aim, sockets fill the lamps the kit missed)
    lamp_sock = {"HeadLight_Left": "DC_HeadLight_Tail_1", "HeadLight_Right": "DC_HeadLight_Tail_2",
                 "Blinker_FrontLeft": "DC_LeftIndicatorLight_Tail_1", "Blinker_FrontRight": "DC_RightIndicatorLight_Tail_1",
                 "Tail_Left": "DC_BrakeLight_Tail_1", "Tail_Right": "DC_BrakeLight_Tail_2", "Reverse": "DC_ReverseLight_Tail_1"}
    spots = []
    for k, loc in (i.get("lights") or {}).items():
        loc = loc or (S(lamp_sock[k]) if k in lamp_sock and k != "Reverse" else None)
        if not loc: continue
        aim = (i.get("light_aim") or {}).get(k)
        rear = k.startswith(("Tail", "Reverse"))
        spots.append({"name": k, "kind": "lamp", "role": light_role(k), "loc": loc, "rot": rot_from_normal([-c for c in aim["normal"]]) if aim else [0, 180 if rear else 0, 0],
                      "colour": "#ff3020" if k.startswith("Tail") else "#ffb000" if k.startswith("Blinker") else "#ffffff",
                      "intensity": 2.0, "angle_deg": 35.0, "range": 1500.0 if k.startswith("HeadLight") else 300.0})

    custom = [{"name": k, "loc": loc, "rot": [0, 0, 0]} for k, loc in (i.get("sockets") or {}).items()]
    custom += [{"name": n, "loc": socks[n]["loc"], "rot": socks[n].get("rot", [0, 0, 0])} for n in socks
               if n.startswith(("DC_Utility_", "DC_ControlPanel"))]

    # suspension: per-axle values as vehicles_biceps.json writes them today (Wheel0 = front, Wheel2 = rear)
    axle = lambda c: {k: comps.get(c, {}).get(k) for k in ("SpringK", "SpringBoundDamping", "SpringReboundDamping", "SpringLength")}
    kind = "race" if r.get("race") else ("sports" if any(t in kit.lower() for t in ("sports", "sk_sport", "exotic")) else "street")
    cen = hull.get("centroid")
    susp = {"curb_kg": r.get("curb"), "front_share": r.get("front"), "drive": r.get("drive") or ("awd" if r.get("awd") else None),
            "engine_pos": r.get("engine_pos") or "front", "engine": r.get("engine"), "stiffness": {"race": 1.5, "sports": 1.25}.get(kind, 1.0),
            "ride_adj_cm": r.get("ride_adj") or [0, 0], "axles": {"front": axle("Wheel0"), "rear": axle("Wheel2")},
            "wheels": {k: {"x": w[0], "y": w[1], "z": w[2], "d": w[3], "w": w[4]} for k, w in wheels.items() if w},
            "arch": arch,
            "com": {"mode": "auto", "loc": [round(cen[0] * 100, 1), round(-cen[1] * 100, 1) + 0.0, round(cen[2] * 100, 1)] if cen else
                    [round(rx + (r.get("front") or 0.5) * (fx - rx), 1), 0, round(bmin[2] + 0.35 * H, 1)]},
            "engine_loc": comps.get("Engine", {}).get("RelativeLocation")}

    return {
        "schema": SCHEMA, "vehicle": key, "vehicle_id": new_id, "kit": kit, "display": v["display"],
        "frame": "unreal_cm_x_forward_y_right_z_up", "rotation_order": "pitch_yaw_roll_deg",
        "mesh": {"fbx": None, "scale": None, "up": "y", "mirror_y": False},
        "steering_wheel": {"loc": sw_loc, "rot": [st["tilt_deg"], 0, 0], "centre": st["centre"], "tilt_deg": st["tilt_deg"],
                           "radius": (ring or {}).get("r", 18.0), "own_mesh": own, "show": True,
                           "flag": {"ring": ring, "mesh": None, "material_slots": [], "faces": {}, "bbox": None, "fbx_stamp": None}},
        "dashboard": {"loc": (dash or {}).get("loc") or list(DASHBOARD_LOC), "tilt": (dash or {}).get("tilt", DASH_TILT),
                      # a tablet car's dash hangs on DC_Dash = the steering centre, unrotated (kit_cars.sockets, apply_car_dash)
                      "anchor": {"socket": "DC_Dash", "loc": list(st["centre"]), "rot": [0, 0, 0], "from": "kit_cars.sockets"} if (dash or {}).get("tablet") else None,
                      "socket": S("DC_Dashboard"), "car_dash": copy.deepcopy(dash) if dash else None},
        "room_mirror": room, "side_mirrors": side, "exhausts": ex, "seats": seats,
        "interior_lights": ilights, "spotlights": spots, "custom_sockets": custom,
        "parts": vehicle_parts(key, v),
        "suspension": susp, "notes": "",
        "derived_from": {"info": f"dc_work/factory/kit/{kit}/info.json", "sockets": "dc_work/car_sockets.json" if socks else None,
                         "cabin": "dc_work/cabin.json" if cabin else None, "car_dash": "dc_work/car_dash.json" if dash else None,
                         "refs": "kit_cars_refs.json" if r else None, "vehicles": "vehicles_biceps.json" if new_id else None,
                         "at": time.strftime("%Y-%m-%d %H:%M")},
    }


def boat_components(e):
    """Replay a boat entry's injector_ops into {export: {lineage, RelativeLocation, RelativeRotation, RelativeScale3D, ...}}
    (last op wins), the way the injector builds the blueprint: a clone copies its source, remove-scs-node drops a node.
    Positions stay in HULL space (the mesh's own frame): a ship's final shift-root-children moves every root child, hull
    included, by the same amount, so nothing moves relative to the hull; the shift is returned separately."""
    wb = (e.get("_workbench") or {}).get("ops") or []
    ops = [o for m in e.get("modifications", []) if m.get("type") == "injector_ops" for o in m.get("ops", []) if o not in wb]
    comps, shift = {}, [0.0, 0.0, 0.0]
    fl = lambda o, k: o[o.index(k) + 1] if k in o else None
    vec3 = lambda t: [float(x) for x in re.split("[,:]", t)]
    for o in ops:
        if not o: continue
        if o[0] == "set-component-props" and fl(o, "--export"):
            c = comps.setdefault(fl(o, "--export"), {"lineage": fl(o, "--export")})
            for flag in ("--vec", "--rotator", "--float", "--int", "--bool", "--fname", "--object"):
                if fl(o, flag): c.update(parse_props(fl(o, flag)))
            for part in (fl(o, "--enum") or "").split(","):
                if "=" in part: c[part.split("=", 1)[0]] = part.split("=", 1)[1].split("::")[-1]
        elif o[0] == "vehicle-clone-component":
            c = comps[fl(o, "--name") + "_GEN_VARIABLE"] = copy.deepcopy(comps.get(fl(o, "--from"), {"lineage": fl(o, "--from")}))
            c["added"] = True
            if fl(o, "--loc"): c["RelativeLocation"] = vec3(fl(o, "--loc"))
            if fl(o, "--int"): c.update(parse_props(fl(o, "--int")))
        elif o[0] == "vehicle-mesh-component":
            c = comps.setdefault(fl(o, "--name") + "_GEN_VARIABLE", {})
            c.update(lineage=fl(o, "--name"), mesh=fl(o, "--mesh"), parent=fl(o, "--parent") or "Mesh", added=True)
            if fl(o, "--loc"): c["RelativeLocation"] = vec3(fl(o, "--loc"))
            if fl(o, "--rot"): c["RelativeRotation"] = vec3(fl(o, "--rot"))
        elif o[0] == "move-scs-node":
            c = comps.setdefault(fl(o, "--name") + "_GEN_VARIABLE", {"lineage": fl(o, "--name")})
            c["parent"] = fl(o, "--parent") or ("node:" + fl(o, "--parent-node") if fl(o, "--parent-node") else c.get("parent"))
            if fl(o, "--loc"): c["RelativeLocation"] = vec3(fl(o, "--loc"))
            if fl(o, "--rot"): c["RelativeRotation"] = vec3(fl(o, "--rot"))
        elif o[0] == "vehicle-crane-joint":     # a jointed body's frame is the joint's: moving it alone tears the joint
            for k in ("--component1", "--component2"):
                if fl(o, k) and fl(o, k) != "Mesh": comps.setdefault(fl(o, k) + "_GEN_VARIABLE", {"lineage": fl(o, k)})["jointed"] = True
        elif o[0] == "vehicle-donor-component":
            comps.setdefault(fl(o, "--name") + "_GEN_VARIABLE", {}).update(lineage=fl(o, "--donor-component"), added=True)
        elif o[0] == "remove-scs-node":
            for n in (fl(o, "--name"), fl(o, "--name") + "_GEN_VARIABLE"): comps.pop(n, None)
        elif o[0] == "shift-root-children":
            shift = [a + b for a, b in zip(shift, vec3(fl(o, "--by")))]
    return comps, shift


# The hull sockets as the game has them: read from the COOKED hull the Boater Town build ships (StaticMeshSocket exports;
# MTBPInjector inspect-export, read-only, cached per file mtime). The hard-coded BOATS values are only the fallback.
COOKED = r"C:/Users/Milea/Documents/Unreal Projects/MTMapAddon/Saved/Cooked/Windows/MTMapAddon/Content"
INJECTOR = os.path.join(ROOT, "MTBPInjector", "bin", "Release", "net8.0", "MTBPInjector.exe")
_sock_cache = {}


def hull_sockets(e):
    """{socket: (loc, rot)} of the boat's hull mesh (the Mesh component's StaticMesh), {} when unreadable"""
    mesh = next((o[o.index("--object") + 1].split("=", 1)[1] for m in e.get("modifications", []) if m.get("type") == "injector_ops"
                 for o in m.get("ops", []) if o[:3] == ["set-component-props", "--export", "Mesh"] and "--object" in o
                 and o[o.index("--object") + 1].startswith("StaticMesh=")), None)
    if not mesh or not mesh.startswith("/Game/"): return {}
    f = os.path.join(COOKED, mesh[len("/Game/"):].split(".")[0] + ".uasset")
    try: key = (f, os.path.getmtime(f))
    except OSError: return {}
    if key not in _sock_cache:
        import subprocess
        mp = next((os.path.join(ROOT, "mappings", n) for n in sorted(os.listdir(os.path.join(ROOT, "mappings")), reverse=True) if n.endswith(".usmap")), None)
        try:
            out = subprocess.run([INJECTOR, "inspect-export", "--cell", f, "--mappings", mp, "--limit", "99", "--deep", "--class", "StaticMeshSocket"],
                                 capture_output=True, text=True, timeout=60).stdout
        except (OSError, subprocess.SubprocessError): out = ""
        socks, cur_ = {}, None
        for line in out.splitlines():
            if (m := re.search(r'SocketName: "([^"]+)"', line)): cur_ = socks[m.group(1)] = [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]
            elif cur_ and (m := re.search(r"RelativeLocation: \(([^)]+)\)", line)): cur_[0] = [round(float(x), 2) for x in m.group(1).split(",")]
            elif cur_ and (m := re.search(r"RelativeRotation: Rot\(P([-\d.eE]+), Y([-\d.eE]+), R([-\d.eE]+)\)", line)): cur_[1] = [round(float(x), 2) for x in m.groups()]
        _sock_cache[key] = socks
    return _sock_cache[key]


def dash_frame(dc, steer, dash_sock, dash, cooked=None):
    name = dc.get("DashboardAttachSocketName") or "SteeringWheel"
    socks = {"SteeringWheel": (steer[0], [steer[1] or 0, 0, 0]) if steer and steer[0] else None, "DC_Dash": (dash_sock, [0, 0, 0]) if dash_sock else None}
    socks.update({k: tuple(v) for k, v in (cooked or {}).items()})          # the cooked hull wins
    a = socks.get(name) or socks.get("DC_Dash") or socks.get("SteeringWheel")
    mesh = str(dc.get("DashboardMesh") or "")
    r = dc.get("DashboardMeshRotation") or [-(dash or {}).get("tilt", DASH_TILT) if isinstance((dash or {}).get("tilt", DASH_TILT), (int, float)) else -DASH_TILT, 0, 0]
    return {"loc": dc.get("DashboardMeshLocation") or (dash or {}).get("loc") or list(DASHBOARD_LOC), "tilt": round(-r[0], 2),
            "anchor": {"socket": name, "loc": list(a[0]), "rot": list(a[1]), "from": "cooked hull" if name in (cooked or {}) else "fallback"} if a else None, "socket": dash_sock,
            "car_dash": copy.deepcopy(dash) if dash else None,
            # every socket the dash can hang on, for the attach choice; the mesh, and whether it is this boat's own
            # (car_dash.py builds SM_<key>_Dash from car_dash.json[key]) or shared with other boats (the tug's console)
            "sockets": {k: {"loc": list(v_[0]), "rot": list(v_[1])} for k, v_ in socks.items() if v_ and k in ("DC_Dash", "SteeringWheel")},
            "mesh": mesh or None}


DASH_DESIGNER_ONLY = ("loc", "tilt")         # + every "_..." key: designer / comment state car_dash.py does not build


def dash_content(cd):
    """the part of a car_dash.json entry that is IN the dash mesh (or its gauge / screen ops)"""
    return {k: v for k, v in (cd or {}).items() if not k.startswith("_") and k not in DASH_DESIGNER_ONLY}


def dash_owner(key, mesh):
    """the boat whose car_dash.json entry builds this dash mesh (/Game/DC/Vehicles/<key>/SM_<key>_Dash), else None"""
    m = re.fullmatch(r"/Game/DC/Vehicles/(\w+)/SM_(\w+)_Dash", mesh or "")
    return m.group(1) if m and m.group(1) == m.group(2) == key else None


def boat_info(v):
    """info.json stand-in: body box from the boat block's hull box ([x0, x1, y0, y1, z0, z1], vehicle frame), minus the shift."""
    h = v["boat"]["boat"].get("hull") or [-500, 500, -200, 200, 0, 300]
    _, sh = boat_components(v["boat"])
    return {"body_min": [h[0] - sh[0], h[2] - sh[1], h[4] - sh[2]], "body_max": [h[1] - sh[0], h[3] - sh[1], h[5] - sh[2]]}


def panel_controls(e, seat):
    """the controls a control-panel seat carries: the entry's vehicle-seat-controls picks, one name per pick
    (the third field: "Crane Up>Constraint_Ramp>Ramp Down>3" -> "Ramp Down")"""
    name = seat.removesuffix("_GEN_VARIABLE")
    for m in e.get("modifications", []):
        if m.get("type") != "injector_ops": continue
        for o in m.get("ops", []):
            if not o or o[0] != "vehicle-seat-controls" or "--seat" not in o: continue
            if o[o.index("--seat") + 1] != name: continue
            pick = o[o.index("--pick") + 1] if "--pick" in o else ""
            return [x.split(">")[2].strip() for x in pick.split(";") if x.count(">") >= 2 and x.split(">")[2].strip()]
    return []


def panel_label(names):
    """what a panel controls: the subjects without their action word ("Ramp Down" -> "Ramp"), one short label + the list"""
    subs = []
    for n in names:
        b = re.sub(r"\s+(Open|Close|Up|Down)$", "", n).strip()
        if b and b not in subs: subs.append(b)
    if not subs: return "", []
    label = subs[0] if len(subs) == 1 else f"{subs[0]} +{len(subs) - 1} more"
    return label, subs


# The parts a vehicle carries (the game's fitted parts: the lamps, the radar, the props, the winches, the panels, the
# seats): the workbench lists them in a "Parts" group, so you can see what is on a vehicle and share the list.
PART_ROLES = ["lights", "radar", "seats", "winches", "panels", "props", "other"]


def part_role(n):
    """the group a part is listed under"""
    n = (n or "").lower()
    if any(k in n for k in ("light", "lamp", "headlight", "tali", "blinker", "reverse", "beacon", "flood", "projector")): return "lights"
    if any(k in n for k in ("radar", "dash", "instrument", "screen")): return "radar"
    if "seat" in n: return "seats"
    if any(k in n for k in ("winch", "crane", "anchor", "hook")): return "winches"
    if any(k in n for k in ("panel", "control", "console", "gauge")): return "panels"
    if any(k in n for k in ("prop", "rudder", "mast", "davit", "cabinet", "door", "wheel", "mirror", "exhaust",
                            "fence", "rail", "cannon", "net", "crate", "seatzone")): return "props"
    return "other"


# A lamp is a FOLDER: its light plus the fixture meshes that make it up (the yacht's SM_BT_BowSpot barrel / SM_BT_YachtFlood
# housing, the coasters' SM_BT_ProjLens 2.7 cm in front of the light, the ferry's nav lens 25 cm off its beacon light).
# Rule: a mesh on the hull (parent Mesh, not jointed, not a node child, not baked at 0,0,0) belongs to the lamp named
# <light>Lens / <light>Body (what the workbench builds), else to the NEAREST hull light within LAMP_R cm. The radars on the
# yacht / fishing boat stand 64-75 cm from a light, so they stay fittings.
LAMP_R = 30.0


def lamp_members(comps, lights):
    """{light export: [fixture mesh exports]} (every light a key, [] when bare)"""
    hull = lambda c: (c.get("parent") or "Mesh") == "Mesh"
    placed = [ln for ln in lights if hull(comps[ln]) and any(comps[ln].get("RelativeLocation") or [])]
    out = {ln: [] for ln in lights}
    for n, c in comps.items():
        if n in lights or not c.get("mesh") or not any(c.get("RelativeLocation") or []) or c.get("jointed") or not hull(c) or NOT_MOVABLE.match(n): continue
        base = n.removesuffix("_GEN_VARIABLE")
        ln = next((ln for ln in placed if re.fullmatch(re.escape(ln.removesuffix("_GEN_VARIABLE")) + "(Lens|Body)", base)), None)
        if not ln:
            d, ln = min(((math.dist(c["RelativeLocation"], comps[l]["RelativeLocation"]), l) for l in placed), default=(LAMP_R + 1, None))
            if d > LAMP_R: continue
        out[ln].append(n)
    return out


def lamp_pairs(comps, v, lights):
    """({light export: [its fixture meshes]}, every fixture mesh) -- see lamp_members"""
    out = lamp_members(comps, lights)
    return out, {m for ms in out.values() for m in ms}


def vehicle_parts(key, v):
    """the parts the game fits on a vehicle, with where they are: the boats' blueprint (the entry's ops) and the cars'
    (the components the pipeline writes + the kit's lamps). Read-only."""
    out = []
    if v.get("boat"):
        comps, _ = boat_components(v["boat"])
        lights = {n: c for n, c in comps.items() if ("Light" in (c.get("lineage") or "") or "Lamp" in (c.get("lineage") or "")) and not c.get("mesh")}
        _, paired = lamp_pairs(comps, v, lights)
        for n, c in comps.items():
            if n in paired: continue          # the fixture of a lamp: it is listed with the lamp
            if c.get("jointed") or NOT_MOVABLE.match(n) or "RelativeLocation" not in c: continue
            mesh, lin = c.get("mesh"), c.get("lineage") or ""
            if not mesh and not any(k in n + lin for k in ("Light", "Lamp")): continue
            fb = fit_fbx(v, mesh) if mesh else None
            out.append({"name": n.replace("_GEN_VARIABLE", ""), "component": n, "role": part_role(n + " " + lin),
                        "loc": [round(x, 2) for x in c["RelativeLocation"]], "rot": rot_of(n, c), "mesh": mesh,
                        "fbx": fb[0] if fb else None})
        return out
    _, comps = written_components(key)          # the cars: the components the pipeline writes for this car
    for n, c in comps.items():
        if "RelativeLocation" not in c: continue
        out.append({"name": n.replace("_GEN_VARIABLE", ""), "component": n, "role": part_role(n),
                    "loc": [round(x, 2) for x in c["RelativeLocation"]], "rot": [0, 0, 0], "mesh": c.get("StaticMesh")})
    i = jload(os.path.join(KIT, v["kit"], "info.json"), {}) or {}       # and the lamps the kit measured
    aim = i.get("light_aim") or {}
    for n, loc in (i.get("lights") or {}).items():
        if not loc: continue
        a = aim.get(n)
        out.append({"name": n, "component": n, "role": "lights", "loc": [round(x, 2) for x in loc],
                    "rot": rot_from_normal(a["normal"]) if a else [0, 180 if n.startswith("Tail") else 0, 0]})
    return out


def seed_boat(key, v):
    """A first document for a Boater Town boat from its vehicles_boats.json entry (+ car_dash.json, the hull sockets)."""
    e = v["boat"]
    fbx, scale, own_wheel, steer, dash_sock = boat_hull(e)
    comps, shift = boat_components(e)
    loc = lambda n: [round(x, 2) for x in comps.get(n, {}).get("RelativeLocation", [])] or None
    def jpath(spec, key):        # "file.json" -> file[key]; ("file.json", k1, k2, ...) -> file[k1][k2]...
        spec = (spec, key) if isinstance(spec, str) else spec
        x = jload(os.path.join(FACTORY, spec[0]), {}) or {}
        for k in spec[1:]: x = x.get(k) if isinstance(x, dict) else None
        return x
    if isinstance(steer, (str, tuple)) and not isinstance(steer[0], list): steer = (jpath(steer, "SteeringWheel"), None)
    if isinstance(dash_sock, (str, tuple)): dash_sock = jpath(dash_sock, "DC_Dash")
    dash = (jload(os.path.join(DC, "car_dash.json"), {}) or {}).get(key)

    # seats: every seat component (the base's DriverSeat / PassengerSeatN, their clones and donated seats); bum = seat - SEAT_FROM_CUSHION
    rel = {"neck": [-8, 0, 62], "knee_l": [45, -12, 12], "knee_r": [45, 12, 12], "foot_l": [85, -12, -22], "foot_r": [85, 12, -22]}
    seats = []
    for n, c in comps.items():
        lin = c.get("lineage") or ""
        if "Seat" not in lin or "Interaction" in lin or "ControlPanel" in lin or c.get("mesh") or "RelativeLocation" not in c: continue
        if str(c.get("parent") or "").startswith("node:"): continue
        r = rot_of(n, c); yaw = math.radians(r[1])
        turn = lambda d: [d[0] * math.cos(yaw) - d[1] * math.sin(yaw), d[0] * math.sin(yaw) + d[1] * math.cos(yaw), d[2]]   # UE yaw 90: +X -> +Y
        p = c["RelativeLocation"]
        bum = [round(p[0] - SEAT_FROM_CUSHION[0], 2), p[1], round(p[2] - SEAT_FROM_CUSHION[1], 2)]
        seats.append({"name": n.replace("_GEN_VARIABLE", ""), "socket": n, "bum": bum, "rot": r, "scale": 1.0, "show": True,
                      **{j: add(bum, turn(d)) for j, d in rel.items()}})
    seats.sort(key=lambda s: not s["socket"].startswith("DriverSeat"))
    if not seats or not seats[0]["socket"].startswith("DriverSeat"):
        seats.insert(0, {"name": "driver", "socket": "DriverSeat_GEN_VARIABLE", "bum": [0, 0, 100], "rot": [0, 0, 0], "scale": 1.0, "show": True,
                         **{j: add([0, 0, 100], d) for j, d in rel.items()}})
    seats[0]["name"] = "driver"
    seats[0]["pov"] = loc("CockpitCamera") or add(seats[0]["bum"], [-14.2, 0, 73.2])

    # lamps: every light component still in the blueprint (aim = local +X; cone = 2 x OuterConeAngle)
    def beam_roles(n, c):     # a headlight component is on at Low AND High unless bHighBeamOnly
        r = light_role(n)
        return (["highbeam"] if c.get("bHighBeamOnly") else ["headlight", "highbeam"]) if r in BEAM else [r] if r else []
    spots = [{"name": n.replace("_GEN_VARIABLE", ""), "kind": "lamp", "component": n, "role": light_role(n), "roles": beam_roles(n, c), "loc": loc(n), "rot": rot_of(n, c),
              "enabled": True, "removable": n.endswith("_GEN_VARIABLE"),      # remove-scs-node takes SCS nodes only (boat_overrides skips the rest)
              "colour": "#ff3020" if re.search("Tali|Tail|Brake", n) else "#ffffff", "intensity": 2.0,
              # what the ops set; None = the component's own default (unknown here): the view previews a default, the build leaves it
              "angle_deg": 2 * c["OuterConeAngle"] if "OuterConeAngle" in c else None, "inner_deg": 2 * c["InnerConeAngle"] if "InnerConeAngle" in c else None,
              "range": c.get("AttenuationRadius"), "intensity_ue": c.get("Intensity")}
             for n, c in comps.items() if "Light" in (c.get("lineage") or "") and "RelativeLocation" in c and not c.get("mesh")
             and not str(c.get("parent") or "").startswith("node:")]
    # ONE folder per lamp: the light and its fixture meshes (lamp_members); the first (nearest) fixture is the lamp's body
    # (mesh_component: the mesh the lamp's mesh picker swaps), every one is a member with its own place
    members, paired = lamp_pairs(comps, v, [sp["component"] for sp in spots])
    for sp in spots:
        ms = sorted(members.get(sp["component"]) or [], key=lambda n: math.dist(comps[n]["RelativeLocation"], sp["loc"]))
        if not ms: continue
        sp["members"] = []
        for n in ms:
            fb = fit_fbx(v, comps[n]["mesh"])
            sp["members"].append({"name": n.replace("_GEN_VARIABLE", ""), "component": n, "mesh": comps[n]["mesh"], "fbx": fb[0] if fb else None,
                                  "loc": loc(n), "rot": rot_of(n, comps[n])})
        m0 = sp["members"][0]
        sp.update(mesh_component=m0["component"], mesh=m0["mesh"], fbx=m0["fbx"])
    for sp in spots:                       # a lamp without a fixture of its own wears the stand-in of its role
        if sp.get("mesh"): continue
        body = LAMP_BODIES.get(sp.get("role"))
        if not body: continue
        fb = fit_fbx(v, body)
        sp.update(mesh=body, fbx=fb[0] if fb else None, stand_in=True)
    taken = {s["socket"] for s in seats} | {x["component"] for x in spots} | paired

    # cargo spaces: MTVehicleCargoSpace (a 1 m cube, BoxExtent 50) and everything cloned or donated from one; scale = metres
    cargo = [{"name": n.replace("_GEN_VARIABLE", ""), "component": n, "loc": loc(n), "size_m": c.get("RelativeScale3D", [1.0, 1.0, 1.0]),
              "type": c.get("CargoSpaceType", "Default")}
             for n, c in comps.items() if (c.get("lineage") or "").startswith("MTVehicleCargoSpace") and "RelativeLocation" in c]
    taken |= {x["component"] for x in cargo}
    # everything else placed on its own in hull space: radar pods, control panels (the panel box, drawn as itself; its use
    # point rides along as a child node), doors, winch mounts, interaction spheres, furniture meshes. Not: child nodes,
    # jointed bodies, hull-space meshes at 0,0,0
    fittings = []
    for n, c in comps.items():
        if n in taken or "RelativeLocation" not in c or c.get("jointed") or NOT_MOVABLE.match(n): continue
        if n in paired: continue          # the fixture mesh is part of its lamp, not a fitting of its own
        if str(c.get("parent") or "").startswith("node:") or (c.get("mesh") and not any(c["RelativeLocation"]) and not FIXTURE.search(n)): continue
        lin = c.get("lineage") or ""
        if lin.startswith("ControlPanelSeat"): continue          # the operator's stand: the panel below is the thing to move
        kind = ("radar" if "Radar" in n or "SubDash" in n else "panel" if "ControlPanel" in lin else "interaction" if "Interaction" in n
                else "door" if "Door" in n or "Door" in lin else "winch" if "Winch" in n else "mesh" if c.get("mesh") else "component")
        fb = fit_fbx(v, c.get("mesh")) if c.get("mesh") else None      # every mesh the pipeline placed, if we have its FBX
        wm = re.fullmatch(r"WinchMount(\d)_GEN_VARIABLE", n)
        if wm and wm.group(1) in WINCH_HOLDERS:
            sl, hm, so, sz = WINCH_HOLDERS[wm.group(1)]
            part = next((m.get("parts", {}).get(sl) for m in e.get("modifications", []) if m.get("type") == "row_parts" and m.get("parts", {}).get(sl)), None)
            wt = "tug" if (part or "").startswith("C0700_Tug") or (not part and e["new_id"] in TUG_WINCH_BOATS) else "boat"
            fittings.append({"name": n.replace("_GEN_VARIABLE", ""), "component": n, "kind": "winch", "loc": loc(n), "rot": rot_of(n, c),
                             "slot": sl, "holder": "/Game/" + hm, "socket": so, "holder_size": sz, "winch": wt, "part": part,
                             "fbx": WINCH_FBX.get(wt)})
            continue
        fittings.append({"name": n.replace("_GEN_VARIABLE", ""), "component": n, "kind": kind, "loc": loc(n), "fbx": fb[0] if fb else None,
                         "rot": rot_of(n, c), "mesh": c.get("mesh"), "enabled": True,
                         "removable": n.endswith("_GEN_VARIABLE")})      # a native one (the interaction spheres) is no SCS node: only switched off

    # the control panels: the panel box is a CHILD of the operator's stand (the Kira donor), so its place comes from the
    # stand; the label says what it controls (the seat's picks). Moving it writes its offset from the stand (apply_boats.py).
    for sn, sc in list(comps.items()):
        if not (sc.get("lineage") or "").startswith("ControlPanelSeat"): continue
        pn = next((n for n, c in comps.items()
                   if c.get("parent") == "node:" + sn.removesuffix("_GEN_VARIABLE")
                   and (c.get("lineage") or "").endswith("ControlPanel_R")), None)
        if not pn: continue
        srot, sloc = rot_of(sn, sc), sc["RelativeLocation"]
        wloc = [round(a + b, 2) for a, b in zip(sloc, rot_apply(srot, (PANEL_OFF, 0.0, PANEL_UP)))]
        label, controls = panel_label(panel_controls(e, sn))
        fittings.append({"name": pn.replace("_GEN_VARIABLE", ""), "component": pn, "kind": "panel", "loc": wloc, "rot": srot,
                         "stand": sn, "label": label, "controls": controls,
                         "box": PANEL_BOX[0], "box_off": PANEL_BOX[1]})

    st_loc = (steer[0] if steer else None) or dash_sock or add(seats[0]["bum"], [40, 0, 35])
    tilt = steer[1] if steer and steer[1] is not None else -20.0
    src = "hull SteeringWheel socket" if steer and steer[0] else ("DC_Dash socket (no SteeringWheel socket)" if dash_sock else "guess: driver bum + (40, 0, 35)")
    b = boat_info(v)
    return {
        "schema": SCHEMA, "vehicle": key, "vehicle_id": e["new_id"], "kit": v["kit"], "display": v["display"], "kind": "boat",
        "frame": "unreal_cm_x_forward_y_right_z_up", "rotation_order": "pitch_yaw_roll_deg", "frame_shift_cm": shift,
        "mesh": {"fbx": None, "scale": scale, "up": "y", "mirror_y": False},
        "steering_wheel": {"loc": st_loc, "rot": [tilt, 0, 0], "centre": st_loc, "tilt_deg": tilt, "radius": 18.0, "own_mesh": bool(own_wheel),
                           "show": True, "source": src, "flag": {"ring": None, "mesh": None, "material_slots": [], "faces": {}, "bbox": None, "fbx_stamp": None}},
        # where the GAME puts the dash: the Dashboard component's final ops (last op wins) -- the mesh hangs on the hull socket
        # DashboardAttachSocketName (DC_Dash / SteeringWheel), at DashboardMeshLocation in that socket's frame, turned by
        # DashboardMeshRotation; a socket's own rotation turns it too (UE socket attachment). car_dash.json "loc"/"tilt" only
        # feed those ops for cars; for boats the entry's ops are the truth (24 Nov: the fishing boat's map showed 27 cm low)
        "dashboard": dash_frame(comps.get("Dashboard", {}), steer, dash_sock, dash, hull_sockets(e)),
        "room_mirror": None, "side_mirrors": {}, "exhausts": [], "seats": seats, "interior_lights": [], "spotlights": spots,
        "custom_sockets": [], "cargo_spaces": cargo, "components": fittings,
        "parts": vehicle_parts(key, v),
        "suspension": {"curb_kg": e["boat"].get("mass"), "front_share": None, "drive": None, "engine_pos": None, "engine": None, "stiffness": 1.0,
                       "ride_adj_cm": [0, 0],
                       "axles": {a: {p: comps.get(w, {}).get(p) for p in ("SpringK", "SpringBoundDamping", "SpringReboundDamping", "SpringLength")}
                                 for a, w in (("front", "Wheel0"), ("rear", "Wheel2"))},
                       "wheels": {}, "arch": {}, "com": {"mode": "auto", "loc": [round((a + c) / 2, 1) for a, c in zip(b["body_min"], b["body_max"])]},
                       "engine_loc": None},
        "notes": "",
        "derived_from": {"vehicles": "vehicles_boats.json " + e["new_id"], "fbx": "dc_work/factory/" + fbx,
                         "car_dash": "dc_work/car_dash.json" if dash else None, "at": time.strftime("%Y-%m-%d %H:%M")},
    }

# ---------------------------------------------------------------- boats: what the user moved (the override layer)
# A boat file's "overrides" ({component: {loc, rot} | {loc, size_m, type} | {removed: true}}) is written on Save: every item
# that differs from the pipeline's CURRENT value. workbench/apply_boats.py turns it into injector ops in vehicles_boats.json;
# untouched items follow the generators (a later geometry change moves them, the user's edits stay).
BOAT_LISTS = (("seats", "socket"), ("spotlights", "component"), ("cargo_spaces", "component"), ("components", "component"))


def boat_items(doc):
    """{component export: comparable values} of every item a boat doc places."""
    out = {}
    for s in doc.get("seats") or []:
        if s.get("socket") and s.get("bum"):
            out[s["socket"]] = {"loc": [round(s["bum"][0] + SEAT_FROM_CUSHION[0], 2), s["bum"][1], round(s["bum"][2] + SEAT_FROM_CUSHION[1], 2)],
                                "rot": s.get("rot") or [0, 0, 0]}
    if (doc.get("seats") or [{}])[0].get("pov"): out["CockpitCamera"] = {"loc": doc["seats"][0]["pov"]}
    for lst in ("spotlights", "components"):
        for x in doc.get(lst) or []:
            if x.get("component") and x.get("loc"):
                out[x["component"]] = {"loc": x["loc"], "rot": x.get("rot") or [0, 0, 0]}
                if x.get("enabled") is False: out[x["component"]]["enabled"] = False      # switched off in the workbench
                if lst == "spotlights" and x.get("mesh"): out[x["component"]]["mesh"] = x["mesh"]   # the body it wears
                rs = set(roles_of(x))
                if lst == "spotlights" and rs & BEAM: out[x["component"]]["high_only"] = rs == {"highbeam"}
                if lst == "spotlights" and x.get("high_beam"): out[x["component"]]["high_beam"] = x["high_beam"]   # its own high-beam lamp
                if lst == "spotlights":
                    for k in LIGHT_SETTINGS: 
                        if x.get(k) is not None: out[x["component"]][k] = x[k]
                for m in x.get("members") or []:       # a lamp folder's fixture meshes: each one where it stands
                    if m.get("component") and m.get("loc"): out[m["component"]] = {"loc": m["loc"], "rot": m.get("rot") or [0, 0, 0]}
    for x in doc.get("cargo_spaces") or []:
        if x.get("component") and x.get("loc"): out[x["component"]] = {"loc": x["loc"], "size_m": x.get("size_m"), "type": x.get("type", "Default")}
    dsh = doc.get("dashboard") or {}
    if doc.get("kind") == "boat" and dsh.get("anchor"):
        out["Dashboard"] = {"loc": dsh.get("loc"), "tilt": dsh.get("tilt"), "socket": dsh["anchor"].get("socket")}
        if dsh.get("car_dash"): out["DashboardContent"] = {"car_dash": dash_content(dsh["car_dash"])}
    return out


def _same(a, b):
    if isinstance(a, list) and isinstance(b, list): return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)): return abs(a - b) < 0.05
    return a == b


def boat_overrides(doc, seed):
    mine, base = boat_items(doc), boat_items(seed)
    ov = {}
    for c, v in mine.items():
        if c not in base or all(_same(v.get(k), base[c].get(k)) for k in v): continue
        ov[c] = v if "size_m" in v else {k: x for k, x in v.items() if k == "loc" or not _same(x, base[c].get(k))}
    for lst, key in BOAT_LISTS:     # removed in the workbench: only SCS components (remove-scs-node), never the driver
        if lst not in doc: continue        # a file from before that list existed removed nothing
        have = {x.get(key) for x in doc.get(lst) or []}
        for x in (seed.get(lst) or [])[1 if lst == "seats" else 0:]:
            c = x.get(key)
            if c and c not in have and c.endswith("_GEN_VARIABLE"): ov[c] = {"removed": True}
    return ov


def legacy_fix(saved, seed):
    """A file saved before BASE_ROT carries 0,0,0 where the old seed did not know the base rotation: put the base one back."""
    if "overrides" in saved: return saved
    base = {x.get(k): x for lst, k in BOAT_LISTS for x in seed.get(lst) or []}
    for lst, k in BOAT_LISTS:
        for x in saved.get(lst) or []:
            b = base.get(x.get(k))
            if b and x.get("rot") is not None and not any(x["rot"]) and any(b.get("rot") or []): x["rot"] = list(b["rot"])
            if b and lst == "spotlights":       # the old seed's made-up lamp defaults (range 1500, cone 35) are not the user's
                if x.get("range") == 1500.0 and b.get("range") is None: x["range"] = None
                if x.get("angle_deg") == 35.0 and b.get("angle_deg") is None: x["angle_deg"] = None
    return saved


def lamp_overrides(ov, seed, aware=()):
    """An override saved on a lamp's FIXTURE mesh (files from before one lamp = one item, 26 Nov) moves the whole lamp:
    the mesh is no longer an item of its own, so the build would move the barrel without its beam and the next Save would
    drop the edit. Returns (overrides, the lamps that took one over). `aware`: the lamps saved as folders (with `members`,
    17 Dec): there an override on a member is that member moved alone, never the lamp."""
    ov, moved = dict(ov), set()
    for sp in seed.get("spotlights") or []:
        mc, c = sp.get("mesh_component"), sp.get("component")
        if c in aware or not (mc in ov and c) or ov[mc].get("removed"): continue
        o = ov.pop(mc)
        if c not in ov: ov[c] = {k: x for k, x in o.items() if k in ("loc", "rot", "enabled")}; moved.add(c)
    return ov, moved


def folder_lamps(doc):
    """the lamps a doc saved as folders (their `members` written): their members move on their own"""
    return {x.get("component") for x in doc.get("spotlights") or [] if x.get("component") and "members" in x}


def merge_members(y, seed_item, ov, legacy):
    """a lamp's members: a member the user moved keeps its override, every other one follows the pipeline; a lamp from a
    file saved before lamp folders (legacy) that was moved carries its body along (one lamp = light + fixture at one place)"""
    if not seed_item.get("members"): y.pop("members", None); return
    c = y.get("component"); y["members"] = []
    for m in seed_item["members"]:
        m = copy.deepcopy(m); o = ov.get(m["component"]) or {}
        if "loc" in o: m["loc"] = o["loc"]
        if "rot" in o: m["rot"] = o["rot"]
        if not o and legacy and c in ov and m["component"] == seed_item.get("mesh_component"):
            m["loc"], m["rot"] = list(y.get("loc") or m["loc"]), list(y.get("rot") or m["rot"])
        y["members"].append(m)


def merge_boat(saved, seed):
    """The saved boat doc with every item the user did not move refreshed from the current pipeline seed."""
    saved = legacy_fix(saved, seed); ov = saved.get("overrides")
    if ov is None: ov = boat_overrides(saved, seed)     # a file saved before the override layer: its edits = what differs now
    aware = folder_lamps(saved)
    ov, lamps = lamp_overrides(ov, seed, aware)
    doc = copy.deepcopy(saved)
    for lst, key in BOAT_LISTS:
        mine = {x.get(key): x for x in saved.get(lst) or [] if x.get(key)}
        out = []
        for x in seed.get(lst) or []:
            c = x.get(key)
            if (ov.get(c) or {}).get("removed"): continue
            # the user's item, with every field it lacks filled from the seed (2 Dec 2026: a lamp saved before lamps had a
            # fixture -- mesh, mesh_component, fbx -- drew no body; the yacht's QX_DeckLight10/12 lost their projectors)
            if c in lamps: y = {**copy.deepcopy(x), **copy.deepcopy(mine.get(c) or {})}; y.update(ov[c])
            elif c in ov and c in mine: y = {**copy.deepcopy(x), **copy.deepcopy(mine[c])}
            else:
                y = copy.deepcopy(x)
                for k in ("issues", "show", "scale"):
                    if k in (mine.get(c) or {}): y[k] = mine[c][k]
            if lst == "spotlights": merge_members(y, x, ov, c not in aware)
            out.append(y)
        out += [x for x in saved.get(lst) or [] if not x.get(key) or (x.get(key) not in {y.get(key) for y in seed.get(lst) or []}
                                                                       and not x[key].endswith("_GEN_VARIABLE") and lst == "seats")]
        doc[lst] = out
    if doc.get("seats") and seed.get("seats") and "CockpitCamera" not in ov: doc["seats"][0]["pov"] = seed["seats"][0].get("pov")
    for k in ("frame_shift_cm", "vehicle_id"): doc[k] = seed[k]
    # the steering wheel: keep the user's move (25 Nov: it was reset on every reload, so moving it did nothing).
    sw_saved, sw_seed = saved.get("steering_wheel") or {}, seed.get("steering_wheel") or {}
    if (sw_saved.get("centre") and sw_saved.get("centre") != sw_seed.get("centre")) or        (sw_saved.get("loc") and sw_saved.get("loc") != sw_seed.get("loc")):
        doc["steering_wheel"] = {**sw_seed, **sw_saved}
    else:
        doc["steering_wheel"] = sw_seed
    # the dash where the game puts it (the entry's Dashboard ops on the cooked hull socket); a moved dash is an override (boat_items "Dashboard"), built by apply_boats.dash_ops
    sd = seed["dashboard"]; doc["dashboard"] = {**(saved.get("dashboard") or {}), "sockets": sd.get("sockets"), "mesh": sd.get("mesh")}
    if "Dashboard" not in ov: doc["dashboard"].update({k: sd[k] for k in ("anchor", "loc", "tilt")})
    if "DashboardContent" not in ov: doc["dashboard"]["car_dash"] = copy.deepcopy(sd.get("car_dash"))
    return doc


# ---------------------------------------------------------------- reference vehicles (read-only, never saved)
# Vanilla / third-party vehicles to study how a strap space (cargo box) is set up: the blueprint the GAME loads (every pak
# in Paks, mods included, patch order), read by workbench/refdump (CUE4Parse): its meshes and its cargo spaces.
REFS = {
    "ref:Lomax": ("REF Lomax (Proxys Oversize Cargo)", "/Game/Cars/Models/Trailer_Lomax/Lomax"),
    "ref:LonghornRollback": ("REF Longhorn Rollback", "/Game/Cars/Models/Longhorn_Rollback/Longhorn_Rollback"),
    "ref:KiraRollback": ("REF Kira Rollback (row Kira_RollbackTow)", "/Game/Cars/Models/Kira/Kira_Rollback"),
}
REFDUMP = os.path.join(HERE, "refdump", "bin", "Release", "net8.0", "RefDump.exe")
_ref_cache = {}


def ref_dump(bp):
    """{pak, components, meshes} of a blueprint, cached until a pak in Paks changes"""
    import subprocess, tempfile
    if ROOT not in sys.path: sys.path.insert(0, ROOT)
    import mt_paths
    pakdir = str(mt_paths.GAME_PAKDIR)
    # shortcut: only top-level paks are stamped; a pak changed in a Paks subfolder needs a server restart
    stamp = max((e.stat().st_mtime for e in os.scandir(pakdir) if e.name.endswith(".pak")), default=0)
    if (bp, stamp) not in _ref_cache:
        if not os.path.exists(REFDUMP): raise RuntimeError("build the reader first: cd workbench/refdump && dotnet build -c Release")
        fd, out = tempfile.mkstemp(suffix=".json"); os.close(fd)
        try:
            r = subprocess.run([REFDUMP, pakdir, mt_paths.MT_AES_KEY, str(mt_paths.MAPPINGS),
                                os.path.join(str(mt_paths.TOOLS_DIR), "oo2core_9_win64.dll"), out, bp], capture_output=True, text=True, timeout=180)
            if r.returncode: raise RuntimeError("refdump failed: " + (r.stderr or r.stdout)[-400:])
            with open(out, encoding="utf-8") as f: _ref_cache[(bp, stamp)] = json.load(f)[bp]
        finally: os.remove(out)
    return _ref_cache[(bp, stamp)]


def ref_vehicle(key):
    """the /api/vehicle answer for a reference vehicle: a read-only doc + the mesh triangles (ref_geo)"""
    import array, base64
    display, bp = REFS[key]
    d = ref_dump(bp)
    comps, geo = d["components"], {m: g for m, g in d["meshes"].items() if "positions" in g}
    # a cargo space is a box of BoxExtent (MTVehicleCargoSpace: 50, a 1 m cube) scaled by RelativeScale3D, centred on its location
    cargo = [{"name": c["name"].replace("_GEN_VARIABLE", ""), "component": c["name"], "loc": c["loc"], "rot": c["rot"],
              "size_m": [round(s * e / 50, 3) for s, e in zip(c["scale"], c.get("box_extent") or [50, 50, 50])],
              "type": ((c.get("props") or {}).get("CargoSpaceType") or "Default").split("::")[-1], "props": c.get("props") or {}}
             for c in comps if "CargoSpace" in c["class"]]
    meshes = [{"component": c["name"], "mesh": c["mesh"], "loc": c["loc"], "rot": c["rot"], "scale": c["scale"]}
              for c in comps if c.get("mesh") in geo and c.get("visible", True)]
    parts = [{"name": c["name"].replace("_GEN_VARIABLE", ""), "component": c["name"], "role": part_role(c["name"] + " " + c["class"]),
              "loc": c["loc"], "rot": c["rot"], "mesh": c.get("mesh")} for c in comps if "CargoSpace" not in c["class"]]
    # the camera frames every mesh and cargo box (rotation ignored: it is framing only)
    boxes = [([c["loc"][i] - c["size_m"][i] * 50 for i in range(3)], [c["loc"][i] + c["size_m"][i] * 50 for i in range(3)]) for c in cargo]
    for m in meshes:
        p = array.array("f"); p.frombytes(base64.b64decode(geo[m["mesh"]]["positions"]))
        lo = [m["loc"][i] + m["scale"][i] * min(p[i::3]) for i in range(3)]; hi = [m["loc"][i] + m["scale"][i] * max(p[i::3]) for i in range(3)]
        boxes.append(([min(a, b) for a, b in zip(lo, hi)], [max(a, b) for a, b in zip(lo, hi)]))
    bmin = [round(min(b[0][i] for b in boxes)) for i in range(3)] if boxes else [-300, -120, 0]
    bmax = [round(max(b[1][i] for b in boxes)) for i in range(3)] if boxes else [300, 120, 300]
    sw = next((c["loc"] for c in comps if c["name"] == "SteeringWheel"), None) or [0, 0, 100]
    doc = {"schema": SCHEMA, "vehicle": key, "kind": "reference", "readonly": True, "vehicle_id": bp.rsplit("/", 1)[-1],
           "kit": f"reference {bp} (from {d.get('pak')})", "display": display,
           "frame": "unreal_cm_x_forward_y_right_z_up", "rotation_order": "pitch_yaw_roll_deg",
           "mesh": {"fbx": None, "scale": 1, "up": "z", "mirror_y": False},
           "steering_wheel": {"loc": sw, "rot": [0, 0, 0], "centre": sw, "tilt_deg": 0, "radius": 18.0, "own_mesh": False, "show": False,
                              "source": "blueprint", "flag": {"ring": None, "mesh": None, "material_slots": [], "faces": {}, "bbox": None, "fbx_stamp": None}},
           "dashboard": {}, "room_mirror": None, "side_mirrors": {}, "exhausts": [], "seats": [], "interior_lights": [], "spotlights": [],
           "custom_sockets": [], "cargo_spaces": cargo, "components": [], "parts": parts, "ref_meshes": meshes,
           "suspension": {"wheels": {}, "axles": {}}, "notes": "",
           "derived_from": {"blueprint": bp, "pak": d.get("pak"), "at": time.strftime("%Y-%m-%d %H:%M")}}
    return {"doc": doc, "seed": copy.deepcopy(doc), "readonly": True, "ref_geo": geo, "roles": {}, "role_groups": [], "saved": False,
            "files": [], "stamps": {}, "fixtures": FIXTURE_MESHES, "role_builds": ROLE_BUILDS, "role_fixtures": LIGHT_FIXTURE,
            "lamp_bodies": LAMP_BODIES, "body_min": bmin, "body_max": bmax, "counts": {}}


def safe_key(k):
    return re.fullmatch(r"(kit:|boat:|ref:)?[A-Za-z0-9_\-]+", k) is not None


def doc_path(key): return os.path.join(OUT, key.replace(":", "__") + ".json")


class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw): super().__init__(*a, directory=HERE, **kw)

    def log_message(self, fmt, *a):
        if "/api/" in str(a[0] if a else ""): sys.stderr.write("%s\n" % (fmt % a))

    def send_json(self, obj, code=200):
        b = json.dumps(obj).encode("utf-8")
        self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        p = unquote(urlparse(self.path).path)
        if p == "/api/vehicles":
            vs = vehicles(); out = []
            for k, v in vs.items():
                f = kit_files(v)
                out.append({"key": k, "kit": v["kit"], "display": v["display"], "body": body_fbx(v, f) in f,
                            "saved": os.path.exists(doc_path(k)), "truck": bool(v["ref"].get("truck")), "boat": bool(v.get("boat"))})
            out = sorted(out, key=lambda x: (x["key"].startswith("kit:"), x["display"].lower()))
            out += [{"key": k, "kit": bp, "display": n, "body": True, "saved": False, "truck": False, "boat": False, "ref": True}
                    for k, (n, bp) in REFS.items()]
            return self.send_json(out)
        m = re.fullmatch(r"/api/vehicle/([^/]+)", p)
        if m:
            k = m.group(1)
            if k in REFS:
                try: return self.send_json(ref_vehicle(k))
                except Exception as e: return self.send_json({"error": f"{k}: {e}"}, 500)
            vs = vehicles()
            if not safe_key(k) or k not in vs: return self.send_json({"error": "unknown vehicle"}, 404)
            v = vs[k]; files = kit_files(v); s = (seed_boat if v.get("boat") else seed)(k, v)
            s["mesh"]["fbx"] = body_fbx(v, files)
            saved = jload(doc_path(k))
            if saved and v.get("boat"): saved = merge_boat(saved, s)
            elif saved and isinstance(saved.get("dashboard"), dict) and "anchor" not in saved["dashboard"]:
                saved["dashboard"]["anchor"] = s["dashboard"].get("anchor")      # files saved before the dash anchor existed
            if saved: saved["parts"] = s.get("parts") or saved.get("parts")      # the parts list follows the pipeline
            info = boat_info(v) if v.get("boat") else jload(os.path.join(KIT, v["kit"], "info.json"), {}) or {}
            stamp = {f: int(os.path.getmtime(p if os.path.isabs(p) else os.path.join(vdir(v), f))) for f, p in files.items()}
            for x in (saved or {}).get("spotlights") or []:     # files saved before roles existed
                x.setdefault("role", light_role(x.get("component") or x.get("name")))
                if "roles" not in x:
                    sx = next((y for y in s.get("spotlights") or [] if y.get("component") and y.get("component") == x.get("component")), None)
                    x["roles"] = list(sx["roles"]) if sx and sx.get("role") == x.get("role") else roles_of(x)
            roles = {k: {"label": r[0], "switch": r[4]} for k, r in LIGHT_ROLES.items() if k in (BOAT_ROLES if v.get("boat") else CAR_ROLES)}
            return self.send_json({"doc": saved or s, "seed": s, "roles": roles, "role_groups": ROLE_GROUPS, "saved": saved is not None, "files": list(files), "stamps": stamp,
                                   "fixtures": FIXTURE_MESHES, "role_builds": ROLE_BUILDS, "role_fixtures": LIGHT_FIXTURE,
                                   "lamp_bodies": LAMP_BODIES,
                                   "body_min": info.get("body_min"), "body_max": info.get("body_max"), "counts": info.get("counts", {})})
        m = re.fullmatch(r"/api/file/([^/]+)/(.+)", p)
        if m:
            k, rel = m.group(1), m.group(2); vs = vehicles()
            if not safe_key(k) or k not in vs: return self.send_json({"error": "unknown vehicle"}, 404)
            if rel not in kit_files(vs[k]):
                # a texture the FBX asks for (relative to the FBX's path): the workbench draws its own materials, so a
                # blank pixel is enough -- and it keeps the console clean
                if not rel.lower().endswith(".fbx"):
                    self.send_response(200); self.send_header("Content-Type", "image/png")
                    self.send_header("Content-Length", str(len(BLANK_PNG))); self.end_headers(); self.wfile.write(BLANK_PNG); return
                return self.send_json({"error": "not a kit file"}, 404)   # whitelist: no path traversal
            fp = kit_files(vs[k])[rel]
            fp = fp if os.path.isabs(fp) else os.path.join(vdir(vs[k]), *rel.split("/"))
            with open(fp, "rb") as f: b = f.read()
            self.send_response(200); self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
            return
        return super().do_GET()

    def do_POST(self):
        p = unquote(urlparse(self.path).path)
        m = re.fullmatch(r"/api/vehicle/([^/]+)", p)
        if not m: return self.send_json({"error": "not found"}, 404)
        k = m.group(1)
        if k in REFS: return self.send_json({"error": "a reference vehicle is read-only: it is never saved"}, 403)
        if not safe_key(k) or k not in vehicles(): return self.send_json({"error": "unknown vehicle"}, 404)
        n = int(self.headers.get("Content-Length", 0))
        if n <= 0 or n > 20_000_000: return self.send_json({"error": "bad length"}, 400)
        try: doc = json.loads(self.rfile.read(n).decode("utf-8"))
        except ValueError as e: return self.send_json({"error": f"bad json: {e}"}, 400)
        if not isinstance(doc, dict) or doc.get("schema") != SCHEMA or doc.get("vehicle") != k:
            return self.send_json({"error": "schema must be 1 and vehicle must match"}, 400)
        os.makedirs(OUT, exist_ok=True)
        path = doc_path(k); old = jload(path)
        if isinstance(old, dict):
            for kk, vv in old.items():            # never drop a top-level field someone else wrote meanwhile
                doc.setdefault(kk, vv)
            shutil.copyfile(path, path + ".bak")
        v = vehicles()[k]
        if v.get("boat"):
            for x in doc.get("spotlights") or []:   # a light given another role: the build replaces it with a new light of that role
                c, r = x.get("component"), x.get("role")
                same = lambda a, b: a == b or {a, b} <= BEAM          # low <-> high beam is a flag, not another light
                if c and r and c.endswith("_GEN_VARIABLE") and not same(r, light_role(c)): x["was"], x["component"] = c, None
                elif not c and x.get("was") and same(r, light_role(x["was"])): x["component"] = x.pop("was")
            doc["overrides"] = boat_overrides(doc, seed_boat(k, v))     # what apply_boats.py writes into the entry
        doc["saved_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f: json.dump(doc, f, indent=1)
        os.replace(tmp, path)                      # atomic: a crash mid-write never leaves half a file
        return self.send_json({"ok": True, "path": os.path.relpath(path, ROOT), "saved_at": doc["saved_at"]})


def selftest():
    vs = vehicles(); assert len(vs) > 50, len(vs)
    for k in ("Sedan", next(k for k in vs if vs[k]["kit"].startswith("LP_Veh_"))):
        s = seed(k, vs[k])
        assert s["schema"] == 1 and s["seats"][0]["name"] == "driver" and len(s["steering_wheel"]["loc"]) == 3, k
        assert all(len(e["loc"]) == 3 for e in s["exhausts"]), k
    assert parse_props("SpringK=1,RelativeLocation=1:2:3") == {"SpringK": 1.0, "RelativeLocation": [1.0, 2.0, 3.0]}
    assert abs(rot_from_normal([1, 0, 0])[1]) == 180.0
    sub = seed_boat("Submarine", vs["Submarine"])
    cam = boat_components(vs["Submarine"]["boat"])[0]["CockpitCamera"]["RelativeLocation"]
    assert len(sub["seats"]) == 4 and sub["seats"][0]["socket"] == "DriverSeat_GEN_VARIABLE" and sub["seats"][0]["pov"] == cam, sub["seats"]
    assert any(c["component"] == "QX_SubDash_GEN_VARIABLE" for c in sub["components"]), "the sub's radar screen is not movable"
    for k in ("CarFerry", "CoasterCargo", "CoasterContainer"):
        b = seed_boat(k, vs[k]); assert b["mesh"]["scale"] == 1.0 and len(b["seats"]) > 3 and b["components"], k
        assert not [s for s in b["seats"] if "Panel" in s["socket"]], (k, "a control panel listed as a seat")
    # override round trip: move one seat and the radar, save-diff, reload-merge keeps them, the rest follows the seed
    co = seed_boat("CoasterCargo", vs["CoasterCargo"]); d = copy.deepcopy(co)
    d["seats"][1]["bum"] = add(d["seats"][1]["bum"], [10, 0, 0]); rad = next(c for c in d["components"] if c["component"] == "QX_BoatRadar_GEN_VARIABLE")
    rad["loc"] = add(rad["loc"], [0, 5, 0]); ov = boat_overrides(d, co)
    assert set(ov) == {d["seats"][1]["socket"], "QX_BoatRadar_GEN_VARIABLE"}, ov
    d["overrides"] = ov; moved = copy.deepcopy(co); moved["seats"][2]["bum"] = add(moved["seats"][2]["bum"], [0, 0, 7])   # a generator moved seat 2
    m = merge_boat(d, moved)
    assert m["seats"][1]["bum"] == d["seats"][1]["bum"] and m["seats"][2]["bum"] == moved["seats"][2]["bum"], "merge"
    del d["seats"][3]; assert boat_overrides(d, co)[co["seats"][3]["socket"]] == {"removed": True}
    ship = seed_boat("ContainerShip", vs["ContainerShip"])
    # 25 Nov: the big ships now carry ONE cargo space each (the user's probe), so the old "> 300 slots" check is stale
    assert ship["frame_shift_cm"] == [5500.0, 0.0, -900.0] and len(ship["cargo_spaces"]) >= 1 and ship["mesh"]["scale"] == 1.1
    for k, v in vs.items():          # every boat file the page may ask for exists (radar pod FBX are absolute paths)
        if v.get("boat"):
            for f, p in kit_files(v).items(): assert os.path.exists(p if os.path.isabs(p) else os.path.join(vdir(v), f)), (k, f)
    print("selftest ok:", len(vs), "vehicles,", sum(1 for v in vs.values() if v.get("boat")), "boats")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--port", type=int, default=8765); ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest: selftest(); sys.exit(0)
    print(f"vehicle workbench: http://localhost:{a.port}  (Ctrl+C to stop)")
    ThreadingHTTPServer(("127.0.0.1", a.port), H).serve_forever()
