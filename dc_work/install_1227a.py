"""27 Dec 2026: island 1227a (hangar, no plates) + BoaterTown/Wildlife DLL + walk graph. Game closed. Then run install_air12.sh.
    python dc_work/install_1227a.py on | off"""
import os, shutil, subprocess, sys
from install_1226m import DIS, INI, N, NX, PK, PL, R, set_ini, write
SAFE = rf"{R}\install_backups\2026-12-27_1227a"; T = ".prev_1227a"; P = os.path.join
F = [rf"{R}\mt_loader\out_n27\mt_plugin_BoaterTown.dll", rf"{R}\mt_loader\out_n27\mt_plugin_Wildlife.dll", rf"{R}\dc_work\metropolis\stage\mangalia_walk.bin"]
if "MotorTown-Win64" in subprocess.run("tasklist", capture_output=True, text=True).stdout: sys.exit("close the game first")
if os.path.exists(rf"{R}\dc_work\GAME_LOCK") or os.path.exists(rf"{R}\dc_work\BUILD_LOCK"): sys.exit("a lock is held")
if sys.argv[1] == "on":
    assert not os.path.exists(P(DIS, N + T)) and os.path.exists(P(NX, N)) and all(map(os.path.exists, F))
    os.makedirs(SAFE, exist_ok=True); shutil.copy2(INI, SAFE)
    for f in F: shutil.copy2(P(PL, os.path.basename(f)), SAFE)
    os.rename(P(PK, N), P(DIS, N + T)); os.rename(P(NX, N), P(PK, N))
    for f in F: shutil.copy2(f, PL); assert open(f, "rb").read() == open(P(PL, os.path.basename(f)), "rb").read()
else:
    os.rename(P(PK, N), P(NX, N)); os.rename(P(DIS, N + T), P(PK, N))
    for f in F: shutil.copy2(P(SAFE, os.path.basename(f)), PL)
write(INI, set_ini(open(INI, "rb").read(), [P(PK, N)])); print(sys.argv[1], "done", os.path.getsize(P(PK, N)))
