"""SM_BT_WeatherRadar (29 Dec 2026): the Weather Radar attachment. A white radome on an orange band over a gearbox, on a mounting plate, with a
wind sensor on an arm (three cups and a vane) -- so it never looks like the flat round "Radar" screen the boat shop also sells.
    blender -b --python dc_work/weather_radar/model/radar_model.py -- <out dir>      -> SM_BT_WeatherRadar.fbx + preview pictures
Rules of the deck gear (deck_models.py): Unreal axes in metres, closed solids (Part.finish asserts), no coplanar overlaps (checked), UVs."""
import math, os, sys
import bpy, bmesh
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); DC = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(DC, "anchor"), os.path.join(DC, "fishing")]
import deck_models as dm, fish_models as fm, fish_export as fx
U = fm.U
fm.COLORS.update({"White": (0.80, 0.81, 0.80, 1), "Orange": (0.80, 0.22, 0.03, 1), "Grey": (0.10, 0.105, 0.115, 1), "Black": (0.03, 0.03, 0.033, 1)})


def lathe(p, prof, m, seg=40):
    """a closed solid turned round the z axis; prof = [(radius, z)] from the bottom's centre to the top's centre, both on the axis"""
    bm, mi = p.bm, p._mi(m); rings = [[bm.verts.new(U(r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z)) for k in range(seg)] if r > 0 else [bm.verts.new(U(0, 0, z))] for r, z in prof]
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            q = [a[k % len(a)], a[(k + 1) % seg % len(a)], b[(k + 1) % seg % len(b)], b[k % len(b)]]; q = list(dict.fromkeys(q))
            bm.faces.new(q).material_index = mi


def model():
    p = fm.Part("SM_BT_WeatherRadar")
    p.box(U(0, 0, .0125), (.36, .36, .025), "Grey")                                            # mounting plate
    for x in (-.145, .145):
        for y in (-.145, .145): p.cyl(U(x, y, .015), U(x, y, .037), .014, "Steel", seg=6)      # its bolts
    lathe(p, [(0, .018), (.115, .018), (.085, .085), (.085, .135), (0, .135)], "Grey")          # pedestal
    lathe(p, [(0, .125), (.150, .125), (.205, .165), (.205, .205), (0, .205)], "Orange")        # the band under the dome
    R, z0 = .222, .198; dome = [(0, z0), (R - .012, z0), (R, z0 + .012), (R, z0 + .125)]        # skirt, then an ellipsoid
    dome += [(R * math.cos(a), z0 + .125 + .185 * math.sin(a)) for a in [math.pi / 2 * i / 10 for i in range(1, 10)]] + [(0, z0 + .31)]
    lathe(p, dome, "White")
    lathe(p, [(0, .255), (R + .003, .255), (R + .003, .264), (0, .264)], "Grey")                # the joint of the two shells
    for i in range(8):                                                                          # its clamps
        a = 2 * math.pi * (i + .5) / 8; p.box(U((R + .004) * math.cos(a), (R + .004) * math.sin(a), .2595), (.016, .026, .034), "Steel", rot=Matrix.Rotation(a, 4, "Z"))
    p.box(U(.09, 0, .085), (.07, .11, .07), "Grey"); p.cyl(U(.12, 0, .09), U(.150, 0, .09), .017, "Black", seg=12)   # cable box and gland
    # the wind sensor: an arm from the pedestal, clear of the dome
    X = -.300
    p.sweep([U(-.07, 0, .10), U(-.20, 0, .10), U(-.27, 0, .115), U(X, 0, .16), U(X, 0, .43)], .013, "Steel", seg=12)
    p.cyl(U(X, 0, .425), U(X, 0, .475), .024, "Black", seg=16); p.cyl(U(X, 0, .47), U(X, 0, .545), .012, "Steel", seg=12)
    for i in range(3):                                                                          # cups
        a = 2 * math.pi * i / 3 + .4; c, s = math.cos(a), math.sin(a)
        p.cyl(U(X + .008 * c, .008 * s, .515), U(X + .075 * c, .075 * s, .515), .0045, "Steel", seg=8)
        t = Vector((-s, c, 0)); q = Vector((X + .088 * c, .088 * s, .515)); p.cyl(U(*(q - t * .020)), U(*(q + t * .016)), .027, "Black", seg=16, r1=.009)
    p.cyl(U(X, 0, .54), U(X, 0, .575), .019, "Black", seg=16)                                    # vane head
    p.cyl(U(X - .085, 0, .558), U(X + .10, 0, .558), .0055, "Steel", seg=8); p.cyl(U(X + .095, 0, .558), U(X + .125, 0, .558), .011, "Orange", seg=12, r1=.002)
    p.box(U(X - .095, 0, .565), (.07, .006, .062), "Orange")
    return p


def shot(o, name, at, look, lens=60):
    sc = bpy.context.scene; c = sc.camera or bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    if not sc.camera: sc.collection.objects.link(c); sc.camera = c
    c.location = at; c.data.lens = lens; c.rotation_euler = (Vector(look) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = name; bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    out = os.path.abspath(sys.argv[-1]); os.makedirs(out, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True)
    o = model().finish(); n = dm.coplanar(o); assert n == 0, f"{n} coplanar overlaps"
    for f in o.data.polygons: f.use_smooth = o.data.materials[f.material_index].name.startswith("White") and abs(f.normal.z) < .999
    fx.bake_colours(o); fx.uv_all(o); bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=os.path.join(out, o.name + ".fbx"), use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False)
    print("RADARMODEL OK", fm.stats(o), [m.name for m in o.data.materials])
    sc = bpy.context.scene; sc.render.engine = "BLENDER_EEVEE_NEXT"; sc.render.resolution_x, sc.render.resolution_y = 1100, 900; sc.view_settings.view_transform = "Standard"; sc.eevee.use_raytracing = True
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .72, .85, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .55
    for m in o.data.materials:
        m.use_nodes = True; b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); k = m.name.split(".")[0]; b.inputs["Base Color"].default_value = fm.COLORS[k]; b.inputs["Roughness"].default_value = .45 if k in ("White", "Orange", "Steel") else .6; b.inputs["Metallic"].default_value = .35 if k == "Steel" else 0
    bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, -.001)); g = bpy.data.materials.new("floor"); g.use_nodes = True; next(x for x in g.node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (.23, .25, .28, 1); bpy.context.object.data.materials.append(g)
    s = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); s.data.energy = 2.6; s.data.angle = .05; s.rotation_euler = (math.radians(48), 0, math.radians(35)); sc.collection.objects.link(s)
    shot(o, out + "/BT_weatherradar_model_front.png", (1.0, -1.25, .62), (-.05, 0, .26)); shot(o, out + "/BT_weatherradar_model_back.png", (-1.35, .9, .75), (-.05, 0, .27)); shot(o, out + "/BT_weatherradar_model_close.png", (-.75, -.62, .62), (-.16, 0, .36), 55)
    # beside a car's height: 1.45 m to the roof, for the size
