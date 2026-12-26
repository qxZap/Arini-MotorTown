#!/usr/bin/env python3
"""PackWheels: the Synty pack rims as Motor Town wheel parts, in their own VehicleParts_PackWheels.

    python pack_wheels.py          build the table into PackWheels_P
    python pack_wheels.py demo     self-check

Meshes come from scratchpad wheels/wheel.py (1 m wheel, left mesh's origin on its outer face,
Wheel_01 = paintable rim, Palette = the pack texture) and are cooked to
/Game/DC/Wheels/StreetRacer/SRWheel_NN_L|R. Each row is a clone of vanilla CustomWheel_05 -- an
aftermarket rim whose ColorSlots already name Wheel_01 -- with its own name and meshes, and MoreTuning's
No Limits gates cleared so it fits any vehicle. Tyre physics stay a separate part (PartType Tire), so these are purely visual.
Registered with DataTableFramework as an adopted VehicleParts table.
"""
import copy
import glob
import json
import os
import sys

sys.path.insert(0, r"D:\MT\MoreTuning\Rebase")

HERE = os.path.dirname(os.path.abspath(__file__))
MESH_DIR = os.path.join(HERE, "PackWheels_P", "MotorTown", "Content", "DC", "Wheels", "StreetRacer")
DEST = os.environ.get("PW_DEST") or os.path.join(HERE, "PackWheels_P", "MotorTown", "Content")
PACKAGE = os.environ.get("PW_PACKAGE") or "/Game/DataAsset/VehicleParts/VehicleParts_PackWheels"
# PW_ONLY=row,row (25 Dec 2026): only these rows, e.g. the race cars' own wheels folded into Boater Town (dc_work/cars_1225/bt_cars.py)
PW_ONLY = {r for r in os.environ.get("PW_ONLY", "").split(",") if r}
# PW_NAMES=file (26 Dec 2026): Boater Town's shop names, prices and stock colours (dc_work/wheels_1226n/catalog.py)
PW_NAMES = json.load(open(os.environ["PW_NAMES"], encoding="utf-8")) if os.environ.get("PW_NAMES") else {}
MESHES = "/Game/DC/Wheels/StreetRacer"
TEMPLATE = "CustomWheel_05"


# Mesh prefix -> label suffix. Each rim ships on the pack's street tyre and its off-road tyre
# (tyre.py); the wide tyre came out cambered and is not shipped.
TYRES = {"SRWheel": "", "SRWheelO": " Off-road"}

# Pro Racer (6 Nov 2026): whole pack wheels, rim + rubber, so no re-tyring (wheel.py, tyre "none").
# Own row prefixes so the Street Racer ZapWheels_NN never renumber: saves key parts by row name.
PR_MESH_DIR = os.path.join(HERE, "PackWheels_P", "MotorTown", "Content", "DC", "Wheels", "ProRacer")
PR_MESHES = "/Game/DC/Wheels/ProRacer"
PR_SETS = [   # (mesh prefix, row prefix, label, description)
    ("PRWheelN", "ZapRacing", "Zap Racing", "Synty Pro Racer narrow wheel {n}"),
    ("PRWheelW", "ZapRacing", "Zap Racing", "Synty Pro Racer wide wheel {n}"),
    ("PRKartF", "ZapKart", "Zap Kart", "Synty Pro Racer kart wheel {n}, front"),
    ("PRKartR", "ZapKart", "Zap Kart", "Synty Pro Racer kart wheel {n}, rear"),
    # the cars' own modelled wheels where no standalone pack wheel matches (dc_work/wheels/carwheel_cut.py)
    ("PRCar", "ZapRacing", "Zap Racing", "Synty Pro Racer {car} wheel"),
]
PR_CAR = {1: "touring and prototype", 2: "vintage", 3: "open-wheeler", 4: "race truck", 5: "race trailer"}


