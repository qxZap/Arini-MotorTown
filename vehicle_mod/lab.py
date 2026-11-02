#!/usr/bin/env python3
"""lab.py -- build ONE pak of vehicle edits on top of everything installed.

    python lab.py build [--config D:\\MTVehicleLab\\lab.json] [--name Arini_CranyLab]
    python lab.py remove [--name Arini_CranyLab]
    python lab.py where <asset>

The engine under build.py (mounts.json). Also runs a raw lab.json of injector ops,
which is how every test that found the winch recipe was run.

WHERE AN ASSET IS EDITED FROM ("from")
    loaded       the copy the game loads NOW: highest patch index, then last by name --
                 Unreal's rule, not a filename sort. Keeps every lower mod's changes.
    third-party  the same, ignoring Arini's own paks. The island paks still carry an
                 older winch attempt on eight blueprints; tests must not build on it.
    ship         Majas Trailerworks' copy if it ships the asset, else vanilla -- the
                 base the shippable mod is built on. Compats layer on top of that.
    vanilla      the untouched game asset.

    "blueprint": true edits the asset from BESIDE its vanilla counterpart: UAssetAPI
    resolves a blueprint's imports off neighbouring files, and identical bytes parse
    as 8 RawExports from a bare folder -- an edit on a RawExport silently does nothing.
    "source" builds a NEW asset from another one. "off": true leaves an asset out.

OPS are raw injector command lines minus --uasset/--output/--mappings.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from mt_paths import MAPPINGS, REPAK  # noqa: E402

DATA = Path(r"D:\MTVehicleLab")                      # unpacked reference copies + staging
CONFIG = DATA / "lab.json"
UNPACKED = DATA / "unpacked"
STAGE = DATA / "stage"
PAKS = Path(r"D:\SteamLibrary\steamapps\common\Motor Town\MotorTown\Content\Paks")
VANILLA = Path(r"D:\MTLiveMap\vanilla_extract\MotorTown\Content")
INJECTOR = Path(r"D:\MTLiveMap\MTBPInjector\bin\Release\net8.0\MTBPInjector.exe")
NAME = "Arini_VehicleLab"                             # default; --name gives a probe its own pak
# Paks WE produce: the test pak and every shipped VehicleLabs pak (VehicleMounts was its
# old name). They are output, never a source, and they are not unpacked -- counting them
# as installed would make a build refuse as "out of date" against its own last release.
LAB_PAK = re.compile(r"(_Arini_\w*Lab_\d+|VehicleLabs\w*_\d+|VehicleMounts\w*_\d+)_P\.pak$", re.I)
SIDECARS = (".uasset", ".uexp", ".ubulk")
SHIP_BASE = ("MajasMnTrailerworks",)
OWN = ("arini",)
MANIFEST = ".built.json"   # rel -> key of what is already staged, so a rerun only redoes what moved


def index_of(pak: Path) -> int:
    m = re.search(r"_(\d+)_P$", pak.stem)
    return int(m.group(1)) if m else 0


def installed() -> list[Path]:
    # rglob: Unreal mounts paks in subfolders too -- a "disabled" folder inside Paks still loads
    return [p for p in PAKS.rglob("*.pak")
            if not p.name.lower().startswith("motortown-windows") and not LAB_PAK.search(p.name)]


def winner(rel: str, exclude: tuple[str, ...] = (), only: tuple[str, ...] = (),
           ext: str = ".uasset") -> tuple[Path, str]:
    """The copy the game loads: highest patch index, then last by name."""
    best = None
    for pak in installed():
        low = pak.name.lower()
        if any(x in low for x in exclude) or (only and not any(x.lower() in low for x in only)):
            continue
        f = UNPACKED / pak.stem / "MotorTown" / "Content" / (rel + ext)
        if not f.is_file():
            continue
        key = (index_of(pak), low)
        if best is None or key > best[0]:
            best = (key, f, pak.name)
    if best:
        return best[1], best[2]
    return VANILLA / (rel + ext), "vanilla"


def source(rel: str, frm: str, ext: str = ".uasset") -> tuple[Path, str]:
    if frm == "vanilla":
        return VANILLA / (rel + ext), "vanilla"
    if frm.startswith("only:"):
        # "only:A|B" -- the winner among just these paks, else vanilla. A shippable variant
        # names the mods it is built to sit with, so our copy of a shared file carries their
        # changes instead of reverting them.
        return winner(rel, only=tuple(frm[len("only:"):].split("|")), ext=ext)
    if frm == "ship":
        return winner(rel, only=SHIP_BASE, ext=ext)
    if frm == "third-party":
        return winner(rel, exclude=OWN, ext=ext)
    return winner(rel, ext=ext)


def sig(f: Path) -> str:
    st = f.stat()
    return f"{st.st_size}:{st.st_mtime_ns}"


def asset_key(a: dict, src: Path) -> str:
    """Everything an asset's staged output depends on. Same key -> the file on disk is still
    what this asset would build, so the injector doesn't have to run again. Covers the ops, the
    source copy the asset is built FROM (a mod update changes its mtime), and the injector
    itself, so rebuilding MTBPInjector invalidates every asset."""
    return hashlib.sha1(json.dumps(
        [a.get("asset"), a.get("source"), a.get("from", "loaded"), bool(a.get("blueprint")),
         a.get("ext", ".uasset"),
         a.get("ops") or [], sig(src), sig(INJECTOR)], sort_keys=True).encode()).hexdigest()


def stale_unpacks() -> list[str]:
    out = []
    for pak in installed():
        stamp = UNPACKED / pak.stem / ".unpacked_from"
        sig = f"{pak.stat().st_size} {pak.stat().st_mtime_ns}"
        if not stamp.is_file() or stamp.read_text() != sig:
            out.append(pak.name)
    return out


def inject(args: list[str]) -> bool:
    r = subprocess.run([str(INJECTOR), *args], capture_output=True, text=True)
    for line in (r.stdout + r.stderr).splitlines():
        if line.strip():
            print("      " + line.rstrip())
    return r.returncode == 0


def copy_asset(src: Path, dst: Path, exts: tuple[str, ...] = SIDECARS) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    for ext in exts:
        s = src.with_suffix(ext)
        if s.is_file():
            shutil.copy2(s, dst.with_suffix(ext))


def build_asset(a: dict, quiet: bool = False, stage: Path = STAGE) -> bool:
    rel = a["asset"].strip("/")
    srel = (a.get("source") or rel).strip("/")
    ext = a.get("ext", ".uasset")                 # ".umap" for a world-partition cell
    src, origin = source(srel, a.get("from", "loaded"), ext)
    if srel != rel:
        origin = f"{origin}:{srel}"
    if not src.is_file():
        print(f"    {rel}: source not found ({origin})")
        return False
    out = stage / "MotorTown" / "Content" / (rel + ext)
    ops = a.get("ops") or []
    if not quiet:
        print(f"  {rel}   <- {origin}")

    if not a.get("blueprint"):
        copy_asset(src, out, (ext,) + tuple(e for e in SIDECARS if e != ext))
        # An op naming {OUT} drives its own paths (a cell verb wants --dst-cell/--output,
        # not --uasset); anything else gets the staged file as --uasset, as before.
        def run_op(op):
            if any("{OUT}" in x for x in op):
                return inject([x.replace("{OUT}", str(out)) for x in op] + ["--mappings", str(MAPPINGS)])
            return inject([op[0], "--uasset", str(out), "--mappings", str(MAPPINGS), *op[1:]])
        return all(run_op(op) for op in ops)

    home = VANILLA / (srel + ".uasset")
    if not home.is_file():
        print(f"    {rel}: no vanilla counterpart to parse a blueprint beside")
        return False
    litter: list[Path] = []
    try:
        cur = home
        if src.resolve() != home.resolve():
            cur = home.with_name(f"{home.stem}__lab.uasset")
            copy_asset(src, cur)
            litter += [cur.with_suffix(e) for e in SIDECARS]
        raw = subprocess.run([str(INJECTOR), "inspect-export", "--cell", str(cur), "--mappings",
                              str(MAPPINGS), "--limit", "999"], capture_output=True, text=True).stdout.count("RawExport")
        if raw:
            print(f"    {rel}: {raw} RawExport(s) at the source -- refusing, edits would do nothing")
            return False
        if not ops:
            copy_asset(cur, out)
            return True
        out.parent.mkdir(parents=True, exist_ok=True)
        for i, op in enumerate(ops):
            last = i == len(ops) - 1
            dst = out if last else home.with_name(f"{home.stem}__lab{i}.uasset")
            if not last:
                litter += [dst.with_suffix(e) for e in SIDECARS]
            if not inject([op[0], "--uasset", str(cur), "--output", str(dst), "--mappings", str(MAPPINGS), *op[1:]]):
                return False
            cur = dst
        return True
    finally:
        for f in litter:
            f.unlink(missing_ok=True)


def deployed(name: str = NAME) -> list[Path]:
    return list(PAKS.glob(f"*_{name}_*_P.pak"))


def remove(name: str = NAME) -> int:
    for p in deployed(name):
        try:
            p.unlink()
            print(f"  removed {p.name}")
        except PermissionError:
            print(f"  {p.name} is locked -- close the game first")
            return 1
    return 0


def build(cfg: dict | None = None, deploy: bool = True, pak_name: str | None = None,
          name: str = NAME, fresh: bool = False, post=None) -> Path | None:
    """Stage every enabled asset, pack one pak. deploy=True puts it in the game's Paks.

    The stage IS the cache. Each asset's staged output is kept with the key of what built it
    (asset_key), so a rerun runs the injector only for the assets whose key moved -- edit one
    vehicle's coordinates and only that vehicle is rebuilt, however many are in the file.
    Repacking is whole-stage and cheap. --fresh throws the cache away.
    """
    cfg = cfg if cfg is not None else json.loads(CONFIG.read_text(encoding="utf-8-sig"))
    # a build that reads only vanilla does not care what is installed
    reads_installed = any(a.get("from", "loaded") != "vanilla" for a in cfg.get("assets") or [])
    if reads_installed and (stale := stale_unpacks()):
        print("  unpacked copies are out of date for: " + ", ".join(stale))
        print("  run lab_unpack.py (and lab_unpack.py --ours) first -- builds must see what the game loads")
        return None
    stage = STAGE / name                             # per pak: parallel lab builds never share a stage
    if fresh:
        shutil.rmtree(stage, ignore_errors=True)
    assets = [a for a in cfg.get("assets") or [] if not a.get("off")]
    if not assets:
        print("  nothing to build")
        return None
    mf = stage / MANIFEST
    try:
        old = json.loads(mf.read_text(encoding="utf-8")) if mf.is_file() else {}
    except (ValueError, OSError):
        old = {}                                      # unreadable cache: rebuild everything
    built, failed, reused = {}, 0, 0
    for a in assets:
        rel = a["asset"].strip("/")
        src, _ = source((a.get("source") or rel).strip("/"), a.get("from", "loaded"),
                        a.get("ext", ".uasset"))
        key = asset_key(a, src) if src.is_file() else None
        out = stage / "MotorTown" / "Content" / (rel + a.get("ext", ".uasset"))
        if key and old.get(rel) == key and out.is_file():
            built[rel], reused = key, reused + 1
            continue
        if build_asset(a, stage=stage):
            built[rel] = key
        else:
            failed += 1
    # Sweep the stage down to exactly what the config asks for. Pruning by manifest only
    # removed what the manifest happened to remember, so anything it missed -- a cell dropped
    # from the config, say -- stayed and kept shipping in every later pak.
    want = {stage / "MotorTown" / "Content" / (a["asset"].strip("/") + e)
            for a in assets for e in (a.get("ext", ".uasset"),) + SIDECARS}
    root = stage / "MotorTown"
    for f in sorted(root.rglob("*"), reverse=True) if root.is_dir() else []:
        if f.is_file() and f not in want:
            f.unlink()
        elif f.is_dir() and not any(f.iterdir()):
            f.rmdir()
    mf.parent.mkdir(parents=True, exist_ok=True)
    mf.write_text(json.dumps(built, indent=1), encoding="utf-8")
    if reused:
        print(f"  {reused} asset(s) unchanged, reused from the last build")
    if failed:
        print("  build FAILED -- nothing deployed, the previous pak (if any) is untouched")
        return None
    if post:
        post(stage)  # last word on the stage before packing (tables.own_table)
    if not pak_name:
        idx = max([index_of(p) for p in installed()] + [0]) + 1
        zrun = max([len(re.match(r"z*", p.stem, re.I).group(0)) for p in installed()] + [0]) + 1
        pak_name = "z" * zrun + f"_{name}_{idx}_P.pak"
    pak = DATA / pak_name
    pak.unlink(missing_ok=True)
    (stage / MANIFEST).replace(cache := DATA / f"{name}{MANIFEST}")   # out of the way of repak
    subprocess.run([str(REPAK), "pack", str(stage), str(pak)], capture_output=True, text=True)
    cache.replace(stage / MANIFEST)
    if not pak.is_file():
        print("  packing failed")
        return None
    if deploy:
        if remove(name):
            return None
        shutil.copy2(pak, PAKS / pak.name)
        print(f"\n  deployed {pak.name}  (patch index {index_of(pak)}, above every installed pak)")
    return pak


def main() -> int:
    args = sys.argv[1:]
    if "--config" in args:
        global CONFIG
        CONFIG = Path(args[args.index("--config") + 1])
    name = args[args.index("--name") + 1] if "--name" in args else NAME
    cmd = args[0] if args else ""
    if cmd == "build":
        return 0 if build(name=name, fresh="--fresh" in args) else 1
    if cmd == "remove":
        return remove(name)
    if cmd == "where" and len(args) > 1:
        src, origin = winner(args[1].strip("/").removesuffix(".uasset"))
        print(f"  {origin}\n  {src}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
