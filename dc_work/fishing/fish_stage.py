"""fish_stage.py (20 Dec 2026): put the fishing assets into the Boater Town staging folder (BoaterTown_P).

    python dc_work/fishing/fish_stage.py          copy (idempotent) and check
    python dc_work/fishing/fish_stage.py check    check only

Sources: the editor's cooked output (cook_dirs.py /Game/DC/BoaterTown/Fishing -> mt_paths.COOKED_CONTENT/DC/BoaterTown/
Fishing: meshes, the skinned net, materials, the mask) and dc_work/fishing/stage/Content (fish_bp.py: BP_BT_NetCrane +
BP_BT_FishSack_*; fish_items.py: DataAsset/Items/Items_BoaterTown). build_boats.sh's restage wipes BoaterTown_P's DC/ and
DataAsset/, so it has to run this after its restage (one line, see FISHING_DESIGN.md). Never ships
ItemSellers_Jeju_World.json (the DataTableFramework owns that file).
"""
import os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
import mt_paths
DEST = os.path.join(ROOT, "BoaterTown_P", "MotorTown", "Content")
COOKED = os.path.join(str(mt_paths.COOKED_CONTENT), "DC", "BoaterTown", "Fishing")
STAGE = os.path.join(HERE, "stage", "Content")
NEED = ["DC/BoaterTown/Fishing/" + n for n in (
    "BP_BT_NetCrane", "BP_BT_FishSack_Coastal", "BP_BT_FishSack_Reef", "BP_BT_FishSack_Deep", "SK_BT_TrawlNet",
    "SK_BT_TrawlNet_Skeleton", "SM_BT_NetCraneBase", "SM_BT_NetCraneSlew", "SM_BT_NetCraneS1", "SM_BT_NetCraneS2",
    "SM_BT_NetCraneS3", "SM_BT_NetHook", "SM_BT_NetHookRing", "SM_BT_HoistWire", "SM_BT_NetBagStowed", "SM_BT_NetFloat", "SM_BT_WireRope", "SM_BT_TrawlNet",
    "SM_BT_FishSack_Coastal", "SM_BT_FishSack_Reef", "SM_BT_FishSack_Deep", "BP_BT_GiantShark", "SM_BT_GiantShark", "M_BT_VC", "M_BT_AnchorIron", "M_BT_Net", "T_BT_NetMask",
    "SM_BT_GaugeNeedle", "T_BT_NetCraneIcon", "SM_BT_RollNetDrum", "SM_BT_RollNetWrap", "SM_BT_RollNetDrumS", "SM_BT_RollNetWrapS", "M_BT_Glow", "BP_BT_NetCraneBig", "BP_BT_RollNet", "T_BT_NetCraneBigIcon", "T_BT_RollNetIcon", "M_BT_PaintedSteel", "M_BT_Galvanised", "M_BT_Rope", "T_BT_SteelD", "T_BT_SteelN", "T_BT_RustD", "T_BT_AluD", "M_BT_GaugeFace", "M_BT_PaintedSteelBig",
    "SM_BT_NetCraneBaseBig", "SM_BT_NetCraneSlewBig", "SM_BT_NetCraneS1Big", "SM_BT_NetCraneS2Big", "SM_BT_NetCraneS3Big")] + \
    ["DC/BoaterTown/DeckGear/" + n for n in (   # 23 Dec c: anchors, dive compressor, deck control unit (dc_work/anchor)
    "BP_BT_AnchorS", "BP_BT_AnchorM", "BP_BT_AnchorL", "BP_BT_DiveCompressor", "BP_BT_DeckControl",
    "SM_BT_AnchorWinchS", "SM_BT_AnchorWinchM", "SM_BT_AnchorWinchL", "SM_BT_AnchorS", "SM_BT_AnchorM", "SM_BT_AnchorL",
    "SM_BT_DiveCompressor", "SM_BT_DeckControl", "T_BT_AnchorSIcon", "T_BT_AnchorMIcon", "T_BT_AnchorLIcon",
    "T_BT_DiveCompressorIcon", "T_BT_DeckControlIcon")] + \
    ["DataAsset/Items/Items_BoaterTown", "DC/BoaterTown/CarSearchlt/BTLamp02", "DC/BoaterTown/CarSearchlt/BTPoliceLightRed", "DC/BoaterTown/CarSearchlt/BTPoliceLightBlu"]
