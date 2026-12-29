"""29 Dec 03:15: set for the two-player night: storm sounds + DLL, TrawlerArcs. Game closed. Explorer goes in with install_mp2.py explorer."""
import hashlib, os, shutil, sys
W = r"D:\MTLiveMap\dc_work"; sys.path[:0] = [W, W + r"\update_1222\scaffold"]
import night as N, install_1226m as I
B = ".bak_2026-12-29_mp3"; md = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
assert not N.running() and not os.path.exists(W + r"\GAME_LOCK")
S = r"D:\MTLiveMap\mt_loader\out_storm3"; new = []
for s, want in ((S + r"\StormSounds_2_P.pak", ""), (W + r"\arcs_fix\TrawlerArcs_3_P.pak", "140a1f6a")):
    assert md(s).startswith(want); t = os.path.join(I.PK, os.path.basename(s)); shutil.copy2(s, t); assert md(s) == md(t); new.append(t); print("in:", os.path.basename(t), md(t)[:8], os.path.getsize(t))
d = N.PLUG + r"\mt_plugin_StormWeather.dll"; s = S + r"\mt_plugin_StormWeather.dll"; assert md(s).startswith("8dcacb36")
if not os.path.exists(d + B): shutil.copy2(d, d + B)
shutil.copy2(s, d); assert md(s) == md(d); print("in: StormWeather", md(d)[:8])
shutil.copy2(N.INI, N.INI + B); I.write(N.INI, I.set_ini(open(N.INI, "rb").read(), new)); t = N.text(N.INI); assert "IncompleteBootDisabled=True" not in t; print("CustomPak.ini", t.count("UserEnabled=True"), "enabled")
