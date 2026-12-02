import json, unreal
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level("/Game/PolygonTown/Maps/Demonstration")
out = []
for a in eas.get_all_level_actors():
    n = ""
    if isinstance(a, unreal.StaticMeshActor):
        m = a.static_mesh_component.static_mesh
        n = m.get_name() if m else ""
    elif isinstance(a, unreal.SkeletalMeshActor):
        m = a.skeletal_mesh_component.skeletal_mesh_asset
        n = m.get_name() if m else ""
    if any(k in n for k in ("Veh", "Road", "Water", "Window", "Glass", "Puddle")):
        l = a.get_actor_location(); r = a.get_actor_rotation()
        out.append([n, round(l.x), round(l.y), round(l.z), round(r.yaw)])
json.dump(out, open("D:/MTLiveMap/crisp_sky/SkyLab/Saved/lab_find.json", "w"))
unreal.SystemLibrary.quit_editor()
