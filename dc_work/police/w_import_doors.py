# Headless (ue_worker), 29 Dec 2026: door_leaves.py's glazed police doors -> /Game/DC/Police/SM_POL_Door_01, 02, 03, 06 (they ship), and the PolDoor_ editor markers with the same glass.
# Slot Police = the game's own police material: a stand-in at the game's path in the editor project, never cooked (cook the four meshes one by one, not the folder it lies in). Slot Glass = the station's window glass.
#   python dc_work/editor/ue_worker.py -f dc_work/police/w_import_doors.py
import unreal, json
ROOT = "D:/MTLiveMap/dc_work/"; src = open(ROOT + "dealership/w_import_dealer.py", encoding="utf8").read(); a = src.index("def fbx("); src = src[a:src.index("for name in MESHES:")]
at = unreal.AssetToolsHelpers.get_asset_tools(); lib = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary; sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem); H = ROOT + "police/out/leaves"
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false"); exec(src)
GD, GN = "/Game/Models/PolygonPoliceStation/Materials/Alts", "MI_PolygonPoliceStation_01_A"; VIEW = unreal.load_asset("/Game/DC/Editor/Police/M_POL_View"); GLASS = unreal.load_asset("/Game/DC/Police/Materials/MI_POL_Glass"); assert VIEW and GLASS
if not lib.does_asset_exist(f"{GD}/{GN}"): at.create_asset(GN, GD, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
POL = unreal.load_asset(f"{GD}/{GN}"); mel.set_material_instance_parent(POL, VIEW); lib.save_loaded_asset(POL, False); INFO = json.load(open(H + "/leaves.json"))
for n, q in INFO.items():
    m = fbx(n, "/Game/DC/Police", n); ms = list(m.get_editor_property("static_materials")); names = [str(s.material_slot_name) for s in ms]; assert sorted(names) == ["Glass", "Police"], names
    for s in ms: s.material_interface = GLASS if str(s.material_slot_name) == "Glass" else POL
    m.set_editor_property("static_materials", ms); bb = m.get_bounding_box(); g = max(max(abs(getattr(bb.min, k) - q["lo"][i]), abs(getattr(bb.max, k) - q["hi"][i])) for i, k in enumerate("xyz")); assert g < .5, (n, g, bb)
    assert m.get_num_triangles(0) >= q["tris"] - 4, (n, m.get_num_triangles(0), q["tris"])
    for sec in range(m.get_num_sections(0)):                      # the glass section is the glass: thin, inside the leaf
        v = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(m, 0, sec)[0]; ys = [p.y for p in v]; thin = max(ys) - min(ys) < 1.5; assert thin == (names[sub.get_lod_material_slot(m, 0, sec)] == "Glass"), (n, sec)
    # one solid box over the whole leaf, nothing else: what F and the body meet
    bs = m.get_editor_property("body_setup"); assert (sub.get_convex_collision_count(m), sub.get_simple_collision_count(m)) == (1, 0), (n, sub.get_convex_collision_count(m), sub.get_simple_collision_count(m))
    bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_DEFAULT); lib.save_loaded_asset(m, False); unreal.log_warning(f"POLDOORS {n} tris {m.get_num_triangles(0)} box-err {g:.2f} cm, 1 solid box")
for n in INFO:                                                    # the editor markers show the same leaf; a level that is open in the user's editor locks them: then only the picture in the editor is old
    for w in ("CW", "CCW"):
        p = f"/Game/DC/Actors/PolDoor_{n[-2:]}_{w}"
        if lib.does_asset_exist(p) and not lib.delete_asset(p): unreal.log_warning(f"POLDOORS marker {p} is in use, left as it was"); continue
        assert lib.duplicate_asset(f"/Game/DC/Police/{n}", p), p; lib.save_asset(p, only_if_is_dirty=False)
unreal.log_warning("POLDOORS done")
