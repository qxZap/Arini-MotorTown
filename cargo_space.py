#!/usr/bin/env python3
"""cargo_space.py -- the cargo space of a vehicle, the way the game reads it.

    python cargo_space.py report
    python cargo_space.py set <BP> <x0,x1,y0,y1,z0,z1>      the clear volume, in metres
    python cargo_space.py set <BP> <x0,x1,halfwidth,zbot,height>   the floor and a height
    python cargo_space.py demo

How the game does it
--------------------
Every vehicle with a cargo bed carries one MTVehicleCargoSpace component: a box of
1 x 1 x 1 m (BoxExtent 50, 50, 50) that is SCALED to the size of the space and put
where the space is. The scale is the size in metres; the location is the centre in
centimetres. Vanilla's own Flanker3S trailer is the reference: BoxExtent 50,50,50,
RelativeScale3D 13.3, 2.35, 4.0 -- a 13.3 m long, 2.35 m wide, 4 m high bed -- and the
cargo fills it from end to end.

So the size is NOT the BoxExtent. Writing a big BoxExtent multiplies the scale on top
of it: the tug's box became 7.19 x 7.19 m and the cargo landed outside the boat
(2026-11-17).

The numbers are in the vehicle's own frame, in metres: the same frame the mesh was
built in. The tug's own build script says it in one line -- CLEARBOX="-9.36,1.88,
-2.38,2.38,-0.43,1.06" -- which is the clear volume of the hold, from the stern to
under the crew room.

The blueprint is edited through UAssetGUI's JSON (tojson -> edit -> fromjson). The
round trip is byte for byte the same file, so nothing else in the asset moves, and
the rebuilt asset is read back and checked before it goes into the pak.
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
BP_DIR = os.path.join(HERE, "BoaterTown_P", "MotorTown", "Content", "Cars", "Models", "Kuda")

# the tug's hold, from its build script (dc_work/factory/tug/build_cmd.sh):
#   CLEARBOX="-9.36,1.88,-2.38,2.38,-0.43,1.06"   x from the stern to under the crew room
TUG = "Tugboat_DC_Kuda1"
TUG_HOLD = "-9.36,1.88,-2.38,2.38,-0.43,1.06"


def run(args):
    # UAssetGUI is a WinForms app: on error it writes nothing, prints nothing and exits 0.
    # The output file is the only reliable test.
    subprocess.run(args, capture_output=True, text=True)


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


def parse_box(spec):
    """The clear volume, in metres: x0,x1,y0,y1,z0,z1 or x0,x1,halfwidth,zbot,height."""
    v = [float(x) for x in spec.replace(" ", "").split(",")]
    if len(v) == 6:
        x0, x1, y0, y1, z0, z1 = v
    elif len(v) == 5:
        x0, x1, half, zbot, height = v
        y0, y1, z0, z1 = -half, half, zbot, zbot + height
    else:
        raise SystemExit("the volume is six numbers (x0,x1,y0,y1,z0,z1) or five (x0,x1,halfwidth,zbot,height)")
    if x1 < x0:
        x0, x1 = x1, x0
    if y1 < y0:
        y0, y1 = y1, y0
    if z1 < z0:
        z0, z1 = z1, z0
    return (x0, x1, y0, y1, z0, z1)


def size_box(doc, vol):
    """Put the cargo space over the clear volume. Returns what it was and what it is."""
    x0, x1, y0, y1, z0, z1 = vol
    length, width, height = x1 - x0, y1 - y0, z1 - z0
    cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
    _, e = find_box(doc)
    ext, loc, scale = prop(e, "BoxExtent"), prop(e, "RelativeLocation"), prop(e, "RelativeScale3D")
    if not (ext and loc and scale):
        raise SystemExit("the cargo space has no BoxExtent, RelativeLocation or RelativeScale3D")
    was = vector_of(ext), vector_of(loc), vector_of(scale)
    # the game's way: a 1 m box, scaled to the space, placed at its centre
    set_vector(ext, 50.0, 50.0, 50.0)
    set_vector(scale, round(length, 4), round(width, 4), round(height, 4))
    set_vector(loc, round(cx * 100, 3), round(cy * 100, 3), round(cz * 100, 3))
    now = vector_of(ext), vector_of(loc), vector_of(scale)
    return was, now


def load(uasset, tmp):
    js = to_json(uasset, os.path.join(tmp, "a.json"))
    with open(js, encoding="utf-8") as f:
        return json.load(f)


def save(doc, tmp, uasset):
    out = os.path.join(tmp, "a.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=2)
    new = from_json(out, os.path.join(tmp, os.path.basename(uasset)))
    uexp = os.path.splitext(new)[0] + ".uexp"
    if not os.path.exists(uexp):
        raise SystemExit("UAssetGUI wrote no .uexp")
    shutil.copyfile(new, uasset)
    shutil.copyfile(uexp, os.path.splitext(uasset)[0] + ".uexp")


def report():
    for f in sorted(os.listdir(BP_DIR)):
        if not f.endswith(".uasset"):
            continue
        tmp = tempfile.mkdtemp()
        try:
            doc = load(os.path.join(BP_DIR, f), tmp)
            for e in doc["Exports"]:
                nm = str(e.get("ObjectName"))
                if "CargoSpace" not in nm:
                    continue
                p = {x.get("Name"): x for x in e.get("Data", [])}
                # a cargo space is a box: it has a BoxExtent and a scale. The invisible mesh
                # under it (the collision surface) has a StaticMesh and no box.
                if not p.get("BoxExtent") or not p.get("RelativeScale3D"):
                    continue
                ext = vector_of(p["BoxExtent"])
                loc = vector_of(p["RelativeLocation"]) if p.get("RelativeLocation") else None
                sc = vector_of(p["RelativeScale3D"])
                size = (round(sc[0] * ext[0] * 2 / 100, 2), round(sc[1] * ext[1] * 2 / 100, 2),
                        round(sc[2] * ext[2] * 2 / 100, 2))
                print(f"{f[:-7]:22} {nm:34} at {loc}  scale {sc}  ->  {size[0]} x {size[1]} x {size[2]} m")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


def set_box(bp, spec):
    uasset = os.path.join(BP_DIR, bp + ".uasset")
    if not os.path.exists(uasset):
        raise SystemExit(f"no blueprint named {bp} in {BP_DIR}")
    vol = parse_box(spec)
    tmp = tempfile.mkdtemp()
    try:
        doc = load(uasset, tmp)
        was, now = size_box(doc, vol)
        save(doc, tmp, uasset)
        # read it back: the file that goes in the pak is the one that carries the new box
        doc2 = load(uasset, tmp)
        _, e2 = find_box(doc2)
        p2 = {x.get("Name"): x for x in e2.get("Data", [])}
        got = vector_of(p2["BoxExtent"]), vector_of(p2["RelativeLocation"]), vector_of(p2["RelativeScale3D"])
        if got != now:
            raise SystemExit(f"the rebuilt asset does not carry the new box: {got}")
        print(f"{bp}: box {was[0]} at {was[1]} scale {was[2]}")
        print(f"        ->  box {now[0]} at {now[1]} scale {now[2]}")
        x0, x1, y0, y1, z0, z1 = vol
        print(f"        the cargo space is now {x1-x0:.2f} x {y1-y0:.2f} x {z1-z0:.2f} m, "
              f"from x {x0:.2f} to {x1:.2f}, {z0:.2f} to {z1:.2f}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def demo():
    doc = {"Exports": [{"ObjectName": "MTVehicleCargoSpace_GEN_VARIABLE", "Data": [
        {"Name": "BoxExtent", "Value": [{"Value": {"X": 50.0, "Y": 50.0, "Z": 50.0}}]},
        {"Name": "RelativeLocation", "Value": [{"Value": {"X": -657.5, "Y": "+0", "Z": 43.5}}]},
        {"Name": "RelativeScale3D", "Value": [{"Value": {"X": 7.19, "Y": 4.98, "Z": 1.75}}]},
    ]}]}
    was, now = size_box(doc, parse_box(TUG_HOLD))
    assert was[0] == (50.0, 50.0, 50.0), was
    assert now[0] == (50.0, 50.0, 50.0), now          # the box stays the game's 1 m cube
    assert now[1] == (-374.0, 0.0, 31.5), now         # the centre of the hold
    assert now[2] == (11.24, 4.76, 1.49), now         # the size of the hold, in metres
    # a big BoxExtent must never come back: the scale is the size
    doc2 = {"Exports": [{"ObjectName": "MTVehicleCargoSpace_GEN_VARIABLE", "Data": [
        {"Name": "BoxExtent", "Value": [{"Value": {"X": 359.5, "Y": 249.0, "Z": 50.0}}]},
        {"Name": "RelativeLocation", "Value": [{"Value": {"X": -657.5, "Y": "+0", "Z": 43.5}}]},
        {"Name": "RelativeScale3D", "Value": [{"Value": {"X": 7.19, "Y": 4.98, "Z": 1.75}}]},
    ]}]}
    size_box(doc2, parse_box(TUG_HOLD))
    e = doc2["Exports"][0]["Data"][0]["Value"][0]["Value"]
    assert (e["X"], e["Y"], e["Z"]) == (50.0, 50.0, 50.0), e
    assert parse_box("0,10,-2,2,0,3") == (0.0, 10.0, -2.0, 2.0, 0.0, 3.0)
    assert parse_box("0,10,2,0,3") == (0.0, 10.0, -2.0, 2.0, 0.0, 3.0)
    print("demo ok")


if __name__ == "__main__":
    if sys.argv[1:2] == ["demo"]:
        demo()
    elif sys.argv[1:2] == ["report"]:
        report()
    elif sys.argv[1:2] == ["set"]:
        set_box(sys.argv[2], sys.argv[3])
    elif len(sys.argv) > 1 and sys.argv[1].startswith(TUG):
        set_box(TUG, TUG_HOLD)
    else:
        print(__doc__)
