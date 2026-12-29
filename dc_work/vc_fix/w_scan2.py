# read-only: per material what feeds each output, node types that exist but reach nothing, textures -> scan2.json
import unreal, json
ar = unreal.AssetRegistryHelpers.get_asset_registry(); mel, MP = unreal.MaterialEditingLibrary, unreal.MaterialProperty
P = {n[3:]: getattr(MP, n) for n in dir(MP) if n.startswith("MP_")}; out = {}; mats = {}; ex = {}
def val(n):
    for k in ("constant", "r"):
        try: v = n.get_editor_property(k); return [round(v.r, 3), round(v.g, 3), round(v.b, 3)] if k == "constant" else round(v, 3)
        except Exception: pass
for a in ar.get_assets_by_path("/Game/DC", True):
    if str(a.asset_class_path.asset_name) == "Material": mats[str(a.package_name)] = unreal.load_asset(str(a.package_name))
for e in unreal.ObjectIterator(unreal.MaterialExpression):
    p = e.get_outermost().get_name()
    if p in mats: ex.setdefault(p, []).append(e)
T = lambda e: e.get_class().get_name()[18:]
for p, m in mats.items():
    I = {k: mel.get_material_property_input_node(m, q) for k, q in P.items()}; todo = [n for n in I.values() if n]; seen = set()
    while todo:
        n = todo.pop()
        if n in seen: continue
        seen.add(n); todo += [i for i in mel.get_inputs_for_material_expression(m, n) if i]
    used = {T(e) for e in seen}
    out[p[9:]] = {"in": {k: [T(n), val(n)] for k, n in I.items() if n}, "dead": sorted({T(e) for e in ex.get(p, [])} - used), "blend": str(m.get_editor_property("blend_mode")).split(".")[-1].split(":")[0], "tex": [t.get_name() for t in mel.get_used_textures(m)], "domain": str(m.get_editor_property("material_domain")).split(".")[-1].split(":")[0]}
json.dump(out, open("D:/MTLiveMap/dc_work/vc_fix/scan2.json", "w"), indent=1); unreal.log_warning(f"VCSCAN2 {len(out)}")
