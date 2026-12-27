"""Renders of the storm in the scratch project's own map (the engine's real ocean, Motor Town's sun / sky / post process).
job_storm.json: {"res", "warmup", "shots": [{"name", "cam": [x, y, z m from the storm's middle], "look": [pitch, yaw], "sun": [pitch, yaw],
"inside": 0..1, "strike": [x, y, seed, power], "bolt", "wind": [x, y], "fov", "rain", "hide", "seconds"}]}. Out: Saved/storm/<name>.png"""
import glob, json, math, os, shutil, time, unreal
ROOT = "D:/MTLiveMap/crisp_sky/SkyLab"; OUT = ROOT + "/Saved/storm"
job = json.load(open("D:/MTLiveMap/dc_work/weather/ue/" + os.environ.get("STORM_JOB", "job_storm3.json")))
base = json.load(open(ROOT + "/job_final5_surf3.json"))["base"]
GS, V = unreal.GameplayStatics, unreal.Vector
S = {}
def world():
    S.setdefault("w", None)
    if not S["w"]: S["w"] = unreal.find_object(None, "/Game/StormLab/StormMap.StormMap")
    return S["w"]
def tag(t): return GS.get_all_actors_with_tag(world(), t)[0]
def snake(n):
    import re; return re.sub(r"(?<!^)(?=[A-Z])", "_", n).lower()
def apply(s):
    ins = s.get("inside", 0.0); sun = s.get("sun", [-38, 200]); k = 1 - 0.75 * ins
    if "mid" not in S:
        S["mid"] = {t: tag(t).static_mesh_component.create_dynamic_material_instance(0) for t in ("StormBox", "RainBox")}
        S["z"] = tag("LabOcean").get_actor_location().z
    z0 = S["z"]
    pp = unreal.PostProcessSettings()
    vals = dict(base["pp"]); vals["AutoExposureBias"] = -0.85 * ins + s.get("bias", 0); sat = 0.9 * (1 - 0.28 * ins)
    vals["ColorSaturation"] = unreal.Vector4(sat, sat, sat, 1); vals["WhiteTemp"] = 6300 + 250 * ins
    for n, v in vals.items(): pp.set_editor_property(snake(n), v); pp.set_editor_property("override_" + snake(n), True)
    if s.get("stars", 1): pp.set_editor_property("weighted_blendables", unreal.WeightedBlendables([unreal.WeightedBlendable(1.0, unreal.load_asset("/Game/CrispSky/MI_CrispSharpen"))]))
    tag("LabPP").set_editor_property("settings", pp)
    su = tag("LabSun"); su.set_actor_rotation(unreal.Rotator(0, sun[0], sun[1]), False)
    night = sun[0] > 3
    su.light_component.set_intensity(80371.0 * k)
    sky = tag("LabSky").get_component_by_class(unreal.SkyAtmosphereComponent)
    for n, v in base["sky"].items(): sky.set_editor_property(snake(n), v)
    sky.set_sky_luminance_factor(unreal.LinearColor(*[(1 / k) * (1 - 0.45 * ins)] * 3, 1) if not night else unreal.LinearColor(1, 1, 1, 1))
    tag("LabSkyLight").light_component.set_intensity(1 - 0.35 * ins)
    fog = tag("LabFog").component; fog.set_editor_property("fog_density", 0.02); fog.set_editor_property("fog_height_falloff", 0.2)
    fog.set_second_fog_data(unreal.ExponentialHeightFogData(fog_density=0.0055 * ins, fog_height_falloff=0.03, fog_height_offset=0))
    c, h = s["cam"], s.get("heading", 0) * math.pi / 180
    box = tag("StormBox"); box.set_actor_scale3d(V(9400, 9400, 8000)); box.set_actor_location(V(0, 0, z0), False, False); box.set_actor_hidden_in_game(bool(s.get("hide")))
    b = S["mid"]["StormBox"]; w = s.get("wind", [0.75, 0.0]); st = s.get("strike", [0, 0, 1, 0])
    for n, v in dict(Storm=(math.cos(h), math.sin(h), 1900, s.get("life", 1)), Rain=(s.get("rainfall", 1), w[0], w[1], 0), Strike=st, Gain=(s.get("sungain", 1) * s.get("night", 1) / k, s.get("skygain", 1) * s.get("night", 1), 1 - ins, s.get("haze", 0.35)), Fog=(0.02, 0.2, -S['z'] / 100, 1), Far=s.get("far", [1, 0, 0.03, 0])).items():
        b.set_vector_parameter_value(n, unreal.LinearColor(*v))
    b.set_scalar_parameter_value("Bolt", s.get("bolt", 1)); b.set_scalar_parameter_value("Steps", s.get("steps", 40))
    r = S["mid"]["RainBox"]; rb = tag("RainBox"); rb.set_actor_hidden_in_game(s.get("rain", ins) <= 0)
    at = V(c[0] * 100, c[1] * 100, z0 + c[2] * 100); rb.set_actor_location(at, False, False)
    f = s.get("fall", [w[0] * 9, w[1] * 9, -9]); r.set_vector_parameter_value("Fall", unreal.LinearColor(*f, 0))
    r.set_scalar_parameter_value("Amount", s.get("rain", ins)); r.set_scalar_parameter_value("NearM", s.get("near", 0)); r.set_vector_parameter_value("Gain", unreal.LinearColor(1, 1, 1, 0))
    cam = tag("LabCam"); cam.set_actor_location_and_rotation(at, unreal.Rotator(0, *s["look"]), False, False); cam.camera_component.set_editor_property("field_of_view", s.get("fov", 80))
    GS.get_player_controller(world(), 0).set_view_target_with_blend(cam, 0.0)
    for x in job.get("cmd", []) + s.get("cmd", []): unreal.SystemLibrary.execute_console_command(world(), x)
