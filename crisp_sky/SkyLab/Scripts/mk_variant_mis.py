"""SkyLab prep (10 Nov 2026): one saved MI_V_<variant> per job variant with its CrispSky scalars. A runtime MID on
the blendable renders nothing in -game (tested: same blendable as a saved MIC draws, as a MID it does not)."""
import json, os, unreal
lib = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
job = json.load(open(os.environ.get("SKYLAB_JOB", "D:/MTLiveMap/crisp_sky/SkyLab/job.json")))
parent = unreal.load_asset("/Game/CrispSky/M_CrispSharpen")
for v in job["variants"]:
    mis = {**job["base"]["mi"], **v.get("mi", {})}
    if not mis.get("on", 1) or mis.get("asset"):
        continue
    p = "/Game/Lab/MI_V_" + v["name"]
    if lib.does_asset_exist(p):
        lib.delete_asset(p)
    mi = at.create_asset("MI_V_" + v["name"], "/Game/Lab", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property("parent", parent)
    for k, val in mis.items():
        if k not in ("on", "asset"):
            mel.set_material_instance_scalar_parameter_value(mi, k, float(val))
    lib.save_loaded_asset(mi)
