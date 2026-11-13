#!/usr/bin/env python3
"""server_safe_pak.py -- strip a CLIENT mod down to what a dedicated server can load.

    python server_safe_pak.py <pak> --out zzzzzz_Foo_P.pak [--deploy]

WHY THIS EXISTS
    A dedicated server cannot load a client mod. Motor Town cooks its content
    twice and the two are not interchangeable -- drop a client pak on a server
    and it hangs before "World loading completed", never lists, and never says
    why. That is the same silent failure the island itself hit (SERVER.md
    section 1).

    But most of a vehicle mod is art the server never renders. Measured on
    Atlas 8x8 Semi, 8 Sep: 186 files, of which the server needs the twelve
    DataAsset tables and NINE BlueprintGeneratedClass assets. Ship those and
    the server starts in seconds and can spawn the vehicles; add the meshes,
    textures, sounds and material instances and it hangs.

    So: keep the data and the classes, drop the art. Clients render from their
    own copy of the mod, which they already have.

WHAT IT KEEPS
    DataAsset/**                     the tables -- rows, parts, prices
    any .uasset containing a BlueprintGeneratedClass, with its sidecars
    plus anything named with --keep: table/channel mods do not put their data
    under DataAsset (the DataTableFramework channels live under
    DataTableFramework/**, and a part mod's definitions under Cars/Parts/**)

WHAT IT DROPS
    Everything else, and Maps/** explicitly: a client-cooked world-partition
    cell in a versioned server map is its own hang, separate from the art.

WHAT IT CANNOT DO
    Make a client BLUEPRINT into a server one. This works because Unreal
    tolerates a class whose mesh imports are absent on a server that never
    draws them. If a mod's blueprint itself refuses to load server-side, only
    the author can fix that by cooking for WindowsServer.

    Always test: start the server and wait for "Session created!". A pak that
    is wrong here produces a server that runs and never appears in any listing.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

from mt_paths import REPAK, WORK_DIR, _cfg

KEEP_DIRS = ("DataAsset",)
DROP_DIRS = ("Maps",)
MARKER = b"BlueprintGeneratedClass"


def under(rel: Path, dirs) -> bool:
    """Is this path inside one of the given directories? Handles nested ones."""
    for d in dirs:
        parts = Path(d).parts
        if rel.parts[:len(parts)] == parts:
            return True
    return False


def repak_exe() -> str:
    return os.environ.get("MTMI_REPAK_OODLE") or str(REPAK)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pak", help="the client mod pak to strip")
    ap.add_argument("--out", help="output pak (default: <name>_ServerSafe_P.pak)")
    ap.add_argument("--deploy", help="server Paks dir to copy the result into")
    ap.add_argument("--keep", help="extra content dirs to keep, comma separated "
                                   "(e.g. DataTableFramework,Cars/Parts)")
    ap.add_argument("--exclude", help="path fragments to drop, comma separated "
                                      "(e.g. Sound -- client-cooked audio the "
                                      "server refuses: 'Serial size mismatch')")
    args = ap.parse_args()

    keep_dirs = list(KEEP_DIRS)
    for d in (args.keep or "").split(","):
        d = d.strip().strip("/\\")
        if d:
            keep_dirs.append(d)

    exclude = [e.strip().lower() for e in (args.exclude or "").split(",") if e.strip()]

    def dropped(rel: Path) -> bool:
        s = "/".join(rel.parts).lower()
        return any(e in s for e in exclude)

    src = Path(args.pak)
    if not src.is_file():
        print(f"  {src} not found", file=sys.stderr)
        return 1

    work = Path(WORK_DIR) / "server_safe"
    shutil.rmtree(work, ignore_errors=True)
    raw, stage = work / "raw", work / "stage"
    raw.mkdir(parents=True, exist_ok=True)
    subprocess.run([repak_exe(), "unpack", "-o", str(raw), str(src)],
                   capture_output=True, text=True)
    content = raw / "MotorTown" / "Content"
    if not content.is_dir():
        print("  nothing unpacked -- Oodle? see MTMI_REPAK_OODLE", file=sys.stderr)
        return 1

    dst = stage / "MotorTown" / "Content"
    kept_tables = kept_classes = 0

    def ignore_excluded(directory, names):
        out = []
        for nm in names:
            rel = (Path(directory) / nm).relative_to(content)
            if dropped(rel):
                out.append(nm)
        return out

    for d in keep_dirs:
        if (content / d).is_dir():
            shutil.copytree(content / d, dst / d, dirs_exist_ok=True,
                            ignore=ignore_excluded if exclude else None)
            kept_tables = sum(1 for _ in (dst / d).rglob("*.uasset"))

    for f in content.rglob("*.uasset"):
        rel = f.relative_to(content)
        if under(rel, keep_dirs) or rel.parts[0] in DROP_DIRS:
            continue
        if dropped(rel):
            continue
        if MARKER not in f.read_bytes():
            continue
        (dst / rel.parent).mkdir(parents=True, exist_ok=True)
        for ext in (".uasset", ".uexp", ".ubulk"):
            s = f.with_suffix(ext)
            if s.is_file():
                shutil.copy2(s, dst / rel.parent / s.name)
        kept_classes += 1

    total = sum(1 for _ in content.rglob("*.uasset"))
    print(f"  {src.name}: {total} assets -> {kept_tables} table(s) + "
          f"{kept_classes} blueprint class(es)")
    if not kept_classes:
        print("  WARNING: no blueprint classes found -- the server will not be able "
              "to spawn anything from this mod", file=sys.stderr)

    out = Path(args.out) if args.out else Path(f"{src.stem}_ServerSafe_P.pak")
    # repak will not overwrite: an old pak left there was reported as freshly written (2026-11-13)
    if out.is_file():
        out.unlink()
    subprocess.run([repak_exe(), "pack", str(stage), str(out)],
                   capture_output=True, text=True)
    if not out.is_file():
        print("  packing failed", file=sys.stderr)
        return 1
    print(f"  wrote {out}  ({out.stat().st_size:,} bytes)")

    if args.deploy:
        target = Path(args.deploy) / out.name
        shutil.copy2(out, target)
        print(f"  deployed {target}")
        print("  NOW START THE SERVER AND WAIT FOR 'Session created!' -- a wrong "
              "pak here runs forever and never lists.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
