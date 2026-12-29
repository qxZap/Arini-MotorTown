"""blender -b -P grounds_blender.py: grounds.npz -> fbx/SM_GRD_<site>.fbx (origin = the building's, UE x/y = x/d) + a still of each site."""
import ast, bpy, json, math, os, sys
import numpy as np
from mathutils import Vector
H = "D:/MTLiveMap/dc_work/dealership/grounds"; os.makedirs(H + "/fbx", exist_ok=True); _ns = {"np": np}
for node in ast.parse(open("D:/MTLiveMap/dc_work/metropolis/blender_proto.py", encoding="utf-8").read()).body:
    if isinstance(node, ast.FunctionDef) and node.name in ("surface_kind", "asphalt_one"): exec(compile(ast.Module([node], []), "bp", "exec"), _ns)
Z = np.load(H + "/grounds.npz"); info = {}
def mesh(name, V, T, C4, grass=None):
    me = bpy.data.meshes.new(name); V = np.asarray(V, np.float32) * (1, -1, 1); T = np.asarray(T)[:, ::-1].astype(np.int32); n = len(T); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype("f4").ravel()); me.loops.add(n * 3); me.loops.foreach_set("vertex_index", T.ravel())
    me.polygons.add(n); me.polygons.foreach_set("loop_start", np.arange(0, n * 3, 3, dtype=np.int32)); me.polygons.foreach_set("loop_total", np.full(n, 3, np.int32)); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.zeros(n, bool))
    me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER").data.foreach_set("color", np.repeat(np.asarray(C4, np.float32), 3, 0).ravel()); me.uv_layers.new(name="UVMap")
    if grass is not None: me.polygons.foreach_set("material_index", (~grass).astype(np.int32))
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob
bpy.ops.wm.read_factory_settings(use_empty=True)
for s in ("EU", "US", "Police"):
    V, T, C = Z["V_" + s], Z["T_" + s], Z["C_" + s]; g = np.all(abs(C - np.array([.24, .40, .16], "f4")) < 1e-4, 1); C4 = np.c_[C, _ns["surface_kind"](C)]; C4[g] = (0, 1, 0, 0); ob = mesh("SM_GRD_" + s, V, T, C4, g)
    ob.data.materials.append(bpy.data.materials.new("Grass"));
    if not g.all(): ob.data.materials.append(bpy.data.materials.new("Hard"))
    for o in bpy.data.objects: o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob; bpy.ops.export_scene.fbx(filepath=f"{H}/fbx/SM_GRD_{s}.fbx", use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE", colors_type="SRGB", use_mesh_modifiers=False, add_leaf_bones=False)
    info[s] = dict(tris=len(T), lo=(V.min(0) * 100).round(1).tolist(), hi=(V.max(0) * 100).round(1).tolist())
json.dump(info, open(H + "/grounds.json", "w")); print("GROUNDS", info)
