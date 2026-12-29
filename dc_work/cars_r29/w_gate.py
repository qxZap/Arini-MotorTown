"""ue_worker, read only: the two new tailgates after the import: faces per slot against the FBX (gate_fbx.json), hinge socket, hulls, lamp materials"""
import unreal, json
W = json.load(open(r"D:/MTLiveMap/dc_work/cars_r29/gate_fbx.json")); S = unreal.StaticMeshEditorSubsystem.get_default_object(); bad = 0
for a, w in W.items():
    m = unreal.load_asset(a); got = {}
    for i in range(m.get_num_sections(0)):
        s = m.static_materials[S.get_lod_material_slot(m, 0, i)]; n = str(s.material_slot_name); got[n] = got.get(n, 0) + len(unreal.ProceduralMeshLibrary.get_section_from_static_mesh(m, 0, i)[1]) // 3
        if n in ("TailLight", "BrakeLight", "ReverseLight", "LeftSignalLight", "RightSignalLight") and "M_DC_" not in str(s.material_interface.get_name() if s.material_interface else None): bad += 1; print("GATE lamp material", a, n, s.material_interface)
    h = [q.relative_location for q in m.get_sockets_by_tag("") if str(q.socket_name) == "DoorHinge_Tailgate"]; ok = len(h) == 1 and (h[0] - unreal.Vector(*w["hinge"])).length() < .1 and S.get_convex_collision_count(m) > 0
    d = {n: (w["slots"].get(n, 0), got.get(n, 0)) for n in set(w["slots"]) | set(got) if abs(w["slots"].get(n, 0) - got.get(n, 0)) > 3 + .03 * w["slots"].get(n, 0)}
    bad += bool(d) + (not ok); print("GATE", a.split("/")[-1], "hinge/hulls", ok, "slot differences", d)
print("GATE CHECK", "ok" if not bad else "BAD"); assert not bad
