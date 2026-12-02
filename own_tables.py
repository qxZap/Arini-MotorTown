#!/usr/bin/env python3
"""
own_tables.py -- ship the island's table edits as tables of its own.

Since 0.7.20 a mod ships its OWN table per composite and its OWN copy of that
composite, never a whole vanilla table, which would shadow every other mod's
copy of it. Since 2 Nov 2026 (user's call) the island ships NO composite:
AAAA_DataTableFramework_99_P is required, and its composites (registry.json
"adopted") list our tables. A composite of ours would mount after the
framework's and switch every channel off.

The injector ops still run on whole staged tables. This then keeps only what
we changed or added:

    Vehicles  /Game/DataAsset/Vehicles/Vehicles_Arini   rows changed vs vanilla in
              any Vehicles_* parent, plus every row of the REGISTER tables
              (Vehicles_Deprecated: Crany, Goliath4-DB), which are not parents
    Cargos    /Game/DataAsset/Cargos_Arini              the new_cargos rows

and drops the staged whole tables and composite copies. The paths are
registered in DataTableFramework/registry.json; renaming them breaks that.

    python own_tables.py <mod Content dir> [--self-test]
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from mt_paths import GAME_CONTENT, MAPPINGS_TAG, WORK_DIR

MT = Path(os.environ.get("MTMI_MORETUNING_DIR", r"D:\MT\MoreTuning"))
sys.path[:0] = [str(MT / "Rebase"), str(MT / "DataTableFramework")]
import channels  # noqa: E402  (MoreTuning's table plumbing, shared with VehicleLabs)
from channels import framework  # noqa: E402
from pipeline import to_json, register_names  # noqa: E402

VEH_DIR = "DataAsset/Vehicles"
VEH_PACKAGE = "/Game/DataAsset/Vehicles/Vehicles_Arini"
CARGO_TABLE = "DataAsset/Cargos_01.uasset"
CARGO_PACKAGE = "/Game/DataAsset/Cargos_Arini"
# Not a parent of the composite, but its rows (Crany) must be reachable.
REGISTER = {x.strip() for x in os.environ.get("MTMI_VEH_REGISTER_TABLES",
                                              "Vehicles_Deprecated").split(",") if x.strip()}
WORK = Path(WORK_DIR) / "own_tables"


def load(path: Path, tag: str) -> dict:
    t = framework.load(to_json(str(path), str(WORK / f"{path.stem}.{tag}.json"), MAPPINGS_TAG))
    if not t["Exports"][0]["$type"].startswith("UAssetAPI.ExportTypes.DataTableExport"):
        sys.exit(f"FAIL: {path} did not parse as a DataTable -- wrong usmap?")
    return t


def changed_rows(ours: list, base: list) -> list:
    """Rows new in `ours` or different from `base`. Import indices can shift
    between the two copies, so a false positive just re-ships a row we would
    have shipped anyway -- never a wrong one."""
    old = {r["Name"]: json.dumps(r["Value"], sort_keys=True) for r in base}
    return [r for r in ours if old.get(r["Name"]) != json.dumps(r["Value"], sort_keys=True)]


def last_wins(parts: list) -> list:
    """A row in several sources keeps only its last copy -- the composite's own rule."""
    seen = set()
    out = []
    for table, rows in reversed(parts):
        keep = [r for r in rows if r["Name"] not in seen]
        seen |= {r["Name"] for r in rows}
        out.append((table, keep))
    return out[::-1]


def drop(path: Path):
    for ext in (".uasset", ".uexp", ".ubulk"):
        path.with_suffix(ext).unlink(missing_ok=True)


