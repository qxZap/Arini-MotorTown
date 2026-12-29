# 29 Dec 2026 (second PC: "stuck on the trawler's bow"): he hung on the forestay, a 2 cm wire that is solid in SM_Trawler_Walk (invisible, collision only).
# Its upper end is folded down to the bow block, so nothing solid is left in the air; the drawn wire (SM_Trawler) stays. Vertices are moved in the asset's own mesh description.
#   python dc_work/editor/ue_worker.py -f dc_work/ships_1224/w_trawler_forestay.py      then   MSYS_NO_PATHCONV=1 python cook_dirs.py /Game/DC/BoaterTown/Trawler/SM_Trawler_Walk
import unreal
sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem); PML = unreal.ProceduralMeshLibrary; P = "/Game/DC/BoaterTown/Trawler/SM_Trawler_Walk"
top = lambda p: 80 < p.x < 84 and abs(p.y) < 1.5 and 1526 < p.z < 1530          # the wire's end at the mast
m = unreal.load_asset(P); bs = m.get_editor_property("body_setup")
state = lambda: dict(tris=m.get_num_triangles(0), verts=sum(len(PML.get_section_from_static_mesh(m, 0, s)[0]) for s in range(m.get_num_sections(0))), lods=sub.get_lod_count(m), slots=[str(s.material_slot_name) for s in m.get_editor_property("static_materials")],
    bb=[round(c) for c in m.get_bounding_box().min.to_tuple() + m.get_bounding_box().max.to_tuple()], ctf=str(bs.get_editor_property("collision_trace_flag")), two=bs.get_editor_property("double_sided_geometry"), convex=sub.get_convex_collision_count(m))
opts = ("remove_degenerates", "recompute_normals", "recompute_tangents", "use_full_precision_u_vs"); b0 = sub.get_lod_build_settings(m, 0); keep = {k: b0.get_editor_property(k) for k in opts}
a = state(); print("STAY before", a); md = m.get_static_mesh_description(0); n = 0
for i in range(md.get_vertex_count()):
    v = unreal.VertexID(i)
    if md.is_vertex_valid(v) and top(md.get_vertex_position(v)):
        p = md.get_vertex_position(v); md.set_vertex_position(v, unreal.Vector(p.x - 82 + 2020, p.y, p.z - 1528 + 394)); n += 1   # 8 cm long, inside the bow block
assert 4 <= n <= 24, n
m.build_from_static_mesh_descriptions([md], False, False)
b1 = sub.get_lod_build_settings(m, 0); [b1.set_editor_property(k, v) for k, v in keep.items()]; sub.set_lod_build_settings(m, 0, b1)
b = state(); print("STAY after ", b, "moved", n)
for k in ("lods", "slots", "bb", "ctf", "two", "convex"): assert a[k] == b[k], (k, a[k], b[k])
assert abs(a["tris"] - b["tris"]) <= 12
assert not any(top(v) for s in range(m.get_num_sections(0)) for v in PML.get_section_from_static_mesh(m, 0, s)[0])
unreal.EditorAssetLibrary.save_loaded_asset(m, only_if_is_dirty=False); print("STAY OK")
