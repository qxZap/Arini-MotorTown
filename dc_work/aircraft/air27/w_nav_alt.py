# air27 (29 Dec): only the side lamps' glass (M_Air_LitNav, M_Air_HaloNav) onto the red / green turn; code taken from w_import_aircraft. Run: python dc_work/editor/ue_worker.py -f <this>, with UE_LOCK, never while the game runs.
import unreal
src = open(r"D:/MTLiveMap/dc_work/aircraft/w_import_aircraft.py", encoding="utf-8").read(); D = "/Game/DC/Vehicles/Aircraft"
lib, mel, at = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools()
exec(src[src.index("def own_mat"):src.index("def glow(mm)")]); exec(src[src.index("BLINK = {"):src.index("LAMPS = {")])
own_mat("M_Air_LitNav", lamp(2, BLINK[""], 0)); own_mat("M_Air_HaloNav", lamp(.10, BLINK[""], 1)); unreal.log_warning("NAV ALT ok")
