"""29 Dec: Weather Radar pak with its own paint (white dome, was black). Game closed."""
import hashlib, os, shutil, sys
W = r"D:\MTLiveMap\dc_work"; sys.path[:0] = [W, W + r"\update_1222\scaffold"]
import night as N, install_1226m as I
B = ".bak_2026-12-29_radarpaint"; md = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
assert not N.running() and not os.path.exists(W + r"\GAME_LOCK"), "game or lock"
s = W + r"\weather_radar\lab\WeatherRadar_2_P.pak"; t = os.path.join(I.PK, "WeatherRadar_2_P.pak"); assert md(s).startswith("f51e0f41")
shutil.copy2(s, t); assert md(s) == md(t); print("in: pak", os.path.getsize(t))      # old one: lab/*.bak_2026-12-29_black
shutil.copy2(N.INI, N.INI + B); I.write(N.INI, I.set_ini(open(N.INI, "rb").read(), [t])); x = N.text(N.INI)
assert "IncompleteBootDisabled=True" not in x and "29600729" in x and "29589501" not in x; print("CustomPak.ini", x.count("UserEnabled=True"), "enabled")