# Car-factory wheels (6 Nov 2026, "all the wheels from the packs"): every distinct wheel of every kit car,
# dc_work/wheels/kit_wheels.py -> wheel.py, one row prefix per pack so no set renumbers another.
KIT_DIR = os.path.join(HERE, "PackWheels_P", "MotorTown", "Content", "DC", "Wheels", "Kit")
KIT_SETS = [   # (pack folder, mesh prefix, row prefix, label, pack name)
    ("lowpolyracing", "LPWheel", "ZapLowPoly", "Zap Low Poly", "Low Poly Racing"),
    ("assetsville", "AVWheel", "ZapAssetsville", "Zap Assetsville", "Assetsville"),
    ("streetracer", "SKWheel", "ZapStreet", "Zap Street", "POLYGON Street Racer"),
    ("polytown", "PTWheel", "ZapTown", "Zap Town", "POLYGON Town"),
    ("polycity", "PCWheel", "ZapCity", "Zap City", "POLYGON City"),
    ("fx", "FXWheel", "ZapFreeform", "Zap Freeform", "freeform car"),   # fx_wheels.py: the user's own .blend cars (7 Nov 2026)
]
KIT_CARS = os.path.join(HERE, "dc_work", "wheels", "src_kit", "car_wheels.json")
# Duplicates (8 Nov 2026 check: same source tris, radius, width, painted faces and colours): the first number stays.
KIT_DUPES = {"AVWheel_027": "AVWheel_009", "AVWheel_028": "AVWheel_010", "AVWheel_017": "AVWheel_016",
             "AVWheel_030": "AVWheel_029", "AVWheel_031": "AVWheel_029", "AVWheel_032": "AVWheel_029",
             "AVWheel_034": "AVWheel_029", "AVWheel_040": "AVWheel_039", "FXWheel_006": "FXWheel_005",
             "LPWheel_020": "LPWheel_019", "LPWheel_044": "LPWheel_043", "PTWheel_004": "PTWheel_003",
             "SKWheel_020": "SKWheel_017", "SKWheel_023": "SKWheel_022", "SKWheel_025": "SKWheel_024",
             # broken in the source (empty drum, rim over the tyre, lone hub, blobs, unpainted outlines; audit 8 Nov
             # 2026): dropped like a dupe, the car that wore it gets a sound wheel of its own pack
             "LPWheel_010": "LPWheel_007", "LPWheel_025": "LPWheel_012", "LPWheel_035": "LPWheel_014",
             "LPWheel_061": "LPWheel_013", "LPWheel_106": "LPWheel_006", "LPWheel_107": "LPWheel_018",
             "LPWheel_108": "LPWheel_018", "SKWheel_001": "SKWheel_002", "SKWheel_005": "SKWheel_006",
             "PCWheel_007": "PCWheel_005", "AVWheel_038": "AVWheel_039"}
_ROW = {mesh: row for _, mesh, row, *_ in KIT_SETS}


def kept_row(row):
    """A dropped duplicate's row name -> its kept twin's (kit cars that wore the dupe as stock wheel)."""
    pre, n = row.rsplit("_", 1)
    mesh = next((m for m, r in _ROW.items() if r == pre), None)
    k = KIT_DUPES.get(f"{mesh}_{n}")
    return f"{_ROW[k.rsplit('_', 1)[0]]}_{k.rsplit('_', 1)[1]}" if k else row


# Each mesh's build report (dc_work/wheels/*/wheels.json from wheel.py), keyed by the source number.
WHEELS_DIR = os.path.join(HERE, "dc_work", "wheels")


def colors_of(prefix):
    """{number: {"Wheel_01": [r, g, b], "Wheel_02": [r, g, b]}}: the pack texture under each paint channel."""
    import json
    kit = {mesh: pack for pack, mesh, *_ in KIT_SETS}
    if prefix.startswith("Gen"):                 # sr_<type> and pr_<type>: rim numbers never collide
        out = {}
        for f in glob.glob(os.path.join(WHEELS_DIR, "out_gen", f"*_{prefix[3:].lower()}", "wheels.json")):
            out.update({n: dict(v.get("color", {}), brake=False) for n, v in json.load(open(f)).items()})
        return out
    f = ("out_v2/wheels_street.json" if prefix == "SRWheel" else "out_v2/wheels.json" if prefix == "SRWheelO"
         else f"out_kit/{kit[prefix]}/wheels.json" if prefix in kit else f"out_pr/{prefix}/wheels.json")
    return {n: dict(v.get("color", {}), brake="Wheel_03" in v.get("color", {}))   # calipers deleted 8 Nov
            for n, v in json.load(open(os.path.join(WHEELS_DIR, f))).items()}


