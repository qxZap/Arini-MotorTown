# ue_worker: only the net's mask texture (no mips) and M_BT_Net's clip -- deploy AB's invisible net
import unreal
D = "/Game/DC/BoaterTown/Fishing"
t = unreal.load_asset(f"{D}/T_BT_NetMask"); assert t
t.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
m = unreal.load_asset(f"{D}/M_BT_Net"); assert m
m.set_editor_property("opacity_mask_clip_value", 0.3)
unreal.MaterialEditingLibrary.recompile_material(m)
for a in (t, m): unreal.EditorAssetLibrary.save_loaded_asset(a, False)
unreal.log_warning(f"net mask ok: mips {t.get_editor_property('mip_gen_settings')}, clip {m.get_editor_property('opacity_mask_clip_value')}")
