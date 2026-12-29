# read-only: nodes of our materials that reach no output (= a connect call that failed silently), and every slot that uses one of the four black materials -> scan.json
import unreal, json
ar = unreal.AssetRegistryHelpers.get_asset_registry(); mel, MP = unreal.MaterialEditingLibrary, unreal.MaterialProperty
FOUR = ("M_BT_VC", "M_BT_Net", "M_EX_VertexColor", "M_WL_Animal"); out = {"mats": {}, "meshes": {}}
props = [getattr(MP, n) for n in dir(MP) if n.startswith("MP_")]
ads = list(ar.get_assets_by_path("/Game/DC", True)); mats = {}
for a in ads:
    if str(a.asset_class_path.asset_name) == "Material": mats[str(a.package_name)] = unreal.load_asset(str(a.package_name))
ex = {}
for e in unreal.ObjectIterator(unreal.MaterialExpression):
    p = e.get_outermost().get_name()
    if p in mats: ex.setdefault(p, []).append(e)
for p, m in mats.items():
    todo = [n for n in (mel.get_material_property_input_node(m, q) for q in props) if n]; seen = set(); empty = []
    while todo:
        n = todo.pop()
        if n in seen: continue
        seen.add(n); names = list(mel.get_material_expression_input_names(n)); ins = list(mel.get_inputs_for_material_expression(m, n))
        empty += [f"{n.get_name()}.{k}" for k, i in zip(names, ins) if not i]; todo += [i for i in ins if i]
    out["mats"][p] = {"n": len(ex.get(p, [])), "orphans": [e.get_name() for e in ex.get(p, []) if e not in seen and "Comment" not in e.get_name()], "empty": empty}
for a in ads:
    c, p = str(a.asset_class_path.asset_name), str(a.package_name)
    if c not in ("StaticMesh", "SkeletalMesh"): continue
    deps = [str(d) for d in ar.get_dependencies(a.package_name, unreal.AssetRegistryDependencyOptions()) or []]
    if not any(d.rsplit("/", 1)[-1] in FOUR for d in deps): continue
    o = unreal.load_asset(p); out["meshes"][p] = [(str(s.material_slot_name), s.material_interface.get_name() if s.material_interface else None) for s in o.get_editor_property("static_materials" if c == "StaticMesh" else "materials")]
json.dump(out, open("D:/MTLiveMap/dc_work/vc_fix/scan.json", "w"), indent=1); unreal.log_warning(f"VCSCAN {len(mats)} materials {len(out['meshes'])} meshes")
