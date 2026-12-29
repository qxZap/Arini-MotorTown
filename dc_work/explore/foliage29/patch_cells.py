"""patch_cells.py: rebuild ONLY the foliage cells that hold a plant of the Entrance chains, with the build's own code (inject_foliage_cells.main).

    python patch_cells.py <out dir on D:>            build them into the empty <out dir>, touch nothing in Arini_P
    python patch_cells.py <out dir on D:> --stage    copy what that built over Arini_P's (old ones kept in <out dir>/old)

No map, no registration: the cells keep their names and places. It refuses when anything else changed since the last full build."""
import json, os, re, shutil, sys
from pathlib import Path
H = Path(__file__).resolve().parent; REPO = H.parents[2]; out = Path(sys.argv[1]).resolve(); STAGE = "--stage" in sys.argv
assert not (REPO / "dc_work/BUILD_LOCK").exists(), "a build is running"
for l in open(REPO / ".env", encoding="utf-8"):           # build.bat hands .env to its steps
    m = re.match(r"\s*([A-Z_0-9]+)=(.*?)\s*$", l)
    if m: os.environ.setdefault(m[1], m[2])
os.environ.setdefault("MTMI_FOLIAGE_AS_ACTORS", "Rock"); os.chdir(REPO); sys.path.insert(0, str(REPO))
import inject_foliage_cells as I, import_meshes as im
LIVE = REPO / "Arini_P/MotorTown/Content/Maps/Jeju/Jeju_World/_Generated_"
def stage():
    files = sorted(out.glob("*.u*")); assert files and len(files) % 2 == 0, "nothing built there"; (out / "old").mkdir()
    for f in files: assert (LIVE / f.name).stat().st_mtime < f.stat().st_mtime, f"{f.name}: Arini_P was built after these, build them again"
    for f in files: shutil.copy2(LIVE / f.name, out / "old"); shutil.copy2(f, LIVE / (f.name + ".new")); os.replace(LIVE / (f.name + ".new"), LIVE / f.name)
    print("STAGED", len(files) // 2, "cells")
def main():
    T = lambda e: tuple(int((e[k] + o) // I.GRID) for k, o in (("X", I.IMPORT_OFFSET_X), ("Y", I.IMPORT_OFFSET_Y), ("Z", I.IMPORT_OFFSET_Z)))
    tiles = {T(e) for e in json.load(open(H / "work/gone.json"))}
    N = I.make_cell_name; may = {N(f"{k}|{t}") for t in tiles for k in ("fol", "folc")} | {N(f"fols{I.SEABED_TILES}|{I.short_square(t)}") for t in tiles}
    live = LIVE; cache = {d.name for d in (REPO / ".foliage_cache").iterdir()}
    tpl = {x: (I.CELLS_DIR / f"{I.FOLIAGE_TEMPLATE}{x}").read_bytes() for x in (".umap", ".uexp")}; todo = []
    def register(_in, _out, specs, _jobs):      # in place of the map: only the empty files the cells are built from
        names = [s["new-cell-name"] for s in specs]
        todo.extend(n for n, s in zip(names, specs) if s.get("seed-content") != "0" and (n != names[0] or n in may))
        print(len(names), "cells in all,", len(todo), "changed:", sorted(todo))
        assert set(names) == cache, f"other cells than the last build's: {len(set(names) ^ cache)}"
        assert todo and set(todo) <= may, f"cells without a cleared plant changed too, a full build is due: {sorted(set(todo) - may)[:5]}"
        assert all((live / f"{n}{x}").is_file() for n in todo for x in tpl)
        for n in {*todo, names[0]}:
            for x, b in tpl.items(): (out / f"{n}{x}").write_bytes(b.replace(I.FOLIAGE_TEMPLATE.encode(), n.encode()))
        return True
    I.register_cells_batch = register; im.copy_asset_to_mod = lambda *a: "left as staged"
    for f in ("inject_sma", "inject_lamps"):    # placed meshes and lamps go back into the changed cells only
        g = getattr(I, f); setattr(I, f, lambda d, gen, g=g: (lambda q: not q or g(q, gen))({t: r for t, r in d.items() if N(f"fol|{t}") in todo}))
    out.mkdir(parents=True, exist_ok=True); assert not any(out.iterdir()), f"{out} is not empty"
    E = os.environ.get; sys.argv = ["x", "--main-in", "-", "--main-out", "-", "--gen-dir", str(out), "--cull-meshes", E("MTMI_FOLIAGE_CULL_MESHES", ""), *(["--cull-zmax", E("MTMI_FOLIAGE_CULL_ZMAX")] if E("MTMI_FOLIAGE_CULL_ZMAX") else []), "--cull-feather", E("MTMI_FOLIAGE_CULL_FEATHER") or "0"]
    if I.main(): sys.exit("NOT BUILT")
    for f in out.iterdir():
        if f.stem not in todo: f.unlink()
    files = sorted(out.glob("*.u*")); assert len(files) == 2 * len(todo)
    for f in files: print(f.name, (live / f.name).stat().st_size, "->", f.stat().st_size)
if __name__ == "__main__": stage() if STAGE else main()
