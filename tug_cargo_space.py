#!/usr/bin/env python3
"""tug_cargo_space.py -- the tug's cargo space, sized to the hold under the hatch.

    python tug_cargo_space.py            size the box and write it back
    python tug_cargo_space.py demo       self-check

The tug's cargo space is one MTVehicleCargoSpace component on the vehicle's blueprint:
a box of 1 x 1 x 1 m in the middle of a 7 m hold. So the cargo only ever appeared in
the middle of the loading bay and stopped well before its end (the user, 2026-11-17:
"it starts in the middle of the loading bay, but it stops at the end ... the whole
place should be usable").

The box is the volume the game places cargo in, so it is widened to the hold:

    the hold, under the hatch: x -10.17..-2.98 m (7.19 long), 4.98 wide, 1.53 high
    (dc_work/boatertown notes, rounds 9c and 13)

The centre is where the box already is (x -657.5 cm is the middle of the hold), and the
height is left alone: the cargo sits where the game puts it today, and only the area
changes.

The blueprint is edited through UAssetGUI's JSON (tojson -> edit -> fromjson). The
round trip is byte for byte the same file, so nothing else in the asset moves.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
UASSETGUI = r"D:\MT\UAssetGUI.exe"
MAPPINGS = "MotorTown720T7"
ENGINE = "VER_UE5_4"

BP = os.path.join(HERE, "BoaterTown_P", "MotorTown", "Content", "Cars", "Models", "Kuda", "Tugboat_DC_Kuda1.uasset")

# the cargo space of the tug: half extents in cm (the box's own units)
BOX_X = 359.5   # 7.19 m of hold, fore and aft
BOX_Y = 249.0   # 4.98 m of hold, across
BOX_Z = 50.0    # unchanged: the height the cargo has today
# where the box sits, relative to the body: the middle of the hold
LOC_X, LOC_Y, LOC_Z = -657.5, 0.0, 43.5


def run(args):
    r = subprocess.run(args, capture_output=True, text=True)
    # UAssetGUI is a WinForms app: on error it writes nothing, prints nothing and exits 0.
    # The output file is the only reliable test.
    return r


def to_json(uasset, out_json):
    run([UASSETGUI, "tojson", uasset, out_json, ENGINE, MAPPINGS])
    if not os.path.exists(out_json):
        raise SystemExit(f"UAssetGUI wrote no JSON for {uasset}")
    return out_json


def from_json(in_json, out_uasset):
    run([UASSETGUI, "fromjson", in_json, out_uasset, MAPPINGS])
    if not os.path.exists(out_uasset):
        raise SystemExit(f"UAssetGUI wrote no asset for {in_json}")
    return out_uasset


def find_box(doc):
    """The cargo space component: the export whose name is the MTVehicleCargoSpace template."""
    for i, e in enumerate(doc["Exports"]):
        if e.get("ObjectName") == "MTVehicleCargoSpace_GEN_VARIABLE":
            return i, e
    raise SystemExit("the blueprint has no MTVehicleCargoSpace component")


def prop(entry, name):
    for p in entry.get("Data", []):
        if p.get("Name") == name:
            return p
    return None


def vector_of(p):
    """A Vector property's X/Y/Z, whatever shape the JSON has it in."""
    v = p.get("Value")
    if isinstance(v, list) and v:
        v = v[0]
    if isinstance(v, dict) and "Value" in v:
        v = v["Value"]
    if not isinstance(v, dict) or "X" not in v:
        raise SystemExit("the property is not a vector")
    return float(v["X"]), float(v["Y"]), float(v["Z"])


def set_vector(p, x, y, z):
    v = p.get("Value")
    if isinstance(v, list) and v:
        v = v[0]
    if isinstance(v, dict) and "Value" in v:
        v = v["Value"]
    v["X"], v["Y"], v["Z"] = x, y, z


def size_box(doc):
    """The box to the size of the hold. Returns what changed."""
    i, e = find_box(doc)
    ext = prop(e, "BoxExtent")
    loc = prop(e, "RelativeLocation")
    if not ext or not loc:
        raise SystemExit("the cargo space has no BoxExtent or RelativeLocation")
    was = vector_of(ext), vector_of(loc)
    set_vector(ext, BOX_X, BOX_Y, BOX_Z)
    set_vector(loc, LOC_X, LOC_Y, LOC_Z)
    return was, (vector_of(ext), vector_of(loc))


def main():
    tmp = tempfile.mkdtemp(prefix="tugcargo")
    try:
        js = to_json(BP, os.path.join(tmp, "tug.json"))
        with open(js, encoding="utf-8") as f:
            doc = json.load(f)
        was, now = size_box(doc)
        out = os.path.join(tmp, "tug.json")
        with open(out, "w", encoding="utf-8") as f:
            json.dump(doc, f, indent=2)
        new_uasset = from_json(out, os.path.join(tmp, "Tugboat_DC_Kuda1.uasset"))
        # the .uexp is written next to it
        new_uexp = os.path.splitext(new_uasset)[0] + ".uexp"
        if not os.path.exists(new_uexp):
            raise SystemExit("UAssetGUI wrote no .uexp")
        # read it back: the file that goes in the pak is the one that has the new size
        check = to_json(new_uasset, os.path.join(tmp, "check.json"))
        with open(check, encoding="utf-8") as f:
            doc2 = json.load(f)
        _, e2 = find_box(doc2)
        got = vector_of(prop(e2, "BoxExtent")), vector_of(prop(e2, "RelativeLocation"))
        if got != now:
            raise SystemExit(f"the rebuilt asset does not carry the new size: {got}")
        shutil.copyfile(new_uasset, BP)
        shutil.copyfile(new_uexp, os.path.splitext(BP)[0] + ".uexp")
        print(f"the tug's cargo space: box {was[0]} -> {now[0]}, at {was[1]} -> {now[1]}")
        print(f"  the hold under the hatch is 7.19 x 4.98 m; the cargo can use all of it now")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def demo():
    doc = {"Exports": [{"ObjectName": "MTVehicleCargoSpace_GEN_VARIABLE", "Data": [
        {"Name": "BoxExtent", "Value": [{"Value": {"X": 50.0, "Y": 50.0, "Z": 50.0}}]},
        {"Name": "RelativeLocation", "Value": [{"Value": {"X": -657.5, "Y": "+0", "Z": 43.5}}]},
    ]}]}
    was, now = size_box(doc)
    assert was[0] == (50.0, 50.0, 50.0), was
    assert now[0] == (BOX_X, BOX_Y, BOX_Z), now
    assert now[1] == (LOC_X, LOC_Y, LOC_Z), now
    print("demo ok")


if __name__ == "__main__":
    if sys.argv[1:2] == ["demo"]:
        demo()
    else:
        main()