def vehicles(mod: Path):
    d = mod / VEH_DIR
    if not d.is_dir():
        return
    manifest = json.loads(Path(framework.MANIFEST).read_text(encoding="utf-8"))
    listed = {p.rsplit("/", 1)[1] for m in manifest if m["composite"] == "Vehicles"
              for p in m["vanilla_parents"]}
    own = VEH_PACKAGE.rsplit("/", 1)[1]
    sources = [s for s in sorted(d.glob("Vehicles_*.uasset")) if s.stem != own]
    if not sources:
        return  # already converted (a pack-only rerun): leave our table and composite alone
    drop(d / "Vehicles.uasset")
    parts = []
    for staged in sources:
        name = staged.stem
        if name in listed:
            ours = load(staged, "staged")
            rows = changed_rows(channels.rows_of(ours),
                                channels.rows_of(load(GAME_CONTENT / VEH_DIR / staged.name, "vanilla")))
        elif name in REGISTER:
            ours = load(staged, "staged")
            rows = channels.rows_of(ours)
        else:
            rows = []  # Test / WIP: never registered, never reachable
        drop(staged)
        if rows:
            print(f"    {name}: {len(rows)} row(s)")
            parts.append((ours, rows))
    if not parts:
        return
    table, rows = channels.combine([p for p in last_wins(parts) if p[1]])
    # the dedicated-server cook ships its tables with the asset-registry flag set and no registry data: written as is,
    # UAssetGUI dies on the null block (T6 server build, 7 Nov 2026)
    if table.get("AssetRegistryData") is None:
        table["doWeHaveAssetRegistryData"] = False
    if table.get("SavedHash") is None:     # likewise no summary hash; the writer always emits 20 bytes for UE5.5
        table["SavedHash"] = "AAAAAAAAAAAAAAAAAAAAAAAAAAA="
    # rows combined from several staged tables use names only the OTHER tables' name maps carry ("FloatValues" on the
    # server build): register every property, struct, array, enum and name value they use
    names = set()
    def walk(o):      # every short string: map keys, tags, enum and name values all live in different fields
        if isinstance(o, dict):
            for k, v in o.items():
                if k != "$type" and isinstance(v, str) and 0 < len(v) < 128: names.add(v)
                else: walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk(rows)
    register_names(table, sorted(n for n in names if n))
    try:
        channels.ship(framework.make_table(table, VEH_PACKAGE, rows), VEH_PACKAGE, str(mod), "Arini")
    except SystemExit:
        # The dedicated-server cook's vehicle tables do not round-trip through UAssetGUI (a null buffer on write, T6,
        # 7 Nov 2026). Our table is generated from the same config on both sides, so the server ships the client's.
        client = Path(__file__).parent / "Arini_P" / "MotorTown" / "Content" / VEH_DIR
        if os.environ.get("MTMI_SERVER_CVARS") != "1" or not (client / "Vehicles_Arini.uasset").is_file():
            raise
        import shutil
        for ext in (".uasset", ".uexp"):
            shutil.copy2(client / f"Vehicles_Arini{ext}", d / f"Vehicles_Arini{ext}")
        print("    WARNING: server tables would not write; shipped the client build's Vehicles_Arini")


def cargos(mod: Path):
    staged = mod / CARGO_TABLE
    if not staged.is_file():
        return
    ours = load(staged, "staged")
    rows = changed_rows(channels.rows_of(ours), channels.rows_of(load(GAME_CONTENT / CARGO_TABLE, "vanilla")))
    drop(staged)
    drop(mod / "DataAsset/Cargos.uasset")
    if not rows:
        return
    print(f"    Cargos_01: {len(rows)} row(s)")
    channels.ship(framework.make_table(ours, CARGO_PACKAGE, rows), CARGO_PACKAGE, str(mod), "Arini")


def self_test():
    a = {"Name": "A", "Value": [1]}
    assert changed_rows([a, {"Name": "B", "Value": [2]}], [a]) == [{"Name": "B", "Value": [2]}]
    assert changed_rows([{"Name": "A", "Value": [3]}], [a]) == [{"Name": "A", "Value": [3]}]
    assert changed_rows([a], [a]) == []
    p = last_wins([("t1", [a, {"Name": "B"}]), ("t2", [{"Name": "A", "Value": [9]}])])
    assert [r["Name"] for r in p[0][1]] == ["B"] and p[1][1][0]["Value"] == [9]
    print("self-test ok")


def main(argv) -> int:
    if "--self-test" in argv:
        self_test()
        return 0
    mod = Path(argv[0])
    WORK.mkdir(parents=True, exist_ok=True)
    import shutil
    shutil.rmtree(mod / "DataTableFramework", ignore_errors=True)  # channel files from before
    vehicles(mod)
    cargos(mod)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
