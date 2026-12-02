"""SkyLab water bench (19 Nov 2026): the engine's WaterExtras/WaterTestMap (a real ocean with Gerstner waves) with
the lab's MTSunSky-like light rig and the game's flashlight, saved as /Game/Lab/WaterLab. Python cannot build an
ocean's waves itself (the wave classes are not exposed), hence the sample map.
The ocean draws MI_LabOcean: the engine Water_Material (MT's master is a copy with the same default values) with MT's
static switches (Enable Ocean Foam on, Caustics off). shoot.py tunes it through the ocean's MID.
  UnrealEditor-Cmd SkyLab.uproject -run=pythonscript -script=<lab>/Scripts/build_water.py -nullrhi"""
import unreal

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
mel = unreal.MaterialEditingLibrary
lib = unreal.EditorAssetLibrary
V = unreal.Vector
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level("/WaterExtras/Maps/WaterTestMap")
world = unreal.EditorLevelLibrary.get_editor_world()
for a in eas.get_all_level_actors():
    if a.get_class().get_name() in ("DirectionalLight", "SkyLight", "SphereReflectionCapture", "SkyAtmosphere",
                                    "PlayerStart", "ExponentialHeightFog", "PostProcessVolume"):
        eas.destroy_actor(a)


def spawn(cls, label, loc=V(0, 0, 0)):
    a = eas.spawn_actor_from_class(cls, loc)
    a.set_actor_label(label)
    a.tags = [label]
    return a


# the lab rig, as build_map.py (MTSunSky values)
sl = spawn(unreal.DirectionalLight, "LabSun", V(0, 0, 1000)).light_component
sl.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
sl.set_editor_property("intensity", 80371.0)
sl.set_editor_property("atmosphere_sun_light", True)
moon = spawn(unreal.DirectionalLight, "LabMoon", V(0, 0, 1000))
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
skyl.set_editor_property("cubemap_resolution", 32)
fog = spawn(unreal.ExponentialHeightFog, "LabFog").component
fog.set_editor_property("start_distance", 10000)
fog.set_editor_property("fog_height_falloff", 0.75)
spawn(unreal.PostProcessVolume, "LabPP").set_editor_property("unbound", True)
spawn(unreal.CameraActor, "LabCam", V(0, 0, 300)).camera_component.set_editor_property("constrain_aspect_ratio", False)
tl = spawn(unreal.SpotLight, "LabTorch", V(0, 0, 300)).spot_light_component   # IT_Flashlight: 4000 K, rest default
tl.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
tl.set_editor_property("use_temperature", True)
tl.set_editor_property("temperature", 4000.0)
tl.set_editor_property("intensity_units", unreal.LightUnits.UNITLESS)   # the game's component default; the editor's
tl.set_editor_property("intensity", 5000.0)                              # light factory would switch it to candelas
unreal.log("SKYLAB torch %s %s radius %s cone %s" % (tl.intensity, tl.intensity_units, tl.attenuation_radius, tl.outer_cone_angle))

if lib.does_asset_exist("/Game/Lab/MI_LabOcean"):
    lib.delete_asset("/Game/Lab/MI_LabOcean")
mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset("MI_LabOcean", "/Game/Lab", unreal.MaterialInstanceConstant,
                                                             unreal.MaterialInstanceConstantFactoryNew())
mi.set_editor_property("parent", unreal.load_asset("/Water/Materials/WaterSurface/Water_Material"))
mel.set_material_instance_static_switch_parameter_value(mi, "Enable Ocean Foam", True)   # MT Water_Material_Ocean
mel.set_material_instance_static_switch_parameter_value(mi, "Caustics", False)           # MT Water_Material_Inst
mel.update_material_instance(mi)
lib.save_loaded_asset(mi)
z, oc = None, []
for a in eas.get_all_level_actors():
    if isinstance(a, unreal.WaterBodyOcean):
        a.tags = ["LabOcean"]
        a.get_water_body_component().set_water_material(mi)
        z = a.get_actor_location().z
        oc.append(a)

# deep open water to stand over: where the ground is far below the ocean surface
for x, y in ((12000, 0), (16000, 0), (20000, 0), (22000, 0), (24000, 0), (30000, 0), (0, 22000), (0, -22000), (-22000, 0)):
    hit = unreal.SystemLibrary.line_trace_single(world, V(x, y, 5000), V(x, y, -20000),
                                                 unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, oc,
                                                 unreal.DrawDebugTrace.NONE, True)
    t = hit.to_tuple() if hit else (False,)
    unreal.log("SKYLAB ground at (%d,%d): hit=%s z=%s  ocean z=%s" % (x, y, t[0], t[4].z if t[0] else None, z))
unreal.EditorLoadingAndSavingUtils.save_map(world, "/Game/Lab/WaterLab")
unreal.log("SKYLAB water map saved")
