# ue_worker, 29 Dec 2026: the lens glow of the four shops as in their json files (the restaurants' level), and the boat shop's mesh again (its ceiling had dark roof bands).
#   python dc_work/editor/ue_worker.py -f dc_work/shops/w_shoplight.py
import unreal, json
W = "D:/MTLiveMap/dc_work/"
ONLY = ["SM_BT_FishingShop"]; exec(open(W + "shops/w_import_shops.py", encoding="utf8").read())
for js, folder, pre in ((W + "shops/shop_mats.json", "/Game/DC/BoaterTown/Shops/Materials", "MI_BTS_"), (W + "electrician/shop/shop.json", "/Game/DC/Electrician/Shop/Materials", "MI_ELS_"), (W + "explore/shop/shop.json", "/Game/DC/Explore/Shop/Materials", "MI_EXS_")):
    d = json.load(open(js, encoding="utf8")); d = d if "M_BT_Black" in d else d.get("mats") or d["materials"]
    for k in ("LampWarm", "LampPanel", "SignGlow", "LampRed", "LampGreen"):
        if "M_BT_" + k not in d: continue
        mi = unreal.load_asset(f"{folder}/{pre}{k}"); assert mi, folder + k; e = d["M_BT_" + k]["e"]
        unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, "Emissive", e); unreal.EditorAssetLibrary.save_loaded_asset(mi, False)
        unreal.log_warning(f"SHOPGLOW {pre}{k} {unreal.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(mi, 'Emissive'):.2f}")
