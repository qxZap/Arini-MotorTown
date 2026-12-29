#!/usr/bin/env python3
"""Tuning parts for the kit cars (Biceps, Exotic, Sedan): one row per kit part, all in the mod's
own VehicleParts_Biceps table (the mod keeps its first car's name for now).

    python biceps_parts.py            build the table into Biceps_P
    python biceps_parts.py demo       self-check of the row naming

The kit (scratchpad factory/kit.py) splits the four Street Racer Muscle presets into one shared
body and per-preset parts, all modelled in body space. Each row is cloned from a vanilla part of
the same slot (the Vista's, a Panther roof), locked to C0100_Biceps by VehicleKeys, and points
Aero.Mesh at /Game/DC/Vehicles/Biceps/Parts/SM_Biceps_<Slot>_P<n>. The table is registered with
DataTableFramework (adopted VehicleParts); the mod never ships AeroParts or the composite.
"""
import copy
import glob
import json
import os
import shutil
import sys

sys.path.insert(0, r"D:\MT\MoreTuning\Rebase")
sys.path.insert(0, r"D:\MT\MoreTuning\DataTableFramework")

KIT = r"D:\MTLiveMap\dc_work\factory\kit"
# BOATS=1: only the boat parts (winches, props), into the Boater Town mod's own table (13 Nov 2026: the boats left Biceps)
BOATS = os.environ.get("BOATS") == "1"
DEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "BoaterTown_P" if BOATS else "Biceps_P", "MotorTown", "Content")
PACKAGE = "/Game/DataAsset/VehicleParts/VehicleParts_" + ("BoaterTown" if BOATS else "Biceps")
# 25 Dec 2026 (user: the race cars ship inside Boater Town): with BOATS=1 these kit cars' tuning parts join the boat parts.
# BT_CARS env (comma list) overrides; "-" = none. dc_work/cars_1225/bt_cars.py moves the same cars into vehicles_boats_0721.json.
BT_CARS_DEFAULT = ["Biceps", "LumenLMP", "VortexFormula", "OvalKing", "GravelStorm", "Brooklands30", "SprintKart", "PaddockHauler", "BlazeCoupe", "CrimsonBolt", "CrimsonStrike", "DrakeGTS", "ApexGT3", "AzureEdge", "CobaltBlade", "Exotic", "Sedan", "SedanPolice", "HarborBrute", "CrewHauler", "SableGTX", "Bastion", "SherpaSix", "ShaleCoupe", "OnyxRacer", "SteelWedge", "StaticBolt", "ZenkiTourer", "SunRoadster", "EmeraldRush", "FrostCoupe", "HarborSport"]
_btc = os.environ.get("BT_CARS")
BT_CARS = [] if _btc == "-" else (_btc.split(",") if _btc else BT_CARS_DEFAULT)
# Every kit car of the mod: its kit frame, the vehicle row its parts lock to, where its meshes live.
CARS = {
    "Biceps": {"frame": "SK_Veh_Preset_Muscle", "vehicle": "C0100_Biceps", "presets": ["01", "02", "03", "04"],
               "names": {"Roof_P1": "Biceps Convertible Top", "Roof_P2": "Biceps Hardtop",
                         "Louvers_P3": "Biceps Rear Window Louvers", "Bullbar_P4": "Biceps Nudge Bar",
                         "RollCage_P2": "Biceps Roll Cage"},
               "colors": {"Roof_P1": [("SoftTop", "Soft Top", (24, 24, 26))]}},
    "Exotic": {"frame": "SK_Veh_Preset_Exotic", "vehicle": "C0101_Exotic", "presets": ["01", "02", "03", "04"]},
    "Sedan": {"frame": "SK_Veh_Preset_Sedan", "vehicle": "C0102_Sedan", "presets": ["01", "02", "03", "04"], "also": ["C0104_SedanPolice"]},
    "SedanPolice": {"frame": "SK_Veh_Preset_Sedan", "vehicle": "C0104_SedanPolice", "presets": ["05"]},
}
# Single cars (one preset each), registered from kit_cars_refs.json: real-world reference per model.
_REFS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kit_cars_refs.json")
SINGLES = {}
DROPPED = set()     # vehicle ids of cars dropped from the refs (already in the game): removed from the config
if os.path.exists(_REFS):
    # row ids are pinned to the original order: removing a car (City Hatch, vanilla) must not
    # renumber the rest, whose rows saves already key by name
    _ORDER = ["SK_Veh_Car_Small_01", "SK_Veh_Car_Van_01", "SK_Cabrio_01", "SK_Muscle_01", "SK_Muscle_02",
              "SK_Offroad_01", "SK_Offroad_02", "SK_Pickup_01", "SK_SUV_01", "SK_Sport_01", "SK_Sport_02",
              "SK_Van_01", "SK_Wagon_01"]
    _lpr, _fam = 0, {}
    for _name, _r in json.load(open(_REFS)).items():
        _key = _r["display"].replace(" ", "")
        # each counted range numbers in file order, DROPPED entries included, so dropping one (Flatbed Trailer 12m,
        # 7 Nov 2026) never renumbers the rows after it that saves already key by name
        if _name.startswith("PR_"):       # POLYGON Pro Racer (pr_prep.py): its own range from C0400, in file order
            _id = 400 + _fam.get("PR", 0); _fam["PR"] = _fam.get("PR", 0) + 1
        elif _name.startswith("FX_"):       # freeform cars (fx_prep.py, any .blend): their own range from C0500
            _id = 500 + _fam.get("FX", 0); _fam["FX"] = _fam.get("FX", 0) + 1
        elif _r.get("truck") and not _name.startswith("FX_"):   # pack trucks and trailers: their own range from C0600
            _id = 600 + _fam.get("T", 0); _fam["T"] = _fam.get("T", 0) + 1
        elif _name.startswith("LP_Veh_"):   # Low Poly Racing: its own id range, clear of the bikes' C0140+
            _id = 300 + _lpr; _lpr += 1   # a dropped car keeps its number, so nobody after it moves
            if _r.get("dropped"): DROPPED.add(f"C{_id:04d}_{_key}"); continue
        else:
            _id = 120 + (_ORDER.index(_name) if _name in _ORDER else len(_ORDER) + len(SINGLES))
        # any family: a dropped vehicle leaves the config (Snack Van, 7 Nov 2026). Only the LAST of a counted range may
        # go this way, since the next one would take its number
        if _r.get("dropped"): DROPPED.add(f"C{_id:04d}_{_key}"); continue
        SINGLES[_key] = {"frame": _name.rsplit("_", 1)[0], "vehicle": f"C{_id:04d}_{_key}",
                         "presets": [_name.rsplit("_", 1)[1]], "source": _name, "ref": _r}
CARS.update(SINGLES)
VEHICLE = CARS["Biceps"]["vehicle"]
TEMPLATE = {"FrontBumper": "Vista_FrontBumper_01", "RearBumper": "Vista_RearBumper_01", "Bonnet": "Vista_Bonnet_01",
            "SideSkirt": "Vista_SideSkirt_01", "Fender": "Vista_Fender_02", "RearWing": "Vista_RearWing_01",
            "Roof": "Panther_Roof_01", "Louvers": "Essam_RearWindowLouvers_01",
            "Bullbar": "Vista_FrontBumper_01", "RollCage": "Vista_FrontBumper_01",
            "SpareWheel": "Essam_RearWindowLouvers_01"}   # a tailgate spare: the free slot nearest it (row: RearWindowLouvers)
# Slots the template's own PartType does not give. The game has no roll-cage slot; the cage goes in
# the spare interior one (FrontWindowSunVisor) so it can be fitted and removed on its own.
PART_TYPE = {"Bullbar": "Bullbar", "RollCage": "FrontWindowSunVisor"}
# kit slot names that are not the game's own slot name (the vehicle row fits parts by game slot)
GAME_SLOT = {"Louvers": "RearWindowLouvers", "RollCage": "FrontWindowSunVisor", "SpareWheel": "RearWindowLouvers"}
LABEL = {"FrontBumper": "Front Bumper", "RearBumper": "Rear Bumper", "SideSkirt": "Side Skirt",
         "RearWing": "Rear Wing", "Bonnet": "Bonnet", "Fender": "Fenders", "Roof": "Roof",
         "Louvers": "Rear Window Louvers", "Bullbar": "Nudge Bar", "RollCage": "Roll Cage", "SpareWheel": "Spare Wheel"}
