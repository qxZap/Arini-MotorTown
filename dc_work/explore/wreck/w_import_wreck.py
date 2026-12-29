# w_import_wreck (ue_worker, 27 Dec 2026): export.py's FBX + sounds.py's WAVs -> /Game/DC/Explore/Wreck (a copy of sites/w_import_sites.py with its own materials).
#   python dc_work/editor/ue_worker.py -f dc_work/explore/wreck/w_import_wreck.py        (ONLY=['Upper'] first: only those meshes)
import json, os, glob
import unreal
lib = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); mel = unreal.MaterialEditingLibrary; MP = unreal.MaterialProperty
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
S = r"D:/MTLiveMap/dc_work/explore/wreck/" + globals().get("WORK", "work"); D = "/Game/DC/Explore/Wreck"; man = json.load(open(S + "/fbx/manifest.json")); nocol = set(json.load(open(S + "/nocol.json"))); ONLY = globals().get("ONLY")
if ONLY: man = {n: v for n, v in man.items() if n.rsplit("_", 1)[1] in ONLY}
def K(E, v): c = E("Constant", -500, 200); c.set_editor_property("r", v); return c
def fresh(name, cls, fac):
    p = f"{D}/{name}"; m = unreal.load_asset(p) if lib.does_asset_exist(p) else at.create_asset(name, D, cls, fac); return m
def tex(name, src):
    p = f"{D}/{name}"
    if not lib.does_asset_exist(p): lib.duplicate_asset("/Game/StarterContent/Textures/" + src, p)
    t = unreal.load_asset(p); t.set_editor_property("max_texture_size", 1024); lib.save_loaded_asset(t); return t
def con(a, o, b, i): assert mel.connect_material_expressions(a, o, b, i), (a.get_name(), b.get_name(), i)
def lit(name, normal, size, strength, rough, ao=1.):   # ao: how much of the sky's light the inside gets (first game test: it came through the hill and made the rock blue)
    m = fresh(name, unreal.Material, unreal.MaterialFactoryNew()); mel.delete_all_material_expressions(m); E = lambda c, x, y: mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + c), x, y)
    vc = E("VertexColor", -900, 0); nz = E("Noise", -900, 200); [nz.set_editor_property(k, v) for k, v in (("scale", .012), ("levels", 3), ("output_min", .72), ("output_max", 1.18))]; mu = E("Multiply", -600, 0); con(vc, "", mu, "A"); con(nz, "", mu, "B"); mel.connect_material_property(mu, "", MP.MP_BASE_COLOR)
    to = E("TextureObject", -1200, 500); to.set_editor_property("texture", normal); to.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL); sz = E("Constant", -1200, 650); sz.set_editor_property("r", size); w = E("MaterialFunctionCall", -900, 500); w.set_editor_property("material_function", unreal.load_asset("/Engine/Functions/Engine_MaterialFunctions01/Texturing/WorldAlignedNormal")); con(to, "", w, "TextureObject"); con(sz, "", w, "TextureSize")
    vn = E("VertexNormalWS", -900, 700); lp = E("LinearInterpolate", -600, 600); lp.set_editor_property("const_alpha", strength); con(vn, "", lp, "A"); con(w, "XYZ Texture", lp, "B"); no = E("Normalize", -450, 600); con(lp, "", no, ""); mel.connect_material_property(no, "", MP.MP_NORMAL); m.set_editor_property("tangent_space_normal", False)
    if ao < 1: mel.connect_material_property(K(E, ao), "", MP.MP_AMBIENT_OCCLUSION)
    r = E("Constant", -600, 300); r.set_editor_property("r", rough); mel.connect_material_property(r, "", MP.MP_ROUGHNESS); sp = E("Constant", -600, 380); sp.set_editor_property("r", .25); mel.connect_material_property(sp, "", MP.MP_SPECULAR); m.set_editor_property("two_sided", name == "M_EX_SiteRock"); mel.recompile_material(m); lib.save_loaded_asset(m); return m   # (the rock faces the hollow: from the sun's side it must cast its shadow too)
