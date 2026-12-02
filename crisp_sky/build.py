"""CrispSky_P (9 Nov 2026): a sharper, more vivid sky + image, pak only, every map.

Ships three things, none of which any other installed pak touches:
  Blueprints/MTSunSky        the sky actor's post process (sharpen blendable, less bloom/vignette, more AO)
                             and a crisper sun (smaller source angle, contact shadows)
  DataAsset/Env/CloudPreset  the per-weather look the game applies: clouds, saturation, contrast
  CrispSky/M|MI_CrispSharpen the contrast-adaptive sharpen (cooked by ecu_fx_cook/EcuFx/Scripts/crisp_sky_assets.py)
Edit LOOK below, then: python crisp_sky/build.py [--no-deploy]"""
import json, os, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO))
from mt_paths import REPAK, UASSETGUI, MT_AES_KEY, MAPPINGS_TAG, GAME_PAKDIR  # noqa: E402

LOOK = {
    # 10 Nov 2026: "F film" + night level "N2 dark", picked from SkyLab renders (crisp_sky/SkyLab). The earlier
    # sharpen/clarity look read as cartoonish; this one is soft, hazy and photographic instead.
    "sharpness": 0.0,            # MI_CrispSharpen, 0..1
    "stars": 50.0,               # star gain: 30 puts V0 at full white, V6 at the edge of visibility; 0 = off
    "milkyway": 3.0,              # 1.6 was invisible (10 Nov tests); the flat-map debug put 20 at ~0.3 grey
    "clarity": 0.0,              # local contrast over ~4 px (the low-poly-pops look), 0 = off
    "sun_ra": 103.0,             # the sun's right ascension (deg): 3 July. Changing it turns the whole star sky
    "dark_exposure": 1.667,      # = the exposure at the night floor below, 1/(1.2*2^floor): full stars when dark
    "clear": 0.08,               # sky pixels darker than this count as clear night; raise if stars miss dusk
    "water_stars": 1.0,          # stars mirrored in Single Layer Water (the ocean), Fresnel-weighted; 0 = off
    "pp": {                      # MTSunSky PostProcess, each gets its bOverride_
        "AutoExposureMinBrightness": -1.0,  # NIGHT LEVEL (EV100). Vanilla -2 lifts night to dim day; 0 darker,
                                            # 1 dark, 2 black. Keep dark_exposure = 1/(1.2*2^this)
        "BloomIntensity": 0.6,   # engine default 0.675
        "VignetteIntensity": 0.3,  # 0.4
        "AmbientOcclusionIntensity": 0.6,  # 0.5
        "LocalExposureHighlightContrastScale": 0.8,  # vanilla 0.5 flattens highlights (the "game" look)
        "LocalExposureShadowContrastScale": 1.0,     # vanilla 0.9
        "FilmSlope": 0.8, "FilmToe": 0.6, "FilmShoulder": 0.3,  # softer film curve (0.88 / 0.55 / 0.26)
        "WhiteTemp": 6300.0,     # a touch warm (6500 neutral)
        "FilmGrainIntensity": 0.12,
        "SceneFringeIntensity": 0.15,  # slight lens chromatic aberration
        "LumenReflectionQuality": 2.0, "LumenMaxRoughnessToTraceReflections": 0.6,
    },
    "sun": {"LightSourceAngle": 2.0, "ContactShadowLength": 0.03},  # vanilla 3.0 (soft, blurry edges) / none
    "sky": {"AerialPespectiveViewDistanceScale": 1.8, "MieScatteringScale": 0.006},  # distance haze (1.0 / 0.003996)
    "weather": {                 # CloudPreset per EMTWeather
        "Sunny": {"Coverage": 0.0, "Density": 0.08, "ColorSaturation": 0.9, "ColorContrast": 1.0},  # -0.2/0.05/1/1
        "Rain": {"ColorSaturation": 0.86, "ColorContrast": 1.0},
    },
}
# --test: every lever overdone so one launch shows which ones the game honours (9 Nov 2026: the real look
# was too subtle to tell). Left half grey = shader runs; dark corners = MTSunSky post process; neon colours
# and a full sky = CloudPreset.
TEST = "--test" in sys.argv
STARS_DAY = "--stars-day" in sys.argv   # preview: stars drawn in daylight too
COMPASS = "--compass" in sys.argv       # N/E/S/W markers + 15 deg ticks on the horizon (finds the sun's north offset)
SPIN = "--spin" in sys.argv             # sky spins every ~21 s, forced visible (finds the Milky Way)
MAP_FLAT = "--map-flat" in sys.argv     # the sky maps drawn flat over the whole screen (checks the textures load)
EXPO_BAR = "--expo-bar" in sys.argv     # stars forced on + a red bar on the top edge = game exposure / dark_exposure / 1.5
if TEST:
    LOOK["sharpness"] = 1.0
    LOOK["pp"]["VignetteIntensity"] = 1.5
    LOOK["weather"]["Sunny"].update(Coverage=0.6, Density=0.3, ColorSaturation=1.8, ColorContrast=1.3)
