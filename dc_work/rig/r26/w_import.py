# Headless (ue_worker): the oil rig's life mesh, its two materials, and the lifeboats' orange (26 Dec 2026, dc_work/rig/r26).
#   /Game/DC/BoaterTown/Rig/  SM_BT_RigLife  M_BT_RigLife (lit, lamps + motion)  M_BT_RigFlame (additive flare)
# MOTION IS SHADER ONLY: Python cannot reach the World Position Offset pin, so both materials are copies of M_SB_PlantWind (SimpleGrassWind
# already sits on that pin, plant_sway.py) with the wind's own weight at 0 and our offset in its AdditionalWPO input.
import unreal, json, os
mel, lib = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); MP = unreal.MaterialProperty
H, D = "D:/MTLiveMap/dc_work/rig", "/Game/DC/BoaterTown/Rig"; J = json.load(open(f"{H}/r26/rig_life.json")); M = J["motion"]
cm = lambda p: f"float2({p[0] * 100:.3f}, {-p[1] * 100:.3f})"                        # Blender metres -> UE cm (y mirrored on FBX import)
STATE = f"""
int id = (int)round(VA * 255.0 / 20.0);
float a = 0.0; float2 c = float2(0, 0);
if (id == 2 || id == 3) {{ a = 6.2831853 * frac(T * {M['spin_rps']}); c = {cm(J['hoist'])}; }}
if (id == 4 || id == 5) {{ a = {M['slew_deg']} * 0.01745329 * sin(6.2831853 * frac(T / {M['slew_period']})); c = {cm(M['crane'])}; }}
if (id == 6) {{ a = 6.2831853 * frac(T * {M['radar_rps']}); c = {cm(M['radar'])}; }}
float sa, ca; sincos(a, sa, ca);
"""
MOVE = STATE + f"""
float3 q = LP;
if (id == 1 || id == 3) {{ float u = frac(T / {M['travel_period']}); q.z += {M['travel'] * 100} * (u < 0.3 ? smoothstep(0.0, 0.3, u) : 1.0 - smoothstep(0.38, 0.95, u)); }}
if (id == 5) q.z += {M['hoist'] * 100} * (0.5 - 0.5 * cos(6.2831853 * frac(T / {M['hoist_period']})));
float2 d = q.xy - c; q.xy = c + float2(d.x * ca - d.y * sa, d.x * sa + d.y * ca);
return q - LP;
"""
NORMAL = STATE + "return float3(N.x * ca - N.y * sa, N.x * sa + N.y * ca, N.z);"      # about z, so the actor's own yaw does not matter
BASE = "int k = (int)floor(UV.x * 8.0); return k == 4 ? float3(0.02, 0.035, 0.05) : (k > 0 ? VC * 0.3 + 0.05 : VC);"
EMIS = """
int k = (int)floor(UV.x * 8.0); float ph = UV.y;
float night = saturate((0.06 - normalize(S).z) / 0.16);                                // the city windows' rule
if (k == 1) return VC * GAIN * night;
if (k == 2) return VC * GAIN * (0.1 + 0.9 * night);
if (k == 3) { float f = frac(T / 1.8 + ph); return VC * GAIN * 1.6 * (0.12 + 0.88 * night) * smoothstep(0.0, 0.08, f) * (1.0 - smoothstep(0.32, 0.5, f)); }
if (k == 4) return VC * 3.0 * night * step(ph, 0.66) * (0.45 + 0.55 * frac(ph * 7.31));
return float3(0, 0, 0);
"""
fz, fh = M["flame"][2] * 100, M["flame_h"] * 100
FMOVE = f"""
float h = saturate((LP.z - {fz}) / {fh}); float2 c = {cm(M['flame'])};
float2 w = float2(sin(T * 5.3 - h * 7.0) * 55.0 + sin(T * 9.1 - h * 12.0) * 30.0, cos(T * 4.7 - h * 6.0) * 50.0 + sin(T * 8.3 - h * 11.0) * 28.0) * pow(h, 1.3) + float2(230.0, 60.0) * h * h;
float g = 1.0 + 0.13 * sin(T * 11.0 - h * 9.0) + 0.09 * sin(T * 17.0 - h * 5.0);
return float3((LP.xy - c) * (g - 1.0) + w, {fh} * h * (0.10 * sin(T * 6.1) + 0.07 * sin(T * 13.7)));
"""
FEMIS = f"""
float h = saturate((LP.z - {fz}) / {fh}); float f = pow(saturate(dot(normalize(N), V)), 1.5);
float3 col = lerp(float3(1.0, 0.62, 0.20), float3(1.0, 0.16, 0.02), smoothstep(0.05, 0.75, h));
return col * GAIN * f * pow(1.0 - h, 0.6) * (0.85 + 0.15 * sin(T * 15.0));
"""
def build(name, move, emis, flame):
    p = f"{D}/{name}"
    if lib.does_asset_exist(p): lib.delete_asset(p)
    m = lib.duplicate_asset("/Game/DC/Seabed/M_SB_PlantWind", p); assert m, name
    E = lambda cls, x, y, **k: [e := mel.create_material_expression(m, cls, x, y), [e.set_editor_property(a, b) for a, b in k.items()]][0]
    link = lambda a, b, pin, out="": _ok(mel.connect_material_expressions(a, out, b, pin), (name, pin))
    def _ok(v, what): assert v, what
    def custom(code, pins, out, y):
        c = E(unreal.MaterialExpressionCustom, 400, y); L = []
        for n in pins: ci = unreal.CustomInput(); ci.set_editor_property("input_name", n); L.append(ci)
        c.set_editor_property("inputs", L); c.set_editor_property("code", code); c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3); c.set_editor_property("description", name)
        for n, (e, o) in pins.items(): link(e, c, n, o)
        return c
    vc, lp, t = E(unreal.MaterialExpressionVertexColor, 0, 0), E(unreal.MaterialExpressionLocalPosition, 0, 200), E(unreal.MaterialExpressionTime, 0, 300)
    n, uv = E(unreal.MaterialExpressionVertexNormalWS, 0, 400), E(unreal.MaterialExpressionTextureCoordinate, 0, 500)
    g = E(unreal.MaterialExpressionScalarParameter, 0, 700, parameter_name="LifeGain", default_value=4.5 if flame else 25.0)
    wind = unreal.find_object(m, "MaterialExpressionMaterialFunctionCall_0"); assert wind and wind.get_editor_property("material_function").get_name() == "SimpleGrassWind", "SimpleGrassWind node"
    pins = [str(i) for i in mel.get_material_expression_input_names(wind)]; add = next(i for i in pins if "additional" in i.lower())
    zero = E(unreal.MaterialExpressionConstant, 400, 900, r=0.0)
    for i in pins:
        if i != add: link(zero, wind, i)
    mv = custom(move, {"LP": (lp, ""), "T": (t, "")} if flame else {"LP": (lp, ""), "T": (t, ""), "VA": (vc, "A")}, None, 300)
    tr = E(unreal.MaterialExpressionTransform, 700, 300, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    link(mv, tr, ""); link(tr, wind, add)
    prop = lambda e, q, o="": _ok(mel.connect_material_property(e, o, q), (name, str(q)))
    m.set_editor_property("two_sided", False)
    if flame:
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE); m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        prop(custom(emis, {"LP": (lp, ""), "N": (n, ""), "V": (E(unreal.MaterialExpressionCameraVectorWS, 0, 600), ""), "T": (t, ""), "GAIN": (g, "")}, None, 600), MP.MP_EMISSIVE_COLOR)
        prop(E(unreal.MaterialExpressionConstant, 400, 1000, r=1.0), MP.MP_OPACITY)
    else:
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE); m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT); m.set_editor_property("tangent_space_normal", False)
        sun = E(unreal.MaterialExpressionSkyAtmosphereLightDirection, 0, 800, light_index=0)
        prop(custom(NORMAL, {"N": (n, ""), "T": (t, ""), "VA": (vc, "A")}, None, 450), MP.MP_NORMAL)
        prop(custom(BASE, {"UV": (uv, ""), "VC": (vc, "")}, None, 0), MP.MP_BASE_COLOR)
        prop(custom(emis, {"UV": (uv, ""), "VC": (vc, ""), "T": (t, ""), "S": (sun, ""), "GAIN": (g, "")}, None, 600), MP.MP_EMISSIVE_COLOR)
        prop(E(unreal.MaterialExpressionConstant, 400, 1000, r=0.5), MP.MP_ROUGHNESS); prop(E(unreal.MaterialExpressionConstant, 400, 1050, r=0.0), MP.MP_METALLIC)
    mel.recompile_material(m); lib.save_loaded_asset(m); return m
