import bpy, numpy as np                                    # blender -b -P dump_pol.py: the police forecourt's triangles, (x, d, z) m
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath="D:/MTLiveMap/dc_work/police/out/SM_POL_Lot.fbx"); P = []
for o in bpy.data.objects:
    if o.type == "MESH": me = o.data; me.calc_loop_triangles(); v = np.array([tuple(o.matrix_world @ q.co) for q in me.vertices]); P.append(v[np.array([q.vertices[:] for q in me.loop_triangles])])
P = np.concatenate(P); P[..., 1] *= -1; np.savez_compressed("D:/MTLiveMap/dc_work/dealership/grounds/lot_police.npz", P=P); print("DUMP", P.shape, P.reshape(-1, 3).min(0), P.reshape(-1, 3).max(0))
