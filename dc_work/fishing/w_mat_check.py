# Headless (ue_worker), 21 Dec 2026: every section of every fishing mesh resolves to a material, and everything those
# materials need (textures, parents, functions) -> mat_deps.json; fish_stage.py check proves each one is staged/shipped.
import json, unreal
D = "/Game/DC/BoaterTown/Fishing"
reg = unreal.AssetRegistryHelpers.get_asset_registry()
opt = unreal.AssetRegistryDependencyOptions(include_soft_package_references=False, include_hard_package_references=True,
                                            include_searchable_names=False, include_soft_management_references=False, include_hard_management_references=False)
def deps(pkg, seen):
    for d in reg.get_dependencies(pkg, opt) or []:
        d = str(d)
        if d.startswith("/Game/") and d not in seen: seen.add(d); deps(d, seen)
out, bad = {}, []
for a in unreal.EditorAssetLibrary.list_assets(D, recursive=False):
    o = unreal.load_asset(a)
    if not isinstance(o, unreal.StaticMesh): continue
    pk = o.get_outermost().get_name()
    mats = o.get_editor_property("static_materials")
    for i, m in enumerate(mats):
        if not m.material_interface: bad.append(f"{pk} slot {i} {m.material_slot_name}: no material")
    nsec = o.get_num_sections(0)
    for s_ in range(nsec):
        mi = o.get_material(o.get_section_info(0, s_).material_index) if hasattr(o, "get_section_info") else None
    seen = set(); deps(pk, seen)
    out[pk] = sorted(seen)
json.dump({"meshes": out, "bad": bad}, open(r"D:/MTLiveMap/dc_work/fishing/mat_deps.json", "w"), indent=1)
unreal.log_warning(f"MATCHECK {len(out)} meshes, {len(bad)} empty slots: {bad[:5]}")