def flat(name, rough, colour=None, glow=0., spec=.25):   # the piece's own colour (or one colour), glow = how much of it shines by itself
    m = fresh(name, unreal.Material, unreal.MaterialFactoryNew()); mel.delete_all_material_expressions(m); E = lambda c, x, y: mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + c), x, y)
    if colour: c = E("Constant3Vector", -500, 0); c.set_editor_property("constant", unreal.LinearColor(*colour, 1))
    else: c = E("VertexColor", -500, 0)
    mel.connect_material_property(c, "", MP.MP_BASE_COLOR)
    for v, p in ((rough, MP.MP_ROUGHNESS), (spec, MP.MP_SPECULAR)): k = E("Constant", -300, 200); k.set_editor_property("r", v); mel.connect_material_property(k, "", p)
    if glow: mu = E("Multiply", -300, 0); mu.set_editor_property("const_b", glow); con(c, "", mu, "A"); mel.connect_material_property(mu, "", MP.MP_EMISSIVE_COLOR)
    mel.recompile_material(m); lib.save_loaded_asset(m); return m
M = dict(Kit=lit("M_EX_WreckIn", tex("T_EX_WreckN", "T_Metal_Rust_N"), 120., .35, .72, .06), Ext=lit("M_EX_WreckOut", tex("T_EX_WreckN", "T_Metal_Rust_N"), 120., .35, .75), Hull=lit("M_EX_WreckHull", tex("T_EX_WreckN", "T_Metal_Rust_N"), 260., .3, .75))
if not lib.does_asset_exist(D + "/M_EX_WreckWater"): lib.duplicate_asset("/Game/DC/Explore/Sites/M_EX_SiteWater", D + "/M_EX_WreckWater")
M["Water"] = unreal.load_asset(D + "/M_EX_WreckWater")
for q in M.values(): q.set_editor_property("used_with_instanced_static_meshes", True); mel.recompile_material(q); lib.save_loaded_asset(q)
for p in [] if ONLY else sorted(glob.glob(S + "/wav/*.wav")):
    n = os.path.basename(p)[:-4]; t = unreal.AssetImportTask(); t.filename = p; t.destination_path = D; t.destination_name = n; t.automated = True; t.replace_existing = True; t.save = False; at.import_asset_tasks([t]); w = unreal.load_asset(f"{D}/{n}"); assert w, n; w.set_editor_property("looping", n in ("S_EX_Generator", "S_EX_ShipHum")); lib.save_loaded_asset(w)
bad = []
for n, info in man.items():
    p = f"{D}/{n}"
    if lib.does_asset_exist(p): lib.delete_asset(p)
    t = unreal.AssetImportTask(); t.filename = f"{S}/fbx/{n}.fbx"; t.destination_path = D; t.destination_name = n; t.automated = True; t.replace_existing = True; t.save = False
    ui = unreal.FbxImportUI(); ui.import_mesh = True; ui.import_as_skeletal = False; ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH; ui.import_materials = False; ui.import_textures = False; sd = ui.static_mesh_import_data
    for k, v in (("combine_meshes", True), ("auto_generate_collision", False), ("import_uniform_scale", 1.), ("generate_lightmap_u_vs", False), ("remove_degenerates", False), ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS), ("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)): sd.set_editor_property(k, v)
    t.options = ui; at.import_asset_tasks([t]); m = unreal.load_asset(p); assert m, p
    ns = m.get_editor_property("nanite_settings"); ns.enabled = False; m.set_editor_property("nanite_settings", ns)
    ss = unreal.get_default_object(unreal.StaticMeshEditorSubsystem); bs = ss.get_lod_build_settings(m, 0); bs.set_editor_property("distance_field_resolution_scale", 1. if n.endswith("Hull") else 0.); bs.set_editor_property("remove_degenerates", False); ss.set_lod_build_settings(m, 0, bs)
    b = m.get_editor_property("body_setup"); b.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_DEFAULT if n in nocol else unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE); b.set_editor_property("double_sided_geometry", True)
    slots = [str(q.get_editor_property("material_slot_name")) for q in m.get_editor_property("static_materials")]; [m.set_material(i, M[s.split(".")[0]]) for i, s in enumerate(slots)]
    x = m.get_bounding_box(); got = [x.min.x, x.min.y, x.min.z, x.max.x, x.max.y, x.max.z]; want = info["lo"] + info["hi"]; tris = m.get_num_triangles(0) if hasattr(m, "get_num_triangles") else info["tris"]
    if max(abs(a - c) for a, c in zip(got, want)) > max(2, .002 * max(map(abs, want))) or abs(tris - info["tris"]) > 10 or sorted(slots) != sorted(info["slots"]): bad.append((n, [round(v) for v in got], want, tris, info["tris"], slots))
    lib.save_loaded_asset(m)
print("WRECK", len(man), "imported,", len(bad), "wrong", bad[:5]); assert not bad