# shop names that differ from the key (26 Dec 2026)
SHOP = {"Sedan": "Marshal", "SedanPolice": "Marshal Police", "HarborBrute": "Brute", "CrewHauler": "Crew Hauler"}
SHOP_PART = {"HarborSport_RearWing_P2": "Harbor Sport Competition Boot Lip", "HarborSport_RearWing_P3": "Harbor Sport Track Wing", "HarborSport_FrontBumper_P2": "Harbor Sport Competition Front Lip", "HarborSport_FrontBumper_P3": "Harbor Sport Lightweight Special Splitter", "HarborSport_Bonnet_P1": "Harbor Sport Bonnet", "HarborSport_Bonnet_P2": "Harbor Sport Vented Carbon Bonnet", "HarborSport_RearBumper_P2": "Harbor Sport Black Tailpipes", "HarborSport_RearBumper_P3": "Harbor Sport Carbon Diffuser", "HarborSport_SideSkirt_P2": "Harbor Sport Side Blades", "EmeraldRush_Bonnet_P1": "Emerald Rush Bonnet", "EmeraldRush_RearWing_P1": "Emerald Rush Fixed Rear Wing", "EmeraldRush_Bonnet_P2": "Emerald Rush Carbon Vented Bonnet", "EmeraldRush_FrontBumper_P2": "Emerald Rush Circuit Front Lip", "EmeraldRush_Fender_P2": "Emerald Rush Circuit Fender Louvres", "EmeraldRush_SideSkirt_P2": "Emerald Rush Circuit Side Blades", "EmeraldRush_RearWing_P2": "Emerald Rush Circuit Wing", "EmeraldRush_RearBumper_P2": "Emerald Rush Circuit Diffuser", "EmeraldRush_FrontBumper_P3": "Emerald Rush Black Two-Stage Splitter", "EmeraldRush_Fender_P3": "Emerald Rush Black Arches", "EmeraldRush_SideSkirt_P3": "Emerald Rush Black Side Blades", "EmeraldRush_RearWing_P3": "Emerald Rush Black Stacked Wing", "EmeraldRush_RearBumper_P3": "Emerald Rush Black Diffuser", "FrostCoupe_Bonnet_P1": "Frost Coupe Bonnet", "FrostCoupe_Bonnet_P2": "Frost Coupe Track Vented Bonnet", "FrostCoupe_Bonnet_P3": "Frost Coupe Carbon Bonnet", "FrostCoupe_FrontBumper_P2": "Frost Coupe Track Splitter and Canards", "FrostCoupe_FrontBumper_P3": "Frost Coupe Night Front Lip", "FrostCoupe_Fender_P2": "Frost Coupe Track Arches", "FrostCoupe_SideSkirt_P2": "Frost Coupe Track Side Blades", "FrostCoupe_SideSkirt_P3": "Frost Coupe Night Side Blades", "FrostCoupe_RearWing_P2": "Frost Coupe Track Wing", "FrostCoupe_RearWing_P3": "Frost Coupe Night Ducktail", "FrostCoupe_RearBumper_P2": "Frost Coupe Track Diffuser", "FrostCoupe_RearBumper_P3": "Frost Coupe Night Diffuser", "SunRoadster_Roof_P1": "Sun Roadster Soft Top, Up", "SunRoadster_Bonnet_P1": "Sun Roadster Bonnet", "SunRoadster_Bonnet_P2": "Sun Roadster Hood Scoop", "SunRoadster_FrontBumper_P2": "Sun Roadster Chin Spoiler", "SunRoadster_RearBumper_P2": "Sun Roadster Big Tailpipes", "SunRoadster_RearWing_P2": "Sun Roadster Ducktail", "SunRoadster_SideSkirt_P2": "Sun Roadster Chrome Rocker Trims", "SunRoadster_Fender_P3": "Sun Roadster Wide Arches", "SunRoadster_RollCage_P2": "Sun Roadster Half Cage", "ZenkiTourer_RearWing_P1": "Zenki Tourer Factory Tall Wing", "ZenkiTourer_RearWing_P2": "Zenki Tourer Street Ducktail", "ZenkiTourer_RearWing_P3": "Zenki Tourer Drift Wing", "ZenkiTourer_FrontBumper_P2": "Zenki Tourer Street Front Lip", "ZenkiTourer_FrontBumper_P3": "Zenki Tourer Drift Splitter", "ZenkiTourer_Bonnet_P1": "Zenki Tourer Bonnet", "ZenkiTourer_Bonnet_P2": "Zenki Tourer Vented Carbon Bonnet", "ZenkiTourer_RearBumper_P2": "Zenki Tourer Big Bore Tailpipe", "ZenkiTourer_RearBumper_P3": "Zenki Tourer Carbon Diffuser", "ZenkiTourer_SideSkirt_P2": "Zenki Tourer Side Blades", "ZenkiTourer_Fender_P2": "Zenki Tourer Drift Wide Arches", "ZenkiTourer_RollCage_P2": "Zenki Tourer Half Cage", "SteelWedge_Bonnet_P1": "Steel Wedge Front Trunk Lid", "SteelWedge_Bonnet_P2": "Steel Wedge Colour Wrap Trunk Lid", "SteelWedge_Fender_P2": "Steel Wedge Colour Wrap", "SteelWedge_FrontBumper_P2": "Steel Wedge Street Front Lip", "SteelWedge_SideSkirt_P3": "Steel Wedge Street Side Blades", "SteelWedge_RearWing_P2": "Steel Wedge Street Tail Spoiler", "SteelWedge_Bullbar_P2": "Steel Wedge Trail Guard and Winch", "SteelWedge_Roof_P2": "Steel Wedge Trail Light Bar and Roof Tray", "SteelWedge_SideSkirt_P2": "Steel Wedge Trail Rock Sliders", "SteelWedge_RearBumper_P2": "Steel Wedge Trail Rear Guard and Shackles", "SteelWedge_Louvers_P2": "Steel Wedge Bed Spare Wheel and Cans", "StaticBolt_Bonnet_P1": "Static Bolt Front Trunk Lid", "StaticBolt_Bonnet_P2": "Static Bolt Carbon Vented Trunk Lid", "StaticBolt_FrontBumper_P2": "Static Bolt Launch Front Lip", "StaticBolt_SideSkirt_P2": "Static Bolt Launch Side Blades", "StaticBolt_RearWing_P2": "Static Bolt Launch Ducktail", "StaticBolt_RearBumper_P2": "Static Bolt Launch Diffuser", "StaticBolt_FrontBumper_P3": "Static Bolt Thrust Splitter and Canards", "StaticBolt_SideSkirt_P3": "Static Bolt Thrust Side Blades", "StaticBolt_RearWing_P3": "Static Bolt Thrust Rear Wing", "StaticBolt_RearBumper_P3": "Static Bolt Thrust Gas Nozzles", "StaticBolt_RollCage_P3": "Static Bolt Thrust Gas Bottles", "Bastion_Bonnet_P1": "Bastion Bonnet", "Bastion_Bonnet_P2": "Bastion Wide Carbon Bonnet", "Bastion_FrontBumper_P2": "Bastion Wide Front Lip and Lamps", "Bastion_Fender_P2": "Bastion Wide Bolt-On Arches", "Bastion_SideSkirt_P3": "Bastion Wide Side Blades", "Bastion_RearWing_P2": "Bastion Wide Roof Spoiler", "Bastion_RearBumper_P2": "Bastion Wide Rear Diffuser", "Bastion_Bullbar_P2": "Bastion Trail Guard and Winch", "Bastion_Fender_P3": "Bastion Trail Arches and Snorkel", "Bastion_Roof_P2": "Bastion Trail Roof Rack and Light Bar", "Bastion_SideSkirt_P2": "Bastion Trail Side Steps", "Bastion_Louvers_P2": "Bastion Trail Rear Ladder", "SherpaSix_Bonnet_P1": "Sherpa Six Bonnet", "SherpaSix_Bonnet_P2": "Sherpa Six Carbon Vented Bonnet", "SherpaSix_FrontBumper_P2": "Sherpa Six Carbon Front Lip", "SherpaSix_Fender_P3": "Sherpa Six Carbon Arch Trims", "SherpaSix_RearBumper_P2": "Sherpa Six Carbon Diffuser, Four Pipes", "SherpaSix_Bullbar_P2": "Sherpa Six Expedition Guard and Winch", "SherpaSix_Fender_P2": "Sherpa Six Expedition Snorkel", "SherpaSix_Roof_P2": "Sherpa Six Expedition Roof Rack", "SherpaSix_SideSkirt_P2": "Sherpa Six Expedition Side Steps", "SherpaSix_Louvers_P2": "Sherpa Six Bed Spare Wheel and Cans", "SherpaSix_RearWing_P2": "Sherpa Six Expedition Work Lights", "OnyxRacer_RearWing_P2": "Onyx Racer Lightweight Ducktail", "OnyxRacer_RearWing_P3": "Onyx Racer Race Wing", "OnyxRacer_FrontBumper_P2": "Onyx Racer Lightweight Carbon Lip", "OnyxRacer_FrontBumper_P3": "Onyx Racer Race Splitter", "OnyxRacer_Bonnet_P1": "Onyx Racer Bonnet", "OnyxRacer_Bonnet_P2": "Onyx Racer Vented Carbon Bonnet", "OnyxRacer_RearBumper_P3": "Onyx Racer Carbon Diffuser", "OnyxRacer_SideSkirt_P2": "Onyx Racer Side Blades", "OnyxRacer_Fender_P2": "Onyx Racer Race Wide Arches", "OnyxRacer_RollCage_P2": "Onyx Racer Half Cage", "ShaleCoupe_RearWing_P1": "Shale Coupe Factory Rear Wing", "ShaleCoupe_RearWing_P2": "Shale Coupe Lightweight Low Wing", "ShaleCoupe_RearWing_P3": "Shale Coupe Track Wing", "ShaleCoupe_FrontBumper_P2": "Shale Coupe GT Front Lip", "ShaleCoupe_FrontBumper_P3": "Shale Coupe Track Splitter", "ShaleCoupe_Bonnet_P1": "Shale Coupe Bonnet", "ShaleCoupe_Bonnet_P2": "Shale Coupe Vented Carbon Bonnet", "ShaleCoupe_RearBumper_P2": "Shale Coupe Black Tailpipes", "ShaleCoupe_RearBumper_P3": "Shale Coupe Track Diffuser", "ShaleCoupe_SideSkirt_P2": "Shale Coupe Side Blades", "ShaleCoupe_Fender_P2": "Shale Coupe Wide Arches", "ShaleCoupe_RollCage_P2": "Shale Coupe Half Cage", "Bastion_Bonnet_P1": "Bastion Bonnet", "Bastion_Bonnet_P2": "Bastion Wide Carbon Bonnet", "Bastion_FrontBumper_P2": "Bastion Wide Front Lip and Lamps", "Bastion_Fender_P2": "Bastion Wide Bolt-On Arches", "Bastion_SideSkirt_P3": "Bastion Wide Side Blades", "Bastion_RearWing_P2": "Bastion Wide Roof Spoiler", "Bastion_RearBumper_P2": "Bastion Wide Rear Diffuser", "Bastion_Bullbar_P2": "Bastion Trail Guard and Winch", "Bastion_Fender_P3": "Bastion Trail Arches and Snorkel", "Bastion_Roof_P2": "Bastion Trail Roof Rack and Light Bar", "Bastion_SideSkirt_P2": "Bastion Trail Side Steps", "Bastion_Louvers_P2": "Bastion Trail Rear Ladder", "SherpaSix_Bonnet_P1": "Sherpa Six Bonnet", "SherpaSix_Bonnet_P2": "Sherpa Six Carbon Vented Bonnet", "SherpaSix_FrontBumper_P2": "Sherpa Six Carbon Front Lip", "SherpaSix_Fender_P3": "Sherpa Six Carbon Arch Trims", "SherpaSix_RearBumper_P2": "Sherpa Six Carbon Diffuser, Four Pipes", "SherpaSix_Bullbar_P2": "Sherpa Six Expedition Guard and Winch", "SherpaSix_Fender_P2": "Sherpa Six Expedition Snorkel", "SherpaSix_Roof_P2": "Sherpa Six Expedition Roof Rack", "SherpaSix_SideSkirt_P2": "Sherpa Six Expedition Side Steps", "SherpaSix_Louvers_P2": "Sherpa Six Bed Spare Wheel and Cans", "SherpaSix_RearWing_P2": "Sherpa Six Expedition Work Lights", "SableGTX_FrontBumper_P1": "Sable GTX Chrome Grille Surround", "SableGTX_FrontBumper_P2": "Sable GTX Comp Black Grille and Lip", "SableGTX_FrontBumper_P3": "Sable GTX Club Carbon Lip", "SableGTX_FrontBumper_P4": "Sable GTX Track Splitter", "SableGTX_Bonnet_P1": "Sable GTX Bonnet", "SableGTX_Bonnet_P2": "Sable GTX Club Vented Carbon Bonnet", "SableGTX_RearWing_P1": "Sable GTX Street Wing", "SableGTX_RearWing_P2": "Sable GTX Track Wing", "SableGTX_RearWing_P3": "Sable GTX Club Ducktail", "SableGTX_RearBumper_P2": "Sable GTX Comp Black Tailpipes", "SableGTX_RearBumper_P3": "Sable GTX Track Diffuser", "SableGTX_SideSkirt_P2": "Sable GTX Carbon Side Blades", "SableGTX_Fender_P2": "Sable GTX Wide Arches", "SableGTX_RollCage_P2": "Sable GTX Track Half Cage", "DrakeGTS_FrontBumper_P1": "Drake GTS Extreme Front Aero", "CobaltBlade_RearBumper_P1": "Cobalt Blade Rear Diffuser", "DrakeGTS_RearBumper_P1": "Drake GTS Extreme Rear Diffuser", "HarborBrute_FrontBumper_P2": "Brute Front Splitter", "HarborBrute_SideSkirt_P2": "Brute Side Skirts", "HarborBrute_RearWing_P2": "Brute Ducktail Spoiler", "HarborBrute_RearWing_P3": "Brute GT Wing", "HarborBrute_Bonnet_P2": "Brute Hood Scoop", "HarborBrute_Louvers_P2": "Brute Rear Window Louvers", "CrewHauler_Roof_P2": "Crew Hauler Roof Rack With Light Bar", "CrewHauler_Bullbar_P2": "Crew Hauler Brush Guard", "CrewHauler_SideSkirt_P2": "Crew Hauler Side Steps", "CrewHauler_RollCage_P2": "Crew Hauler Sport Bar", "CrewHauler_Bonnet_P2": "Crew Hauler Hood Scoop", "SedanPolice_Bullbar_P5": "Marshal Police Push Bar", "SedanPolice_Roof_P5": "Marshal Police Light Bar"}
# Part-level paint channels every car gets for a slot (a roll cage is always its own colour).
SLOT_COLORS = {"RollCage": [("RollCage_01", "Roll Cage", (30, 30, 32))]}