def brake_slot(slots):
    """A third paint channel for a wheel's modelled brake caliper (mesh slot Wheel_03, wheel.py find_brakes).
    Its default is the pack's caliper colour, written by the colour loop below (user 6 Nov 2026: "a real
    brake color"; white is only the fallback). Same shape as the third-party HTPT row's Wheel_03 "DrumColor":
    a copy of the Wheel_01 slot with its own label and key."""
    import hashlib
    key, val = copy.deepcopy(slots[0])
    key["Value"] = "Wheel_03"
    dn = next(p for p in val["Value"] if p["Name"] == "DisplayName")
    dn.update(HistoryType="Base", Namespace="", CultureInvariantString="Brake",
              Value=hashlib.md5(b"PackWheels_Brake").hexdigest().upper())
    next(p for p in val["Value"] if p["Name"] == "DefaultColor")["Value"][0]["Value"] = "255, 255, 255"
    return [key, val]


# Generated tyres (tyre_gen.py, user 7 Nov 2026: "I want them all"): five types on every Street Racer rim and the
# two cut Pro Racer rims, as wide as the vehicles each type is for. Rows are named by type and rim, so they stay put.
GEN_DIR = os.path.join(HERE, "PackWheels_P", "MotorTown", "Content", "DC", "Wheels", "Generated")
GEN_TYPES = [("slick", "Slick"), ("semislick", "Semislick"), ("street", "Street Tyre"), ("allterrain", "All-Terrain"), ("mud", "Mud")]


def gen_set():
    out = []
    for t, label in GEN_TYPES:
        mesh = "Gen" + t.capitalize()
        for sub, pack in (("SR", "Synty Street Racer"), ("PR", "Synty Pro Racer")):
            nums = lambda s: {os.path.basename(f)[len(mesh) + 1:-len(f"_{s}.uasset")]
                              for f in glob.glob(os.path.join(GEN_DIR, sub, f"{mesh}_*_{s}.uasset"))}
            for n in sorted(nums("L") & nums("R")):
                row = "Zap" + label.replace(" ", "").replace("-", "")
                out.append((f"{row}_{n}", f"Zap {label} {n}", f"generated {t} tyre on {pack} rim {n}",
                            f"/Game/DC/Wheels/Generated/{sub}", mesh, n))
    return out


def kit_set():
    """[(row name, label, description, mesh dir, mesh prefix, number)] for every staged car-factory wheel."""
    import json, re
    first = {}
    if os.path.exists(KIT_CARS):
        for car, ax in sorted(json.load(open(KIT_CARS)).items()):
            for _, (_, mesh, *_row) in sorted(ax.items()): first.setdefault(mesh, car)
    out = []
    for pack, mesh, row, label, pname in KIT_SETS:
        nums = lambda s: {re.match(rf"{mesh}_(\d+)_{s}\.uasset$", os.path.basename(f)).group(1)
                          for f in glob.glob(os.path.join(KIT_DIR, pack, f"{mesh}_*_{s}.uasset"))}
        for n in sorted(nums("L") & nums("R")):
            if f"{mesh}_{n}" in KIT_DUPES: continue
            src = first.get(f"{mesh}_{n}", "")
            out.append((f"{row}_{n}", f"{label} {n}", f"{pname} wheel {int(n)}" + (f", from {src}" if src else ""),
                        f"/Game/DC/Wheels/Kit/{pack}", mesh, n))
    return out


def pr_set():
    """[(row name, label, description, mesh dir, mesh prefix, number)], numbered per row prefix in PR_SETS order."""
    out, count = [], {}
    for mesh, row, label, desc in PR_SETS:
        side = lambda s: {os.path.basename(f)[len(mesh) + 1:len(mesh) + 3]
                          for f in glob.glob(os.path.join(PR_MESH_DIR, f"{mesh}_*_{s}.uasset"))}
        for n in sorted(side("L") & side("R")):
            i = count[row] = count.get(row, 0) + 1
            out.append((f"{row}_{i:02d}", f"{label} {i:02d}", desc.format(n=int(n), car=PR_CAR.get(int(n), "")), PR_MESHES, mesh, n))
    return out


