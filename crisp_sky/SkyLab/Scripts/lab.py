"""SkyLab renderer (10 Nov 2026): Motor Town's sky + post process rebuilt on the PolygonTown demo map, so CrispSky
looks can be compared in the real engine without launching the game.
  UnrealEditor SkyLab.uproject "-ExecCmds=py D:/MTLiveMap/crisp_sky/SkyLab/Scripts/lab.py" -RenderOffscreen -unattended
Reads crisp_sky/SkyLab/job.json (variants x times x views) and writes Saved/shots/<variant>__<time>__<view>.png.
Property names in the job are the engine's own (BloomIntensity, AerialPespectiveViewDistanceScale, ...), the same
names crisp_sky/build.py writes into the pak, so a look that wins here ports one to one."""
import json, re, time, unreal

ROOT = "D:/MTLiveMap/crisp_sky/SkyLab"
job = json.load(open(ROOT + "/job.json"))
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
mel = unreal.MaterialEditingLibrary
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level("/Game/PolygonTown/Maps/Demonstration")
world = unreal.EditorLevelLibrary.get_editor_world()


def snake(n):
    return re.sub(r"(?<!^)(?=[A-Z])", "_", n).lower()


def setp(obj, name, v):
    """Engine property name -> python name; enums given as 'EnumType.VALUE'."""
    if isinstance(v, str) and "." in v:
        t, val = v.split(".")
        v = getattr(getattr(unreal, t), val)
    obj.set_editor_property(snake(name), v)


# ---- the demo's own lighting out, Motor Town's MTSunSky in
for a in eas.get_all_level_actors():
    if a.get_class().get_name() in ("DirectionalLight", "AtmosphericFog", "SkyLight", "PostProcessVolume",
                                    "BoxReflectionCapture", "ExponentialHeightFog", "SkyAtmosphere"):
        eas.destroy_actor(a)
V = unreal.Vector
sun = eas.spawn_actor_from_class(unreal.DirectionalLight, V(0, 0, 1000))
sl = sun.light_component
sl.set_editor_property("intensity", 80371.0)            # MTSunSky SunLight
sl.set_editor_property("atmosphere_sun_light", True)
sl.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
sky = eas.spawn_actor_from_class(unreal.SkyAtmosphere, V(0, 0, 0)).get_component_by_class(unreal.SkyAtmosphereComponent)
skyl = eas.spawn_actor_from_class(unreal.SkyLight, V(0, 0, 500)).light_component
skyl.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
skyl.set_editor_property("real_time_capture", False)   # the real-time capture skips scene-capture views (ReflectionEnvironmentRealTimeCapture.cpp:309), and offscreen there is no other view
skyl.set_editor_property("cubemap_resolution", 32)        # MTSunSky SkyLight
fog = eas.spawn_actor_from_class(unreal.ExponentialHeightFog, V(0, 0, 0)).component
fog.set_editor_property("start_distance", 10000)          # Jeju (build.bat notes): 0.02 / 0.75 / 100 m
fog.set_editor_property("fog_height_falloff", 0.75)
ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, V(0, 0, 0))
ppv.set_editor_property("unbound", True)
mi = unreal.load_asset("/Game/CrispSky/MI_CrispSharpen")

# a game-like car paint on one convertible, so reflections have something to show
paint = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_LabPaint", "/Game/Lab", unreal.Material,
                                                                  unreal.MaterialFactoryNew())
c = mel.create_material_expression(paint, unreal.MaterialExpressionConstant3Vector, -300, 0)
c.set_editor_property("constant", unreal.LinearColor(0.35, 0.02, 0.02, 1))
mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
for prop, val, y in ((unreal.MaterialProperty.MP_ROUGHNESS, 0.18, 100), (unreal.MaterialProperty.MP_METALLIC, 0.3, 200)):
    k = mel.create_material_expression(paint, unreal.MaterialExpressionConstant, -300, y)
    k.set_editor_property("r", val)
    mel.connect_material_property(k, "", prop)
mel.recompile_material(paint)
for a in eas.get_all_level_actors():
    if isinstance(a, unreal.SkeletalMeshActor) and (round(a.get_actor_location().x), round(a.get_actor_location().y)) == (3030, -4220):
        comp = a.skeletal_mesh_component
        for i in range(comp.get_num_materials()):
            comp.set_material(i, paint)

W, H = job.get("res", [1280, 720])
rt = unreal.RenderingLibrary.create_render_target2d(world, W, H, unreal.TextureRenderTargetFormat.RTF_RGBA8)
cap = eas.spawn_actor_from_class(unreal.SceneCapture2D, V(0, 0, 300))
cc = cap.capture_component2d
cc.set_editor_property("texture_target", rt)
cc.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
cc.set_editor_property("always_persist_rendering_state", True)
cc.set_editor_property("capture_every_frame", False)

BASE = job["base"]
shots = [(v, t, w) for v in job["variants"] for t in job["times"] for w in job["views"]]


def apply(v, t, w):
    pp = unreal.PostProcessSettings()
    for k, val in {**BASE["pp"], **v.get("pp", {})}.items():
        if k in ("ColorSaturation", "ColorContrast"):
            val = unreal.Vector4(val, val, val, 1)
        setp(pp, k, val)
        pp.set_editor_property("override_" + snake(k), True)
    mis = {**BASE["mi"], **v.get("mi", {})}
    if mis.get("on", 1):
        pp.set_editor_property("weighted_blendables", unreal.WeightedBlendables([unreal.WeightedBlendable(1.0, mi)]))
        for k, val in mis.items():
            if k != "on":
                mel.set_material_instance_scalar_parameter_value(mi, k, val)
    ppv.set_editor_property("settings", pp)
    sky_defaults = {"AerialPespectiveViewDistanceScale": 1.0, "MieScatteringScale": 0.003996, "MieAnisotropy": 0.8,
                    "HeightFogContribution": 3.0}
    for k, val in {**sky_defaults, **BASE["sky"], **v.get("sky", {})}.items():
        setp(sky, k, val)
    for k, val in {**BASE["sun"], **v.get("sun", {})}.items():
        setp(sl, k, val)
    sun.set_actor_rotation(unreal.Rotator(0, t["sun"][0], t["sun"][1]), False)
    yaw = t["sun"][1] + 180 + w.get("sun_rel", 0) if "sun_rel" in w else w["rot"][1]
    cap.set_actor_location_and_rotation(V(*w["loc"]), unreal.Rotator(0, w["rot"][0], yaw), False, False)
    cc.set_editor_property("fov_angle", w.get("fov", 70))


state = {"i": 0, "t0": None}
SETTLE, CAPT = job.get("settle", 1.0), job.get("seconds", 3.0)   # real seconds: sky recapture, then exposure + Lumen + TAA


def tick(dt):
    if state["i"] >= len(shots):
        if state["t0"] != "done":
            unreal.log("SKYLAB done")
            unreal.SystemLibrary.quit_editor()
        state["t0"] = "done"
        return
    v, t, w = shots[state["i"]]
    now = time.time()
    if state["t0"] is None:
        apply(v, t, w)
        skyl.recapture_sky()
        state["t0"] = now
        return
    el = now - state["t0"]
    if el > SETTLE:
        cc.capture_scene()
    if el > SETTLE + CAPT:
        unreal.RenderingLibrary.export_render_target(world, rt, ROOT + "/Saved/shots", f"{v['name']}__{t['name']}__{w['name']}")
        state["i"] += 1
        state["t0"] = None


unreal.register_slate_post_tick_callback(tick)
