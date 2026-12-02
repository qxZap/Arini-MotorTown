"""SkyLab probe (10 Nov 2026): what is in the PolygonTown demo map, and can this editor render a shot offscreen?"""
import json, unreal

OUT = "D:/MTLiveMap/crisp_sky/SkyLab/Saved/lab"
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level("/Game/PolygonTown/Maps/Demonstration")
actors = eas.get_all_level_actors()
info = {"classes": {}, "light": []}
lo, hi = [1e9] * 3, [-1e9] * 3
for a in actors:
    c = a.get_class().get_name()
    info["classes"][c] = info["classes"].get(c, 0) + 1
    if c == "StaticMeshActor":
        o, e = a.get_actor_bounds(False)
        for i, v in enumerate((o.x, o.y, o.z)):
            lo[i] = min(lo[i], v); hi[i] = max(hi[i], v)
    if any(k in c for k in ("Light", "Sky", "Fog", "PostProcess", "Cloud", "Atmosphere")):
        l = a.get_actor_location()
        info["light"].append([a.get_name(), c, round(l.x), round(l.y), round(l.z)])
info["bounds"] = [lo, hi]
json.dump(info, open(OUT + "_probe.json", "w"), indent=1)

cap = eas.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 400),
                                 unreal.Rotator(0, -5, 0))
rt = unreal.RenderingLibrary.create_render_target2d(unreal.EditorLevelLibrary.get_editor_world(), 1280, 720,
                                                    unreal.TextureRenderTargetFormat.RTF_RGBA8)
cc = cap.capture_component2d
cc.set_editor_property("texture_target", rt)
cc.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
cc.set_editor_property("always_persist_rendering_state", True)
cc.set_editor_property("capture_every_frame", False)
cc.set_editor_property("fov_angle", 70)
frames = [0]


def tick(dt):
    frames[0] += 1
    if frames[0] % 2 == 0 and frames[0] < 400:
        cc.capture_scene()
    if frames[0] == 400:
        unreal.RenderingLibrary.export_render_target(unreal.EditorLevelLibrary.get_editor_world(), rt,
                                                     "D:/MTLiveMap/crisp_sky/SkyLab/Saved", "lab_probe_cap")
    if frames[0] == 420:
        unreal.log("SKYLAB probe done")
        unreal.SystemLibrary.quit_editor()


unreal.register_slate_post_tick_callback(tick)
