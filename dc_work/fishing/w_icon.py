# w_icon.py (ue_worker, 21 Dec 2026 AL): import the Fishing Net Crane's item icon like the vanilla item icons
# (/Game/UI/Icons/Item/*: 512 x 512 DXT5, no mips, sRGB, UI group).
#   python dc_work/editor/ue_worker.py -f dc_work/fishing/w_icon.py
import unreal
D = "/Game/DC/BoaterTown/Fishing"
for N in ("T_BT_NetCraneIcon", "T_BT_NetCraneBigIcon", "T_BT_RollNetIcon"):   # AP: one icon per net item
    SRC = f"D:/MTLiveMap/dc_work/fishing/fbx_game/{N}.png"
    tk = unreal.AssetImportTask(); tk.filename = SRC; tk.destination_path = D; tk.destination_name = N
    tk.replace_existing = True; tk.automated = True; tk.save = False
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([tk])
    t = unreal.load_asset(f"{D}/{N}")
    assert t, "icon import failed: " + N
    t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
    t.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
    t.set_editor_property("srgb", True)
    t.set_editor_property("never_stream", True)
    unreal.EditorAssetLibrary.save_loaded_asset(t)
    unreal.log_warning(f"FISHICON {N} {t.blueprint_get_size_x()}x{t.blueprint_get_size_y()}")