# Presets reuse pieces: Muscle_02 and _04 carry the very same roof. partsig.py (scratchpad factory/)
# fingerprints every part's vertices; a part identical to an earlier preset's is left out.
SIGS = os.path.join(os.path.dirname(KIT), "partsig.json")
# Display names where "Roof 2" says nothing about what you are buying.


PART_SLOTS = {("TrailWagon", "Roof"): 6}
CAR_STORAGE = {"TrailWagon": {"label": "Trail Wagon Cargo Box", "slots": 8}}
AERO = os.path.join(os.path.dirname(KIT), "..", "aero.json")
# Aero from the mesh (user's review 13 Nov 2026; factory/aero.py, a Newtonian panel model): each part against its slot's
# stock (P1) part -- or against nothing for a slot the stock car leaves empty (a wing) -- in the game's units, calibrated on
# vanilla's AeroParts: a GT wing ~ -0.05 m2 of downforce area -> RearAeroLift ~ -2500 (vanilla -128..-7561); bumpers ->
# FrontAeroLift (vanilla -132..-952); drag area over a 2 m2 car -> AirDragMultiplier (vanilla 0.98..1.20). Clamped to vanilla.
AERO_AXLE = {"RearWing": "RearAeroLift", "RearBumper": "RearAeroLift", "FrontBumper": "FrontAeroLift", "FrontSpoiler": "FrontAeroLift"}
AERO_K = {"RearWing": 50000, "RearBumper": 15000, "FrontBumper": 10000, "FrontSpoiler": 10000}


