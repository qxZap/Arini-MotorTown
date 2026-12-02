"""SkyLab step 2 (10 Nov 2026): render job.json in -game mode on /Game/Lab/LabMap (see build_map.py).
  UnrealEditor SkyLab.uproject /Game/Lab/LabMap -game -RenderOffscreen -ResX=1280 -ResY=720 -windowed
      "-ExecCmds=py D:/MTLiveMap/crisp_sky/SkyLab/Scripts/shoot.py"
Shots: Saved/shots/<variant>__<time>__<view>.png. Property names are the engine's own, as in crisp_sky/build.py."""
import glob, json, os, re, shutil, time, unreal

ROOT = "D:/MTLiveMap/crisp_sky/SkyLab"
SHOTS = ROOT + "/Saved/shots"
job = json.load(open(os.environ.get("SKYLAB_JOB", ROOT + "/job.json")))
mel = unreal.MaterialEditingLibrary
GS = unreal.GameplayStatics
mi = unreal.load_asset("/Game/CrispSky/MI_CrispSharpen")
S = {"world": None}


def world():
    if S["world"] is None:
        m = os.environ.get("SKYLAB_MAP", "/Game/Lab/LabMap")
        S["world"] = unreal.find_object(None, m + "." + m.split("/")[-1])
    return S["world"]


def tagged(t):
    return GS.get_all_actors_with_tag(world(), t)[0]


def snake(n):
    return re.sub(r"(?<!^)(?=[A-Z])", "_", n).lower()


def setp(obj, name, v):
    if isinstance(v, str) and "." in v:                    # enums as 'EnumType.VALUE'
        t, val = v.split(".")
        v = getattr(getattr(unreal, t), val)
    obj.set_editor_property(snake(name), v)


BASE = job["base"]
shots = [(v, t, w) for v in job["variants"] for t in job["times"] for w in job["views"]]


def apply(v, t, w):
    pp = unreal.PostProcessSettings()
    for k, val in {**BASE["pp"], **v.get("pp", {})}.items():
        if k in ("ColorSaturation", "ColorContrast", "ColorGamma", "ColorGain", "ColorOffset"):
            val = unreal.Vector4(val, val, val, 1) if not isinstance(val, list) else unreal.Vector4(*val)
        setp(pp, k, val)
        pp.set_editor_property("override_" + snake(k), True)
    mis = {**BASE["mi"], **v.get("mi", {})}
    if mis.get("asset"):   # a saved instance as is (debug: proves the blendable path without a MID)
        pp.set_editor_property("weighted_blendables", unreal.WeightedBlendables([unreal.WeightedBlendable(1.0, unreal.load_asset(mis["asset"]))]))
    elif mis.get("on", 1):   # saved per variant by mk_variant_mis.py
        mic = unreal.load_asset("/Game/Lab/MI_V_" + v["name"])
        pp.set_editor_property("weighted_blendables", unreal.WeightedBlendables([unreal.WeightedBlendable(1.0, mic)]))
    tagged("LabPP").set_editor_property("settings", pp)
    sky = tagged("LabSky").get_component_by_class(unreal.SkyAtmosphereComponent)
    for k, val in {"AerialPespectiveViewDistanceScale": 1.0, "MieScatteringScale": 0.003996, "MieAnisotropy": 0.8,
                   "HeightFogContribution": 3.0, **BASE["sky"], **v.get("sky", {})}.items():
        setp(sky, k, val)
    sun = tagged("LabSun")
    for k, val in {**BASE["sun"], **v.get("sun", {}), **w.get("sun_props", {})}.items():
        setp(sun.light_component, k, val)
    s = w.get("sun", t["sun"])   # a view may set its own sun and settle time: transitions (job_final5_ev.json)
    sun.set_actor_rotation(unreal.Rotator(0, s[0], s[1]), False)
    cam = tagged("LabCam")
    yaw = t["sun"][1] + 180 + w["sun_rel"] if "sun_rel" in w else w["rot"][1]
    cam.set_actor_location_and_rotation(unreal.Vector(*w["loc"]), unreal.Rotator(0, w["rot"][0], yaw), False, False)
    cam.camera_component.set_editor_property("field_of_view", w.get("fov", 70))
    GS.get_player_controller(world(), 0).set_view_target_with_blend(cam, 0.0)
    torch = GS.get_all_actors_with_tag(world(), "LabTorch")   # the game flashlight, held at the camera
    if torch:
        torch[0].set_actor_location_and_rotation(cam.get_actor_location(), cam.get_actor_rotation(), False, False)
        torch[0].spot_light_component.set_visibility(bool(w.get("torch")))
        torch[0].spot_light_component.set_intensity(float(v.get("torch_intensity", 5000.0)))   # 5000 = engine default = the game
        torch[0].spot_light_component.set_attenuation_radius(float(v.get("torch_radius", 1000.0)))   # IT_Flashlight: default 10 m
        unreal.log("SKYLAB torch %s at %s rot %s on=%s" % (w["name"], torch[0].get_actor_location(), torch[0].get_actor_rotation(), bool(w.get("torch"))))
    # local lights by the shore (add_lamps.py rig): job "lamps" = [{"type": point|spot, "loc", "rot"?, "cd", "radius",
    # "cone"?}], a variant can scale every radius with "lamp_radius" (a game lamp's reach vs. the mirror point)
    free = {"point": iter(range(4)), "spot": iter(range(4, 8))}
    used = set()
    for lp in (w["lamps"] if isinstance(w.get("lamps"), list) else job.get("lamps", []) if w.get("lamps", True) else []):   # a view may carry its own list
        i = next(free[lp.get("type", "point")])
        used.add(i)
        la, bu = tagged("LabLamp%d" % i), tagged("LabBulb%d" % i)
        r = lp.get("rot", [0, 0])
        la.set_actor_location_and_rotation(unreal.Vector(*lp["loc"]), unreal.Rotator(0, r[0], r[1]), False, False)
        bu.set_actor_location(unreal.Vector(*lp["loc"]), False, False)
        lc = la.get_component_by_class(unreal.LocalLightComponent)
        lc.set_intensity(float(lp.get("cd", 3000)))
        lc.set_attenuation_radius(float(lp.get("radius", 2000)) * v.get("lamp_radius", 1.0))
        if "cone" in lp:
            lc.set_outer_cone_angle(float(lp["cone"]))
            lc.set_inner_cone_angle(float(lp["cone"]) * 0.6)
        lc.set_visibility(True)
        bu.static_mesh_component.set_visibility(bool(lp.get("bulb", True)))
    for i in set(range(8)) - used:
        for t in ("LabLamp%d", "LabBulb%d"):
            for a in GS.get_all_actors_with_tag(world(), t % i):
                a.get_component_by_class(unreal.SceneComponent).set_visibility(False, True)
    ocean = GS.get_all_actors_with_tag(world(), "LabOcean")   # water material params: scalars, or [r,g,b,a] vectors
    if ocean:
        mid = ocean[0].get_water_body_component().get_water_material_instance()
        if "water0" not in S:
            S["water0"] = {}
        for k, val in {**S["water0"], **BASE.get("water", {}), **v.get("water", {})}.items():
            if isinstance(val, list):
                S["water0"].setdefault(k, list(mid.get_vector_parameter_value(k).to_tuple()))
                mid.set_vector_parameter_value(k, unreal.LinearColor(*val))
            else:
                S["water0"].setdefault(k, mid.get_scalar_parameter_value(k))
                mid.set_scalar_parameter_value(k, float(val))
        # variant "underwater": the water body's underwater post-process material (default the engine's = MT's copy),
        # "uw": its scalars through the body's MID
        wb = ocean[0].get_water_body_component()
        wb.set_underwater_post_process_material(unreal.load_asset(v.get("underwater", "/Water/Materials/PostProcessing/M_UnderWater_PostProcess_Volume")))
        uw = wb.get_underwater_post_process_material_instance()
        uw0 = S.setdefault("uw0", {})   # the MID survives a variant change: put back what earlier variants set
        for k, val in {**uw0, **v.get("uw", {})}.items():
            uw0.setdefault(k, uw.get_scalar_parameter_value(k))
            uw.set_scalar_parameter_value(k, float(val))
        unreal.log("SKYLAB underwater %s %s" % (uw.get_base_material().get_path_name(), v.get("uw", {})))
        unreal.log("SKYLAB water %s %s" % (v["name"], {k: (mid.get_vector_parameter_value(k).to_tuple() if isinstance(x, list) else mid.get_scalar_parameter_value(k)) for k, x in S["water0"].items()}))


