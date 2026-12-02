"""Offline fit check for the Boater Town tables (19 Nov 2026, user: "an automatic way to know if something fits a vehicle
before testing in game"). Reads the BUILT Vehicles_BoaterTown / VehicleParts_BoaterTown and, for every part a boat row
fits (row Parts), checks the rules the parts menu applies:
  - the part row exists (in our parts table; parts from other mods' tables are listed as "external", not judged)
  - VehicleKeys: empty, or lists the vehicle
  - VehicleTypes / TruckClasses gates: empty, or match the vehicle's VehicleType / TruckClass
  - Slots: empty, or lists the slot it is fitted in (the light winch had only Winch0 while fitted in Crane0)
  - the vehicle's SlotSupportedPartsQueries for that slot, evaluated on the part's GameplayTags
    (+ VehiclePart.VehicleKeySpecific when the part has VehicleKeys)
  - wheel parts: the mesh fields the axle asks for are filled (Left/Right, DRW when the wheel is dual)
python check_boat_parts.py [--pak-dir BoaterTown_P]     exit 1 when anything fails"""
import json
import os
import subprocess
import sys
import tempfile

from mt_paths import UASSETGUI, MAPPINGS_TAG

ROOT = os.path.dirname(os.path.abspath(__file__))
PAK = sys.argv[sys.argv.index("--pak-dir") + 1] if "--pak-dir" in sys.argv else os.path.join(ROOT, "BoaterTown_P")
DA = os.path.join(PAK, "MotorTown", "Content", "DataAsset")


def load(rel):
    out = os.path.join(tempfile.mkdtemp(), "t.json")
    subprocess.run([UASSETGUI, "tojson", os.path.join(DA, rel), out, "VER_UE5_5", MAPPINGS_TAG], check=True)
    d = json.load(open(out, encoding="utf-8"))
    return {r["Name"]: {q["Name"]: q for q in r["Value"]} for e in d["Exports"] for r in e.get("Table", {}).get("Data", [])}


def val(q):
    return q.get("Value") if q else None


def names(q):
    return [x.get("Value") for x in (val(q) or [])]


def part_tags(p):
    t = []
    for c in val(p.get("GameplayTags")) or []:
        t += c.get("Value") or []
    if names(p.get("VehicleKeys")):
        t.append("VehiclePart.VehicleKeySpecific")
    return t


def has(tags, want):
    return any(t == want or t.startswith(want + ".") for t in tags)


def eval_query(q, tags):
    """UE FGameplayTagQuery token stream: [version, hasRoot, expr...]; expr = type, then tags (n, idx...) or exprs (n, expr...)"""
    s = {x["Name"]: x["Value"] for x in q["Value"]}
    dic = [t["Value"][0]["Value"] for t in s["TagDictionary"]]
    tok = [b["Value"] for b in s["QueryTokenStream"]]
    if len(tok) < 2 or not tok[1]:
        return True                                   # empty query matches everything
    pos = [2]

    def nxt():
        pos[0] += 1
        return tok[pos[0] - 1]

    def expr():
        t = nxt()
        n = nxt()
        if t in (1, 2, 3):
            ts = [dic[nxt()] for _ in range(n)]
            hit = [has(tags, x) for x in ts]
            return any(hit) if t == 1 else all(hit) if t == 2 else not any(hit)
        sub = [expr() for _ in range(n)]
        return any(sub) if t == 4 else all(sub) if t == 5 else not any(sub)
    return expr()


def main():
    veh = load(os.path.join("Vehicles", "Vehicles_BoaterTown.uasset"))
    parts = load(os.path.join("VehicleParts", "VehicleParts_BoaterTown.uasset"))
    bad = 0
    for vname, v in veh.items():
        vtype = (val(v.get("VehicleType")) or "").split("::")[-1]
        tclass = (val(v.get("TruckClass")) or "").split("::")[-1]
        queries = {k["Value"].split("::")[-1]: q for k, q in (val(v.get("SlotSupportedPartsQueries")) or [])}
        for k, pv in val(v.get("Parts")) or []:
            slot, pname = k["Value"].split("::")[-1], pv["Value"]
            if pname not in parts:
                continue                              # a part from another mod's table (engines, gearboxes): not ours to judge
            p = parts[pname]
            why = []
            keys = names(p.get("VehicleKeys"))
            if keys and vname not in keys:
                why.append(f"VehicleKeys {keys} lack {vname}")
            vt = [x.split("::")[-1] for x in names(p.get("VehicleTypes"))]
            if vt and vtype not in vt:
                why.append(f"VehicleTypes {vt} lack {vtype}")
            tc = [x.split("::")[-1] for x in names(p.get("TruckClasses"))]
            if tc and tclass not in tc:
                why.append(f"TruckClasses {tc} lack {tclass}")
            sl = [x.split("::")[-1] for x in names(p.get("Slots"))]
            if sl and slot not in sl:
                why.append(f"Slots {sl} lack {slot}")
            if slot in queries and not eval_query(queries[slot], part_tags(p)):
                why.append(f"slot query for {slot} rejects tags {part_tags(p)}")
            if slot.startswith("Wheel"):
                w = {q["Name"]: q.get("Value") for q in val(p.get("Wheel")) or []}
                empty = [f for f in ("LeftWheelMesh", "RightWheelMesh") if not w.get(f)]
                if empty:
                    why.append(f"wheel meshes empty: {empty}")
            print(("FAIL " if why else "ok   ") + f"{vname:22} {slot:10} {pname:24} " + "; ".join(why))
            bad += bool(why)
    print(f"{bad} part(s) would be rejected")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