def aero_fields(r, car, slot, preset):
    a = json.load(open(AERO)) if os.path.exists(AERO) else {}
    me = a.get(os.path.basename(part_file(car, slot, preset) or "")[:-4])
    if not me: return
    ref = a.get(os.path.basename(part_file(car, slot, "P1") or "")[:-4]) if preset != "P1" else me
    if ref is None: ref = {"drag": 0.0, "down": 0.0}
    dd, dl = me["drag"] - ref["drag"], me["down"] - ref["down"]
    field = AERO_AXLE.get(slot, "AeroLift")
    lift = max(-8000.0, min(2000.0, round(dl * AERO_K.get(slot, 8000))))
    vals = {"AirDragMultiplier": round(max(0.95, min(1.25, 1.0 + dd / 2.0)), 3), "AeroLift": 0.0, "FrontAeroLift": 0.0, "RearAeroLift": 0.0}
    vals[field] = float(lift)
    for k, v_ in vals.items():
        try: prop(r, k)["Value"] = v_
        except (StopIteration, KeyError, TypeError): pass


def kit_parts(sigs=None, car="Biceps"):
    """[(slot, 'P<n>')] for every distinct part the kit wrote for this car."""
    if sigs is None:
        sigs = {k: (v[2] if len(v) > 2 else v[0]) for k, v in json.load(open(SIGS)).items()} if os.path.exists(SIGS) else {}
    c = CARS[car]
    out, seen = [], set()
    for pre in c["presets"]:
        for f in sorted(glob.glob(os.path.join(KIT, f"{c['frame']}_{pre}", "parts", "*.fbx"))):
            name = os.path.basename(f)[:-4]
            slot, preset = name.rsplit("_", 2)[-2:]
            key = (slot, sigs.get(name, name))
            if key in seen:
                print(f"    {car} {slot}_{preset}: identical to an earlier preset's, left out")
                continue
            seen.add(key)
            out.append((slot, preset))
    return out


# P1 parts that are upgrades, not pieces of the car as sold: the body is whole without them
OPTIONAL = {("SableGTX", "RearWing"), ("AzureEdge", "RearWing"), ("AzureEdge", "SideSkirt"), ("CobaltBlade", "RearWing"), ("CobaltBlade", "SideSkirt")}      # 29 Dec 2026 b, user: the Sun Roadster is sold with its soft top up (the part comes off for an open car)


def stock_parts(car, parts):
    """[(slot, 'P<n>')] the car leaves the factory with: every P1 piece, since the body was cut without it (28 Dec 2026: cars came
    without a bonnet). A car whose kit IS one later preset (the police Sedan, 05) wears that whole preset."""
    n = CARS[car]["presets"][0]
    n = f"P{int(n)}" if n.isdigit() and parts and {p for _, p in parts} == {f"P{int(n)}"} else "P1"
    return [(s, p) for s, p in parts if p == n and (car, s) not in OPTIONAL]


def part_file(car, slot, preset):
    """The kit FBX of one part: whichever of the car's preset folders wrote it."""
    c = CARS[car]
    for pre in c["presets"]:
        hit = glob.glob(os.path.join(KIT, f"{c['frame']}_{pre}", "parts", f"*_{slot}_{preset}.fbx"))
        if hit: return hit[0]


def lpr_info(car):
    """Low Poly Racing pieces split by lpr_prep.py: {"labels": {tag: name}, "areas": {tag: share of body}}."""
    c = CARS[car]
    if not c.get("source", "").startswith(("LP_Veh_", "PR_")): return {"labels": {}, "areas": {}}
    pj = os.path.join(os.path.dirname(KIT), "fbx", c["source"] + "_parts.json")
    aj = os.path.join(KIT, c["source"], "parts", "areas.json")
    return {"labels": json.load(open(pj))["labels"] if os.path.exists(pj) else {},
            "areas": json.load(open(aj)) if os.path.exists(aj) else {}}


def row_name(slot, preset, car="Biceps"):
    return f"{car}_{slot}_{preset}"


def mesh_dir(car):
    return f"/Game/DC/Vehicles/{car}/Parts"


def text(name):
    return {"$type": "UAssetAPI.PropertyTypes.Objects.TextPropertyData, UAssetAPI", "Flags": "CultureInvariant",
            "HistoryType": "None", "Namespace": None, "CultureInvariantString": name, "SourceFmt": None,
            "Arguments": None, "ArgumentsData": None, "TransformType": "ToLower", "SourceValue": None,
            "FormatOptions": None, "TargetCulture": None, "Name": "Name", "ArrayIndex": 0, "IsZero": False,
            "PropertyTagFlags": "None", "PropertyTagExtensions": "NoExtension", "Value": None}


def prop(row, name):
    return next(p for p in row["Value"] if p["Name"] == name)


