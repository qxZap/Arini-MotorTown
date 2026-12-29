"""29 Dec 2026: as merge.py, but from given paks (new Explorer round 6, new animals, new aircraft pak, storm sounds) and with the preload fix (object_arcs --fix) on the merged stage.
python merge2.py [--check] -> dc_work/mp_pack/qxZap_BoaterTown_P.pak. Later paks win; two labs may only share a file listed in OVER."""
import glob, hashlib, os, shutil, subprocess as sp, sys
from concurrent.futures import ThreadPoolExecutor
from merge import H, RP, P, MAIN, hashes
D = r"D:\SteamLibrary\steamapps\common\Motor Town\MotorTown\Content\_disabled_paks\merged_into_BoaterTown_2026-12-28"; W = r"D:\MTLiveMap\dc_work"; R6 = W + r"\explore\lab\round6"
NEXT = P[:-4] + rf"_next_pak\{MAIN}.pak"
SRC = [NEXT if os.path.exists(NEXT) else rf"{P}\{MAIN}.pak", D + r"\ElectricianLab_P.pak", D + r"\Restaurants_P.pak", *sorted(glob.glob(R6 + r"\*.pak"), key=lambda p: "House" in p), W + r"\wildlife\lab\WildlifeLab_P.pak", D + r"\StormWeather_P.pak", r"D:\MTLiveMap\mt_loader\out_storm3\StormSounds_2_P.pak", W + r"\aircraft\AircraftLab_1_P.pak"]
COOK = r"C:\Users\Milea\Documents\Unreal Projects\MTMapAddon\Saved\Cooked\Windows\MTMapAddon\Content"   # cooked tonight, newer than the lab paks
EXTRA = ["DC/Explore/M_EX_VertexColor", "DC/Vehicles/Aircraft/M_Air_LitNav", "DC/Vehicles/Aircraft/M_Air_HaloNav", "DC/RearCam/M_DC_RearCam", "DC/RearCam/RT_DC_RearCam_SteelWedge", "DC/RearCam/RT_DC_RearCam_StaticBolt", "DC/RearCam/RT_DC_RearCam_CrimsonStrike", "DC/Vehicles/ShaleCoupe/SM_ShaleCoupe_Dash", "DC/BoaterTown/Shops/SM_BT_FishingShop"] + ["DC/BoaterTown/Shops/Materials/MI_BTS_" + n for n in ("LampPanel", "LampWarm")] + ["DC/Electrician/Shop/Materials/MI_ELS_" + n for n in ("LampWarm", "SignGlow", "LampRed", "LampGreen")] + ["DC/Explore/Shop/Materials/MI_EXS_LampWarm"]
OVER = {("StormSounds_2_P", "StormWeather_P"), ("ExploreHouse_P", "ExploreSites_P")}   # the house of round 6 is newer than the copy in Sites
ST = os.path.join(H, MAIN)
if __name__ == "__main__":
    assert len(glob.glob(R6 + r"\*.pak")) >= 5 or "--check" in sys.argv, "round6 is not sealed"
    miss = [s for s in SRC if not os.path.exists(s)]; print("missing:", miss) if miss else None
    if "--check" not in sys.argv: assert not miss and not os.path.exists(ST)
    SRC = [s for s in SRC if s not in miss]; nm = lambda s: os.path.basename(s)[:-4]
    with ThreadPoolExecutor(4) as e: hs = dict(zip(SRC, e.map(hashes, SRC)))
    want, seen = {}, {}
    for s in SRC:
        n = nm(s); 
        if n != MAIN:
            bad = {seen[k] for k in hs[s] if k in seen and (n, seen[k]) not in OVER}; assert not bad, (n, bad); seen.update({k: n for k in hs[s]})
        print(n, len(hs[s]), "files, over the island:", sum(k in hs[SRC[0]] for k in hs[s]) if n != MAIN else "-"); want.update(hs[s])
    # 29 Dec 2026 (user): no helicopter for sale off Dasa; an aircraft pak from before that, or an old merged pak as the island, still holds its cell
    assert not any("0MGM0DINCJYF2FKKJUMZ3IMAZ" in k.upper() for k in want), "the Dasa helicopter bay is back: rerun dc_work/aircraft/build_lab.py (and merge from a fresh _next_pak)"
    if "--check" in sys.argv: sys.exit()
    for s in SRC: sp.run([RP, "unpack", "-q", "-f", "-o", ST, s], check=True)
    old = {}; low = {k.lower(): k for k in want}
    for a, root in [(a, COOK) for a in EXTRA] + [("DataAsset/Vehicles/Vehicles_BoaterTown", r"D:\MTLiveMap\BoaterTown_P\MotorTown\Content")]:   # the helicopter row (heli_row.py), newer than _next_pak
        for x in (".uasset", ".uexp", ".ubulk"):
            if x == ".ubulk" and not os.path.exists(os.path.join(root, a + x)): assert ("motortown/content/" + a + x).lower() not in low; continue
            c, k = os.path.join(root, a + x), "MotorTown/Content/" + a + x; assert k.lower() in low and os.path.getmtime(c) > 1798506000, k     # in a pak already, cooked after 28 Dec
            shutil.copy2(c, os.path.join(ST, k)); want[low[k.lower()]] = hashlib.sha256(open(c, "rb").read()).hexdigest()
    for d, _, fs in os.walk(os.path.join(ST, "MotorTown", "Content")):
        for f in fs:
            if f.endswith((".uasset", ".uexp")): p = os.path.join(d, f); old[p] = os.stat(p).st_mtime_ns
    r = sp.run([sys.executable, W + r"\tests\object_arcs.py", "--fix", ST], capture_output=True, text=True); print(r.stdout[-3000:]); assert r.returncode == 0, r.stderr[-800:]
    ch = {os.path.relpath(p, ST).replace("\\", "/").lower(): hashlib.sha256(open(p, "rb").read()).hexdigest() for p in old if os.stat(p).st_mtime_ns != old[p]}
    keys = {k.lstrip("./"): k for k in want}; assert set(ch) <= set(keys), sorted(set(ch) - set(keys))[:3]
    print("rewritten by the preload fix:", sum(want[keys[k]] != h for k, h in ch.items())); want.update({keys[k]: h for k, h in ch.items()})
    sp.run([RP, "pack", "-q", ST, ST + ".pak"], check=True); got = hashes(ST + ".pak")
    assert got == want, ([k for k in want if got.get(k) != want[k]][:5], [k for k in got if k not in want][:5])
    shutil.rmtree(ST); print("OK", len(got), "files", os.path.getsize(ST + ".pak"))
