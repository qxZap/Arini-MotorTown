"""the 18 storm sounds of snd2/ into the SkyLab scratch project, /Game/StormSounds.  bash run_ue.sh py D:/MTLiveMap/dc_work/weather/ue/import_sounds.py"""
import glob, os, unreal
D = "D:/MTLiveMap/dc_work/weather/ue/snd2/"; G = "/Game/StormSounds"; tools = unreal.AssetToolsHelpers.get_asset_tools(); n = 0
for w in sorted(glob.glob(D + "*.wav")):
    t = unreal.AssetImportTask(); t.filename, t.destination_path, t.automated, t.replace_existing, t.save = w, G, True, True, False
    tools.import_asset_tasks([t]); name = os.path.basename(w)[:-4]; s = unreal.load_asset(G + "/" + name); assert s, name
    loop = name in ("SW_WX_Howl", "SW_WX_HeavyRain"); s.set_editor_property("looping", loop); s.set_editor_property("priority", 1.0 if loop else 5.0)
    assert s.get_editor_property("looping") == loop and unreal.EditorAssetLibrary.save_loaded_asset(s, False), name; n += 1
unreal.log("STORM sounds imported: %d" % n); assert n == 18, n
