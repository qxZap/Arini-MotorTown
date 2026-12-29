"""29 Dec night: the merged pak of merge2.py + tonight's DLLs + Explorer round 6. Game closed.   python install_mp4.py [undo]
Old pak, loose paks, DLLs, maps go to Content/_disabled_paks/replaced_2026-12-29/ ; undo puts all of it back."""
import glob, hashlib, os, shutil, sys
W = r"D:\MTLiveMap\dc_work"; ML = r"D:\MTLiveMap\mt_loader"; sys.path[:0] = [W, W + r"\update_1222\scaffold", W + r"\mp_pack"]
import night as N, install_1226m as I
from merge import hashes
md = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
BK = os.path.join(I.DIS, "replaced_2026-12-29"); MAIN = "qxZap_BoaterTown_P.pak"; R6 = W + r"\explore\lab\round6"
LOOSE = ["WeatherRadar_2_P.pak", "TrawlerArcs_3_P.pak", "StormSounds_2_P.pak", "ExploreEstate_2_P.pak", "ExploreSites_2_P.pak", "ExploreWreck_2_P.pak"]
DLL = {"BoaterTown": ("out_ded3_bt", "7e9f9649"), "StormWeather": ("out_ded_sw", "ba31b204"), "AircraftLab": ("out_air31", "0125be3a"), "Wildlife": ("out_wildmodels", "bc58c895"), "Explore": ("out_ded2_ex", "ba434e7d"), "Electrician": ("out_shop36x_el", "75a14a2d"), "RealRope": ("out_rope2", "8bc71be8")}
MAPS = N.PLUG + r"\explore\maps"
assert not N.running() and not os.path.exists(W + r"\BUILD_LOCK"), "game or build running"
def ini(paks): I.write(N.INI, I.set_ini(open(N.INI, "rb").read(), paks)); t = N.text(N.INI); assert "IncompleteBootDisabled=True" not in t; print("CustomPak.ini", t.count("UserEnabled=True"), "enabled")
if "undo" in sys.argv:
    os.remove(os.path.join(I.PK, MAIN)); back = [n for n in [MAIN] + LOOSE if os.path.exists(os.path.join(BK, n))]
    for n in back: os.rename(os.path.join(BK, n), os.path.join(I.PK, n))
    for f in glob.glob(BK + r"\plugins\*.*"): shutil.copy2(f, N.PLUG)
    if os.path.exists(N.PLUG + r"\mt_plugin_RealRope.dll"): os.remove(N.PLUG + r"\mt_plugin_RealRope.dll")     # new on 29 Dec: not part of the old set
    shutil.rmtree(MAPS); shutil.copytree(BK + r"\maps", MAPS); ini([os.path.join(I.PK, n) for n in back]); os.rename(BK, BK + "_undone"); print("old set is back"); sys.exit()
new = W + r"\mp_pack" + "\\" + MAIN; h = {k.lower() for k in hashes(new)}
for k in ("dc/boatertown/mapscreen/bp_bt_mapscreen.uasset", "dc/wildlife/sk_wl_horse_pinto.uasset", "stormsounds/sw_wx_far1.uasset", "maps/jeju/jeju_world.umap", "dc/vehicles/rescuecage/sm_rescuecage.uasset"): assert "motortown/content/" + k in h, k
for n, (o, want) in DLL.items(): assert md(rf"{ML}\{o}\mt_plugin_{n}.dll").startswith(want), n
if "again" in sys.argv:      # same set, newer pak or DLLs; undo still leads back to the 28 Dec set
    t = os.path.join(I.PK, MAIN); assert os.path.exists(os.path.join(BK, MAIN)); shutil.copy2(new, t); assert md(new) == md(t)
    for n, (o, want) in DLL.items(): d = rf"{N.PLUG}\mt_plugin_{n}.dll"; shutil.copy2(rf"{ML}\{o}\mt_plugin_{n}.dll", d); assert md(d).startswith(want)
    ini([t]); print("again:", os.path.getsize(t)); sys.exit()
assert len(glob.glob(R6 + r"\*.pak")) >= 5 and not os.path.exists(BK)
os.makedirs(BK + r"\plugins"); shutil.copytree(MAPS, BK + r"\maps")
for n in DLL: shutil.copy2(rf"{N.PLUG}\mt_plugin_{n}.dll", BK + r"\plugins")
shutil.copy2(N.PLUG + r"\climb.ini", BK + r"\plugins"); shutil.copy2(N.INI, BK)
for n in [MAIN] + LOOSE:
    if os.path.exists(os.path.join(I.PK, n)): os.rename(os.path.join(I.PK, n), os.path.join(BK, n))
t = os.path.join(I.PK, MAIN); shutil.copy2(new, t); assert md(new) == md(t); print("in:", MAIN, os.path.getsize(t))
for n, (o, want) in DLL.items(): d = rf"{N.PLUG}\mt_plugin_{n}.dll"; shutil.copy2(rf"{ML}\{o}\mt_plugin_{n}.dll", d); assert md(d).startswith(want); print("in:", n, want)
shutil.copy2(R6 + r"\climb.ini", N.PLUG); shutil.rmtree(MAPS); os.makedirs(MAPS)
for f in glob.glob(R6 + r"\*.png") + [R6 + r"\maps.txt"]:
    n = os.path.basename(f); shutil.copy2(f, os.path.join(N.PLUG, "explore", n) if n in ("circle.png", "expedition_map.png") else os.path.join(MAPS, n))
assert not os.path.exists(MAPS + r"\cave.png"); print("maps", len(os.listdir(MAPS)) - 1); ini([t])
