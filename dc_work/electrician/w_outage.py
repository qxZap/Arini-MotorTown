# w_outage (26 Dec 2026) -- headless: gives Mangalia's window, lamp-lens and light-pool materials an outage switch the Electrician
# plugin can set. NOT RUN on the island's materials yet; for the next island build:
#   python dc_work/editor/ue_worker.py -f dc_work/electrician/w_outage.py          (again after any w_windows / w_lightpool / w_streetlamp_lit rebuild)
#   MSYS_NO_PATHCONV=1 python dc_work/editor/cook_dirs.py /Game/DC/Metropolis/Lit /Game/DC/Metropolis/LightPool /Game/DC/Metropolis/CityProxy
# Test on copies first:  python dc_work/editor/ue_worker.py "TEST=1; exec(open(r'D:/MTLiveMap/dc_work/electrician/w_outage.py').read())"
#
# MPC_MP_Outage has four vectors OutageA..D = x, y, radius (cm), strength; all zero = no outage, and then every material draws exactly as
# before. Each material's Custom node already multiplies its light by its "Gain" pin: the switch goes in front of that pin, so no HLSL
# changes and w_windows_code.py keeps working. Windows use the building's own position (a house goes dark as a whole), the rest the pixel's.
import unreal
mel, lib = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
TEST = globals().get("TEST", 0); L = "/Game/DC/Metropolis/Lit"; DIR = "/Game/DC/Electrician/Test" if TEST else L
NAMES = [f"{L}/M_MP_{n}" for n in ("CityWindows", "GlassWindows", "ShopWindows", "CityWindows_Far", "GlassWindows_Far", "FarBlock", "StreetlampTown")] + ["/Game/DC/Metropolis/CityProxy/M_MP_CityProxy", "/Game/DC/Metropolis/LightPool/M_MP_LightPool"]
WHOLE = ("CityWindows", "GlassWindows", "ShopWindows", "CityWindows_Far", "GlassWindows_Far")
CODE = """float k = 1;
k *= 1 - saturate(A.w) * step(distance(P.xy, A.xy), A.z);
k *= 1 - saturate(B.w) * step(distance(P.xy, B.xy), B.z);
k *= 1 - saturate(C.w) * step(distance(P.xy, C.xy), C.z);
k *= 1 - saturate(D.w) * step(distance(P.xy, D.xy), D.z);
return Gain * k;"""
KEYS = ["Outage" + c for c in "ABCD"]
p = f"{DIR}/MPC_MP_Outage"
mpc = unreal.load_asset(p) if lib.does_asset_exist(p) else at.create_asset("MPC_MP_Outage", DIR, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
if [str(v.get_editor_property("parameter_name")) for v in mpc.get_editor_property("vector_parameters")] != KEYS:
    vs = []
    for k in KEYS: v = unreal.CollectionVectorParameter(); v.set_editor_property("parameter_name", k); v.set_editor_property("default_value", unreal.LinearColor(0, 0, 0, 0)); vs.append(v)
    mpc.set_editor_property("vector_parameters", vs); lib.save_loaded_asset(mpc)
for path in NAMES:
    n = path.rsplit("/M_MP_", 1)[1]
    if not lib.does_asset_exist(path): print("OUTAGE skip, not there:", path); continue
    if TEST: d = f"{DIR}/T_{n}"; lib.delete_asset(d) if lib.does_asset_exist(d) else None; m = lib.duplicate_asset(path, d)
    else: m = unreal.load_asset(path)
    # the Custom node with the Gain pin: straight under Emissive, or one Add above it (the lamp post keeps its atlas glow)
    top = mel.get_material_property_input_node(m, unreal.MaterialProperty.MP_EMISSIVE_COLOR); seen = [top] + (list(mel.get_inputs_for_material_expression(m, top)) if not isinstance(top, unreal.MaterialExpressionCustom) else [])
    pins = lambda c: [str(i.get_editor_property("input_name")) for i in c.get_editor_property("inputs")]
    cu = next(c for c in seen if isinstance(c, unreal.MaterialExpressionCustom) and "Gain" in pins(c))
    gain = mel.get_inputs_for_material_expression(m, cu)[pins(cu).index("Gain")]; assert gain, n
    if isinstance(gain, unreal.MaterialExpressionCustom): print("OUTAGE already in", n); continue
    new = lambda cls, y: mel.create_material_expression(m, cls, -1300, 1400 + y)
    sw = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -900, 1400); ins = []
    for k in ("Gain", "P", "A", "B", "C", "D"): i = unreal.CustomInput(); i.set_editor_property("input_name", k); ins.append(i)
    sw.set_editor_property("inputs", ins); sw.set_editor_property("code", CODE); sw.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1); sw.set_editor_property("description", "MangaliaOutage")
    wire = lambda a, pin: (_ for _ in ()).throw(AssertionError((n, pin))) if not mel.connect_material_expressions(a, "", sw, pin) else None
    wire(gain, "Gain"); wire(new(unreal.MaterialExpressionObjectPositionWS if n in WHOLE else unreal.MaterialExpressionWorldPosition, 0), "P")
    for i, k in enumerate(KEYS):
        c = new(unreal.MaterialExpressionCollectionParameter, 120 * (i + 1)); c.set_editor_property("collection", mpc); c.set_editor_property("parameter_name", k); wire(c, "ABCD"[i])
    assert mel.connect_material_expressions(sw, "", cu, "Gain"), n
    assert mel.get_inputs_for_material_expression(m, cu)[pins(cu).index("Gain")] == sw, n
    mel.recompile_material(m); lib.save_loaded_asset(m); print("OUTAGE in", m.get_path_name())
