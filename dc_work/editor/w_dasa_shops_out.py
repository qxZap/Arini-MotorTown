# Level worker, 29 Dec 2026 (user: "inside the DASA harbor, we have 2 shops ... Drop it"): the dive shop and the boat shop at Dasa leave
# /Game/testeziarna. The pair in Agigea stays. Only these five actors, each where the 29 Dec export has it (game cm); anything else = stop.
#   MSYS_NO_PATHCONV=1 python dc_work/editor/ue_level_worker.py dc_work/editor/w_dasa_shops_out.py     (dc_work/map29b_go.sh does it, backup first)
import unreal


def _run():
    OFF = (-512003.0, 123148.0)
    GONE = {"DiveShop_Dasa_Building": (-821451, 1176189), "DiveShop_Dasa_Mannequins": (-821451, 1176189), "BTDiveShop_Dasa": (-820859, 1176080),
            "BoatShop_Dasa_Building": (-822003, 1177366), "BTBoatShop_Dasa": (-821359, 1177243)}
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    hits = {}
    for a in sub.get_all_level_actors():
        n = a.get_actor_label()
        if n in GONE:
            p = a.get_actor_location()
            assert n not in hits and abs(p.x + OFF[0] - GONE[n][0]) < 200 and abs(p.y + OFF[1] - GONE[n][1]) < 200, f"{n} moved or doubled: {p}"
            hits[n] = a
    assert set(hits) == set(GONE), f"missing: {set(GONE) - set(hits)}"
    for a in hits.values():
        assert sub.destroy_actor(a)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    ok = unreal.EditorLoadingAndSavingUtils.save_map(world, "/Game/testeziarna")
    print(f"DASASHOPS removed={len(hits)} saved={ok}")


_run()
del _run
