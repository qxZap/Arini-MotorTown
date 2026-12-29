# Headless (ue_worker), 26 Dec 2026 (dealer27): a generated dealership (dealership.py, out/<id>) -> /Game/DC/Dealership, on its own masters.
# From dc_work/explore/w_import_shop.py: classic FBX importer, one flat instance per slot, collision = the mesh, slot boxes checked
# against Blender's (y flipped) so a mirrored import fails. Also makes the editor marker /Game/DC/Actors/DealerIcon (never ships).
#   python dc_work/editor/ue_worker.py -f dc_work/dealership/w_import_dealer.py        (another one: "ID='X'; exec(open(...).read())")
import unreal, json
at = unreal.AssetToolsHelpers.get_asset_tools()
lib = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
ID = globals().get("ID", "US")
H, D = "D:/MTLiveMap/dc_work/dealership/out/" + ID, "/Game/DC/Dealership"
DM = D + "/Materials"
INFO = json.load(open(f"{H}/dealer.json")); MATS = INFO["mats"]; MESHES = [m for m in INFO["meshes"] if globals().get("ONLY", "") in m]
LOD_AT = {"Building": (110, 300, 800), "Interior": (55, 140), "Lot": (90, 260)}          # metres where each farther version takes over


def material(name, translucent, tex=None):
    path = f"{DM}/{name}"
    m = unreal.load_asset(path) if lib.does_asset_exist(path) else at.create_asset(name, DM, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    def p(cls, pname, y, val):
        e = mel.create_material_expression(m, cls, -500, y); e.set_editor_property("parameter_name", pname)
        e.set_editor_property("default_value", val); return e
    col = p(unreal.MaterialExpressionVectorParameter, "Color", 0, unreal.LinearColor(0.8, 0.8, 0.8, 1))
    if tex:
        col = mel.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -500, 0)
        col.set_editor_property("parameter_name", "Print"); col.set_editor_property("texture", tex)
    assert mel.connect_material_property(col, "RGB" if tex else "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(p(unreal.MaterialExpressionScalarParameter, "Roughness", 200, 0.7), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(p(unreal.MaterialExpressionScalarParameter, "Metallic", 300, 0.0), "", unreal.MaterialProperty.MP_METALLIC)
    if translucent:
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
        m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE)
        mel.connect_material_property(p(unreal.MaterialExpressionScalarParameter, "Opacity", 400, 0.18), "", unreal.MaterialProperty.MP_OPACITY)
    else:
        mul = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -200, 500)
        assert mel.connect_material_expressions(col, "RGB" if tex else "", mul, "A")
        mel.connect_material_expressions(p(unreal.MaterialExpressionScalarParameter, "Emissive", 500, 0.0), "", mul, "B")
        mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    return m


def instance(slot, parent):
    v = MATS[slot]; name = f"MI_DLR_{ID}_" + slot[len("M_BT_"):]
    path = f"{DM}/{name}"
    mi = unreal.load_asset(path) if lib.does_asset_exist(path) else \
        at.create_asset(name, DM, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, parent)
    if parent != PRINT: mel.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(*v["c"], 1))
    mel.set_material_instance_scalar_parameter_value(mi, "Roughness", v["r"])
    mel.set_material_instance_scalar_parameter_value(mi, "Metallic", v["m"])
    if parent == PRINT: mel.set_material_instance_texture_parameter_value(mi, "Print", TEX[slot]); assert mel.get_material_instance_texture_parameter_value(mi, "Print") == TEX[slot]   # the setter returns False even when it worked
    if v["a"] < 1: mel.set_material_instance_scalar_parameter_value(mi, "Opacity", v["a"])
    else: mel.set_material_instance_scalar_parameter_value(mi, "Emissive", .35 if parent == PRINT else v["e"])
    lib.save_loaded_asset(mi, False)
    return mi


unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
TEX = {}                                                     # one picture per board (29 Dec 2026): slot M_BT_Print_<board> -> T_DLR_P_<ID>_<board>
for slot in [q for q in MATS if q.startswith("M_BT_Print_")]:
    n = f"T_DLR_P_{ID}_{slot[11:]}"; tk = unreal.AssetImportTask(); tk.filename = f"D:/MTLiveMap/dc_work/dealership/out/prints/{n}.png"; tk.destination_path = DM; tk.destination_name = n
    tk.automated = True; tk.replace_existing = True; tk.save = True; at.import_asset_tasks([tk]); TEX[slot] = unreal.load_asset(DM + "/" + n); assert TEX[slot], n
assert TEX, "no pictures in dealer.json"
FLAT, GLASS, PRINT = material("M_DLR_Flat", False), material("M_DLR_Glass", True), material("M_DLR_Print", False, next(iter(TEX.values())))
[lib.save_loaded_asset(q, False) for q in (FLAT, GLASS, PRINT)]
sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)


def pick(slot): return instance(slot, PRINT if slot in TEX else GLASS if MATS[slot]["a"] < 1 else FLAT)


