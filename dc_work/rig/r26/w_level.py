# Level worker, 26 Dec 2026: the oil rig's life mesh and its real floodlights at BOTH rigs of the user's level. Backs the .umap up first,
# adds only (nothing of the user's is moved), follows each rig's own transform, and replaces its own actors when run again.
#   MSYS_NO_PATHCONV=1 UE_LEVEL_WORKER_LEVEL=/Game/testeziarna UE_LEVEL_WORKER_TIMEOUT=1500 python dc_work/editor/ue_level_worker.py dc_work/rig/r26/w_level.py
# (the worker ends with "the level file changed while this ran": that is this script's own save.)
import json, os, shutil, time, unreal
def run():
    here = "D:/MTLiveMap/dc_work/rig/r26"; sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    umap = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()) + "testeziarna.umap"
    level = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_name(); assert level == "testeziarna", level
    life, lamp = (unreal.load_asset(p) for p in ("/Game/DC/BoaterTown/Rig/SM_BT_RigLife", "/Game/DC/Actors/LampFlood")); assert life and lamp
    lamps = json.load(open(f"{here}/rig_life.json"))["lamps"]; acts = sub.get_all_level_actors(); rigs = {}
    for a in acts:
        c = a.static_mesh_component if isinstance(a, unreal.StaticMeshActor) else None
        if c and c.static_mesh and c.static_mesh.get_name() == "SM_BT_OilRig": rigs[a.get_actor_label()] = a
    assert sorted(rigs) == ["Harbour_OilRig", "POI_OilRig"], sorted(rigs)
    bak = f"D:/MTLiveMap/dc_work/editor/handedit_backup/testeziarna.umap.bak_2026-12-26_rig_{time.strftime('%H%M%S')}"
    os.makedirs(os.path.dirname(bak), exist_ok=True); shutil.copy2(umap, bak); assert os.path.getsize(bak) == os.path.getsize(umap)
    own = lambda n: n.startswith(tuple(f"{r}_{k}" for r in rigs for k in ("Life", "Flood")))
    for a in acts:
        if own(a.get_actor_label()): sub.destroy_actor(a)
    n = 0
    for name, rig in rigs.items():
        T = rig.get_actor_transform()
        def put(mesh, label, loc, yaw):
            t = unreal.MathLibrary.compose_transforms(unreal.Transform(loc, unreal.Rotator(roll=0, pitch=0, yaw=yaw), unreal.Vector(1, 1, 1)), T)
            a = sub.spawn_actor_from_object(mesh, t.translation, t.rotation.rotator()); a.set_actor_label(label); a.set_folder_path("OilRig"); return a
        put(life, f"{name}_Life", unreal.Vector(0, 0, 0), 0.0); n += 1
        for i, l in enumerate(lamps): put(lamp, f"{name}_Flood_{i:02d}", unreal.Vector(l["x"], l["y"], l["z"]), l["yaw"]); n += 1
    if os.environ.get("RIG_DRY") == "1": unreal.log_warning(f"RIGLEVEL dry run: {n} actors placed, NOT saved: " + str([(a.get_actor_label(), str(a.get_actor_location()), round(a.get_actor_rotation().yaw, 1)) for a in sub.get_all_level_actors() if own(a.get_actor_label())])); return
    ok = unreal.EditorLevelLibrary.save_current_level(); assert ok, "not saved"
    unreal.log_warning(f"RIGLEVEL saved: {n} actors added at {len(rigs)} rigs, backup {bak}")
run()