def main():
    import channels
    framework = channels.framework
    from pipeline import register_names
    src = channels.vanilla("AeroParts")
    by_name = {r["Name"]: r for r in channels.rows_of(src)}
    vista_query = copy.deepcopy(prop(by_name["Vista_RearWing_01"], "VehicleRowGameplayTagQuery"))
    rows, names, colors = [], [], {}
    for car, c in (({k: CARS[k] for k in BT_CARS if k in CARS}) if BOATS else CARS).items():
        names += [c["vehicle"]] + c.get("also", [])
        lpr = lpr_info(car)["labels"]
        # the shop's numbers run 1, 2, 3 per slot over the parts actually kept (user's review 13 Nov 2026: duplicates dropped,
        # "a clean listing", no "front bumper 1, 3, 5"); row names keep the preset number, so owned parts stay valid
        _kept = kit_parts(car=car); _nth = {}
        for slot, preset in _kept:
            _nth[(slot, preset)] = sum(1 for s_, _ in _kept[:_kept.index((slot, preset)) + 1] if s_ == slot)
        for slot, preset in _kept:
            r = copy.deepcopy(by_name[TEMPLATE[slot]])
            r["Name"] = row_name(slot, preset, car)
            label = c.get("names", {}).get(f"{slot}_{preset}", f"{SHOP.get(car, car)} {LABEL[slot]} {_nth[(slot, preset)]}")
            if f"{slot}_{preset}" in lpr: label = f"{c['ref']['display']} {lpr[f'{slot}_{preset}']}"
            label = SHOP_PART.get(f"{car}_{slot}_{preset}", label)
            r["Value"] = [text(label) if p["Name"] == "Name" else p for p in r["Value"]]
            if car == "SprintKart": prop(r, "MassKg")["Value"] = 3.0      # Vista's 30 kg bumpers made four plastic pods weigh 71 kg on a 200 kg kart
            if slot in PART_TYPE: prop(r, "PartType")["Value"] = PART_TYPE[slot]
            aero_fields(r, car, slot, preset)
            # a part that carries cargo (user's review 13 Nov 2026, Trail Wagon: "if you're buying the [roof] upgrade, it
            # would make sense to use that top part like a cargo space"): item slots on the part itself
            if PART_SLOTS.get((car, slot)):
                try:
                    for q in prop(r, "ItemInventory")["Value"]:
                        if q["Name"] == "NumSlots": q["Value"] = PART_SLOTS[(car, slot)]
                except StopIteration: print("    no ItemInventory on", r["Name"])
            prop(r, "ColorSlots")["Value"] = []      # templates carry their own car's (Panther: Body_02 -> a dead "Body2")
            keys = prop(r, "VehicleKeys")
            keys["Value"] = [dict(keys["Value"][0], Value=k) for k in [c["vehicle"]] + c.get("also", [])]
            q = prop(r, "VehicleRowGameplayTagQuery")
            q["Value"] = copy.deepcopy(vista_query["Value"])                 # Panther's roof is tag-locked
            mesh = f"SM_{car}_{slot}_{preset}"
            pkg = framework.add_import(src, f"{mesh_dir(car)}/{mesh}", 0, "/Script/CoreUObject", "Package")
            obj = framework.add_import(src, mesh, pkg, "/Script/Engine", "StaticMesh")
            names += [f"{mesh_dir(car)}/{mesh}", mesh]
            for a in prop(r, "Aero")["Value"]:
                if a["Name"] == "Mesh": a["Value"] = obj
                # every kit part is modelled in body space: attach at the body origin, wing included
                elif a["Name"] == "bUseCustomSocket": a["Value"] = True
                elif a["Name"] in ("CustomSocketName", "AttachParentComponentName"): a["Value"] = None
            colors[r["Name"]] = c.get("colors", {}).get(f"{slot}_{preset}", []) + SLOT_COLORS.get(slot, [])
            rows.append(r)
    # Pop-up headlights (factory popup.py): one Headlight part per car, Panther's row with our
    # skeletal mesh and its LightOn animation; the game plays it when the lights come on.
    hl_src = {r["Name"]: r for r in channels.rows_of(channels.vanilla("Headlights"))}
    # only cars whose config ships the rig: a row naming an asset the pak lacks is a dead part
    _cfg = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "vehicles_biceps.json"), encoding="utf-8"))
    shipped = {x for e in _cfg["vehicles"] for m in e["modifications"] if m["type"] == "ship_assets" for x in m["assets"]}
    for car, c in (({k: CARS[k] for k in BT_CARS if k in CARS}) if BOATS else CARS).items():
        if f"/Game/DC/Vehicles/{car}/Popup/SK_{car}_Popup" not in shipped: continue
        r = copy.deepcopy(hl_src["Panther_Headlight_01"])
        r["Name"] = f"{car}_Headlight_P1"
        r["Value"] = [text(f"{c['ref']['display']} Pop-up Headlights") if p["Name"] == "Name" else p for p in r["Value"]]
        keys = prop(r, "VehicleKeys"); keys["Value"] = [dict(keys["Value"][0], Value=c["vehicle"])]
        prop(r, "VehicleRowGameplayTagQuery")["Value"] = copy.deepcopy(vista_query["Value"])
        prop(r, "ColorSlots")["Value"] = []
        d = f"/Game/DC/Vehicles/{car}/Popup"
        def imp(obj, cls):
            pkg = framework.add_import(src, f"{d}/{obj}", 0, "/Script/CoreUObject", "Package")
            names.extend([f"{d}/{obj}", obj, cls]); return framework.add_import(src, obj, pkg, "/Script/Engine", cls)
        sk, anim = imp(f"SK_{car}_Popup", "SkeletalMesh"), imp(f"SK_{car}_Popup_Anim", "AnimSequence")
        for a in prop(r, "Aero")["Value"]:
            if a["Name"] == "SkelealMesh": a["Value"] = sk
        for a in prop(r, "Headlight")["Value"]:
            if a["Name"] == "LightOnAnim": a["Value"] = anim
        rows.append(r)
    # The tug's tow winch (11 Nov 2026, user via moretuning-d8): vanilla Winch_Tow_04 with our 2.5x body and drum
    # (factory/winch/tug_winch.py, vanilla's convention: pivot = drum centre, drum along Y) and vanilla's hook,
    # locked to the boats. Every object reference is re-imported here: an index means another table's import.
    vp0 = channels.vanilla("VehicleParts0")
    # (moretuning-d8 11 Nov night: the winch IS the tug's own drum, cut out of the hull; an empty deck until bought.
    #  Body = the drum, pivot at its centre; vanilla's small axle turns hidden inside it)
    # round 7 (moretuning-d8): vanilla Winch_Tow_04 carries TruckClasses [HeavyDuty], which refused the boats at the garage
    # before VehicleKeys was read -> every boat part row gets the RemoveReq strip (keys stay). C0700_BoatWinch: the small
    # boats' own light winch (vanilla Winch_01, 2 t), so their Crane0 can be fitted at the garage.
    for rname, label, body, base, bkeys, cost in (
            ("C0700_TugWinch", "Tug Tow Winch (stern drum)", "SM_Tugboat_CutWinchStern", "Winch_Tow_04", ("C0700_Tugboat", "C0701_ContainerShip", "C0705_OilTanker", "C0706_GrainCarrier", "C0707_OreCarrier", "C0715_CarFerry"), 250000),
            ("C0700_TugBowWinch", "Tug Bow Winch (bow drum)", "SM_Tugboat_CutWinchBow", "Winch_Tow_04", ("C0700_Tugboat", "C0701_ContainerShip", "C0705_OilTanker", "C0706_GrainCarrier", "C0707_OreCarrier", "C0715_CarFerry"), 250000),
            ("C0700_BoatWinch", "Boat Winch (light)", None, "Winch_01", ("C0702_TenderBoat", "C0703_FishingBoat", "C0704_SpeedBoat", "C0711_Submarine", "C0715_CarFerry", "C0712_Trawler"), 15000)) if BOATS else ():
        w = copy.deepcopy(next(r for r in channels.rows_of(vp0) if r["Name"] == base))
        w["Name"] = rname
        w["Value"] = [text(label) if q["Name"] == "Name" else q for q in w["Value"]]
        channels.removereq.strip_row(w)
        keys = prop(w, "VehicleKeys"); kt = next(prop(r_, "VehicleKeys")["Value"][0] for r_ in channels.rows_of(src) if prop(r_, "VehicleKeys")["Value"])
        keys["Value"] = [dict(kt, Value=k) for k in bkeys]
        prop(w, "Cost")["Value"] = cost
        # 19 Nov 2026 (user: the light winch "not valid" on the fishing boat): Winch_01's Slots list only Winch0, but the small
        # boats fit it in Crane0 -- list every winch slot, as Winch_Tow_04 (the tug winch's base) does
        sl = prop(w, "Slots")["Value"]
        if sl:
            sl[:] = [dict(copy.deepcopy(sl[0]), Name=str(i), Value=f"EMTVehiclePartSlot::{s}") for i, s in enumerate(("Winch0", "Crane0", "Crane1", "Crane2"))]
        def reimp(i):
            im = vp0["Imports"][-i - 1]; pk = vp0["Imports"][-im["OuterIndex"] - 1]
            names.extend([pk["ObjectName"], im["ObjectName"], im["ClassName"]])
            return framework.add_import(src, im["ObjectName"], framework.add_import(src, pk["ObjectName"], 0, "/Script/CoreUObject", "Package"),
                                        im["ClassPackage"], im["ClassName"])
        def own(obj):
            pkg = framework.add_import(src, f"/Game/DC/Vehicles/Tugboat/{obj}", 0, "/Script/CoreUObject", "Package")
            names.extend([f"/Game/DC/Vehicles/Tugboat/{obj}", obj]); return framework.add_import(src, obj, pkg, "/Script/Engine", "StaticMesh")
        for q in prop(w, "Winch")["Value"]:
            if q["Name"] == "MaxForceKg" and body: q["Value"] = 60000.0       # pulls a 300 t ship off a pier
            elif q["Name"] == "MaxLength": q["Value"] = 100000.0       # 20 Nov 2026 (user): 1 km of line on every boat winch -- hauls from the seabed (was 60 m on the drums)
            elif q["Name"] == "BodyMesh" and body: q["Value"] = own(body)
            elif isinstance(q.get("Value"), int) and q["Value"] < 0: q["Value"] = reimp(q["Value"])
        for q in w["Value"]:          # any other object reference on the row (icon etc.)
            if q.get("$type", "").startswith("UAssetAPI.PropertyTypes.Objects.ObjectPropertyData") and isinstance(q.get("Value"), int) and q["Value"] < 0:
                q["Value"] = reimp(q["Value"])
        rows.append(w)
    # Boat propellers (11 Nov 2026): a wheel part whose mesh is a prop (factory/prop/prop.py), on the boats' rear wheels
    # turned 90 deg, so it spins with the drivetrain (backwards in reverse). Vanilla CustomWheel_05's row, bronze Wheel_01.
    wsrc = channels.vanilla("Wheels")
    # upgrades (moretuning-d8 11 Nov: the plugin scales thrust by the fitted prop; these draw 1.25x / 1.5x on the same wheel)
    for suf, label, cost in (("", "Bronze Propeller", 40000), ("Large", "Bronze Propeller (Large)", 120000), ("XL", "Bronze Propeller (XL)", 300000)) if BOATS else ():
        pr = copy.deepcopy(next(r for r in channels.rows_of(wsrc) if r["Name"] == "CustomWheel_05"))
        pr["Name"] = "C0700_BoatProp" + suf
        pr["Value"] = [text(label) if q["Name"] == "Name" else q for q in pr["Value"]]
        channels.removereq.strip_row(pr)      # round 7: CustomWheel_05's VehicleTypes [Small, Pickup] / TruckClasses refused every boat
        # 27 Nov 2026 round 4 (user: ships are static, the propeller cannot be changed): the upgrades leave the shop. bIsHidden
        # only (rows, keys and tags stay), so a boat that already carries one keeps a valid part; the stock Bronze stays as is
        prop(pr, "bIsHidden")["Value"] = suf != ""
        # every boat in vehicles_boats.json (12 Nov round 3: tender, fishing boat, speedboat joined)
        boat_ids = [v["new_id"] for v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "vehicles_boats.json"), encoding="utf-8"))["vehicles"] if v.get("boat") or v.get("prop_wheels")]   # + the helicopter (17 Nov: rotors on the prop)
        prop(pr, "VehicleKeys")["Value"] = [dict(kt, Value=k) for k in boat_ids]
        prop(pr, "Cost")["Value"] = cost
        # the tag the boats' prop wheel slots ask for (boat_rows.py: other slots ask for one nothing carries) -- so only a
        # propeller fits, and only where a propeller is (moretuning-d8 12 Nov: the tug took car wheels at the front)
        prop(pr, "GameplayTags")["Value"][0]["Value"] = ["VehiclePart.Utility.Small"]; names.append("VehiclePart.Utility.Small")
        def own_prop(obj):
            pkg = framework.add_import(src, f"/Game/DC/Vehicles/Boats/{obj}", 0, "/Script/CoreUObject", "Package")
            names.extend([f"/Game/DC/Vehicles/Boats/{obj}", obj]); return framework.add_import(src, obj, pkg, "/Script/Engine", "StaticMesh")
        for q in prop(pr, "Wheel")["Value"]:
            # round 11b (user: only the fitted Bronze shows, no upgrades; moretuning-d8: an axle is offered only rows filling
            # the mesh-slot kind it asks for): the boats sit on Kuda's dual-wheel rear axle, so DRW/Rear get the prop too
            # (round 11b filled DRW/Rear too: in game the parts menu then ran the RAM to 30 GB and the boats fell back to Kuda
            # wheels, "invalid parts" -- reverted 14 Nov 2026; Left/Right only, as before)
            # 14 Nov 2026 (moretuning-ea, WheelWorkshop make_universal): a row is VALID for a slot only if it fills the mesh
            # field that axle asks for -- the Kuda's rear axles (the props' Wheel2/3) ask for DRW. Left/Right only made the
            # props invalid: Kuda fallback wheels, nothing choosable. DRW + Quad filled as every shipped wheel table does
            # (the 30 GB parts-menu leak blamed on this on 13 Nov happens without it too -- not the cause).
            if q["Name"] in ("LeftWheelMesh", "DRWLeftWheelMesh", "QuadWheelMesh"): q["Value"] = own_prop(f"SM_DC_BoatProp{suf}_L")
            elif q["Name"] in ("RightWheelMesh", "DRWRightWheelMesh"): q["Value"] = own_prop(f"SM_DC_BoatProp{suf}_R")
        for q in pr["Value"]:
            if q.get("$type", "").startswith("UAssetAPI.PropertyTypes.Objects.ObjectPropertyData") and isinstance(q.get("Value"), int) and q["Value"] < 0:
                im = wsrc["Imports"][-q["Value"] - 1]; pk = wsrc["Imports"][-im["OuterIndex"] - 1]
                names.extend([pk["ObjectName"], im["ObjectName"], im["ClassName"]])
                q["Value"] = framework.add_import(src, im["ObjectName"], framework.add_import(src, pk["ObjectName"], 0, "/Script/CoreUObject", "Package"),
                                                  im["ClassPackage"], im["ClassName"])
        colors[pr["Name"]] = []
        for k_, v_ in prop(pr, "ColorSlots")["Value"]:
            for q in v_["Value"]:
                if q["Name"] == "DefaultColor": q["Value"][0]["Value"] = "184, 134, 70"      # bronze
                elif q["Name"] == "DefaultMetallic": q["Value"] = 0.9
        rows.append(pr)
    # The boats' storage locker (12 Nov 2026, moretuning-d8: "bigger storage boxes, a lot more inventory"): vanilla
    # Inventory_01 (5 slots) with our cabinet mesh (factory/steps/cabinet.py, same pivot convention) and 20 slots.
    usrc = channels.vanilla("UtilityParts")
    for _ in (1,) if BOATS else ():
        cb = copy.deepcopy(next(r for r in channels.rows_of(usrc) if r["Name"] == "Inventory_01"))
        cb["Name"] = "C0700_BoatCabinet"
        cb["Value"] = [text("Boat Storage Locker") if q["Name"] == "Name" else q for q in cb["Value"]]
        prop(cb, "VehicleKeys")["Value"] = [dict(kt, Value=k) for k in ("C0700_Tugboat", "C0701_ContainerShip", "C0705_OilTanker", "C0706_GrainCarrier", "C0707_OreCarrier")]
        prop(cb, "Cost")["Value"] = 4000; prop(cb, "MassKg")["Value"] = 80.0
        for q in prop(cb, "ItemInventory")["Value"]:
            if q["Name"] == "NumSlots": q["Value"] = 20
        pkg = framework.add_import(src, "/Game/DC/BoaterTown/SM_BT_Cabinet", 0, "/Script/CoreUObject", "Package")
        names.extend(["/Game/DC/BoaterTown/SM_BT_Cabinet", "SM_BT_Cabinet"])
        for a in prop(cb, "Aero")["Value"]:
            if a["Name"] == "Mesh": a["Value"] = framework.add_import(src, "SM_BT_Cabinet", pkg, "/Script/Engine", "StaticMesh")
        for q in cb["Value"]:
            if q.get("$type", "").startswith("UAssetAPI.PropertyTypes.Objects.ObjectPropertyData") and isinstance(q.get("Value"), int) and q["Value"] < 0:
                im = usrc["Imports"][-q["Value"] - 1]; pk = usrc["Imports"][-im["OuterIndex"] - 1]
                names.extend([pk["ObjectName"], im["ObjectName"], im["ClassName"]])
                q["Value"] = framework.add_import(src, im["ObjectName"], framework.add_import(src, pk["ObjectName"], 0, "/Script/CoreUObject", "Package"),
                                                  im["ClassPackage"], im["ClassName"])
        colors[cb["Name"]] = []
        rows.append(cb)
    # Tug round 10 (user: "a full-on cabinet ... the whole wall ... a stupid amount of storage", and "new spots ... even
    # more extra fuel ... new meshes for new fuel tanks ... 5 to 10 tons"): the crew room's built-in cabinet wall (factory-
    # fitted, 80 slots) and two boat fuel tanks sized from their meshes (steps/boat_storage.py: 90% of the cylinder).
    def own_row(src_table, src_row, name, label, mesh, cost, mass, edit):
        r = copy.deepcopy(next(x for x in channels.rows_of(src_table) if x["Name"] == src_row))
        r["Name"] = name
        r["Value"] = [text(label) if q["Name"] == "Name" else q for q in r["Value"]]
        prop(r, "VehicleKeys")["Value"] = [dict(kt, Value="C0700_Tugboat")]
        prop(r, "Cost")["Value"] = cost; prop(r, "MassKg")["Value"] = mass
        edit(r)
        pkg = framework.add_import(src, f"/Game/DC/BoaterTown/{mesh}", 0, "/Script/CoreUObject", "Package")
        names.extend([f"/Game/DC/BoaterTown/{mesh}", mesh])
        for a in prop(r, "Aero")["Value"]:
            if a["Name"] == "Mesh": a["Value"] = framework.add_import(src, mesh, pkg, "/Script/Engine", "StaticMesh")
        for q in r["Value"]:
            if q.get("$type", "").startswith("UAssetAPI.PropertyTypes.Objects.ObjectPropertyData") and isinstance(q.get("Value"), int) and q["Value"] < 0:
                im = src_table["Imports"][-q["Value"] - 1]; pk = src_table["Imports"][-im["OuterIndex"] - 1]
                names.extend([pk["ObjectName"], im["ObjectName"], im["ClassName"]])
                q["Value"] = framework.add_import(src, im["ObjectName"], framework.add_import(src, pk["ObjectName"], 0, "/Script/CoreUObject", "Package"),
                                                  im["ClassPackage"], im["ClassName"])
        colors[r["Name"]] = []
        rows.append(r)

    def slots(n):
        def f(r):
            for q in prop(r, "ItemInventory")["Value"]:
                if q["Name"] == "NumSlots": q["Value"] = n
        return f

    def litres(n):
        def f(r):
            for q in prop(r, "FuelTank")["Value"]:
                if q["Name"] == "FuelLiter": q["Value"] = float(n)
        return f
    for _ in (1,) if BOATS else ():
        own_row(usrc, "Inventory_01", "C0700_BoatCabinetWall", "Crew Room Cabinet Wall", "SM_BT_CabinetWall", 12000, 450.0, slots(80))
        # 14 Nov (user): tanks back as an option next to the cabinets (compact, cabinet-slot sized)
        own_row(usrc, "FuelTank_01", "C0700_BoatFuelTankMid", "Boat Fuel Tank 1 t (1190 L)", "SM_BT_FuelTankMid", 6000, 180.0, litres(1190))
        own_row(usrc, "FuelTank_01", "C0700_BoatFuelTankStern", "Boat Fuel Tank 3.5 t (4170 L)", "SM_BT_FuelTankStern", 18000, 450.0, litres(4170))
        # 27 Nov 2026 round 4 (user: ships are static): the tug's optional extras leave the shop too (bIsHidden only, as the props)
        for r_ in rows[-3:]:
            if r_["Name"] in ("C0700_BoatCabinetWall", "C0700_BoatFuelTankMid", "C0700_BoatFuelTankStern"): prop(r_, "bIsHidden")["Value"] = True
    # cars' own storage boxes (user's review 13 Nov 2026, Trail Wagon: "the rear tailgate ... a small interaction ... used as
    # this storage box, like holding up ten, five item slots"): vanilla Inventory_01 (its own crate mesh), more slots, this
    # car only, factory-fitted in the slot kit_cars puts by the tailgate (refs "storage")
    usrc_c = channels.vanilla("UtilityParts")
    for car, st in (({k: v for k, v in CAR_STORAGE.items() if k in BT_CARS}) if BOATS else CAR_STORAGE).items():
        if car not in CARS: continue
        cb = copy.deepcopy(next(r for r in channels.rows_of(usrc_c) if r["Name"] == "Inventory_01"))
        cb["Name"] = f"{car}_CargoBox"
        cb["Value"] = [text(st["label"]) if q["Name"] == "Name" else q for q in cb["Value"]]
        kt_c = next(prop(r_, "VehicleKeys")["Value"][0] for r_ in channels.rows_of(src) if prop(r_, "VehicleKeys")["Value"])
        prop(cb, "VehicleKeys")["Value"] = [dict(kt_c, Value=CARS[car]["vehicle"])]
        for q in prop(cb, "ItemInventory")["Value"]:
            if q["Name"] == "NumSlots": q["Value"] = st["slots"]
        for q in cb["Value"]:
            if q.get("$type", "").startswith("UAssetAPI.PropertyTypes.Objects.ObjectPropertyData") and isinstance(q.get("Value"), int) and q["Value"] < 0:
                im = usrc_c["Imports"][-q["Value"] - 1]; pk = usrc_c["Imports"][-im["OuterIndex"] - 1]
                names.extend([pk["ObjectName"], im["ObjectName"], im["ClassName"]])
                q["Value"] = framework.add_import(src, im["ObjectName"], framework.add_import(src, pk["ObjectName"], 0, "/Script/CoreUObject", "Package"),
                                                  im["ClassPackage"], im["ClassName"])
        for a in prop(cb, "Aero")["Value"]:
            if a["Name"] == "Mesh" and isinstance(a.get("Value"), int) and a["Value"] < 0:
                im = usrc_c["Imports"][-a["Value"] - 1]; pk = usrc_c["Imports"][-im["OuterIndex"] - 1]
                names.extend([pk["ObjectName"], im["ObjectName"]])
                a["Value"] = framework.add_import(src, im["ObjectName"], framework.add_import(src, pk["ObjectName"], 0, "/Script/CoreUObject", "Package"),
                                                  im["ClassPackage"], im["ClassName"])
        colors[cb["Name"]] = []
        rows.append(cb)
    # Boat horns (19 Nov 2026, user: a horn that matches the vessel -- ship, tug -- much louder, heard from far away):
    # vanilla TruckAirHorn_01's row with our looping horns (factory/horns/horns.py); each wave carries its own long
    # attenuation (editor import: ATT_DC_*), so how far it carries ships with the sound, not with the part
    hsrc = channels.vanilla("Horns")
    BIG = ("C0701_ContainerShip", "C0705_OilTanker", "C0706_GrainCarrier", "C0707_OreCarrier", "C0708_SuperYacht", "C0715_CarFerry", "C0720_CoasterCargo", "C0721_CoasterContainer", "C0712_Trawler")   # 23 Nov: + the car ferry; 20 Dec: + the trawler
    for rname, label, snd, keys, fin, fout in ((("C0700_ShipHorn", "Ship's Horn", "SW_DC_ShipHorn", BIG, 0.35, 0.8),
                                                ("C0700_TugHorn", "Tug Horn", "SW_DC_TugHorn", ("C0700_Tugboat",), 0.25, 0.6))   # small boats: the car horn (user)
                                               if BOATS else ()):
        h = copy.deepcopy(next(r for r in channels.rows_of(hsrc) if r["Name"] == "Horn_TruckAirHorn_01_e9cdf6b9"))
        h["Name"] = rname
        h["Value"] = [text(label) if q["Name"] == "Name" else q for q in h["Value"]]
        channels.removereq.strip_row(h)
        prop(h, "VehicleKeys")["Value"] = [dict(kt, Value=k) for k in keys]
        pkg = f"/Game/DC/BoaterTown/Sounds/{snd}"
        for q in prop(h, "Horn")["Value"]:
            if q["Name"] == "Sound": q["Value"]["AssetPath"]["PackageName"], q["Value"]["AssetPath"]["AssetName"] = pkg, snd
            elif q["Name"] == "FadeInSeconds": q["Value"] = fin
            elif q["Name"] == "FadeOutSeconds": q["Value"] = fout
        names.extend([pkg, snd])
        for q in h["Value"]:
            if q.get("$type", "").startswith("UAssetAPI.PropertyTypes.Objects.ObjectPropertyData") and isinstance(q.get("Value"), int) and q["Value"] < 0:
                im = hsrc["Imports"][-q["Value"] - 1]; pk = hsrc["Imports"][-im["OuterIndex"] - 1]
                names.extend([pk["ObjectName"], im["ObjectName"], im["ClassName"]])
                q["Value"] = framework.add_import(src, im["ObjectName"], framework.add_import(src, pk["ObjectName"], 0, "/Script/CoreUObject", "Package"),
                                                  im["ClassPackage"], im["ClassName"])
        colors[h["Name"]] = []
        rows.append(h)
    # 21 Dec 2026 (user: the trawler sounds like a tank; MoreTuning stays untouched): Boater Town's OWN marine engine and gear
    # rows, NEW keys copied from MoreTuning's built C0001_ rows (their engine / gearbox assets stay MoreTuning's, by soft
    # path), keyed to the trawler only. Add places, not parts: MoreTuning's rows are read, never shipped or overridden.
    if BOATS:
        from pipeline import to_json
        mt_path = r"D:\MT\MoreTuning\qxZap_MoreTuning_P\MotorTown\Content\DataAsset\VehicleParts\VehicleParts_MoreTuning.uasset"
        mt = framework.load(to_json(mt_path, os.path.join(os.environ.get("TEMP", "."), "bt_mt_parts.json")))
        mt_rows = {r["Name"]: r for r in mt["Exports"][0]["Table"]["Data"]}
        # 27 Dec 2026 (user: the mod must stand alone): every boat's engine and gear is our own row now, and the engine and
        # gearbox assets behind them are our own copies too (standalone.copy).
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "dc_work", "standalone")); import standalone
        print("  marine engines, gears and sounds copied:", len(standalone.copy(DEST)))
        # 28 Dec 2026 (user): race cars run More Tuning's track tyre, sports cars its sport tyre (car_fixes.TYRE). Same row names, same values, so
        # with that mod it is one and the same tyre (a later parent of the composite replaces the row), without it ours is there with its own asset.
        for tyre, asset in (("DragTire", "PerformanceTire_10"), ("PerformanceTire_15", "PerformanceTire_15"), ("PerformanceTire_25", "PerformanceTire_25")):
            m_ = copy.deepcopy(mt_rows[tyre]); names.append(tyre); colors[tyre] = []; rows.append(m_)
            for q in m_["Value"]:
                if q.get("$type", "").startswith("UAssetAPI.PropertyTypes.Objects.ObjectPropertyData") and isinstance(q.get("Value"), int) and q["Value"] < 0:
                    im = mt["Imports"][-q["Value"] - 1]; pk = mt["Imports"][-im["OuterIndex"] - 1]
                    names.extend([pk["ObjectName"], im["ObjectName"], im["ClassName"]])
                    q["Value"] = framework.add_import(src, im["ObjectName"], framework.add_import(src, pk["ObjectName"], 0, "/Script/CoreUObject", "Package"),
                                                      im["ClassPackage"], im["ClassName"])
            for x in ("uasset", "uexp"):
                os.makedirs(os.path.join(str(DEST), "Cars", "Parts", "Tire"), exist_ok=True)
                shutil.copy2(rf"D:\MT\MoreTuning\qxZap_MoreTuning_P\MotorTown\Content\Cars\Parts\Tire\{asset}.{x}", os.path.join(str(DEST), "Cars", "Parts", "Tire"))
        for src_row, new_name, label, keys in (("C0001_Marine3508C_1200HP", "BT_Marine_Cat3508C", "Caterpillar 3508C Marine 1200HP (Trawler)", ("C0712_Trawler",)),
                                               ("C0001_MarineGear_Coastal", "BT_MarineGear_3to1", "Marine Reverse-Reduction Gear 3:1 (Trawler)", ("C0712_Trawler",)),
                                               *((a, b, None, None) for a, b in standalone.MARINE.items())):       # None: label and boats as in the source row
            m_ = copy.deepcopy(mt_rows[src_row])
            m_["Name"] = new_name
            if label:
                m_["Value"] = [text(label) if q["Name"] == "Name" else q for q in m_["Value"]]
                vk = prop(m_, "VehicleKeys")
                vk["Value"] = [dict(vk["Value"][0], Value=k, Name=str(i), ArrayIndex=i) for i, k in enumerate(keys)]
            path = prop(m_, "TransmissionAsset" if "Gear" in new_name else "EngineAsset")["Value"]["AssetPath"]
            path["PackageName"] = standalone.ours(path["PackageName"]); names.extend([path["PackageName"], path["AssetName"]])
            for q in m_["Value"]:
                if q.get("$type", "").startswith("UAssetAPI.PropertyTypes.Objects.ObjectPropertyData") and isinstance(q.get("Value"), int) and q["Value"] < 0:
                    im = mt["Imports"][-q["Value"] - 1]; pk = mt["Imports"][-im["OuterIndex"] - 1]
                    names.extend([pk["ObjectName"], im["ObjectName"], im["ClassName"]])
                    q["Value"] = framework.add_import(src, im["ObjectName"], framework.add_import(src, pk["ObjectName"], 0, "/Script/CoreUObject", "Package"),
                                                      im["ClassPackage"], im["ClassName"])
            colors[m_["Name"]] = []
            rows.append(m_)
    # 26 Dec 2026: the race cars' own engines and gearboxes (rows here, their data assets beside the table)
    import race_drive
    _dr, _dn = race_drive.rows(channels, framework, src, text, prop)
    rows += _dr; names += _dn
    print("  engines + gearboxes:", len(race_drive.write_assets(DEST)) // 2)
    # Part-level paint channels, the way vanilla custom rims declare Wheel_01: the convertible
    # roof's folded top is its own colour (material slot SoftTop on SM_Biceps_Roof_P1).
    wheel_cs = prop(next(r for r in channels.rows_of(channels.vanilla("Wheels")) if r["Name"] == "CustomWheel_05"), "ColorSlots")
    for r in rows:
        for slot, label, rgb in colors.get(r["Name"], []):
            k, v = copy.deepcopy(wheel_cs["Value"][0])
            k["Value"] = slot
            for q in v["Value"]:
                if q["Name"] == "DisplayName":
                    q.update(text(label), Name="DisplayName")
                elif q["Name"] == "DefaultColor":
                    q["Value"][0]["Value"] = f"{rgb[0]}, {rgb[1]}, {rgb[2]}"      # UAssetAPI writes Color as "R, G, B"
            cs = prop(r, "ColorSlots"); cs["Value"] = [x for x in cs["Value"] if x[0]["Value"] != slot] + [[k, v]]
            names.append(slot)
    names += [n for r in rows for n in channels.fnames_in(r)]
    register_names(src, names + [r["Name"] for r in rows])
    table = framework.make_table(src, PACKAGE, rows)
    framework.write_table(table, PACKAGE, DEST)
    print(f"  {PACKAGE}: {len(rows)} rows -> {DEST}")
    for r in rows:
        print("   ", r["Name"])


def demo():
    assert row_name("FrontBumper", "P1") == "Biceps_FrontBumper_P1"
    assert row_name("Roof", "P2", "Exotic") == "Exotic_Roof_P2"
    print("ok")


if __name__ == "__main__":
    demo() if sys.argv[1:] == ["demo"] else main()