def wheel_set():
    """[(prefix, rim number)] that have both a cooked _L and _R mesh."""
    out = []
    for prefix in TYRES:
        side = lambda s: {os.path.basename(f)[len(prefix) + 1:len(prefix) + 3]
                          for f in glob.glob(os.path.join(MESH_DIR, f"{prefix}_*_{s}.uasset"))}
        out += [(prefix, n) for n in sorted(side("L") & side("R"))]
    return out


def text(name, prop="Name"):
    return {"$type": "UAssetAPI.PropertyTypes.Objects.TextPropertyData, UAssetAPI", "Flags": "CultureInvariant",
            "HistoryType": "None", "Namespace": None, "CultureInvariantString": name, "SourceFmt": None,
            "Arguments": None, "ArgumentsData": None, "TransformType": "ToLower", "SourceValue": None,
            "FormatOptions": None, "TargetCulture": None, "Name": prop, "ArrayIndex": 0, "IsZero": False,
            "PropertyTagFlags": "None", "PropertyTagExtensions": "NoExtension", "Value": None}


def main():
    import channels
    from pipeline import register_names
    framework = channels.framework
    src = channels.vanilla("Wheels")
    tpl = next(r for r in channels.rows_of(src) if r["Name"] == TEMPLATE)
    # two paint channels per rim (user 6 Nov 2026): Wheel_01 spokes, Wheel_02 lip and barrel, as
    # vanilla CustomWheel_04 names them; its ColorSlots + decal slots replace CustomWheel_05's single one
    two = next(r for r in channels.rows_of(src) if r["Name"] == "CustomWheel_04")
    for name in ("ColorSlots", "DecalableMaterialSlotNames"):
        i = next(k for k, p in enumerate(tpl["Value"]) if p["Name"] == name)
        tpl["Value"][i] = copy.deepcopy(next(p for p in two["Value"] if p["Name"] == name))
    # Any vehicle, as MoreTuning's rows (user 6 Nov 2026: "all of these new wheels can be applied on any
    # vehicle we add, just like in MoreTuning"): its No Limits gates cleared off the template -- VehicleTypes,
    # TruckClasses, OverrideAllowedVehicleKeys, VehicleKeys and the VehicleRowGameplayTagQuery.
    channels.removereq.strip_row(tpl, channels.removereq.NOLIMIT_GATES)
    rows, names, colors = [], [], {}
    # No combinations (user 8 Nov 2026): a wheel is one rim with its own tyre, as the pack modelled it. The
    # re-tyred Street Racer rims (ZapWheels_NN, rough, rim and tyre unmatched) and the generated-tyre set
    # (gen_set: every tread on every rim) are dropped; whole pack wheels stay (Pro Racer + car-factory kits).
    specs = pr_set() + kit_set()
    # Gate probe (8 Nov 2026): on our DC cars only ungated wheels show. Each probe row carries ONE vanilla gate;
    # the one that vanishes on the Biceps names it. shortcut: remove PROBE_GATES once the user reports.
    probes = {}   # dropped 8 Nov 2026: the user won't test them (was ZapProbe_Type/Truck/Garage, one vanilla gate each)
    van = next(r for r in channels.rows_of(src) if r["Name"] == "CustomWheel_01")
    specs += [(row, f"PROBE {gate}", f"gate probe: {gate} as vanilla CustomWheel_01", *specs[0][3:]) for row, gate in probes.items()]
    if PW_ONLY:
        specs = [s_ for s_ in specs if s_[0] in PW_ONLY]
        assert {s_[0] for s_ in specs} == PW_ONLY, f"PW_ONLY rows not built: {sorted(PW_ONLY - {s_[0] for s_ in specs})}"
    for row, label, desc, meshes, prefix, n in specs:
        r = copy.deepcopy(tpl)
        if row in probes:
            keep = {probes[row]} | ({"bTruckClassIncludeNone"} if probes[row] == "TruckClasses" else set())
            vp = {p["Name"]: p for p in van["Value"]}
            r["Value"] = [copy.deepcopy(vp[p["Name"]]) if p["Name"] in keep and p["Name"] in vp else p for p in r["Value"]]
        r["Name"] = row
        shop = PW_NAMES.get(row, {})
        label, desc = shop.get("name", label), shop.get("desc", desc)
        if shop: next(p for p in r["Value"] if p["Name"] == "Cost")["Value"] = shop["price"]
        r["Value"] = [text(label) if p["Name"] == "Name"
                      else text(desc, "Desciption") if p["Name"] == "Desciption"
                      else p for p in r["Value"]]
        refs = {}
        for side in ("L", "R"):
            mesh = f"{prefix}_{n}_{side}"
            pkg = framework.add_import(src, f"{meshes}/{mesh}", 0, "/Script/CoreUObject", "Package")
            refs[side] = framework.add_import(src, mesh, pkg, "/Script/Engine", "StaticMesh")
            names += [f"{meshes}/{mesh}", mesh]
        for w in next(p for p in r["Value"] if p["Name"] == "Wheel")["Value"]:
            # every axle kind, as MoreTuning 1.20's make_universal (commit 8d47b3206): a wheel is offered where its
            # row fills the slot the vehicle's axle asks for, so Left/Right only hid them from every truck dual rear
            # and quad (user 8 Nov 2026: "all the wheels, for any car"). Rear* stays empty: a different position.
            if w["Name"] in ("LeftWheelMesh", "DRWLeftWheelMesh", "QuadWheelMesh"): w["Value"] = refs["L"]
            elif w["Name"] in ("RightWheelMesh", "DRWRightWheelMesh"): w["Value"] = refs["R"]
            elif w["Name"].endswith("WheelMesh"): w["Value"] = 0
        # sold at every garage: CustomWheel_05's flag 2 limits a part to one garage kind (98 of 121 vanilla wheels use 0)
        for p in r["Value"]:
            if p["Name"] == "RequiredGarageFlags" and row != "ZapProbe_Garage": p["Value"] = 0
        # stock look = the pack's colours, not CustomWheel_04's 197/96 greys (user 6 Nov 2026: "white patches")
        col = colors.setdefault(prefix, colors_of(prefix))[n]
        col = dict(col, **shop.get("colors", {}))
        slots = next(p for p in r["Value"] if p["Name"] == "ColorSlots")["Value"]
        # only the channels the mesh has (9 Nov 2026: "Wheel 2" listed but never painted on one-colour rims)
        slots[:] = [s for s in slots if s[0]["Value"] != "Wheel_02" or "Wheel_02" in col]
        if col["brake"]: slots.append(brake_slot(slots))
        for key, slot in slots:
            if key["Value"] in col:
                dc = next(p for p in slot["Value"] if p["Name"] == "DefaultColor")
                dc["Value"][0]["Value"] = ", ".join(map(str, col[key["Value"]]))
        rows.append(r)
    register_names(src, names + ["Wheel_03", "Brake"] + [r["Name"] for r in rows])
    framework.write_table(framework.make_table(src, PACKAGE, rows), PACKAGE, DEST)
    print(f"  {PACKAGE}: {len(rows)} rows -> {DEST}")


