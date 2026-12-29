"""SM_BT_MapScreen (29 Dec 2026): the Map Screen attachment, a 40 cm screen on a small stand. +X = ahead: you look at the face from behind it (-X).
    blender -b --python dc_work/map_screen/model/map_model.py -- <out dir>      -> SM_BT_MapScreen.fbx + BT_mapscreen_model.png
The face (slot MapFace, 16:10, picture upright and not mirrored) is what mt_loader/plugins/radar_host.hpp draws the live map on.
Rules of the deck gear: metres, closed solids, no coplanar overlaps (both asserted)."""
import math, os, sys
import bpy
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); DC = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(DC, "anchor"), os.path.join(DC, "fishing"), os.path.join(DC, "weather_radar", "model")]
import deck_models as dm, fish_models as fm, fish_export as fx, radar_model as rm
U = fm.U; W, H, Z, TILT = .32, .20, .235, math.radians(12)
fm.COLORS.update({"MapFace": (.05, .09, .16, 1)})


def model():
    p = fm.Part("SM_BT_MapScreen")
    # the head, upright round (0, 0, Z); then tilted back
    p.box(U(.012, 0, Z), (.036, W + .046, H + .046), "Black")                                       # housing, its front at x -.006
    for s in (-1, 1):
        p.box(U(-.009, s * (W / 2 + .0115), Z), (.020, .021, H + .040), "Black")                    # the frame round the face
        p.box(U(-.0095, 0, Z + s * (H / 2 + .0115)), (.016, W + .004, .0215), "Black")
        p.box(U(.031, s * .105, Z), (.012, .012, .150), "Grey")                                     # ribs of the back
    p.box(U(-.006, 0, Z), (.006, W + .010, H + .008), "MapFace")                                    # the glass, 1 cm behind the frame's front
    for i in range(3): p.box(U(-.0190, -.030 + .030 * i, Z - H / 2 - .0115), (.006, .016, .008), "Orange" if i == 1 else "Grey")
    p.box(U(.040, 0, Z - .01), (.030, .10, .09), "Grey")                                            # the hinge block
    c = U(0, 0, Z); R = Matrix.Translation(c) @ Matrix.Rotation(TILT, 4, "Y") @ Matrix.Translation(-c)
    for v in p.bm.verts: v.co = R @ v.co
    # the stand
    p.box(U(.035, 0, .009), (.17, .22, .018), "Grey")
    for x in (-.030, .100):
        for y in (-.088, .088): p.cyl(U(x, y, .012), U(x, y, .025), .009, "Steel", seg=6)
    p.cyl(U(.045, 0, .012), U(.045, 0, .036), .042, "Black", seg=24)
    p.cyl(U(.045, 0, .030), U(.045, 0, .215), .017, "Steel", seg=20)
    p.cyl(U(.045, -.062, Z - .012), U(.045, .062, Z - .012), .015, "Steel", seg=16)
    p.sweep([U(.030, .070, Z - .03), U(.085, .075, .17), U(.100, .060, .08), U(.085, .045, .012)], .0055, "Black", seg=8)
    return p


def face_uv(o):
    """the glass's front: the whole picture, top up, read from -X; every other face of the slot gets the picture's corner"""
    me = o.data; uv = me.uv_layers.active.data; i = [m.name.split(".")[0] for m in me.materials].index("MapFace"); front = 0
    for f in me.polygons:
        if f.material_index != i: continue
        if f.normal.x > -.9:
            for l in f.loop_indices: uv[l].uv = (.002, .002)
            continue
        front += 1; co = {l: me.vertices[me.loops[l].vertex_index].co for l in f.loop_indices}; zs = [q.z for q in co.values()]
        for l, q in co.items(): uv[l].uv = (float(q.y < 0), float(q.z > (min(zs) + max(zs)) / 2))      # UE right (+Y) = Blender -y = u 1
    a, b, c = [(me.vertices[me.loops[l].vertex_index].co, uv[l].uv) for f in me.polygons if f.material_index == i and f.normal.x < -.9 for l in f.loop_indices][:3]
    n = (b[0] - a[0]).cross(c[0] - b[0]); t = (b[1] - a[1]).cross(c[1] - b[1]); assert front == 1 and n.x < 0 and t > 0, (front, n, t)   # seen from outside the picture winds the same way = not mirrored


if __name__ == "__main__":
    out = os.path.abspath(sys.argv[-1]); os.makedirs(out, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True)
    o = model().finish(); n = dm.coplanar(o); assert n == 0, f"{n} coplanar overlaps"
    fx.bake_colours(o); fx.uv_all(o); face_uv(o); bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=os.path.join(out, o.name + ".fbx"), use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False)
    print("MAPMODEL OK", fm.stats(o), [m.name for m in o.data.materials])
    sc = bpy.context.scene; sc.render.engine = "BLENDER_EEVEE_NEXT"; sc.render.resolution_x, sc.render.resolution_y = 1000, 900; sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .72, .85, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .6
    for m in o.data.materials:
        m.use_nodes = True; nt = m.node_tree; b = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"); k = m.name.split(".")[0]; b.inputs["Base Color"].default_value = fm.COLORS[k]; b.inputs["Roughness"].default_value = .5; b.inputs["Metallic"].default_value = .35 if k == "Steel" else 0
        if k == "MapFace":
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(HERE, "..", "out", "BT_mapscreen_face_0.png")); e = nt.nodes.new("ShaderNodeEmission"); nt.links.new(t.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], next(x for x in nt.nodes if x.type == "OUTPUT_MATERIAL").inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, -.001)); g = bpy.data.materials.new("floor"); g.use_nodes = True; next(x for x in g.node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (.23, .25, .28, 1); bpy.context.object.data.materials.append(g)
    s = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); s.data.energy = 2.6; s.rotation_euler = (math.radians(48), 0, math.radians(-60)); sc.collection.objects.link(s)
    rm.shot(o, out + "/front.png", (-.80, .28, .42), (0, 0, .175)); rm.shot(o, out + "/back.png", (.75, .48, .45), (.02, 0, .175))