SETTLE = job.get("seconds", 4.0)   # real seconds per shot: exposure, Lumen and TAA settle
st = {"i": -1, "t0": 0.0, "shot": None}
W, H = job.get("res", [1280, 720])
SCR = ROOT + "/Saved/Screenshots"


def newest():
    f = glob.glob(SCR + "/**/*.png", recursive=True)
    return max(f, key=os.path.getmtime) if f else None


def tick(dt):
    try:
        _tick()
    except Exception as e:
        unreal.log_error(f"SKYLAB failed: {e!r}")
        unreal.SystemLibrary.execute_console_command(world(), "quit")


def _tick():
    now = time.time()
    if world() is None:
        return
    if st["i"] == -1:                                     # first frames: let the map finish loading
        st["i"], st["t0"] = 0, now + job.get("warmup", 3)   # first run after a material change: shaders compile on demand
        os.makedirs(SHOTS, exist_ok=True)
        return
    if now < st["t0"]:
        return
    if st["shot"]:                                        # a HighResShot was asked for: move it once written
        f = newest()
        if f and f != st["before"] and os.path.getmtime(f) > st["asked"]:
            shutil.move(f, SHOTS + "/" + st["shot"] + ".png")
            st["shot"] = None
            st["i"] += 1
            st["t0"] = now
        elif now - st["asked"] > 20:
            unreal.log_warning("SKYLAB no screenshot for " + st["shot"])
            st["shot"] = None
            st["i"] += 1
        return
    if st["i"] >= len(shots):
        unreal.log("SKYLAB done")
        unreal.SystemLibrary.execute_console_command(world(), "quit")
        st["t0"] = now + 1e9
        return
    v, t, w = shots[st["i"]]
    if st.get("applied") != st["i"]:
        apply(v, t, w)
        st["applied"] = st["i"]
        st["t0"] = now + w.get("seconds", SETTLE)
        return
    st["before"], st["asked"] = newest(), now
    st["shot"] = f"{v['name']}__{t['name']}__{w['name']}"
    unreal.SystemLibrary.execute_console_command(world(), job.get("shotcmd", f"HighResShot {W}x{H}"))


unreal.register_slate_post_tick_callback(tick)
