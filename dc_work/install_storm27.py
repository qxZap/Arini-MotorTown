"""27 Dec 2026: Storm Weather v2 (DLL + ini + its own pak). Game closed.   python dc_work/install_storm27.py on | off"""
import json, os, shutil, subprocess, sys
from install_1226m import INI, PK, PL, R, set_ini, write
S = rf"{R}\mt_loader\out_weather2"; SAFE = rf"{R}\install_backups\2026-12-27_storm"; F = [("mt_plugin_StormWeather.dll", PL), ("storm_weather.ini", PL), ("StormWeather_P.pak", PK)]
if "MotorTown-Win64" in subprocess.run("tasklist", capture_output=True, text=True).stdout: sys.exit("close the game first")
if os.path.exists(rf"{R}\dc_work\GAME_LOCK"): sys.exit("GAME_LOCK is held")
if sys.argv[1] == "on":
    os.makedirs(SAFE, exist_ok=True); shutil.copy2(INI, SAFE)
    for n, d in F:
        if n.endswith(".pak"): continue
        if not os.path.exists(rf"{SAFE}\{n}"): shutil.copy2(rf"{d}\{n}", SAFE)
    for n, d in F: shutil.copy2(rf"{S}\{n}", d); assert open(rf"{S}\{n}", "rb").read() == open(rf"{d}\{n}", "rb").read()
    write(INI, set_ini(open(INI, "rb").read(), [rf"{PK}\StormWeather_P.pak"]))
else:
    for n, d in F: shutil.copy2(rf"{SAFE}\{n}", d) if not n.endswith(".pak") else os.remove(rf"{d}\{n}")
print(sys.argv[1], "done")
