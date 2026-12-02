"""SkyLab water bench, lamps (21 Nov 2026): add a hidden, movable rig of local lights to /Game/Lab/WaterLab so a job
can place harbour lamps and car headlights by the shore (shoot.py "lamps"). Each lamp is a light plus a small
emissive bulb, because a lamp reflects in water twice: its light's specular (needs the light to REACH the water at
the mirror point) and the bulb's image in Lumen/screen reflections.
  UnrealEditor-Cmd SkyLab.uproject -run=pythonscript -script=<lab>/Scripts/add_lamps.py -nullrhi"""
import unreal

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
mel = unreal.MaterialEditingLibrary
lib = unreal.EditorAssetLibrary
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level("/Game/Lab/WaterLab")
for a in eas.get_all_level_actors():
    if any(str(t).startswith("LabLamp") or str(t).startswith("LabBulb") for t in a.tags):
        eas.destroy_actor(a)

if not lib.does_asset_exist("/Game/Lab/M_LabBulb"):
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_LabBulb", "/Game/Lab", unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    c = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -300, 0)
    c.set_editor_property("constant", unreal.LinearColor(400.0, 300.0, 180.0, 1.0))   # a warm bulb, HDR
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    lib.save_loaded_asset(m)
bulb_m = unreal.load_asset("/Game/Lab/M_LabBulb")
sphere = unreal.load_asset("/Engine/BasicShapes/Sphere")

for i in range(8):
    cls = unreal.SpotLight if i >= 4 else unreal.PointLight   # 0-3 lamps, 4-7 headlights
    a = eas.spawn_actor_from_class(cls, unreal.Vector(0, 0, -100000))
    a.set_actor_label("LabLamp%d" % i)
    a.tags = ["LabLamp%d" % i]
    lc = a.get_component_by_class(unreal.LocalLightComponent)
    lc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    lc.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    lc.set_editor_property("use_temperature", True)
    lc.set_editor_property("temperature", 3200.0 if i < 4 else 5500.0)
    lc.set_editor_property("visible", False)
    b = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, -100000))
    b.set_actor_label("LabBulb%d" % i)
    b.tags = ["LabBulb%d" % i]
    smc = b.static_mesh_component
    smc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    smc.set_static_mesh(sphere)
    smc.set_material(0, bulb_m)
    smc.set_editor_property("cast_shadow", False)
    smc.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    b.set_actor_scale3d(unreal.Vector(0.25, 0.25, 0.25))
    smc.set_editor_property("visible", False)
world = unreal.EditorLevelLibrary.get_editor_world()
unreal.EditorLoadingAndSavingUtils.save_map(world, "/Game/Lab/WaterLab")
unreal.log("SKYLAB lamps added")
