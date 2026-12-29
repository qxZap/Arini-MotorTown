"""w_import_wildlife.py (25 Dec 2026): the 7 animals of animals.py into /Game/DC/Wildlife, headless (ue_worker), for the
WildlifeLab_P pak -- nothing here is referenced by the island or Boater Town.

    blender -b -P dc_work/wildlife/animals.py -- fbx
    python dc_work/editor/ue_worker.py -f dc_work/wildlife/w_import_wildlife.py
    MSYS_NO_PATHCONV=1 python dc_work/editor/cook_dirs.py /Game/DC/Wildlife
    python dc_work/wildlife/pack_lab.py

Per species: SK_WL_<N> (skeletal mesh) + SK_WL_<N>_Skeleton + A_WL_<N>_Walk/_Run/_Idle on that skeleton. One material
M_WL_Animal (vertex colour, used with skeletal meshes, so it compiles for them at cook). classic FBX importer, Blender metres -> uniform scale 100 (as the suits). Each mesh's bounds are checked against animals.py's body length / shoulder height.
"""
import unreal, os
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")   # classic importer: own skeleton per mesh

SRC = r"D:/MTLiveMap/dc_work/wildlife/fbx"
DEST = "/Game/DC/Wildlife"
# name: (body length m, shoulder height m) from animals.SPECIES, for the bounds check
SPECIES = {"Wolf": (1.10, 0.78), "Fox": (0.62, 0.40), "Bear": (1.55, 1.05), "Deer": (1.20, 1.05), "Horse": (1.70, 1.55),
           "Tiger": (1.70, 0.95), "Boar": (1.10, 0.75)}
lib = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary


def material():
    path = f"{DEST}/M_WL_Animal"
    if lib.does_asset_exist(path): assert lib.delete_asset(path)
    m = at.create_asset("M_WL_Animal", DEST, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("used_with_skeletal_mesh", True)
    vc = mel.create_material_expression(m, unreal.MaterialExpressionVertexColor, -400, 0)
    rough = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 200); rough.set_editor_property("r", 0.85)
    pw = mel.create_material_expression(m, unreal.MaterialExpressionPower, -200, 0); pw.set_editor_property("const_exponent", 2.2)   # VertexColor has no pin called "RGB": that call failed silently and drew black. Stored colours are sRGB bytes, hence ^2.2
    assert mel.connect_material_expressions(vc, "", pw, "Base") and mel.connect_material_property(pw, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m); lib.save_loaded_asset(m)
    return m


def task(fbx, name, ui):
    t = unreal.AssetImportTask(); t.filename = os.path.join(SRC, fbx); t.destination_path = DEST; t.destination_name = name
    t.automated = True; t.replace_existing = True; t.save = True; t.options = ui
    at.import_asset_tasks([t])
    return [str(p) for p in t.get_editor_property("imported_object_paths")]


COATS = ("Chestnut", "Black", "Grey", "Palomino", "Pinto")   # models.COATS: the horse's other colours, on the horse's own skeleton


def dress(sk):
    """M_WL_Animal on every slot. A NEW SkeletalMaterial per slot: editing the structs of get_editor_property's list did not stick (25 Dec: slot None in game)"""
    old = sk.get_editor_property("materials")
    sk.set_editor_property("materials", [unreal.SkeletalMaterial(material_interface=mat, material_slot_name=o.get_editor_property("material_slot_name")) for o in old])
    got = [m.get_editor_property("material_interface") for m in sk.get_editor_property("materials")]
    assert got and all(g == mat for g in got), (sk.get_name(), got)
    lib.save_loaded_asset(sk)


mat = material()
for c in COATS:   # before their skeleton goes
    if lib.does_asset_exist(f"{DEST}/SK_WL_Horse_{c}"): assert lib.delete_asset(f"{DEST}/SK_WL_Horse_{c}"), c
