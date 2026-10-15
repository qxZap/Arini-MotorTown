#!/usr/bin/env python3
"""test_absorb.py -- what we absorbed from Capitalist Economy still matches what it ships.

    python vehicle_mod/test_absorb.py

Vehicle Labs stopped shipping a CapEcon compat and reproduces its changes instead, which is
only safe while the two agree: whichever pak wins a shared file, the player must get the same
values. This compares the last build's staged assets against the installed CapEcon paks and
fails if they have drifted apart. Skips silently when those paks are not installed.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import lab  # noqa: E402
from mt_paths import MAPPINGS  # noqa: E402

INJ = HERE.parent / "MTBPInjector" / "bin" / "Release" / "net8.0" / "MTBPInjector.exe"
STAGE = lab.STAGE / f"{lab.NAME}_Ship" / "MotorTown" / "Content"
FIELDS = ("bIsTaxiable,bIsLimoable,bIsBusable,CompanyAIConditionUsageMultiplier,"
          "CompanyAIConditionUsageMultiplierOffroad,bHidden,bDisabled,bIsRaceCar,"
          "NotOptionalPartTypes,NotSupportedPartTypes")


def unpacked(part):
    hit = [p for p in lab.installed() if part.lower() in p.name.lower()]
    return lab.UNPACKED / hit[0].stem / "MotorTown" / "Content" if hit else None


def rows(f):
    out = subprocess.run([str(INJ), "dump-table", "--uasset", str(f), "--mappings", str(MAPPINGS),
                          "--fields", FIELDS], capture_output=True, text=True,
                         env=dict(os.environ, MTMI_DUMP_CAP="99")).stdout
    return {l.split("\t")[0]: l for l in out.splitlines() if "\t" in l}


def dump_volume(f):
    out = subprocess.run([str(INJ), "inspect-export", "--cell", str(f), "--mappings", str(MAPPINGS),
                          "--limit", "999"], capture_output=True, text=True).stdout
    import re
    m = re.search(r"DumpVolume \(FloatPropertyData\) = ([\d.]+)", out)
    return float(m.group(1)) if m else None


def main() -> int:
    if not STAGE.is_dir():
        print("  no ship build staged yet -- run: python build.py --ship")
        return 0
    bad = []

    core = unpacked("CapitalistEconomy_P.pak")
    if core:
        for t in ("Vehicles_1", "Vehicles_Truck", "Vehicles_Trailers"):
            theirs, ours = rows(core / "DataAsset/Vehicles" / f"{t}.uasset"), rows(STAGE / "DataAsset/Vehicles" / f"{t}.uasset")
            if not theirs or not ours:
                bad.append(f"{t}: could not read both tables")
                continue
            drift = [k for k in set(theirs) & set(ours) if theirs[k] != ours[k]]
            print(f"  {t:18} {len(set(theirs) & set(ours)):3} shared rows, {len(drift)} drifted")
            bad += [f"{t}/{k}" for k in drift]
    else:
        print("  Capitalist Economy not installed -- table check skipped")

    boost = unpacked("CapitalistEconomyVehicleCargoBoost")
    if boost:
        n = 0
        for f in boost.rglob("*.uasset"):
            rel = str(f.relative_to(boost).with_suffix("")).replace("\\", "/")
            mine = STAGE / (rel + ".uasset")
            if not rel.startswith("Cars/") or not mine.is_file():
                continue            # one of theirs we do not ship: their pak still provides it
            n += 1
            a, b = dump_volume(f), dump_volume(mine)
            if a != b:
                bad.append(f"{rel}: DumpVolume theirs {a} ours {b}")
        print(f"  DumpVolume         {n} shared vehicle(s) compared")
    else:
        print("  Cargo Boost not installed -- DumpVolume check skipped")

    if bad:
        print("\n  DRIFT -- the absorbed values no longer match:")
        for b in bad[:20]:
            print("     " + b)
        print("  Re-read their pak and update compats.json 'absorb', or ship a compat again.")
        return 1
    print("\n  ok: everything absorbed still matches what Capitalist Economy ships")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
