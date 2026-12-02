"""SkyLab step 1 (10 Nov 2026): the PolygonTown demo map with Motor Town's MTSunSky lighting, saved as /Game/Lab/LabMap.
  UnrealEditor-Cmd SkyLab.uproject -run=pythonscript -script=D:/MTLiveMap/crisp_sky/SkyLab/Scripts/build_map.py
The demo's own sun, fog, sky light and post process go; the game's values come in (MTSunSky + Jeju notes in build.bat).
Rendered in -game mode by shoot.py: a scene capture cannot run the real-time sky light (it skips capture views)."""
import unreal

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
mel = unreal.MaterialEditingLibrary
lib = unreal.EditorAssetLibrary
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level("/Game/PolygonTown/Maps/Demonstration")
world = unreal.EditorLevelLibrary.get_editor_world()
V = unreal.Vector
for a in eas.get_all_level_actors():
    if a.get_class().get_name() in ("DirectionalLight", "AtmosphericFog", "SkyLight", "PostProcessVolume",
                                    "BoxReflectionCapture", "ExponentialHeightFog", "SkyAtmosphere", "PlayerStart"):
        eas.destroy_actor(a)


def spawn(cls, label, loc=V(0, 0, 0)):
    a = eas.spawn_actor_from_class(cls, loc)
    a.set_actor_label(label)
    a.tags = [label]
    return a


sun = spawn(unreal.DirectionalLight, "LabSun", V(0, 0, 1000))
sl = sun.light_component
sl.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
sl.set_editor_property("intensity", 80371.0)            # MTSunSky SunLight
sl.set_editor_property("atmosphere_sun_light", True)
moon = spawn(unreal.DirectionalLight, "LabMoon", V(0, 0, 1000))   # MTSunSky MoonLight: 0.25, atmosphere light 1
ml = moon.light_component
ml.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
ml.set_editor_property("intensity", 0.25)
ml.set_editor_property("atmosphere_sun_light", True)
ml.set_editor_property("atmosphere_sun_light_index", 1)
moon.set_actor_rotation(unreal.Rotator(0, -40, 300), False)
spawn(unreal.SkyAtmosphere, "LabSky")
skyl = spawn(unreal.SkyLight, "LabSkyLight", V(0, 0, 500)).light_component
skyl.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
skyl.set_editor_property("real_time_capture", True)
skyl.set_editor_property("cubemap_resolution", 32)        # MTSunSky SkyLight
fog = spawn(unreal.ExponentialHeightFog, "LabFog").component
fog.set_editor_property("start_distance", 10000)          # Jeju: density 0.02 default, falloff 0.75, 100 m start
fog.set_editor_property("fog_height_falloff", 0.75)
ppv = spawn(unreal.PostProcessVolume, "LabPP")
ppv.set_editor_property("unbound", True)
cam = spawn(unreal.CameraActor, "LabCam", V(0, 0, 300))
cam.camera_component.set_editor_property("constrain_aspect_ratio", False)

# a game-like car paint on one convertible, so reflections have something to show
for p in ("/Game/Lab/M_LabPaint",):
    if lib.does_asset_exist(p):
        lib.delete_asset(p)
paint = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_LabPaint", "/Game/Lab", unreal.Material,
                                                                  unreal.MaterialFactoryNew())
c = mel.create_material_expression(paint, unreal.MaterialExpressionConstant3Vector, -300, 0)
c.set_editor_property("constant", unreal.LinearColor(0.35, 0.02, 0.02, 1))
mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
for prop, val, y in ((unreal.MaterialProperty.MP_ROUGHNESS, 0.15, 100), (unreal.MaterialProperty.MP_METALLIC, 0.3, 200)):
    k = mel.create_material_expression(paint, unreal.MaterialExpressionConstant, -300, y)
    k.set_editor_property("r", val)
    mel.connect_material_property(k, "", prop)
paint.set_editor_property("used_with_skeletal_mesh", True)   # else -game draws the default material
mel.recompile_material(paint)
lib.save_loaded_asset(paint)
for a in eas.get_all_level_actors():
    l = a.get_actor_location()
    if isinstance(a, unreal.SkeletalMeshActor) and (round(l.x), round(l.y)) == (3030, -4220):
        comp = a.skeletal_mesh_component
        for i in range(comp.get_num_materials()):
            comp.set_material(i, paint)
# a calm Single Layer Water pond south of town (the shading model the Water plugin's ocean uses), for sky reflections
if lib.does_asset_exist("/Game/Lab/M_LabWater"):
    lib.delete_asset("/Game/Lab/M_LabWater")
wm = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_LabWater", "/Game/Lab", unreal.Material, unreal.MaterialFactoryNew())
wm.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_SINGLE_LAYER_WATER)
wc = mel.create_material_expression(wm, unreal.MaterialExpressionConstant3Vector, -300, 0)
wc.set_editor_property("constant", unreal.LinearColor(0.01, 0.02, 0.03, 1))
mel.connect_material_property(wc, "", unreal.MaterialProperty.MP_BASE_COLOR)
wr = mel.create_material_expression(wm, unreal.MaterialExpressionConstant, -300, 100)
wr.set_editor_property("r", 0.02)
mel.connect_material_property(wr, "", unreal.MaterialProperty.MP_ROUGHNESS)
so = mel.create_material_expression(wm, unreal.MaterialExpressionSingleLayerWaterMaterialOutput, 0, 300)
for inp, col in (("ScatteringCoefficients", (0.01, 0.02, 0.02)), ("AbsorptionCoefficients", (0.3, 0.08, 0.05))):
    k = mel.create_material_expression(wm, unreal.MaterialExpressionConstant3Vector, -300, 300)
    k.set_editor_property("constant", unreal.LinearColor(*col, 1))
    assert mel.connect_material_expressions(k, "", so, inp), inp
mel.recompile_material(wm)
lib.save_loaded_asset(wm)
pond = spawn(unreal.StaticMeshActor, "LabPond", V(48000, 0, 0))   # past the map edge: open water to the horizon
pond.static_mesh_component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Plane"))
pond.static_mesh_component.set_material(0, wm)
pond.set_actor_scale3d(V(400, 400, 1))
unreal.EditorLoadingAndSavingUtils.save_map(world, "/Game/Lab/LabMap")
unreal.log("SKYLAB map saved")
