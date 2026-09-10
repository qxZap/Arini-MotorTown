"""Unpack installed mod paks into the vehicle lab, one folder per pak.

    python lab_unpack.py [--ours]

Third-party paks by default. --ours adds the Arini paks, which should only be
unpacked once they are back to a build that carries no vehicle experiments --
otherwise the lab's baseline already contains the changes it is meant to test.
"""
import shutil, subprocess, sys, time
from pathlib import Path

PAKS = Path(r"D:\SteamLibrary\steamapps\common\Motor Town\MotorTown\Content\Paks")
LAB = Path(r"D:\MTVehicleLab\unpacked")
REPAK = r"D:\MT\PakMerge\repak.exe"      # the repak that reads Oodle paks
ours = "--ours" in sys.argv

LAB.mkdir(parents=True, exist_ok=True)
for pak in sorted(PAKS.rglob("*.pak"), key=lambda p: p.name.lower()):  # subfolders mount too
    if pak.name.lower().startswith("motortown-windows"):
        continue
    if ("arini" in pak.name.lower()) != ours:
        continue
    dest = LAB / pak.stem
    stamp = dest / ".unpacked_from"
    sig = f"{pak.stat().st_size} {pak.stat().st_mtime_ns}"
    if stamp.is_file() and stamp.read_text() == sig:
        print(f"  up to date   {pak.name}")
        continue
    shutil.rmtree(dest, ignore_errors=True)
    t = time.time()
    r = subprocess.run([REPAK, "unpack", "-o", str(dest), str(pak)], capture_output=True, text=True)
    files = sum(1 for _ in dest.rglob("*") if _.is_file()) if dest.is_dir() else 0
    if r.returncode != 0 or files == 0:
        print(f"  FAILED       {pak.name}: {(r.stderr or r.stdout).strip()[:200]}")
        continue
    stamp.write_text(sig)
    print(f"  unpacked     {pak.name}  ({files} files, {time.time() - t:.0f}s)")
print("  done")
