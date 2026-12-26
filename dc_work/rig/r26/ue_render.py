# ue_level_worker (never saves): the rig with its life mesh, real materials, day + night stills and a night clip.
#   UE_LEVEL_WORKER_LEVEL=/Game/Racetrack/RT_Preview python dc_work/editor/ue_level_worker.py dc_work/rig/r26/ue_render.py      RIG_MODE = stills | all
import unreal, os, json, time
OUT = "D:/MTLiveMap/dc_work/rig/r26/ren"; J = json.load(open("D:/MTLiveMap/dc_work/rig/r26/rig_life.json"))
ELL = unreal.EditorLevelLibrary; RL = unreal.RenderingLibrary; V, R = unreal.Vector, unreal.Rotator
def main():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for a in ELL.get_all_level_actors():
        if not isinstance(a, (unreal.WorldSettings,)):
            try: a.set_actor_hidden_in_game(True); a.set_is_temporarily_hidden_in_editor(True)
            except Exception: pass
        c = a.get_component_by_class(unreal.LightComponentBase)
        if c: c.set_visibility(False)
        if a.get_component_by_class(unreal.SkyAtmosphereComponent) or a.get_component_by_class(unreal.ExponentialHeightFogComponent) or a.get_component_by_class(unreal.PostProcessComponent): a.destroy_actor()
    O = V(0, 0, 0)
    for n in ("SM_BT_OilRig", "Rig/SM_BT_RigLife"): ELL.spawn_actor_from_object(unreal.load_asset(f"/Game/DC/BoaterTown/{n}"), O, R(0, 0, 0))
    sea = ELL.spawn_actor_from_object(unreal.load_asset("/Engine/BasicShapes/Plane"), V(0, 0, 0), R(0, 0, 0)); sea.set_actor_scale3d(V(20000, 20000, 1))
    sea.static_mesh_component.set_material(0, unreal.load_asset("/Engine/EngineDebugMaterials/BlackUnlitMaterial"))
    fill = ELL.spawn_actor_from_class(unreal.DirectionalLight, V(0, 0, 9000), R(0, -25, -75)); fc = fill.light_component; fc.set_mobility(unreal.ComponentMobility.MOVABLE); fc.set_editor_property("atmosphere_sun_light", False); fc.set_cast_shadows(False)
    sun = ELL.spawn_actor_from_class(unreal.DirectionalLight, V(0, 0, 9000), R(0, -42, -20)); sc = sun.light_component; sc.set_mobility(unreal.ComponentMobility.MOVABLE); sc.set_editor_property("atmosphere_sun_light", True)
    sky = ELL.spawn_actor_from_class(unreal.SkyAtmosphere, V(0, 0, 0)); sl = ELL.spawn_actor_from_class(unreal.SkyLight, V(0, 0, 5000)); sl.light_component.set_mobility(unreal.ComponentMobility.MOVABLE); sl.light_component.set_editor_property("real_time_capture", True)
    spots = []
    for l in J["lamps"]:
        import math
        y = math.radians(l["yaw"]); s = ELL.spawn_actor_from_class(unreal.SpotLight, V(l["x"], l["y"], l["z"] + 360), R(0, -10, l["yaw"] + 90)); c = s.spot_light_component
        c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS); c.set_intensity(900); c.set_attenuation_radius(3000); c.set_outer_cone_angle(60); spots.append(c)
    cam = ELL.spawn_actor_from_class(unreal.SceneCapture2D, V(0, 0, 0)); cc = cam.capture_component2d; cc.set_editor_property("capture_every_frame", False); cc.set_editor_property("capture_on_movement", False)
    cc.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR); cc.set_editor_property("always_persist_rendering_state", True)
    rts = {k: RL.create_render_target2d(world, *k, unreal.TextureRenderTargetFormat.RTF_RGBA8) for k in ((1600, 900), (1280, 720))}
    def shot(name, eye, look, fov, ev, size=(1600, 900), warm=6):
        e, t = V(*eye), V(*look); cam.set_actor_location_and_rotation(e, unreal.MathLibrary.find_look_at_rotation(e, t), False, False); cc.set_editor_property("fov_angle", fov); cc.set_editor_property("texture_target", rts[size])
        pp = cc.get_editor_property("post_process_settings")
        for k, v in (("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL), ("auto_exposure_bias", ev), ("bloom_intensity", .8), ("auto_exposure_apply_physical_camera_exposure", False)): pp.set_editor_property("override_" + k, True); pp.set_editor_property(k, v)
        cc.set_editor_property("post_process_settings", pp)
        for _ in range(warm): cc.capture_scene(); yield
        RL.export_render_target(world, rts[size], OUT, name)
    VIEWS = {"over": ((-14500, 15500, 8200), (900, 0, 4700), 58), "heli": ((-10800, 7600, 8300), (-6400, 2300, 5300), 50), "hoist": ((-1900, 4600, 7000), (0, 300, 6500), 62), "crane": ((8200, 9500, 5600), (5900, 4200, 5100), 48),
             "flare": ((12500, 5200, 10400), (8600, 0, 10100), 45), "stair": ((-4300, 10200, 1700), (-1500, 5200, 2000), 55)}
    def day(on):
        sc.set_intensity(6.0 if on else 0.02); fc.set_intensity(2.0 if on else 0.3); fc.set_light_color(unreal.LinearColor(1, 1, 1, 1) if on else unreal.LinearColor(.55, .7, 1, 1)); sun.set_actor_rotation(R(0, -42 if on else 25, -20), False)
        for s in spots: s.set_visibility(not on)
    for _ in range(300): cc.capture_scene() if _ % 40 == 0 else None; yield
    for tag, on, ev in (("day", True, 0.0), ("night", False, 1.5)):
        day(on)
        for _ in range(60): yield
        for n, (e, t, f) in VIEWS.items(): yield from shot(f"{tag}_{n}.png", e, t, f, ev)
    t0 = time.time()
    for k in range(2): yield from shot(f"late_{k}.png", *VIEWS["hoist"], 1.5); yield from shot(f"latec_{k}.png", *VIEWS["crane"], 1.5)
    if os.environ.get("RIG_MODE") == "all":
        stamps = []
        for i, (v, on, step) in enumerate((("crane", True, .5), ("hoist", True, .45), ("flare", False, 0), ("over", False, .12))):
            day(on); nxt = time.time()
            for _ in range(60): yield
            for k in range(60):
                while time.time() < nxt: yield
                nxt = time.time() + step
                yield from shot(f"clip_{i * 60 + k:03d}.png", *VIEWS[v], 0.0 if on else 1.5, (1280, 720), 2 if k else 5); stamps.append(time.time() - t0)
        json.dump(stamps, open(OUT + "/stamps.json", "w"))
    unreal.log_warning("RIGRENDER done")
LEVELWORKER_STEPS = main()
