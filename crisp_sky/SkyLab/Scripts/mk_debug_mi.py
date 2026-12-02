import unreal
lib = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
if lib.does_asset_exist("/Game/Lab/MI_LabDebug"):
    lib.delete_asset("/Game/Lab/MI_LabDebug")
mi = at.create_asset("MI_LabDebug", "/Game/Lab", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
mi.set_editor_property("parent", unreal.load_asset("/Game/CrispSky/M_CrispSharpen"))
mel.set_material_instance_scalar_parameter_value(mi, "Debug", 1.0)
lib.save_loaded_asset(mi)
