#!/usr/bin/env python3
"""tables.py -- Vehicle Labs' table edits as ONE table of its own, for the DataTableFramework.

    python tables.py demo      self-check

Since 0.7.20 a mod ships its own table (/Game/DataAsset/Vehicles/Vehicles_VehicleLabs) and
its own copy of the Vehicles composite listing vanilla's tables plus it -- never a whole
vanilla table, which would shadow every other mod's copy of it. The injector ops still
run on whole staged tables (the fuel-pump flag, the absorbed bulk economy); own_table()
then keeps only the rows that came out different from vanilla, and drops the whole tables
from the stage.

It also makes front bumpers removable on every vehicle, the way spoilers are: the game
offers Uninstall for a factory-fitted part only when its type is in the row's
OptionalPartTypes (vanilla does it for Bulko alone), so FrontBumper goes in there on every
row, and out of NotOptionalPartTypes (Panther, Zydro, Mammoth).

The table plumbing is MoreTuning's (D:\\MT\\MoreTuning\\DataTableFramework, Rebase), so the
framework and every mod build tables the same way.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

MT = Path(r"D:\MT\MoreTuning")
sys.path[:0] = [str(MT / "Rebase"), str(MT / "DataTableFramework")]
import channels  # noqa: E402
from channels import framework  # noqa: E402
from pipeline import register_names, to_json  # noqa: E402

PACKAGE = "/Game/DataAsset/Vehicles/Vehicles_VehicleLabs"
COMP = "Vehicles"
# Body parts that get an Uninstall button: what MoreTuning's "No X" mesh parts used to do
# Everything cosmetic or utility in the parts menu (No Limits' "remove anything", 11-21);
# never what makes it go: engine, gearbox, intake, turbo, wheels, cargo bed.
OPTIONAL = ["FrontBumper", "RearBumper", "Bonnet", "SideSkirt", "Fender", "Headlight", "Roof",
            "Trunk", "FrontSpoiler", "RearSpoiler", "RearWing", "TrailerHitch", "CargoBedAttachment",
            "RoofRack", "FrontWindowSticker", "FrontWindowSunVisor", "RearWindowLouvers", "WheelSpacer",
            "AngleKit", "Winch", "Utility", "Bullbar", "Horn", "BackupBeeper"]
# Engine tried 11-21: the game offers no Uninstall for it even when listed, so it stays out.
# Arini's vehicle table: listed before ours in the framework, its rows carry our changes (on_arini)
ARINI = Path(r"D:\MTLiveMap\Arini_P\MotorTown\Content\DataAsset\Vehicles\Vehicles_Arini.uasset")
ARINI_PACKAGE = "/Game/DataAsset/Vehicles/Vehicles_Arini"


def enum(t: str) -> str:
    return "EMTVehiclePartType::" + t


def element(t: str) -> dict:
    return {"$type": "UAssetAPI.PropertyTypes.Objects.EnumPropertyData, UAssetAPI",
            "EnumType": "EMTVehiclePartType", "InnerType": "ByteProperty", "Name": "0",
            "ArrayIndex": 0, "PropertyGuid": None, "IsZero": False, "PropertyTagFlags": "None",
            "PropertyTypeName": None, "PropertyTagExtensions": "NoExtension", "Value": enum(t)}


def make_optional(row: dict, types=OPTIONAL) -> bool:
    """These part types can be uninstalled on this vehicle. True if the row changed."""
    props = {p["Name"]: p for p in row["Value"]}
    opt, req = props.get("OptionalPartTypes"), props.get("NotOptionalPartTypes")
    if opt is None:
        return False
    changed = False
    have = {e["Value"] for e in opt["Value"] or []}
    for t in types:
        if enum(t) not in have:
            opt["Value"] = (opt["Value"] or []) + [element(t)]
            changed = True
    # a type can also be locked by its slot (vanilla: SideSkirt on 4 vehicles)
    slots = props.get("NotOptionalPartSlots")
    for lock, full in ((req, set(map(enum, types))), (slots, {"EMTVehiclePartSlot::" + t for t in types})):
        if lock and lock["Value"]:
            keep = [e for e in lock["Value"] if e["Value"] not in full]
            changed |= len(keep) != len(lock["Value"])
            lock["Value"] = keep
            for i, e in enumerate(keep):
                e["Name"] = str(i)
    for i, e in enumerate(opt["Value"]):
        e["Name"] = str(i)
    return changed


def changed_rows(table: dict, vanilla: dict) -> list[dict]:
    """Rows of `table` (OPTIONAL types made removable) that differ from vanilla's."""
    base = {r["Name"]: json.dumps(r["Value"], sort_keys=True) for r in channels.rows_of(vanilla)}
    out = []
    for r in channels.rows_of(table):
        make_optional(r)
        if base.get(r["Name"]) != json.dumps(r["Value"], sort_keys=True):
            out.append(r)
    return out


def hard(prop: dict) -> bool:
    return '"UAssetAPI.PropertyTypes.Objects.ObjectPropertyData,' in json.dumps(prop)


