"""27 Dec 2026: Electrician 3 (sewer light, water, stair rails). Game closed.   python dc_work/install_27c_electrician.py on | off"""
import os, shutil, subprocess, sys
from install_1226m import INI, PK, PL, R, set_ini, write
SAFE = rf"{R}\install_backups\2026-12-27c_electrician"
F = [(rf"{R}\dc_work\electrician\lab\ElectricianLab_P.pak", PK), (rf"{R}\mt_loader\out_electrician\mt_plugin_Electrician.dll", PL)]
F = [(s, rf"{d}\{os.path.basename(s)}") for s, d in F]
if "MotorTown-Win64" in subprocess.run("tasklist", capture_output=True, text=True).stdout: sys.exit("close the game first")
if os.path.exists(rf"{R}\dc_work\GAME_LOCK"): sys.exit("GAME_LOCK is held")
bak = lambda d: rf"{SAFE}\{d[len(PK if d.startswith(PK) else PL) + 1:]}"
paks = [d for _, d in F if d.endswith(".pak")]
if sys.argv[1] == "on":
    if os.path.exists(SAFE): sys.exit("already installed")
    for d in [d for _, d in F]:
        if os.path.exists(d): os.makedirs(os.path.dirname(bak(d)), exist_ok=True); shutil.copy2(d, bak(d))
    shutil.copy2(INI, SAFE)
    for s, d in F:
        os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(s, d); assert open(s, "rb").read() == open(d, "rb").read(), d
else:
    for d in [d for _, d in F]: shutil.copy2(bak(d), d) if os.path.exists(bak(d)) else os.remove(d)
write(INI, set_ini(open(INI, "rb").read(), paks))
print(sys.argv[1], "done", len(F), "files")
