"""27 Dec 2026 afternoon: Storm Weather 3, Electrician 2, Explore 11 (no island build). Game closed.   python dc_work/install_27b.py on | off"""
import glob, os, shutil, subprocess, sys
from install_1226m import INI, PK, PL, R, set_ini, write
SAFE = rf"{R}\install_backups\2026-12-27b"
F = [(rf"{R}\mt_loader\out_weather3\{n}", PL) for n in ("mt_plugin_StormWeather.dll", "storm_weather.ini")]
F += [(rf"{R}\mt_loader\out_weather3\StormWeather_P.pak", PK), (rf"{R}\dc_work\electrician\lab\ElectricianLab_P.pak", PK),
      (rf"{R}\mt_loader\out_electrician\mt_plugin_Electrician.dll", PL), (rf"{R}\mt_loader\out_explore11\mt_plugin_Explore.dll", PL)]
F += [(f, rf"{PL}\electrician") for f in glob.glob(rf"{R}\dc_work\electrician\lab\plugin_files\electrician\*")]
F += [(f, rf"{PL}\explore") for f in glob.glob(rf"{R}\dc_work\explore\lab\plugin_files\explore\*")]
F = [(s, rf"{d}\{os.path.basename(s)}") for s, d in F]
if "MotorTown-Win64" in subprocess.run("tasklist", capture_output=True, text=True).stdout: sys.exit("close the game first")
if os.path.exists(rf"{R}\dc_work\GAME_LOCK"): sys.exit("GAME_LOCK is held")
E = rf"{PL}\electrician.ini"; bak = lambda d: rf"{SAFE}\{d[len(PK if d.startswith(PK) else PL) + 1:]}"
paks = [d for _, d in F if d.endswith(".pak")]
if sys.argv[1] == "on":
    if os.path.exists(SAFE): sys.exit("already installed")
    for d in [d for _, d in F] + [E]:
        if os.path.exists(d): os.makedirs(os.path.dirname(bak(d)), exist_ok=True); shutil.copy2(d, bak(d))
    shutil.copy2(INI, SAFE)
    for s, d in F:
        os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(s, d); assert open(s, "rb").read() == open(d, "rb").read(), d
    t = open(E, "rb").read(); assert b"[Test]" not in t
    open(E, "wb").write(t.rstrip() + b"\r\n[Test]\r\nForceSite=36,39\r\n")
else:
    for d in [d for _, d in F] + [E]: shutil.copy2(bak(d), d) if os.path.exists(bak(d)) else os.remove(d)
write(INI, set_ini(open(INI, "rb").read(), paks))
print(sys.argv[1], "done", len(F), "files")