life, flame = build("M_BT_RigLife", MOVE, EMIS, False), build("M_BT_RigFlame", FMOVE, FEMIS, True)
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX false")
ui = unreal.FbxImportUI(); ui.import_mesh = True; ui.import_as_skeletal = False; ui.import_materials = False; ui.import_textures = False
ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH; sd = ui.static_mesh_import_data; sd.combine_meshes = True; sd.auto_generate_collision = False; sd.one_convex_hull_per_ucx = True
sd.import_uniform_scale = 1.0; sd.generate_lightmap_u_vs = False; sd.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS; sd.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE
P = f"{D}/SM_BT_RigLife"
if lib.does_asset_exist(P): lib.delete_asset(P)
k = unreal.AssetImportTask(); k.filename = f"{H}/r26/SM_BT_RigLife.fbx"; k.destination_path = D; k.destination_name = "SM_BT_RigLife"; k.automated = True; k.replace_existing = True; k.save = False; k.options = ui; at.import_asset_tasks([k])
s = unreal.load_asset(P); assert s, "import"
sm = list(s.get_editor_property("static_materials")); assert [str(x.material_slot_name) for x in sm] == ["Life", "Flame"], [str(x.material_slot_name) for x in sm]
sm[0].material_interface, sm[1].material_interface = life, flame; s.set_editor_property("static_materials", sm)
sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem); b = sub.get_lod_build_settings(s, 0)
b.use_full_precision_u_vs = True; b.remove_degenerates = False; b.distance_field_resolution_scale = 0.0; sub.set_lod_build_settings(s, 0, b)     # no distance field: it would stand still
s.set_editor_property("positive_bounds_extension", unreal.Vector(300, 2000, 700)); s.set_editor_property("negative_bounds_extension", unreal.Vector(0, 2000, 0))   # the crane's sweep, the flame's lick
lib.save_loaded_asset(s)
bb = s.get_bounding_box(); want = J["bounds"]
print("RIGLIFE import", s.get_num_triangles(0), "of", J["tris"], "tris | bounds", bb.min, bb.max, "| hulls", sub.get_convex_collision_count(s), "| colours", sub.has_vertex_colors(s))
assert s.get_num_triangles(0) == J["tris"] and sub.get_convex_collision_count(s) == 1
assert abs(bb.min.x - want[0][0] * 100) < 5 and abs(bb.max.y + 2000 * 0 + want[0][1] * 100) < 2005, "axes"
t = unreal.AssetImportTask(); t.filename = f"{H}/T_BT_OilRig_Palette.png"; t.destination_path = "/Game/DC/BoaterTown"; t.destination_name = "T_BT_OilRig_Palette"; t.automated = True; t.replace_existing = True; t.save = False; at.import_asset_tasks([t])
x = unreal.load_asset("/Game/DC/BoaterTown/T_BT_OilRig_Palette"); x.set_editor_property("filter", unreal.TextureFilter.TF_NEAREST); lib.save_loaded_asset(x)
print("RIGLIFE done")