def on_arini(ours: list[dict], vanilla: dict, arini: list[dict]) -> list[dict]:
    """Arini redefines 171 vehicles and is listed before us, so a row of ours for one of them
    would throw Arini's away. Instead each of its rows gets our changes (every property that
    differs from vanilla, hard refs aside: those index our imports) and the removable parts."""
    mine = {r["Name"]: r for r in ours}
    out = []
    for r in arini:
        row = copy.deepcopy(r)
        if r["Name"] in mine and r["Name"] in vanilla:
            base = {p["Name"]: json.dumps(p, sort_keys=True) for p in vanilla[r["Name"]]["Value"]}
            at = {p["Name"]: i for i, p in enumerate(row["Value"])}
            for p in mine[r["Name"]]["Value"]:
                if (p["Name"] in at and p["Name"] not in {"OptionalPartTypes", "NotOptionalPartTypes", "NotOptionalPartSlots"}
                        and base.get(p["Name"]) != json.dumps(p, sort_keys=True) and not hard(p)):
                    row["Value"][at[p["Name"]]] = copy.deepcopy(p)
        make_optional(row)
        out.append(row)
    return out


def own_table(stage: Path, vanilla_root: Path, work: Path) -> int:
    """Whole vehicle tables staged under `stage` -> Vehicles_VehicleLabs + our composite copy.
    Returns the number of rows shipped."""
    content = stage / "MotorTown" / "Content"
    work.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(Path(framework.MANIFEST).read_text(encoding="utf-8"))
    parents = next(m["vanilla_parents"] for m in manifest if m["composite"] == COMP)
    parts, vanilla_rows = [], {}
    for pkg in parents:
        rel, name = pkg[len("/Game/"):], pkg.rsplit("/", 1)[1]
        vanilla = framework.load(to_json(str(vanilla_root / (rel + ".uasset")),
                                         str(work / f"{name}.vanilla.json")))
        staged = content / (rel + ".uasset")
        if staged.is_file():
            table = framework.load(to_json(str(staged), str(work / f"{name}.staged.json")))
            for ext in (".uasset", ".uexp"):
                staged.with_suffix(ext).unlink(missing_ok=True)
        else:
            table = copy.deepcopy(vanilla)
        rows = changed_rows(table, vanilla)
        print(f"      {name}: {len(rows)} row(s)")
        parts.append((table, rows))
        vanilla_rows.update({r["Name"]: r for r in channels.rows_of(vanilla)})
    composite = [PACKAGE]
    if ARINI.is_file():
        arini = framework.load(to_json(str(ARINI), str(work / "Vehicles_Arini.json")))
        merged = on_arini([r for _, rows in parts for r in rows], vanilla_rows, channels.rows_of(arini))
        names = {r["Name"] for r in merged}
        parts = [(t, [r for r in rows if r["Name"] not in names]) for t, rows in parts] + [(arini, merged)]
        composite = [ARINI_PACKAGE, PACKAGE]
        print(f"      on Arini: {len(merged)} of its rows carry ours")
    table, rows = channels.combine([p for p in parts if p[1]])
    register_names(table, [enum(t) for t in OPTIONAL])
    channels.ship(framework.make_table(table, PACKAGE, rows), PACKAGE, str(content), "VehicleLabs")
    framework.mod_composite(COMP, composite, str(content))
    return len(rows)


def demo() -> None:
    slot = lambda s: {"Name": "0", "Value": "EMTVehiclePartSlot::" + s}
    row = {"Name": "X", "Value": [{"Name": "OptionalPartTypes", "Value": [element("Roof")]},
                                  {"Name": "NotOptionalPartTypes", "Value": [element("FrontBumper"), element("Transmission")]},
                                  {"Name": "NotOptionalPartSlots", "Value": [slot("SideSkirt"), slot("Utility0")]}]}
    assert make_optional(row)
    props = {p["Name"]: [e["Value"] for e in p["Value"]] for p in row["Value"]}
    assert props["OptionalPartTypes"] == [enum("Roof")] + [enum(t) for t in OPTIONAL if t != "Roof"], props
    assert props["NotOptionalPartTypes"] == [enum("Transmission")], "only OPTIONAL types stop being required"
    assert props["NotOptionalPartSlots"] == ["EMTVehiclePartSlot::Utility0"], "and only their slots"
    assert not make_optional(row), "second pass is a no-op"
    assert not make_optional({"Value": []}), "rows without the field are left alone"

    done = copy.deepcopy(row)
    plain = {"Name": "Y", "Value": [{"Name": "OptionalPartTypes", "Value": []}]}
    vanilla = {"Exports": [{"Table": {"Data": [done, copy.deepcopy(plain)]}}]}
    ours = {"Exports": [{"Table": {"Data": [copy.deepcopy(done), copy.deepcopy(plain)]}}]}
    assert [r["Name"] for r in changed_rows(ours, vanilla)] == ["Y"], "only rows that differ ship"

    fuel = lambda v: {"Name": "Fuel", "Value": v}
    van = {"Z": {"Name": "Z", "Value": [fuel(1), {"Name": "Mass", "Value": 10}, {"Name": "OptionalPartTypes", "Value": []}]}}
    vl = [{"Name": "Z", "Value": [fuel(2), {"Name": "Mass", "Value": 10}, {"Name": "OptionalPartTypes", "Value": []}]}]
    ar = [{"Name": "Z", "Value": [fuel(1), {"Name": "Mass", "Value": 99}, {"Name": "OptionalPartTypes", "Value": []}]}]
    got = {p["Name"]: p["Value"] for p in on_arini(vl, van, ar)[0]["Value"]}
    assert got["Fuel"] == 2 and got["Mass"] == 99, "ours on top of Arini's, Arini's own kept"
    assert len(got["OptionalPartTypes"]) == len(OPTIONAL)
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["demo"]:
        demo()
    else:
        print(__doc__)
