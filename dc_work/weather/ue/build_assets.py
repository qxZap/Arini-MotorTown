"""The storm's materials, meshes' instances and sounds in the SkyLab scratch project: /Game/StormWeather/*, plus the lab's own map
/Game/StormLab/StormMap (WaterLab with the two boxes; never cooked).  bash run_ue.sh py D:/MTLiveMap/dc_work/weather/ue/build_assets.py"""
import glob, os, unreal
D = "D:/MTLiveMap/dc_work/weather/ue/"; G = "/Game/StormWeather/"
lib, mel, tools = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools()
E = lambda n: getattr(unreal, "MaterialExpression" + n)
MP = unreal.MaterialProperty


def material(name):
    p = G + name
    m = unreal.load_asset(p) if lib.does_asset_exist(p) else tools.create_asset(name, G[:-1], unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    for k, v in dict(shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_ALPHA_COMPOSITE, two_sided=True,
                     disable_depth_test=True, use_translucency_vertex_fog=False).items():
        m.set_editor_property(k, v)
    return m


def node(m, cls, **kw):
    n = mel.create_material_expression(m, E(cls), 0, 0)
    for k, v in kw.items():
        n.set_editor_property(k, v)
    return n


def link(a, out, b, inp):
    assert mel.connect_material_expressions(a, out, b, inp), (a.get_name(), out, b.get_name(), inp)


def custom(m, code, inputs, extra=()):
    c = node(m, "Custom", code=code, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT4)
    ins = []
    for n in inputs:
        i = unreal.CustomInput(); i.set_editor_property("input_name", n); ins.append(i)
    c.set_editor_property("inputs", ins)
    outs = []
    for n, t in extra:
        o = unreal.CustomOutput(); o.set_editor_property("output_name", n); o.set_editor_property("output_type", t); outs.append(o)
    c.set_editor_property("additional_outputs", outs)
    for n, (src, out) in inputs.items():
        link(src, out, c, n)
    return c


def small(m, code, inputs, t=unreal.CustomMaterialOutputType.CMOT_FLOAT3):
    c = custom(m, code, inputs); c.set_editor_property("output_type", t); return c


def vec(m, n, v):
    p, a = node(m, "VectorParameter", parameter_name=n, default_value=unreal.LinearColor(*v)), node(m, "AppendVector")
    link(p, "", a, "A"); link(p, "A", a, "B"); return a, ""


scl = lambda m, n, v: (node(m, "ScalarParameter", parameter_name=n, default_value=v), "")
F1, F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3


def common(m):
    cam, obj, sub = node(m, "CameraPositionWS"), node(m, "ObjectPositionWS"), node(m, "Subtract")
    link(cam, "", sub, "A"); link(obj, "", sub, "B")
    d = small(m, "return -V;", {"V": (node(m, "CameraVectorWS"), "")})
    depth = small(m, "return D / max(0.02, dot(V, View.ViewForward));", {"D": (node(m, "SceneDepth"), ""), "V": (d, "")}, F1)
    return sub, d, depth


back = "return S < 0 ? 1 : 0;"            # only the box's far side draws, so it works from inside as well

# ---- the storm ----
m = material("M_StormCloud")
sub, d, depth = common(m)
tex = node(m, "TextureObject", texture=unreal.load_asset("/Engine/EngineSky/VolumetricClouds/VT_PerlinWorley_Balanced"),
           sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
sv = node(m, "ScreenPosition")
c = custom(m, "float2 SvPos = Parameters.SvPosition.xy;\n" + open(D + "storm_cloud.hlsl", encoding="utf-8").read(), {
    "Cam": (sub, ""), "Dir": (d, ""), "Depth": (depth, ""), "Vol": (tex, ""), "T": (node(m, "Time"), ""),
    "Storm": vec(m, "Storm", (1, 0, 1900, 1)), "Rain": vec(m, "Rain", (1, 0.9, 0, 0)), "Strike": vec(m, "Strike", (0, 0, 1, 0)),
    "Gain": vec(m, "Gain", (1, 1, 1, 1)), "Fog": vec(m, "Fog", (0.02, 0.2, 0, 1)), "Far": vec(m, "Far", (1, 0, 0.03, 0)), "Bolt": scl(m, "Bolt", 1), "Steps": scl(m, "Steps", 40),
    "SunDir": (node(m, "SkyAtmosphereLightDirection", light_index=0), ""), "SunCol": (node(m, "SkyAtmosphereLightIlluminanceOnGround", light_index=0), ""),
    "MoonDir": (node(m, "SkyAtmosphereLightDirection", light_index=1), ""), "MoonCol": (node(m, "SkyAtmosphereLightIlluminanceOnGround", light_index=1), ""),
    "SkyCol": (node(m, "SkyAtmosphereDistantLightScatteredLuminance"), "")}, [("MeanD", F1)])
at, add, mul = node(m, "CameraPositionWS"), node(m, "Add"), node(m, "Multiply")     # where the cloud is, for the air in between
link(d, "", mul, "A"); link(c, "MeanD", mul, "B"); link(at, "", add, "A"); link(mul, "", add, "B")
ap = node(m, "SkyAtmosphereAerialPerspective"); link(add, "", ap, "")     # its light only at 0.35: at full strength a base 8 km off is as pale as the horizon
side = (small(m, back, {"S": (node(m, "TwoSidedSign"), "")}, F1), "")
em = small(m, "return (C.rgb * A.a + A.rgb * C.a * 0.35) * K;", {"C": (c, "return"), "A": (ap, ""), "K": side})
op = small(m, "return saturate(C.a) * K;", {"C": (c, "return"), "K": side}, F1)
assert mel.connect_material_property(em, "", MP.MP_EMISSIVE_COLOR) and mel.connect_material_property(op, "", MP.MP_OPACITY)
mel.recompile_material(m); lib.save_loaded_asset(m)

# ---- the rain round the camera ----
m = material("M_StormRain")
sub, d, depth = common(m)
c = custom(m, open(D + "storm_rain.hlsl", encoding="utf-8").read(), {
    "Dir": (d, ""), "Depth": (depth, ""), "Cam": (sub, ""), "T": (node(m, "Time"), ""), "Fall": vec(m, "Fall", (6, 0, -9, 0)),
    "Amount": scl(m, "Amount", 1), "NearM": scl(m, "NearM", 0), "Sky": (node(m, "SkyAtmosphereDistantLightScatteredLuminance"), ""), "Gain": vec(m, "Gain", (1, 1, 1, 0))})
side = (small(m, back, {"S": (node(m, "TwoSidedSign"), "")}, F1), "")
em = small(m, "return C.rgb * K;", {"C": (c, ""), "K": side}); op = small(m, "return C.a * K;", {"C": (c, ""), "K": side}, F1)
assert mel.connect_material_property(em, "", MP.MP_EMISSIVE_COLOR) and mel.connect_material_property(op, "", MP.MP_OPACITY)
mel.recompile_material(m); lib.save_loaded_asset(m)

# ---- thunder ----
for w in glob.glob(D + "snd/*.wav"):
    t = unreal.AssetImportTask(); t.filename, t.destination_path, t.automated, t.replace_existing, t.save = w, G[:-1], True, True, True
    tools.import_asset_tasks([t]); unreal.log("STORM sound " + str(t.get_editor_property("imported_object_paths")))

# ---- the lab map ----
if not lib.does_asset_exist("/Game/StormLab/StormMap") or os.environ.get("STORM_MAP"):
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level("/Game/Lab/WaterLab")
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in eas.get_all_level_actors(): unreal.log("STORM has %s %s" % (a.get_class().get_name(), a.get_actor_location()))
    for tag, mat, sc in (("StormBox", "M_StormCloud", (9400, 9400, 8000)), ("RainBox", "M_StormRain", (400, 400, 400))):
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0)); a.tags = [tag]; a.set_actor_label(tag)
        a.set_mobility(unreal.ComponentMobility.MOVABLE)
        s = a.static_mesh_component; s.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube")); s.set_material(0, unreal.load_asset(G + mat))
        s.set_editor_property("cast_shadow", False); s.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); a.set_actor_scale3d(unreal.Vector(*sc))
    unreal.EditorLoadingAndSavingUtils.save_map(unreal.EditorLevelLibrary.get_editor_world(), "/Game/StormLab/StormMap")
unreal.log("STORM assets built")