import fish_items
if fish_items.RADAR_ON: NEED += ["DC/BoaterTown/DeckGear/" + n for n in ("BP_BT_Radar", "SM_BT_RadarUnit", "T_BT_RadarIcon")]   # 26 Dec
NEED += ["DC/BoaterTown/Radar/" + n for n in ("BP_BT_WeatherRadar", "SM_BT_WeatherRadar", "T_BT_WeatherRadarIcon", "T_WX_Atlas", "T_WX_Map", "T_WX_Waves")]   # 29 Dec (dc_work/weather_radar)
if fish_items.MAP_ON: NEED += ["DC/BoaterTown/MapScreen/" + n for n in ("BP_BT_MapScreen", "SM_BT_MapScreen", "M_BT_MapFace", "T_BT_MapScreenIcon", "T_MS_Kinds", "T_MS_Map")]   # 29 Dec (dc_work/map_screen)
FOLDERS = ("Fishing", "DeckGear", "Radar") + (("MapScreen",) if fish_items.MAP_ON else ())


def copy():
    n = 0
    for fo in FOLDERS:   # the editor's cooked output, folder by folder
        src, dst = os.path.join(os.path.dirname(COOKED), fo), os.path.join(DEST, "DC", "BoaterTown", fo)
        os.makedirs(dst, exist_ok=True)
        for f in os.listdir(src):
            shutil.copy2(os.path.join(src, f), os.path.join(dst, f)); n += 1
    for dp, _, fs in os.walk(STAGE):
        for f in fs:
            rel = os.path.relpath(os.path.join(dp, f), STAGE)
            os.makedirs(os.path.dirname(os.path.join(DEST, rel)), exist_ok=True)
            shutil.copy2(os.path.join(dp, f), os.path.join(DEST, rel)); n += 1
    # drop what neither source makes any more (a texture recooked without mips leaves its old .ubulk behind)
    for fo in FOLDERS:
        fd, sd = os.path.join(DEST, "DC", "BoaterTown", fo), os.path.join(STAGE, "DC", "BoaterTown", fo)
        keep = set(os.listdir(os.path.join(os.path.dirname(COOKED), fo))) | (set(os.listdir(sd)) if os.path.isdir(sd) else set())
        for f in sorted(set(os.listdir(fd)) - keep):
            os.remove(os.path.join(fd, f)); print("fish stage: removed stale", fo, f)
    print(f"fish stage: {n} files into {DEST}")


def check():
    miss = [p for p in NEED for ext in (".uasset", ".uexp") if not os.path.exists(os.path.join(DEST, p + ext))]
    assert not miss, miss
    assert not os.path.exists(os.path.join(DEST, "RawAssets", "ItemSellers_Jeju_World.json")), "never ship ItemSellers"
    # the crane passed its clearance gate for THIS geometry (crane_check.py: no coplanar overlap, no part closer than 5 mm
    # to another over the whole cycle)
    import hashlib, json
    h = hashlib.sha1(open(os.path.join(HERE, "fish_models.py"), "rb").read()).hexdigest()
    ok = os.path.join(HERE, "crane_check.ok")
    assert os.path.exists(ok) and open(ok).read().strip() == h, "crane_check.py has not passed on the current fish_models.py"
    okt = os.path.join(HERE, "crane_check_trawler.ok")          # AI: and as the trawler carries it (x2.5, its deck)
    assert os.path.exists(okt) and open(okt).read().strip() == h, "CC_BOAT=trawler crane_check.py has not passed on the current fish_models.py"
    hb = hashlib.sha1((h + open(os.path.join(HERE, "crane_big.py"), "rb").read().hex()).encode()).hexdigest()   # 23 Dec c: the big arm
    for f in ("crane_check_big.ok", "crane_check_big_trawler.ok"):
        assert os.path.exists(os.path.join(HERE, f)) and open(os.path.join(HERE, f)).read().strip() == hb, f"CC_BIG=1 crane_check.py ({f}) has not passed on the current crane_big.py"
    # every material section resolves (w_mat_check.py) and every package those materials need is staged
    md = json.load(open(os.path.join(HERE, "mat_deps.json")))
    assert not md["bad"], md["bad"]
    roots = [DEST, os.path.join(ROOT, "Arini_P", "MotorTown", "Content")]
    # packages the boats build ships itself from vehicles_boats.json (the sealife list: M_DC_SeaLife, T_DC_OceanPalette) are
    # copied AFTER this runs in build_boats.sh's restage, so they count as provided when they are listed and cooked
    vb = open(os.path.join(ROOT, "vehicles_boats.json"), encoding="utf-8").read()
    cooked = str(mt_paths.COOKED_CONTENT)
    provided = lambda d: f'"{d}"' in vb and os.path.exists(os.path.join(cooked, d[len("/Game/"):] + ".uasset"))
    miss = sorted({d for v in md["meshes"].values() for d in v
                   if not any(os.path.exists(os.path.join(r, d[len("/Game/"):] + ".uasset")) for r in roots) and not provided(d)})
    assert not miss, f"materials/textures the fishing meshes need are not staged: {miss}"
    print(f"fish stage ok: {len(NEED)} packages in BoaterTown_P")


if __name__ == "__main__":
    if sys.argv[1:] != ["check"]:
        copy()
    check()
