# runs w_level.py's logic on the RT_Preview scratch level with two stand-in rigs, never saving (the user's level is not opened)
import unreal
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); m = unreal.load_asset("/Game/DC/BoaterTown/SM_BT_OilRig")
for n, l in (("POI_OilRig", (595063.17, -1303067.32, -194)), ("Harbour_OilRig", (-362997, 1029637, -194))):
    a = sub.spawn_actor_from_object(m, unreal.Vector(*l), unreal.Rotator(0, 0, 0)); a.set_actor_label(n)
s = open("D:/MTLiveMap/dc_work/rig/r26/w_level.py", encoding="utf-8").read()
for a, b in (('assert level == "testeziarna", level', "pass"), ("shutil.copy2(umap, bak); assert os.path.getsize(bak) == os.path.getsize(umap)", "pass"), ('os.environ.get("RIG_DRY") == "1"', "True")):
    assert a in s, a; s = s.replace(a, b)
exec(s); exec(s)      # twice: the second run must replace, not add