def demo():
    ws = wheel_set()
    assert len(set(ws)) == len(ws)
    pr = pr_set()
    assert len({p[0] for p in pr}) == len(pr) and not any(p[0].startswith("ZapWheels_") for p in pr)
    print("pro racer rows:", len(pr), [p[0] for p in pr[:2]], "...")
    kit = kit_set()
    assert len({k[0] for k in kit}) == len(kit)
    print("car-factory rows:", len(kit), sorted({k[0].rsplit("_", 1)[0] for k in kit}))
    for _, _, _, _, prefix, n in [(None, None, None, None, p, n) for p, n in ws] + pr + kit:
        assert "Wheel_01" in colors_of(prefix)[n], (prefix, n)
    gen = gen_set()
    assert len({g[0] for g in gen}) == len(gen) and not {g[0] for g in gen} & {k[0] for k in kit + pr}
    print("generated rows:", len(gen))
    print("brake rows:", sum(colors_of(prefix)[n]["brake"] for *_, prefix, n in [(None,) * 4 + (p, n) for p, n in ws] + pr + kit))
    print("ok", len(ws), "wheels staged:", sum(p == "SRWheel" for p, _ in ws), "street,", sum(p == "SRWheelO" for p, _ in ws), "off-road")


if __name__ == "__main__":
    demo() if sys.argv[1:] == ["demo"] else main()
