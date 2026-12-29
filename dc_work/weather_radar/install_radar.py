"""29 Dec: Weather Radar into the game (game closed). Backups *.bak_2026-12-29_radar beside each file."""
import hashlib, os, shutil, sys
W = r"D:\MTLiveMap\dc_work"; R = r"D:\MTLiveMap\mt_loader\out_radar"; sys.path[:0] = [W, W + r"\update_1222\scaffold"]
import night as N, install_1226m as I
B = ".bak_2026-12-29_radar"; md = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
assert not N.running() and not os.path.exists(W + r"\GAME_LOCK"), "game or lock"
for n, want in (("StormWeather", "0a360dd2"), ("BoaterTown", "2b52676b")):
    s, d = rf"{R}\mt_plugin_{n}.dll", rf"{N.PLUG}\mt_plugin_{n}.dll"; assert md(s).startswith(want)
    if not os.path.exists(d + B): shutil.copy2(d, d + B); assert md(d) == md(d + B)
    shutil.copy2(s, d); assert md(s) == md(d); print("in:", n, md(d))
s = W + r"\weather_radar\lab\WeatherRadar_2_P.pak"; t = os.path.join(I.PK, "WeatherRadar_2_P.pak"); assert md(s).startswith("429ac781")
if not os.path.exists(t): shutil.copy2(s, t)
assert md(s) == md(t); print("in: pak", os.path.getsize(t))
shutil.copy2(N.INI, N.INI + B); I.write(N.INI, I.set_ini(open(N.INI, "rb").read(), [t])); x = N.text(N.INI)
assert "IncompleteBootDisabled=True" not in x; print("CustomPak.ini", x.count("UserEnabled=True"), "enabled")