for n, (L, H) in SPECIES.items():
    for k in [f"A_WL_{n}_{a}" for a in ("Walk", "Run", "Idle")] + [f"SK_WL_{n}", f"SK_WL_{n}_PhysicsAsset", f"SK_WL_{n}_Skeleton"]:   # skeleton last: an animation without one cannot be opened
        if lib.does_asset_exist(f"{DEST}/{k}"): assert lib.delete_asset(f"{DEST}/{k}"), k   # a reimport keeps its old skeleton
    ui = unreal.FbxImportUI(); ui.import_mesh = True; ui.import_as_skeletal = True; ui.import_animations = False
    ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH; ui.import_materials = False; ui.import_textures = False
    ui.create_physics_asset = False
    d = ui.skeletal_mesh_import_data
    d.set_editor_property("import_uniform_scale", 100.0)   # classic importer reads metres (Interchange applied the unit: 93 m wolf at 100)
    d.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)   # the default IGNORE drops them
    d.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    task(f"SK_WL_{n}.fbx", f"SK_WL_{n}", ui)
    sk = unreal.load_asset(f"{DEST}/SK_WL_{n}")
    assert sk, n
    skel = sk.get_editor_property("skeleton")
    assert skel and skel.get_name() == f"SK_WL_{n}_Skeleton", (n, skel)   # one skeleton per species
    dress(sk)
    b = sk.get_bounds(); e = b.box_extent; o = b.origin
    # length along X (+ head/tail beyond the body), height = top of the head/antlers; loose bounds, catches a 100x error
    assert 0.8 * L * 100 < 2 * e.x < 3.0 * L * 100 and 0.8 * H * 100 < o.z + e.z < 2.5 * H * 100, (n, e, o)
    for a in ("Walk", "Run", "Idle"):
        ua = unreal.FbxImportUI(); ua.import_mesh = False; ua.import_animations = True; ua.skeleton = skel
        ua.mesh_type_to_import = unreal.FBXImportType.FBXIT_ANIMATION; ua.import_materials = False; ua.import_textures = False
        ad = ua.anim_sequence_import_data
        ad.set_editor_property("import_uniform_scale", 100.0)   # classic importer reads metres (Interchange applied the unit: 93 m wolf at 100)
        ad.set_editor_property("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
        got = task(f"A_WL_{n}_{a}.fbx", f"A_WL_{n}_{a}", ua)
        seqs = [p for p in got if isinstance(unreal.load_asset(p.split(".")[0]), unreal.AnimSequence)]
        assert len(seqs) == 1, (n, a, got)
        want = f"{DEST}/A_WL_{n}_{a}"
        if seqs[0].split(".")[0] != want: assert lib.rename_asset(seqs[0].split(".")[0], want), (seqs[0], want)
        seq = unreal.load_asset(want)
        assert seq.get_editor_property("skeleton") == skel, (n, a)
        seq.set_editor_property("enable_root_motion", False)
        lib.save_loaded_asset(seq)
        T = seq.get_play_length()
        assert 0.3 < T < 3.5, (n, a, T)   # animals.py: walk/run 0.4-1.3 s, idle 3 s
        print(f"WILDLIFE {n} {a}: {T:.2f} s")
    for c in COATS if n == "Horse" else ():
        ui.skeleton = skel; task(f"SK_WL_Horse_{c}.fbx", f"SK_WL_Horse_{c}", ui)
        sc = unreal.load_asset(f"{DEST}/SK_WL_Horse_{c}"); assert sc and sc.get_editor_property("skeleton") == skel, c
        dress(sc)
    print(f"WILDLIFE {n}: mesh {2 * e.x:.0f} x {2 * e.y:.0f} cm, top {o.z + e.z:.0f} cm, skeleton {skel.get_name()}")
left = sorted(str(p) for p in lib.list_assets(DEST, recursive=True))
print("WILDLIFE assets:", len(left)); [print("  ", p) for p in left]
