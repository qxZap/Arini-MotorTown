"""Zip the currently active paks + plugins for a test with Tommy (21 Dec 2026).
Run with the game closed. Writes C:/Users/Milea/Downloads/MotorTown_mods_<stamp>.zip.
Layout inside the zip mirrors the game folder (MotorTown/Content/Paks/..., MotorTown/Binaries/Win64/...).
"""
import os, re, sys, time, zipfile

G = r"D:/SteamLibrary/steamapps/common/Motor Town/MotorTown"
PAKS = G + "/Content/Paks"
WIN = G + "/Binaries/Win64"
SKIP_PAKS = {"MotorTown-Windows.pak", "BetterCars_9_P.pak", "Biceps_P.pak", "zzzzzOverseas_Import_Compat__P.pak"}
DEV_PLUGINS = {"DpProbe", "SoundProbe", "POITeleport", "Coordinates"}
LOADER = ["version.dll", "winhttp.dll", "mt_loader.ini", "mt_loader_cvars.txt"]
BACKUP = re.compile(r"\.(bak|off|new|hung|installed|migrated|ackermann)|\.dll2$|\.log$|\.zip$", re.I)

files = []
for f in sorted(os.listdir(PAKS)):
    if f.endswith(".pak") and f not in SKIP_PAKS:
        files.append((f"{PAKS}/{f}", f"MotorTown/Content/Paks/{f}"))
for d in ("LogicMods",):  # subfolders of Paks mount too
    for root, _, fs in os.walk(f"{PAKS}/{d}"):
        for f in fs:
            p = os.path.join(root, f)
            files.append((p, "MotorTown/Content/Paks/" + os.path.relpath(p, PAKS).replace("\\", "/")))
for f in LOADER:
    if os.path.exists(f"{WIN}/{f}"):
        files.append((f"{WIN}/{f}", f"MotorTown/Binaries/Win64/{f}"))
P = WIN + "/plugins"
for f in sorted(os.listdir(P)):
    p = f"{P}/{f}"
    if not os.path.isfile(p) or BACKUP.search(f):
        continue
    m = re.match(r"mt_plugin_(.+)\.dll$", f)
    if m and m.group(1) in DEV_PLUGINS:
        continue
    files.append((p, f"MotorTown/Binaries/Win64/plugins/{f}"))

total = sum(os.path.getsize(s) for s, _ in files)
print(f"{len(files)} files, {total/1e9:.2f} GB")
for s, a in files:
    print(f"  {os.path.getsize(s)/1e6:10.1f} MB  {a}")
if "--list" in sys.argv:
    sys.exit(0)

out = f"C:/Users/Milea/Downloads/MotorTown_mods_{time.strftime('%Y-%m-%d_%H%M')}.zip"
with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED, allowZip64=True) as z:
    for s, a in files:
        if a.endswith("plugins/boats.ini"):  # the engine diag was only for my test session
            txt = open(s, encoding="utf-8", errors="replace").read()
            z.writestr(a, re.sub(r"(?m)^EngineDiag=1\r?\n", "", txt))
        else:
            z.write(s, a)
with zipfile.ZipFile(out) as z:
    assert len(z.namelist()) == len(files), "entry count mismatch"
    bad = z.testzip()
    assert bad is None, f"corrupt entry {bad}"
print("wrote", out, f"{os.path.getsize(out)/1e9:.2f} GB")