# --vanilla: same files, every value at the game's own (a baseline that keeps the pak enabled in the Mods list).
# --set a.b=v (repeatable): override one LOOK value by path, e.g. pp.BloomIntensity=0.6, weather.Sunny.ColorSaturation=1.05
if "--vanilla" in sys.argv:
    LOOK.update(sharpness=0.0, clarity=0.0, stars=0.0, milkyway=0.0,
                pp={"BloomIntensity": 0.675, "VignetteIntensity": 0.4, "AmbientOcclusionIntensity": 0.5},
                sun={"LightSourceAngle": 3.0, "ContactShadowLength": 0.0},
                weather={"Sunny": {"Coverage": -0.2, "Density": 0.05, "ColorSaturation": 1.0, "ColorContrast": 1.0},
                         "Rain": {"ColorSaturation": 1.0, "ColorContrast": 1.0}})
for i, a in enumerate(sys.argv):
    if a == "--set":
        path, val = sys.argv[i + 1].split("=")
        *keys, leaf = path.split(".")
        node = LOOK
        for k in keys:
            node = node[k]
        # pp/sun/sky take any engine property name; the rest must already be in LOOK
        assert leaf in node or keys[:1] in (["pp"], ["sun"], ["sky"]), f"--set {path}: no such LOOK value"
        node[leaf] = float(val)
ASSETS = ["MotorTown/Content/Blueprints/MTSunSky", "MotorTown/Content/DataAsset/Env/CloudPreset"]
COOK = HERE / "cook" / "EcuFx" / "Content" / "CrispSky"
VAN, WORK, STAGE = HERE / "vanilla", HERE / "work", HERE / "stage" / "CrispSky_P"
F = "UAssetAPI.PropertyTypes.Objects.FloatPropertyData, UAssetAPI"
B = "UAssetAPI.PropertyTypes.Objects.BoolPropertyData, UAssetAPI"
TAIL = {"ArrayIndex": 0, "IsZero": False, "PropertyTagFlags": "None", "PropertyTagExtensions": "NoExtension"}


def run(*a):
    r = subprocess.run([str(x) for x in a], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"FAILED {a[0]}: {r.stdout[-800:]}{r.stderr[-800:]}")


def setp(lst, name, value, typ=F):
    hit = next((p for p in lst if p["Name"] == name), None)
    if hit:
        hit["Value"] = value
    else:
        lst.append({"$type": typ, "Name": name, **TAIL, "Value": value})


def add_import(d, obj, cls_pkg, cls, outer):
    for i, im in enumerate(d["Imports"]):
        if im["ObjectName"] == obj and im["OuterIndex"] == outer:
            return -(i + 1)
    for n in (obj, cls_pkg, cls):
        if n not in d["NameMap"]:
            d["NameMap"].append(n)
    d["Imports"].append({"$type": "UAssetAPI.Import, UAssetAPI", "ObjectName": obj, "OuterIndex": outer,
                         "ClassPackage": cls_pkg, "ClassName": cls, "PackageName": None, "bImportOptional": False})
    return -len(d["Imports"])


def names(d, *ns):
    for n in ns:
        if n not in d["NameMap"]:
            d["NameMap"].append(n)


def sunsky(d):
    ex = {e["ObjectName"]: e for e in d["Exports"]}
    st = next(p for p in ex["PostProcess"]["Data"] if p["Name"] == "Settings")["Value"]
    for k, v in LOOK["pp"].items():
        names(d, k, "bOverride_" + k)
        setp(st, "bOverride_" + k, True, B)
        setp(st, k, v)
    pkg = add_import(d, "/Game/CrispSky/MI_CrispSharpen", "/Script/CoreUObject", "Package", 0)
    mi = add_import(d, "MI_CrispSharpen", "/Script/Engine", "MaterialInstanceConstant", pkg)
    names(d, "WeightedBlendables", "WeightedBlendable", "Array", "Weight", "Object", "StructProperty")
    st[:] = [p for p in st if p["Name"] != "WeightedBlendables"]
    st.append({"$type": "UAssetAPI.PropertyTypes.Structs.StructPropertyData, UAssetAPI", "StructType": "WeightedBlendables",
               "SerializeNone": True, "StructGUID": "{00000000-0000-0000-0000-000000000000}",
               "SerializationControl": "NoExtension", "Operation": "None", "Name": "WeightedBlendables", **TAIL, "Value": [
        {"$type": "UAssetAPI.PropertyTypes.Objects.ArrayPropertyData, UAssetAPI", "ArrayType": "StructProperty",
         "DummyStruct": None, "Name": "Array", **TAIL, "Value": [
            {"$type": "UAssetAPI.PropertyTypes.Structs.StructPropertyData, UAssetAPI", "StructType": "WeightedBlendable",
             "SerializeNone": True, "StructGUID": "{00000000-0000-0000-0000-000000000000}",
             "SerializationControl": "NoExtension", "Operation": "None", "Name": "Array", **TAIL, "Value": [
                {"$type": F, "Name": "Weight", **TAIL, "Value": 1.0},
                {"$type": "UAssetAPI.PropertyTypes.Objects.ObjectPropertyData, UAssetAPI", "Name": "Object", **TAIL,
                 "Value": mi}]}]}]})
    for k, v in LOOK["sun"].items():
        names(d, k)
        setp(ex["SunLight"]["Data"], k, v)
    for k, v in LOOK["sky"].items():
        names(d, k)
        setp(ex["SkyAtmosphere_GEN_VARIABLE"]["Data"], k, v)


