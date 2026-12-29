"""28 Dec evening installs (game closed). python install_mp2.py boats | explorer.  Backups: *.bak_2026-12-28_mp2 beside each file, outside Paks for paks."""
import glob, hashlib, os, shutil, sys
W = r"D:\MTLiveMap\dc_work"; sys.path[:0] = [W, W + r"\update_1222\scaffold"]
import night as N, install_1226m as I
B = ".bak_2026-12-28_mp2"; md = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
def put(src, dst, want=None):
    assert not want or md(src).startswith(want), src
    if os.path.exists(dst) and not os.path.exists(dst + B): shutil.copy2(dst, dst + B); assert md(dst) == md(dst + B)
    shutil.copy2(src, dst); assert md(src) == md(dst); print("in:", os.path.basename(dst), md(dst)[:8], os.path.getsize(dst))
assert not N.running() and not os.path.exists(W + r"\GAME_LOCK") and not os.path.exists(W + r"\STOP_PERF"), "game, lock or stop file"
if sys.argv[1] == "boats": put(r"D:\MTLiveMap\mt_loader\out_sync2\mt_plugin_BoaterTown.dll", N.PLUG + r"\mt_plugin_BoaterTown.dll", "d769c920")
elif sys.argv[1] == "explorer":
    L = W + r"\explore\lab"; new = []
    for s, d in ((r"\ExploreEstate_2_P.pak", "ExploreEstate_2_P.pak"), (r"\round5c\ExploreSites_P.pak", "ExploreSites_2_P.pak"), (r"\round5c\ExploreWreck_P.pak", "ExploreWreck_2_P.pak")):
        t = os.path.join(I.PK, d); assert not os.path.exists(t), t; shutil.copy2(L + s, t); assert md(L + s) == md(t); new.append(t); print("in:", d, md(t)[:8], os.path.getsize(t))
    assert md(new[0]).startswith("cbeea6a7")
    put(r"D:\MTLiveMap\mt_loader\out_set2d\mt_plugin_Explore.dll", N.PLUG + r"\mt_plugin_Explore.dll", "73cfa8076ded7099e356513e7f32db85"); put(L + r"\plugin_files\climb.ini", N.PLUG + r"\climb.ini")
    m = N.PLUG + r"\explore\maps"; shutil.copytree(m, W + r"\tests\out\explore_maps" + B); shutil.rmtree(m); os.makedirs(m)
    for f in glob.glob(L + r"\round5c\*.png") + [L + r"\round5c\maps.txt"]:
        n = os.path.basename(f); t = os.path.join(N.PLUG, "explore", n) if n in ("circle.png", "expedition_map.png") else os.path.join(m, n); shutil.copy2(f, t); assert md(f) == md(t)
    print("map pictures", len(os.listdir(m)) - 1)
    shutil.copy2(N.INI, N.INI + B); I.write(N.INI, I.set_ini(open(N.INI, "rb").read(), new)); t = N.text(N.INI); assert "IncompleteBootDisabled=True" not in t; print("CustomPak.ini", t.count("UserEnabled=True"), "enabled")
if sys.argv[1] == "boats":
    B = ".bak_2026-12-28_air21"; put(r"D:\MTLiveMap\mt_loader\out_air21\mt_plugin_AircraftLab.dll", N.PLUG + r"\mt_plugin_AircraftLab.dll", "ba60245e")