st = {"i": 0, "t": 0, "ask": None, "on": -1}
W, H = job.get("res", [1280, 720]); SC = ROOT + "/Saved/Screenshots"; os.makedirs(OUT, exist_ok=True)
newest = lambda: max(glob.glob(SC + "/**/*.png", recursive=True), key=os.path.getmtime, default=None)
def tick(dt):
    try:
        now = time.time()
        if world() is None: return
        if not st["t"]: apply(job["shots"][0]); st["t"] = now + job.get("warmup", 25); return
        if now < st["t"]: return
        if st["ask"]:
            f = newest()
            if f and f != st["old"] and os.path.getmtime(f) > st["ask"]:
                shutil.move(f, OUT + "/" + job["shots"][st["i"]]["name"] + ".png"); st["ask"] = None; st["i"] += 1
            elif now - st["ask"] > 20: unreal.log_warning("STORM no shot"); st["ask"] = None; st["i"] += 1
            return
        if st["i"] >= len(job["shots"]):
            unreal.log("STORM done"); unreal.SystemLibrary.execute_console_command(world(), "quit"); st["t"] = now + 1e9; return
        s = job["shots"][st["i"]]
        if st["on"] != st["i"]: apply(s); st["on"] = st["i"]; st["t"] = now + s.get("seconds", 5); return
        if s.get("prof") and not s.get("done"): s["done"] = 1; unreal.SystemLibrary.execute_console_command(world(), "ProfileGPU"); st["t"] = now + 2; unreal.log("STORM prof " + s["name"]); return
        st["old"], st["ask"] = newest(), now
        unreal.SystemLibrary.execute_console_command(world(), f"HighResShot {W}x{H}")
    except Exception as e:
        import traceback; unreal.log_error("STORM failed " + traceback.format_exc()); unreal.SystemLibrary.execute_console_command(world(), "quit"); st["t"] = 1e18
unreal.register_slate_post_tick_callback(tick)