def cloudpreset(d):
    for key, look in d["Exports"][0]["Data"][0]["Value"]:
        w = key["Value"].split("::")[-1]
        for k, v in LOOK["weather"].get(w, {}).items():
            setp(look["Value"], k, v)


def mi_sharpness(d):
    want = {"Sharpness": LOOK["sharpness"], "Debug": 6.0 if COMPASS else 5.0 if SPIN else 4.0 if MAP_FLAT else 3.0 if EXPO_BAR else 2.0 if STARS_DAY else 1.0 if TEST else 0.0,
            "Stars": LOOK["stars"], "MilkyWay": LOOK["milkyway"], "Clear": LOOK["clear"],
            "Clarity": LOOK["clarity"], "DarkExposure": LOOK["dark_exposure"], "SunRA": LOOK["sun_ra"],
            "WaterStars": LOOK["water_stars"]}
    for p in d["Exports"][0]["Data"]:
        if p["Name"] == "ScalarParameterValues":
            for s in p["Value"]:
                f = {q["Name"]: q for q in s["Value"]}
                name = next(x["Value"] for x in f["ParameterInfo"]["Value"] if x["Name"] == "Name")
                if name in want:
                    f["ParameterValue"]["Value"] = want.pop(name)
            if want:
                sys.exit(f"MI_CrispSharpen lacks {list(want)}: recook it")
            return
    sys.exit("MI_CrispSharpen has no ScalarParameterValues")


def edit(src_uasset, dst_uasset, fn):
    js = WORK / (Path(src_uasset).stem + ".json")
    run(UASSETGUI, "tojson", src_uasset, js, "VER_UE5_5", MAPPINGS_TAG)
    d = json.load(open(js, encoding="utf-8"))
    fn(d)
    json.dump(d, open(js, "w", encoding="utf-8"))
    dst_uasset.parent.mkdir(parents=True, exist_ok=True)
    run(UASSETGUI, "fromjson", js, dst_uasset, MAPPINGS_TAG)
    # read it back: a property UAssetAPI could not place would be gone or garbled here
    run(UASSETGUI, "tojson", dst_uasset, WORK / (js.stem + ".check.json"), "VER_UE5_5", MAPPINGS_TAG)
    return json.load(open(WORK / (js.stem + ".check.json"), encoding="utf-8"))


def main():
    for p in (WORK, STAGE.parent):
        shutil.rmtree(p, ignore_errors=True)
        p.mkdir(parents=True)
    pak = Path(GAME_PAKDIR) / "MotorTown-Windows.pak"
    if not (VAN / (ASSETS[0] + ".uasset")).exists():
        run(REPAK, "--aes-key", MT_AES_KEY, "unpack", "-o", VAN,
            *[x for a in ASSETS for x in ("-i", a + ".uasset", "-i", a + ".uexp")], pak)
    C = STAGE / "MotorTown" / "Content"
    chk = edit(VAN / (ASSETS[0] + ".uasset"), STAGE / (ASSETS[0] + ".uasset"), sunsky)
    st = next(p for e in chk["Exports"] if e["ObjectName"] == "PostProcess" for p in e["Data"] if p["Name"] == "Settings")["Value"]
    got = {p["Name"]: p.get("Value") for p in st}
    assert all(abs(float(got[k]) - v) < 1e-6 for k, v in LOOK["pp"].items()), got
    assert "WeightedBlendables" in got, "blendable did not survive the round trip"
    edit(VAN / (ASSETS[1] + ".uasset"), STAGE / (ASSETS[1] + ".uasset"), cloudpreset)
    (C / "CrispSky").mkdir(parents=True)
    for f in ("M_CrispSharpen.uasset", "M_CrispSharpen.uexp", *(t + x for t in ("T_CrispStars", "T_CrispMilkyWay")
                                                             for x in (".uasset", ".uexp", ".ubulk"))):
        shutil.copy(COOK / f, C / "CrispSky" / f)
    edit(COOK / "MI_CrispSharpen.uasset", C / "CrispSky" / "MI_CrispSharpen.uasset", mi_sharpness)
    run(REPAK, "pack", STAGE)
    out = STAGE.parent / "CrispSky_P.pak"
    print("built", out, out.stat().st_size, "bytes")
    if "--no-deploy" in sys.argv:
        return
    running = subprocess.run(["tasklist", "/FI", "IMAGENAME eq MotorTown-Win64-Shipping.exe"], capture_output=True, text=True).stdout
    if "MotorTown" in running:
        print("game is running: not deployed")
        return
    shutil.copy(out, Path(GAME_PAKDIR) / out.name)
    print("deployed to", GAME_PAKDIR)


if __name__ == "__main__":
    main()
