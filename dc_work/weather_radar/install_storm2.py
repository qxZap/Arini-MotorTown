"""29 Dec: F by look + boat faults + big storms (game closed). Backups *.bak_2026-12-29_storm2."""
import hashlib, os, shutil, sys
W = r"D:\MTLiveMap\dc_work"; M = r"D:\MTLiveMap\mt_loader"; sys.path[:0] = [W, W + r"\update_1222\scaffold"]
import night as N
B = ".bak_2026-12-29_storm2"; md = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
assert not N.running() and not os.path.exists(W + r"\GAME_LOCK"), "game or lock"
for n, f, want in (("BoaterTown", "out_faults29", "59060268"), ("StormWeather", "out_storm2", "577c42bb")):
    s, d = rf"{M}\{f}\mt_plugin_{n}.dll", rf"{N.PLUG}\mt_plugin_{n}.dll"; assert md(s).startswith(want)
    if not os.path.exists(d + B): shutil.copy2(d, d + B); assert md(d) == md(d + B)
    shutil.copy2(s, d); assert md(s) == md(d); print("in:", n, md(d))
E_ = M + r"\out_elec_mark"      # Electrician: F by look + the map mark
for s, d, want in ((E_ + r"\mt_plugin_Electrician.dll", N.PLUG + r"\mt_plugin_Electrician.dll", "3d53cc32"), (E_ + r"\plugins\electrician\mark.png", N.PLUG + r"\electrician\mark.png", "52469457")):
    assert md(s).startswith(want), s
    if os.path.exists(d) and not os.path.exists(d + B): shutil.copy2(d, d + B); assert md(d) == md(d + B)
    shutil.copy2(s, d); assert md(s) == md(d); print("in:", os.path.basename(d), md(d))
