"""29 Dec 2026: Boater Town's row C0710_Helicopter becomes our helicopter's row (C0732_HeliLab, the lab table), field for field; only its NAME stays, because owned helicopters are saved under it.
Both rows name the class Helicopter_Mi8Kd and the game takes the first it finds: the dealer sold the old "Mi-8" row. Called by build_boats_0721.sh after boat_rows.py.
python heli_row.py [--check]   -> writes BoaterTown_P's table (old one kept in air28/bak), reads both back, stops on any difference; also stops when another aircraft class has two unequal rows."""
import copy, json, os, shutil, subprocess, sys, tempfile, time
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(H)); sys.path.insert(0, R); import mt_paths
T = "MotorTown/Content/DataAsset/Vehicles/"; OLD, NEW = "C0710_Helicopter", "C0732_HeliLab"
DST, SRC, ARI = (os.path.join(R, *p.split("/")) for p in ("BoaterTown_P/" + T + "Vehicles_BoaterTown.uasset", "dc_work/aircraft/AircraftLab_1_P/" + T + "Vehicles_Biceps.uasset", "Arini_P/" + T + "Vehicles_Arini.uasset"))
INJ = os.path.join(R, "MTBPInjector", "bin", "Release", "net8.0", "MTBPInjector.exe"); W = tempfile.mkdtemp()
run = lambda *a: subprocess.run([INJ, "uasset-json", *a, "--mappings", str(mt_paths.MAPPINGS)], check=True, stdout=subprocess.DEVNULL)
def load(p):
    j = os.path.join(W, "t.json"); run("--to", p, "--out", j); d = json.load(open(j, encoding="utf-8-sig")); return d, next(e for e in d["Exports"] if "Table" in e)["Table"]["Data"]
row = lambda rows, n: next(r for r in rows if r["Name"] == n)
def refs(v):   # object references are import numbers of their own file; the rows have none today, and this copy would not carry them
    if isinstance(v, dict): return (".ObjectPropertyData" in v.get("$type", "") and v["Value"] != 0) or any(map(refs, v.values()))
    return isinstance(v, list) and any(map(refs, v))
def names(v):
    if isinstance(v, dict): v = v.values()
    return {v} if isinstance(v, str) else set().union(*map(names, v)) if not isinstance(v, (int, float, type(None))) else set()
def check():
    a, b = row(load(DST)[1], OLD)["Value"], row(load(SRC)[1], NEW)["Value"]; bad = [x["Name"] for x, y in zip(a, b) if x != y]; assert len(a) == len(b) and not bad, ("rows differ", bad)
    seen = {}
    for p in (DST, SRC, ARI):
        for r in load(p)[1]:
            c = json.dumps(next(q for q in r["Value"] if q["Name"] == "VehicleClass")["Value"]); s = json.dumps(r["Value"]); assert seen.setdefault(c, (r["Name"], s))[1] == s, ("two unequal rows for one class", r["Name"], seen[c][0])
    f = {q["Name"]: q for q in a}; parts = {k["Value"].split("::")[1]: v["Value"] for k, v in f["Parts"]["Value"]}
    print(f"{OLD} == {NEW}: {len(a)} fields equal;", f["VehicleName"]["CultureInvariantString"], f["Cost"]["Value"], {k: v for k, v in parts.items() if k in ("Engine", "BusLicense", "Crane0", "Crane1", "Crane2")}, "busable", f["bIsBusable"]["Value"], "fuel in row" if "FuelTankCapacityInLiter" in f else "")
    return len(seen)
if __name__ == "__main__":
    if "--check" not in sys.argv:
        d, rows = load(DST); n = len(rows); before = {r["Name"]: json.dumps(r) for r in rows}; s, sr = load(SRC); new = copy.deepcopy(row(sr, NEW)["Value"]); assert not refs(new), "the row holds object references"
        row(rows, OLD)["Value"] = new; use = names(new); have = set(d["NameMap"]); d["NameMap"] += [x for x in s["NameMap"] if x in use and x not in have]
        bak = os.path.join(H, "air28", "bak_" + time.strftime("%Y-%m-%d_%H%M%S")); os.makedirs(bak)
        for x in (".uasset", ".uexp"): shutil.copy2(DST[:-7] + x, bak)
        j, o = os.path.join(W, "n.json"), os.path.join(W, "Vehicles_BoaterTown.uasset"); json.dump(d, open(j, "w", encoding="utf-8")); run("--from", j, "--out", o)
        back = load(o)[1]; assert len(back) == n and all(json.dumps(r) == before[r["Name"]] for r in back if r["Name"] != OLD), "another row changed"
        for x in (".uexp", ".uasset"): shutil.copy2(o[:-7] + x, DST[:-7] + x + ".new"); os.replace(DST[:-7] + x + ".new", DST[:-7] + x)     # new files: the staged one may be hard-linked into Arini_P
        print("patched", DST, "| old copy", bak)
    print(check(), "vehicle classes, none with two unequal rows")
