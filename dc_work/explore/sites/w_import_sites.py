# w_import_sites (ue_worker, 27 Dec 2026): export_sites.py's FBX -> /Game/DC/Explore/Sites, its four materials, two texture copies.
#   python dc_work/editor/ue_worker.py -f dc_work/explore/sites/w_import_sites.py
# Collision = the mesh itself, both sides (a cave wall must stop you from inside whatever way its faces look); no distance fields but for the hills.
import json, os
import unreal
lib = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); mel = unreal.MaterialEditingLibrary; MP = unreal.MaterialProperty
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
TUN = globals().get("TUN")   # "TUN='tun'; exec(...)": the mountain tunnels; 'pool': the doors and insides. Both use the mines' materials
S = r"D:/MTLiveMap/dc_work/explore/sites/work" + ("/" + TUN if TUN else ""); D0 = "/Game/DC/Explore/Sites"; D = {"tun": "/Game/DC/Explore/Tunnels", "pool": "/Game/DC/Explore/Pool", "rock": "/Game/DC/Explore/Rock"}.get(TUN, D0); man = json.load(open(S + "/fbx/manifest.json")); nocol = set(json.load(open(S + "/gen/nocol.json")))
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
def plain(name, glow):
    m = fresh(name, unreal.Material, unreal.MaterialFactoryNew()); mel.delete_all_material_expressions(m); E = lambda c, x, y: mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + c), x, y)
    if glow: m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT); vc = E("VertexColor", -500, 0); mel.connect_material_property(vc, "", MP.MP_BASE_COLOR); mu = E("Multiply", -300, 0); mu.set_editor_property("const_b", 12.); con(vc, "", mu, "A"); mel.connect_material_property(mu, "", MP.MP_EMISSIVE_COLOR)
    else:
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT); m.set_editor_property("two_sided", True); m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
        c = E("Constant3Vector", -500, 0); c.set_editor_property("constant", unreal.LinearColor(.012, .045, .05, 1)); mel.connect_material_property(c, "", MP.MP_BASE_COLOR); [mel.connect_material_property(k, "", p) for k, p in ((K(E, .7), MP.MP_OPACITY), (K(E, .06), MP.MP_ROUGHNESS))]
    mel.recompile_material(m); lib.save_loaded_asset(m); return m
def K(E, v): c = E("Constant", -500, 200); c.set_editor_property("r", v); return c
if TUN:
    R = unreal.load_asset(D0 + "/T_EX_RockN"); M = {k: unreal.load_asset(f"{D0}/M_EX_Site{k}") for k in ("Rock", "Kit", "Porch", "Glow", "Water")}; M["Hill"] = unreal.load_asset("/Game/DC/Materials/MI_DC_DirtBase"); assert R and all(M.values())
    if TUN == "tun": M.update(Stone=lit("M_EX_TunStone", R, 260., .75, .92), Steel=lit("M_EX_TunSteel", R, 120., .08, .45), Mud=lit("M_EX_TunMud", R, 200., .35, .16, .06))
else: M = dict(Rock=lit("M_EX_SiteRock", tex("T_EX_RockN", "T_Rock_Basalt_N"), 260., .75, .92, .03), Kit=lit("M_EX_SiteKit", tex("T_EX_WoodN", "T_Wood_Pine_N"), 90., .4, .85, .06), Porch=lit("M_EX_SitePorch", tex("T_EX_WoodN", "T_Wood_Pine_N"), 90., .4, .85), Glow=plain("M_EX_SiteGlow", True), Water=plain("M_EX_SiteWater", False), Hill=unreal.load_asset("/Game/DC/Materials/MI_DC_DirtBase"))
bad = []
for n, info in man.items():
    p = f"{D}/{n}"
    if lib.does_asset_exist(p): lib.delete_asset(p)
    t = unreal.AssetImportTask(); t.filename = f"{S}/fbx/{n}.fbx"; t.destination_path = D; t.destination_name = n; t.automated = True; t.replace_existing = True; t.save = False
    ui = unreal.FbxImportUI(); ui.import_mesh = True; ui.import_as_skeletal = False; ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH; ui.import_materials = False; ui.import_textures = False; sd = ui.static_mesh_import_data
    for k, v in (("combine_meshes", True), ("auto_generate_collision", False), ("import_uniform_scale", 1.), ("generate_lightmap_u_vs", False), ("remove_degenerates", False), ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS), ("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)): sd.set_editor_property(k, v)
    t.options = ui; at.import_asset_tasks([t]); m = unreal.load_asset(p); assert m, p
    ns = m.get_editor_property("nanite_settings"); ns.enabled = False; m.set_editor_property("nanite_settings", ns)
    ss = unreal.get_default_object(unreal.StaticMeshEditorSubsystem); bs = ss.get_lod_build_settings(m, 0); bs.set_editor_property("distance_field_resolution_scale", 1. if "Hill_" in n else 0.); bs.set_editor_property("remove_degenerates", False); ss.set_lod_build_settings(m, 0, bs)
    b = m.get_editor_property("body_setup"); b.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_DEFAULT if n in nocol else unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE); b.set_editor_property("double_sided_geometry", True)
    slots = [str(q.get_editor_property("material_slot_name")) for q in m.get_editor_property("static_materials")]; [m.set_material(i, M[s.split(".")[0]]) for i, s in enumerate(slots)]
    x = m.get_bounding_box(); got = [x.min.x, x.min.y, x.min.z, x.max.x, x.max.y, x.max.z]; want = info["lo"] + info["hi"]; tris = m.get_num_triangles(0) if hasattr(m, "get_num_triangles") else info["tris"]
    if max(abs(a - c) for a, c in zip(got, want)) > max(2, .002 * max(map(abs, want))) or abs(tris - info["tris"]) > .001 * info["tris"] or sorted(slots) != sorted(info["slots"]): bad.append((n, [round(v) for v in got], want, tris, info["tris"], slots))
    lib.save_loaded_asset(m)
print("SITES", len(man), "imported,", len(bad), "wrong", bad[:5]); assert not bad
