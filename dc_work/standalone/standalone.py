"""Boater Town stands alone (27 Dec 2026, user): nothing in our pak may name a part row or an asset that only More Tuning ships.

copy(dest)   the marine engines and gears of More Tuning (its author is the user) under our own paths, with every asset they
             really reference. A same-length path swap in the cooked files, as race_drive.py does for the sound folders.
             biceps_parts.py calls it: the boats build wipes DC/, so the copies are made again each time.
check(pak)   every part row a vehicle row fits, and every asset path our files reference, exists in the vanilla pak or in ours.
    python -X utf8 dc_work/standalone/standalone.py BoaterTown_P [Arini_P]     # exit 1 = something is missing
"""
from concurrent.futures import ThreadPoolExecutor
import json, os, re, subprocess, sys, threading
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
MT = Path(r"D:\MT\MoreTuning\qxZap_MoreTuning_P\MotorTown\Content")
# More Tuning's part row -> our copy. A key never changes once a player's boat carries it. boats.cpp swaps the old ones.
MARINE = {"C0001_" + n: "BT_" + n for n in (
    "Marine3512C_1800HP", "MaK8M32C_5400HP", "Marine3516C_2575HP", "Marine3516C_Coaster2575HP", "Outboard_F115_115HP", "Outboard_TwinF200_400HP",
    "Sterndrive_62L_300HP", "MarineGear_Tug", "MarineGear_Ship", "MarineGear_Tender", "MarineGear_Fisher", "MarineGear_Sterndrive", "MarineGear_Coastal")}
SWAP = (("/Game/Cars/Parts/Engine/Sound/", "/Game/DC/BoaterTown/Drive/Snd/"), ("/Game/Cars/Parts/Engine/", "/Game/DC/BoaterTown/Drv/"),
        ("/Game/Cars/Parts/Transmission/", "/Game/DC/BoaterTown/Drive/Box/"))
assert all(len(a) == len(b) for a, b in SWAP)
# an unused import rename-package leaves behind (the composite's parent Vehicles_1, "Vehicles" + number, got our name): the
# table has no ParentTables, nothing reads it, and it has shipped since November
KNOWN = {"/Game/DataAsset/Vehicles/Vehicles_BoaterTown_1"}
PATH = re.compile(rb"/Game/[^\0]+")


def ours(pkg):
    """Our own path for one of More Tuning's packages."""
    a, b = next(x for x in SWAP if pkg.startswith(x[0])); return b + pkg[len(a):]


def vanilla():
    import mt_paths
    pak = Path(mt_paths.GAME_PAKDIR) / "MotorTown-Windows.pak"
    return {"/game/" + os.path.splitext(x.split("Content/", 1)[1])[0].lower() for x in mt_paths.pak_list(pak) if "Content/" in x}


def packed(*paks):
    return {"/game/" + p.relative_to(r).with_suffix("").as_posix().lower() for r in (Path(k) / "MotorTown/Content" for k in paks)
            for p in r.rglob("*") if p.suffix in (".uasset", ".umap")}


def dump(p):
    import mt_paths
    j = Path(os.environ.get("TEMP", ".")) / f"bt_standalone_{os.getpid()}_{threading.get_ident()}.json"
    subprocess.run([str(ROOT / "MTBPInjector/bin/Release/net8.0/MTBPInjector.exe"), "uasset-json", "--to", str(p), "--out", str(j),
                    "--mappings", str(mt_paths.MAPPINGS)], check=True, stdout=subprocess.DEVNULL)
    d = json.loads(j.read_text(encoding="utf-8-sig")); j.unlink(); return d


def names(p):
    return {m.decode("latin1").split(".")[0] for m in PATH.findall(Path(p).read_bytes())}


def refs(p):
    """The packages an asset really references: imports and soft paths. Its name map also keeps names nothing uses any more."""
    d = dump(p); out = {i["ObjectName"] for i in d["Imports"] if i["ClassName"] == "Package"}
    def walk(x):
        if isinstance(x, dict):
            for v in x.values(): walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
        elif isinstance(x, str) and x.startswith("/Game/"): out.add(x.split(".")[0])
    walk(d["Exports"]); walk(d.get("SoftObjectPathList"))
    if any("RawExport" in e["$type"] for e in d["Exports"]): out |= names(p)       # unreadable: every name counts
    return {x for x in out if x.startswith("/Game/")}


def copy(dest):
    """More Tuning's marine engines and gears, and what they reference and the game lacks, into <dest>. -> packages copied"""
    van = vanilla(); f = lambda pkg: MT / pkg[len("/Game/"):]
    todo = [f"/Game/Cars/Parts/{'Transmission' if 'Gear' in n else 'Engine'}/{n[len('C0001_'):]}" for n in (*MARINE, "C0001_Marine3508C_1200HP")]
    got = set()
    while todo:
        k = todo.pop()
        if k in got: continue
        got.add(k); p = f"{f(k)}.uasset"
        if any(x != k and x.lower() not in van for x in names(p)): todo += [r for r in refs(p) if r.lower() not in van]
    for k in got:
        to = Path(dest) / ours(k)[len("/Game/"):]; to.parent.mkdir(parents=True, exist_ok=True)
        for x in (".uasset", ".uexp", ".ubulk"):
            src = Path(f"{f(k)}{x}")
            if not src.is_file(): assert x == ".ubulk", src; continue
            b = src.read_bytes()
            if x == ".uasset": b = PATH.sub(lambda m: ours(m[0].decode()).encode() if m[0].decode("latin1") in got else m[0], b)
            Path(f"{to}{x}").write_bytes(b)
    return sorted(got)


def part_rows(p):
    return [r for e in dump(p)["Exports"] for r in (e.get("Table") or {}).get("Data", [])]


def check(*paks):
    have = vanilla() | packed(*paks); bad = []
    tables = [p for d in [ROOT / "vanilla_extract/MotorTown/Content"] + [Path(k) / "MotorTown/Content" for k in paks] for p in d.glob("DataAsset/VehicleParts/*.uasset")]
    with ThreadPoolExecutor(4) as e: parts = {r["Name"] for rows in e.map(part_rows, tables) for r in rows}
    for p in Path(paks[0]).glob("MotorTown/Content/DataAsset/Vehicles/*.uasset"):
        for r in part_rows(p):
            for _, v in next(q for q in r["Value"] if q["Name"] == "Parts")["Value"]:
                if v["Value"] not in parts: bad.append(f"{r['Name']} fits part {v['Value']}: in no table of the game or ours")
    n = 0
    for p in Path(paks[0]).rglob("*.uasset"):
        n += 1
        if any(x.lower() not in have for x in names(p)):       # a name alone may be a leftover: look at the real references
            bad += [f"{p.relative_to(paks[0]).as_posix()} -> {x}" for x in sorted(refs(p) - KNOWN) if x.lower() not in have]
    return n, bad


if __name__ == "__main__":
    n, bad = check(*(sys.argv[1:] or ["BoaterTown_P", "Arini_P"]))
    print("\n".join(bad)); print(f"standalone: {n} assets, {len(bad)} reference(s) to what neither the game nor our mod ships"); sys.exit(bool(bad))