def fbx(file, dest, name):
    if lib.does_asset_exist(f"{dest}/{name}"):   # fresh: a re-import keeps old slot names
        assert lib.delete_asset(f"{dest}/{name}"), "could not delete " + name
    ui = unreal.FbxImportUI(); ui.import_mesh = True; ui.import_materials = False; ui.import_textures = False
    ui.import_as_skeletal = False; ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    sd = ui.static_mesh_import_data
    sd.combine_meshes = True; sd.auto_generate_collision = False; sd.import_uniform_scale = 100.0   # metres in Blender, the FBX comes in 1 m = 1 uu
    sd.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    tk = unreal.AssetImportTask(); tk.filename = f"{H}/{file}.fbx"; tk.destination_path = dest; tk.destination_name = name
    tk.automated = True; tk.replace_existing = True; tk.save = False; tk.options = ui
    at.import_asset_tasks([tk])
    m = unreal.load_asset(f"{dest}/{name}"); assert m, name
    return m


for name in MESHES:
    m = fbx(name, D, name)
    sm = list(m.get_editor_property("static_materials"))
    slots = [str(s.material_slot_name) for s in sm]
    want = INFO["meshes"][name]["boxes"]
    assert sorted(slots) == sorted(want), f"{name}: slots {slots} vs FBX {sorted(want)}"
    for s in sm: s.material_interface = pick(str(s.material_slot_name))
    m.set_editor_property("static_materials", sm)
    sub.remove_collisions(m)
    bs = m.get_editor_property("body_setup")
    bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    worst = 0.0
    for sec in range(m.get_num_sections(0)):
        slot = slots[sub.get_lod_material_slot(m, 0, sec)]
        verts = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(m, 0, sec)[0]
        lo = [min(getattr(v, a) for v in verts) for a in "xyz"]; hi = [max(getattr(v, a) for v in verts) for a in "xyz"]
        (blo, bhi) = want[slot]
        # UE (x, y, z) = Blender (x, -y, z): the box's y range flips. Not mirrored = this holds; mirrored = lo/hi y match unflipped
        err = max(abs(lo[0] - blo[0]), abs(hi[0] - bhi[0]), abs(lo[1] + bhi[1]), abs(hi[1] + blo[1]), abs(lo[2] - blo[2]), abs(hi[2] - bhi[2]))
        worst = max(worst, err)
    assert worst < 1.0, f"{name}: slot boxes off by {worst:.1f} cm from Blender (x, -y, z) -- mirrored or moved"
    assert str(m.get_editor_property("body_setup").get_editor_property("collision_trace_flag")) == str(unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    # farther versions: the same mesh without its small pieces (own FBX each), on the same slots; the collision stays the near one's
    kind = name.rsplit("_", 1)[1]; bb = m.get_bounding_box(); rad = m.get_bounds().sphere_radius / 100; tris = [m.get_num_triangles(0)]
    for k in range(1, len(INFO["meshes"][name]["lod_tris"]) + 1):
        t = fbx(f"{name}_LOD{k}", D + "/Tmp", f"{name}_LOD{k}"); ts = list(t.get_editor_property("static_materials"))
        for q in ts: q.material_interface = pick(str(q.material_slot_name))
        t.set_editor_property("static_materials", ts)
        assert sub.set_lod_from_static_mesh(m, k, t, 0, True) == k, (name, k)
        want_mat = {str(q.material_interface.get_name()) for q in ts}; now = list(m.get_editor_property("static_materials")); got = {str(now[sub.get_lod_material_slot(m, k, x)].material_interface.get_name()) for x in range(m.get_num_sections(k))}
        assert got == want_mat, (name, k, got ^ want_mat); tris.append(m.get_num_triangles(k)); assert lib.delete_asset(f"{D}/Tmp/{name}_LOD{k}")
    assert len(m.get_editor_property("static_materials")) == len(slots), "a farther version brought new slots"
    sz = [1.0] + [min(.99, 1.78 * rad / d) for d in LOD_AT[kind]]; assert sub.set_lod_screen_sizes(m, sz) is not False
    assert m.get_num_lods() == len(sz) and [round(x, 2) for x in sub.get_lod_screen_sizes(m)] == [round(x, 2) for x in sz], sub.get_lod_screen_sizes(m)
    assert str(m.get_editor_property("body_setup").get_editor_property("collision_trace_flag")) == str(unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE) and m.get_editor_property("lod_for_collision") == 0
    lib.save_loaded_asset(m, False)
    unreal.log_warning(f"DEALERIMPORT {name} tris {tris} sizes {[round(x, 2) for x in sz]} slots {len(slots)} "
                       f"box-err {worst:.1f} cm bounds {bb.min} .. {bb.max}")

p = "/Game/DC/Actors/DealerIcon"
if not lib.does_asset_exist(p): assert lib.duplicate_asset("/Game/DC/Actors/EVCharger", p), p
assert lib.save_asset(p, only_if_is_dirty=False), p
CFG = json.load(open("D:/MTLiveMap/dc_work/dealership/dealership_bays" + ("" if ID == "US" else "_" + ID) + ".json", encoding="utf8")); made = []
for q in CFG["slots"] + CFG["outside"]:                                    # the editor arrows of the cars for sale
    v = q["vehicle"]; a = f"/Game/DC/Actors/Dealership_{v}"
    if v and not lib.does_asset_exist(a): assert lib.duplicate_asset("/Game/DC/Editor/SM_SpawnArrow", a), a; assert lib.save_asset(a, only_if_is_dirty=False), a; made.append(v)
    assert not v or lib.does_asset_exist(a), a
if lib.does_directory_exist(D + "/Tmp"): lib.delete_directory(D + "/Tmp") if not lib.list_assets(D + "/Tmp") else None
unreal.log_warning(f"DEALERIMPORT done {ID}, marker {p}, new car arrows {made}")
