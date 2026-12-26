"""Fishing net crane showreel v5 (v4 + the outer edge spreading on the water, Snodo-style per-frame skin) (20 Dec 2026, after v3 "good track"): the catch stays in the net; the floats ride the
waves; the net folds back clean; retracted with fish in it the crane offers "Drop cargo" and lowers the sack onto the
cargo deck, where the sack itself is the cargo (one sack = one load of the zone's Fresh Fish). Mounted on the divider
between the cargo deck and the engine well, so it takes no cargo room.

blender -b --python showreel4.py -- <boat fbx> <out dir> [frame step] [--check-only]
Every frame is checked first (BVH overlap of evaluated meshes in world space): crane parts, net, lines, hook, sack vs
the hull and vs each other. A hit aborts with the frame and the pair.
"""
import bpy, sys, os, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fish_models as fm

args = sys.argv[sys.argv.index("--") + 1:]
BOAT_FBX, OUT = args[0], args[1]
STEP = int(args[2]) if len(args) > 2 and args[2].isdigit() else 1
CHECK_ONLY = "--check-only" in args
os.makedirs(os.path.join(OUT, "frames"), exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
FPS, END = 24, 548
sc.render.fps, sc.frame_start, sc.frame_end = FPS, 1, END

# ---------------- the boat ----------------
bpy.ops.import_scene.fbx(filepath=BOAT_FBX)
boat = bpy.data.objects.new("Boat", None); sc.collection.objects.link(boat)
hull = None
for o in list(sc.objects):
    if o.type == "MESH" and o.name.startswith("UCX_"):
        bpy.data.objects.remove(o)
    elif o.type == "MESH":
        o.parent = boat; hull = o
HULLC = {"Body_0": (0.92, 0.92, 0.90, 1), "Body_1": (0.75, 0.12, 0.10, 1), "DarkTrim": (0.12, 0.12, 0.13, 1),
         "Windows": (0.25, 0.42, 0.55, 1), "HeadLight": (1, 1, 0.8, 1)}
for m in hull.data.materials:
    m.diffuse_color = HULLC.get(m.name, (0.62, 0.66, 0.70, 1))
dg = bpy.context.evaluated_depsgraph_get()


def deck_z(x, y=0.0):
    hit, loc, *_ = sc.ray_cast(dg, Vector((x, -y, 20)), Vector((0, 0, -1)))
    return loc.z if hit else 0.0


# the divider between the cargo deck (x -2.65..+0.15) and the engine well: a 0.98 m high top, x -3.25..-2.85
ATT_X, ATT_Y = -3.05, -0.5
ATT_Z = max(deck_z(ATT_X + dx, ATT_Y + dy) for dx in (-0.2, 0, 0.2) for dy in (-0.45, 0, 0.45)) + 0.004
DROP_XY = (-1.95, 0.40)                                  # the sack's place on the cargo deck (boat m, UE axes)
DROP_Z = max(deck_z(DROP_XY[0] + dx, DROP_XY[1] + dy) for dx in (-0.4, 0, 0.4) for dy in (-0.4, 0, 0.4)) + 0.02
print("SHOWREEL5 plate z", round(ATT_Z, 3), "drop deck z", round(DROP_Z, 3))

# ---------------- the crane ----------------
col = bpy.data.collections.new("Fishing"); sc.collection.children.link(col)
def link(o):
    for c in o.users_collection: c.objects.unlink(o)
    col.objects.link(o); return o
def empty(name, parent, loc):
    e = bpy.data.objects.new(name, None); col.objects.link(e); e.parent = parent; e.location = loc; return e
def key(o, path, f, v):
    setattr(o, path, v); o.keyframe_insert(path, frame=f)
def ease(t):
    t = min(1.0, max(0.0, t)); return t * t * t * (t * (6 * t - 15) + 10)

att = empty("Attachment", boat, (ATT_X, -ATT_Y, ATT_Z))
base = link(fm.crane_base().finish()); base.parent = att
slew = empty("Slew", att, fm.U(0, 0, fm.SLEW_Z)); turret = link(fm.crane_slew().finish()); turret.parent = slew
h1 = empty("H1", slew, fm.U(0, 0, fm.HINGE - fm.SLEW_Z)); s1 = link(fm.crane_s1().finish()); s1.parent = h1
k1 = empty("K1", h1, fm.U(0, 0, fm.L1)); s2 = link(fm.crane_s2().finish()); s2.parent = k1
k2 = empty("K2", k1, fm.U(0, 0, -fm.L2)); s3 = link(fm.crane_s3().finish()); s3.parent = k2
tip = empty("Tip", k2, fm.U(0, fm.HOOK_Y, fm.L3 + 0.11))   # under the bracket's sheave

DP_PSI, DP_PHI = fm.spot_pose(DROP_XY[0] - ATT_X, DROP_XY[1] - ATT_Y)
P = lambda psi, phi: (psi,) + tuple(phi)
F = {k: P(0.0, v) for k, v in fm.POSES.items()}
F["folded_fwd"] = (0.0, 0.0, 540.0, 0.0)
DP = (DP_PSI, DP_PHI[0], DP_PHI[1], DP_PHI[2])
STOW_DP = (DP_PSI,) + F["stow"][1:]
KEYS = [(1, F["folded"]), (40, F["folded"]), (104, F["trawl"]), (300, F["trawl"]), (325, F["lift"]), (350, F["over"]),
        (372, F["stow"]), (395, F["folded_fwd"]), (430, F["folded_fwd"]), (446, (DP_PSI, 0.0, 540.0, 0.0)),
        (457, (DP_PSI, -5.0, 450.0, 40.0)),                  # unfold high first: the sack clears the gunwale and cabin
        (468, DP),
        (510, DP), (525, STOW_DP), (548, F["folded_fwd"])]
print("SHOWREEL5 drop pose", round(DP_PSI, 1), [round(v, 1) for v in DP_PHI])
def pose_at(f):
    for (f0, a), (f1, b) in zip(KEYS, KEYS[1:]):
        if f0 <= f <= f1:
            t = ease((f - f0) / max(1, f1 - f0))
            return tuple(pa + (pb - pa) * t for pa, pb in zip(a, b))
    return KEYS[-1][1]
for f in range(1, END + 1):
    psi, p1, p2, p3 = pose_at(f)
    t1, t2, t3 = fm.joint_angles((p1, p2, p3))
    key(slew, "rotation_euler", f, (0, 0, math.radians(-psi)))
    key(h1, "rotation_euler", f, (0, math.radians(t1), 0))
    key(k1, "rotation_euler", f, (0, math.radians(t2), 0))
    key(k2, "rotation_euler", f, (0, math.radians(t3), 0))

# ---------------- the water: the same kind of wave sum the plugin rides (sea::surface) ----------------
def wave(x, y, f):
    t = f / FPS
    return (0.22 * math.sin(2 * math.pi * x / 16.0 - 1.1 * t) + 0.12 * math.sin(2 * math.pi * (0.7 * x + 0.7 * y) / 7.5 - 1.9 * t)
            + 0.05 * math.sin(2 * math.pi * (0.3 * x - 0.95 * y) / 3.1 - 2.7 * t))

# ---------------- the net: origin = the headline's middle; the netting is re-skinned every frame ----------------
# Like the Snodo bus's bellows (a PoseableMesh whose bones its plugin poses every frame), the net is ONE continuous skin
# whose edge is driven: on landing its outer edge (headline + footrope) spreads into a wide arc, the headline lying ON
# the waves with its floats; the rows behind blend back into the funnel; the cod end swells with the catch.
net = empty("NetRoot", boat, (0, 0, 0))
grid = link(fm.net_grid()); grid.parent = net
REST = [v.co.copy() for v in grid.data.vertices]
FULL = [kb.co.copy() for kb in grid.data.shape_keys.key_blocks["Full"].data]
grid.shape_key_clear()
SEG, NRING = 56, 36
wf = grid.modifiers.new("cords", "WIREFRAME"); wf.thickness = 0.014; wf.use_replace = True
SPREAD_W, SPREAD_FWD, FOOT_Z = 7.2, 1.6, -2.3            # the spread mouth: 7.2 m across, wings 1.6 m forward, footrope depth
def arc(u, w=SPREAD_W, fwd=SPREAD_FWD):
    """net-space (UE x, y) of the spread edge at u (0 port wing .. 1 starboard wing)."""
    a = math.pi * (u - 0.5)
    return fwd * (1 - math.cos(a)), (w / 2) * math.sin(a)
DOORS5 = [(4.4, y, -1.4) for y in (-3.9, 3.9)]
from mathutils import Matrix
doors = fm.Part("SM_BT_TrawlDoors")
for d in DOORS5:
    doors.box(fm.U(*d), (0.9, 0.10, 0.65), "Rubber", rot=Matrix.Rotation(math.radians(-18 if d[1] < 0 else 18), 4, "Z"))
rig = link(doors.finish()); rig.parent = net
wire_proto = fm.wire().finish(); link(wire_proto); wire_proto.hide_render = True; wire_proto.hide_viewport = True
def wire_obj(name, radius):
    o = bpy.data.objects.new(name, wire_proto.data); col.objects.link(o); o.parent = boat; o["r"] = radius; return o
def line_key(o, f, a, b, vis):
    """o spans boat-space points a -> b (the proto runs along -Z from its origin)."""
    d = b - a
    L = max(0.01, d.length)
    q = Vector((0, 0, -1)).rotation_difference(d.normalized()) if d.length > 1e-6 else Vector((0, 0, 1)).to_track_quat("Z", "Y")
    o.rotation_mode = "QUATERNION"
    key(o, "location", f, a); key(o, "rotation_quaternion", f, q); key(o, "scale", f, (o["r"] * 2, o["r"] * 2, L))
    o.hide_render = not vis; o.keyframe_insert("hide_render", frame=f)
warps = [wire_obj("WarpP", 0.022), wire_obj("WarpS", 0.022)]
whip = wire_obj("Whip", 0.016)
float_proto = link(fm.net_float().finish()); float_proto.hide_render = True; float_proto.hide_viewport = True
NHL = 13
floats = []
for i in range(NHL):
    o = bpy.data.objects.new(f"Float{i}", float_proto.data); col.objects.link(o); o.parent = boat; floats.append(o)
headline = [wire_obj(f"Head{i}", 0.014) for i in range(NHL - 1)]
footrope = [wire_obj(f"Foot{i}", 0.045) for i in range(NHL - 1)]
bridles = [wire_obj(f"Bridle{i}", 0.016) for i in range(4)]       # door -> headline wing, door -> footrope wing (x2)

# fish swimming into the cod end (the Sea plugin's own models), and the full sack's fish
SPECIES = fm.REGIONS["Coastal"]
proto = {}
for sp in SPECIES:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(fm.FISH_DIR, sp + ".fbx"))
    new = [x for x in bpy.data.objects if x not in before]
    m = next(x for x in new if x.type == "MESH")
    for x in new:
        if x is not m: bpy.data.objects.remove(x)
    m.hide_render = True; m.hide_viewport = True
    for mt in m.data.materials:
        mt.diffuse_color = {"Silver": (0.75, 0.78, 0.82, 1), "White": (0.92, 0.92, 0.9, 1), "Orange": (0.95, 0.45, 0.1, 1)}[sp]
    proto[sp] = m
def fish_copy(sp, parent, loc, size, f_on, f_off=None, seed=0):
    m = proto[sp]
    o = bpy.data.objects.new(f"{sp}_c", m.data); col.objects.link(o); o.parent = parent
    o.scale = [size / (max(m.dimensions) or 0.1)] * 3
    o.location = loc
    for f, h in ((1, True), (f_on, False)) + (((f_off, True),) if f_off else ()):
        o.hide_render = h; o.keyframe_insert("hide_render", frame=f)
    for f in range(f_on, (f_off or END) + 1, 6):
        key(o, "rotation_euler", f, (math.radians(10 * math.sin(f / 3 + seed)), math.radians(90),
                                     math.radians(90 + 25 * math.sin(seed) + 12 * math.sin(f / 4 + seed * 2))))
    return o
N_NET = 56
for i in range(N_NET):
    t = 0.62 + 0.35 * ((i * 37) % 100) / 100
    a = 2 * math.pi * ((i * 53) % 100) / 100
    rr = 0.55 * (((i * 71) % 100) / 100) ** 0.5
    x, ry, rz, cz = fm.net_ring(t)
    sw = 1 + 1.7 * max(0, (t - 0.55) / 0.45) ** 1.5
    cz -= 0.25 * math.sin(math.pi * t) + 1.1 * max(0, t - 0.6)
    fish_copy(SPECIES[i % 3], grid, fm.U(x + 0.6 * t, math.cos(a) * ry * sw * rr, cz + math.sin(a) * rz * sw * rr - 0.15 * rz),
              0.32 + 0.08 * ((i * 13) % 5) / 4, 140 + int(110 * i / N_NET), 300, seed=i)

sk = link(fm.sack().finish()); sk.parent = boat
swf = sk.modifiers.new("cords", "WIREFRAME"); swf.thickness = 0.016; swf.use_replace = True
for i in range(18):
    a = 2 * math.pi * i / 18
    fish_copy(SPECIES[i % 3], sk, fm.U(0.30 * math.cos(a * 3), 0.27 * math.sin(a * 2), -0.55 - 0.55 * ((i * 7) % 9) / 9),
              0.30, 262, seed=i + 50)
hook = link(fm.hook_block().finish()); hook.parent = boat
bag = link(fm.bag_stowed().finish()); bag.parent = hook

# ---------------- the timeline of the net, the floats, the lines, the sack ----------------
NET_OUT = 10.0                     # the headline trails this far behind the hook (boat m)
PAY = (104, 140); HAUL = (260, 300)
LOWER = (468, 486); RELEASE = 486; HOOK_UP = (488, 500)
SPREAD = (140, 168); GATHER = (258, 274)
def net_state(f):
    """(net scale 0..1, visible): out from PAY until the haul is wound in."""
    if f < PAY[0] or f >= HAUL[1]: return 0.0, False
    if f < PAY[1]: return max(0.04, ease((f - PAY[0]) / (PAY[1] - PAY[0]))), True
    if f < GATHER[1]: return 1.0, True
    return max(0.04, 1 - ease((f - GATHER[1]) / (HAUL[1] - GATHER[1]))), True
def spread_at(f):
    return ease((f - SPREAD[0]) / (SPREAD[1] - SPREAD[0])) * (1 - ease((f - GATHER[0]) / (GATHER[1] - GATHER[0])))
def fill_at(f):
    return ease((f - 140) / (255 - 140))
STATE = {}                       # frame -> (spread, fill, root, scale) for the skin handler

def edge_points(f, root, s_, bw, inv, sp):
    """the edge this frame, boat space: headline points (on the waves once spread) and footrope points under them."""
    head, foot = [], []
    for i in range(NHL):
        u = i / (NHL - 1)
        ax, ay = arc(u, SPREAD_W * sp + 3.8 * (1 - sp), SPREAD_FWD * sp)
        p = root + Vector(fm.U(ax, ay, 0.0)) * s_
        w = bw @ p
        sea = wave(w.x, w.y, f) + 0.06
        if w.z <= sea + 0.3:                                       # down at the water: the float rides the wave
            w.z = sea
            p = inv @ w
        head.append(p)
        foot.append(root + Vector(fm.U(ax * 0.85, ay * 0.85, FOOT_Z * sp - 2.2 * (1 - sp))) * s_)
    return head, foot

for f in range(1, END + 1):
    sc.frame_set(f)
    inv = boat.matrix_world.inverted()
    tw = inv @ tip.matrix_world.translation                       # the hook point (boat space)
    s_, nv = net_state(f)
    out = Vector((tw.x - NET_OUT, tw.y, 0.0))                     # the headline's middle when fully out, at mean sea level
    root = tw.lerp(out, s_)
    key(net, "location", f, root); key(net, "scale", f, (s_, s_, s_))
    grid.hide_render = rig.hide_render = not nv
    grid.keyframe_insert("hide_render", frame=f); rig.keyframe_insert("hide_render", frame=f)
    bw = boat.matrix_world
    sp = spread_at(f) if nv else 0.0
    head, foot = edge_points(f, root, s_, bw, inv, sp)
    STATE[f] = (sp, fill_at(f), root.copy(), s_)
    for i in range(NHL):
        key(floats[i], "location", f, head[i])
        floats[i].hide_render = not nv; floats[i].keyframe_insert("hide_render", frame=f)
    for i in range(NHL - 1):
        line_key(headline[i], f, head[i], head[i + 1], nv)
        line_key(footrope[i], f, foot[i], foot[i + 1], nv)
    for k, d in enumerate(DOORS5):
        dp = root + Vector(fm.U(*d)) * s_
        end = 0 if d[1] < 0 else NHL - 1
        line_key(bridles[2 * k], f, dp, head[end], nv)
        line_key(bridles[2 * k + 1], f, dp, foot[end], nv)
    warp_from = tw - Vector((0, 0, 0.62))                          # the hook block's throat (the hook hangs 0.35 under the tip)
    for wo, d in zip(warps, DOORS5):
        line_key(wo, f, warp_from, root + Vector(fm.U(*d)) * s_, nv)
    # the sack: grows at the hook while the net comes in; carried; lowered on "Drop cargo"; left on the deck as cargo
    if f < HAUL[0]:
        ring, ssc, svis = tw - Vector((0, 0, 0.30)), 0.3, False
    elif f < HAUL[1]:
        ssc = 0.3 + 0.7 * ease((f - HAUL[0]) / (HAUL[1] - HAUL[0])); ring, svis = tw - Vector((0, 0, 0.30)), True
    elif f < LOWER[0]:
        ring, ssc, svis = tw - Vector((0, 0, 0.30)), 1.0, True
    elif f <= RELEASE:
        hang = tw.z - 0.30
        ssc, svis = 1.0, True
        land = DROP_Z + 1.375                                     # the sack's ring when its bottom is on the deck
        ring = Vector((tw.x, tw.y, hang + (land - hang) * ease((f - LOWER[0]) / (LOWER[1] - LOWER[0]))))
    else:
        ring, ssc, svis = Vector((DROP_XY[0], -DROP_XY[1], DROP_Z + 1.375)), 1.0, True
    key(sk, "location", f, ring); key(sk, "scale", f, (ssc, ssc, ssc))
    sk.hide_render = not svis; sk.keyframe_insert("hide_render", frame=f)
    # hook block: on the sack's ring while it carries it, then back up the line to the tip
    if f <= RELEASE and f >= HAUL[0]:
        hk = ring + Vector((0, 0, 0.29 * ssc))
    elif f > RELEASE:
        u = ease((f - HOOK_UP[0]) / (HOOK_UP[1] - HOOK_UP[0]))
        hk = (Vector((DROP_XY[0], -DROP_XY[1], DROP_Z + 1.375 + 0.29))).lerp(tw - Vector((0, 0, 0.35)), u)
    else:
        hk = tw - Vector((0, 0, 0.35))
    key(hook, "location", f, hk)
    line_key(whip, f, tw, hk, True)
    bag_vis = f < PAY[0] or f > RELEASE + 6
    bag.hide_render = not bag_vis; bag.keyframe_insert("hide_render", frame=f)
    hook.hide_render = False; hook.keyframe_insert("hide_render", frame=f)

# ---------------- the netting skin, every frame (after the animation): the edge follows the floats ----------------
NBLEND = 10
def skin(scene, *_):
    f = scene.frame_current
    sp, fill, root, s_ = STATE.get(f, (0.0, 0.0, Vector(), 1.0))
    me = grid.data
    bw = boat.matrix_world
    head, foot = edge_points(f, root, s_, bw, bw.inverted(), sp) if sp > 0.001 else (None, None)
    for j in range(NRING):
        wgt = (1 - j / NBLEND) ** 2 if (head and j < NBLEND) else 0.0
        for k in range(SEG):
            i = j * SEG + k
            r = REST[i].lerp(FULL[i], fill)
            if wgt > 0:
                a = 2 * math.pi * (k + 0.5 * (j % 2)) / SEG
                u = 0.5 - 0.5 * math.cos(a)                          # around the ring: port wing .. starboard wing
                fu = min(NHL - 1.001, u * (NHL - 1)); i0 = int(fu); t = fu - i0
                hp, fp = head[i0].lerp(head[i0 + 1], t), foot[i0].lerp(foot[i0 + 1], t)
                lift = math.sin(a)                                   # top of the ring -> headline, bottom -> footrope
                e = fp.lerp(hp, 0.5 + 0.5 * max(-1.0, min(1.0, lift * 4)))
                el = (e - root) / s_                                 # net space (the root has no rotation)
                el.x -= 0.70 * j                                     # the rows behind trail back from the edge
                r = r.lerp(el, wgt * sp)
            me.vertices[i].co = r
    me.update()
bpy.app.handlers.frame_change_post.append(skin)

# ---------------- the boat: cruise, drag with the net out, idle while dropping the catch ----------------
x, xs = 0.0, []
for f in range(1, END + 1):
    outn = ease((f - PAY[0]) / 34) * (1 - ease((f - HAUL[0]) / 30))
    v = 4.0 - 1.8 * outn * (0.6 + 0.4 * ease((f - 140) / 110))
    if f > 380: v *= 1 - 0.8 * ease((f - 380) / 40)               # slows to drop the catch
    x += v / FPS; xs.append(x)
for f in range(1, END + 1, 4):
    key(boat, "location", f, (xs[f - 1], 0, 0.10 * math.sin(f / 13)))
    key(boat, "rotation_euler", f, (math.radians(1.0 * math.sin(f / 17)), math.radians(1.2 * math.sin(f / 11)), 0))

# ---------------- clearance, every frame ----------------
def wbvh(o):
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh(); mw = ev.matrix_world
    t = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    ev.to_mesh_clear(); return t
CRANE = [base, turret, s1, s2, s3]
PAIRS = [(hull, o) for o in CRANE + [bag, sk, hook, grid, rig, whip] + warps] + \
        [(s1, s3), (base, s2), (base, s3), (turret, s2), (turret, s3)] + \
        [(sk, o) for o in CRANE] + [(bag, o) for o in CRANE] + [(hook, o) for o in [base, turret, s1, s2]] + \
        [(o, c) for o in [grid, rig] + warps + bridles for c in CRANE] + [(hull, o) for o in bridles + headline + footrope]
bad = []
for f in range(1, END + 1, 1 if CHECK_ONLY or STEP == 1 else 2):
    sc.frame_set(f)
    cache = {}
    for a, b in PAIRS:
        if a.hide_render or b.hide_render: continue
        for o in (a, b):
            if o.name not in cache: cache[o.name] = wbvh(o)
        if cache[a.name].overlap(cache[b.name]):
            bad.append((f, a.name, b.name))
if bad:
    import collections
    summ = collections.defaultdict(list)
    for f, a, b in bad: summ[(a, b)].append(f)
    print("SHOWREEL5 CLEARANCE FAIL", len(bad), {k: (v[0], v[-1], len(v)) for k, v in summ.items()}); sys.exit(1)
print("SHOWREEL5 clearance ok: every frame, %d pairs" % len(PAIRS))
if CHECK_ONLY:
    sys.exit(0)

# ---------------- water mesh following the boat, waves by frame ----------------
bpy.ops.mesh.primitive_grid_add(x_subdivisions=90, y_subdivisions=36, size=1)
water = bpy.context.object
water.scale = (180, 72, 1)
bpy.ops.object.transform_apply(scale=True)
wm = bpy.data.materials.new("Water"); wm.diffuse_color = (0.0, 0.30, 0.40, 0.40); water.data.materials.append(wm)
base_co = [v.co.copy() for v in water.data.vertices]
def water_frame(scene, *_):
    f = scene.frame_current
    cx = xs[min(len(xs), max(1, f)) - 1] - 30
    water.location = (cx, 0, 0)
    for v, b0 in zip(water.data.vertices, base_co):
        v.co.z = wave(cx + b0.x, -b0.y, f)
    water.data.update()
bpy.app.handlers.frame_change_pre.append(water_frame)

# ---------------- camera + captions ----------------
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam)
sc.camera = cam; cam.data.lens = 30
tgt = bpy.data.objects.new("Tgt", None); sc.collection.objects.link(tgt)
tr = cam.constraints.new("TRACK_TO"); tr.target = tgt; tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"
NETC = ATT_X - 4.6 - NET_OUT - 3.5
SHOTS = [(1, (ATT_X - 3.5, -5.5, 3.4), (ATT_X, -0.4, 2.0)), (40, (ATT_X - 5, -6, 4.0), (ATT_X - 0.5, 0, 2.3)),
         (110, (ATT_X - 16, -15, 9), (ATT_X - 8, 0, 0.0)), (160, (NETC + 6, -9, 3.6), (NETC + 1, 0, -1.2)),
         (240, (NETC - 1, -7.5, 3.2), (NETC + 2, 0, -1.6)), (290, (ATT_X - 14, -13, 7), (ATT_X - 6, 0, 1.5)),
         (360, (ATT_X - 4, -7, 4.5), (ATT_X, 0, 2.4)), (430, (ATT_X - 3.2, -5.5, 3.6), (ATT_X + 0.2, 0, 2.2)),
         (490, (DROP_XY[0] - 3.5, -6.5, 4.2), (DROP_XY[0], 0, 1.0)), (548, (ATT_X - 3.5, -5.5, 3.2), (ATT_X + 0.4, -0.2, 1.9))]
def lerp3(a, b, t): return tuple(p + (q - p) * t for p, q in zip(a, b))
for f in range(1, END + 1, 2):
    for (f0, c0, t0), (f1, c1, t1) in zip(SHOTS, SHOTS[1:]):
        if f0 <= f <= f1:
            u = ease((f - f0) / (f1 - f0)); c, t = lerp3(c0, c1, u), lerp3(t0, t1, u); break
    key(cam, "location", f, (xs[f - 1] + c[0], c[1], c[2])); key(tgt, "location", f, (xs[f - 1] + t[0], t[1], t[2]))
def text(body, f0, f1, row=0, size=0.5, color=(0.02, 0.03, 0.08, 1)):
    bpy.ops.object.text_add()
    t = bpy.context.object; t.data.body = body; t.data.size = size * 0.25
    tm = bpy.data.materials.new("Txt"); tm.diffuse_color = color; t.data.materials.append(tm)
    t.parent = cam; t.location = (-6.6 * 0.25, (3.5 - 0.75 * row) * 0.25, -3)
    for f, h in ((1, True), (f0, False), (f1, True)):
        t.hide_render = h; t.keyframe_insert("hide_render", frame=f)
for body, f0, f1 in (("1  Folded on the divider: no cargo room taken", 1, 40),
                     ("2  Unfolds, the net pays out", 40, 140),
                     ("3  It lands: the outer edge spreads on the water, floats riding the waves", 140, 200),
                     ("4  Trawling: the net fills with fish, sagging with the weight", 200, 260),
                     ("5  Haul: the edge gathers, the net winds into one full sack", 260, 300),
                     ("6  Retracted with the catch aboard", 300, 430),
                     ("7  Drop cargo: the sack goes onto the cargo deck", 430, 500),
                     ("8  One sack = one load of Fresh Fish (coastal): your cargo", 500, END + 1)):
    text(body, f0, f1)
for n in range(6):
    text(f"coastal waters: net {20 * n}% full   speed {100 - 9 * n}%", 140 + n * 20, 140 + (n + 1) * 20 if n < 5 else 260, row=1, size=0.38)
text("[F]  Drop cargo", 398, 432, row=1, size=0.46, color=(0.95, 0.75, 0.05, 1))

sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light, sh.color_type = "STUDIO", "MATERIAL"
sh.show_shadows, sh.show_cavity, sh.show_specular_highlight = True, True, False
sc.display.render_aa = "8"
sc.world = bpy.data.worlds.new("W"); sc.world.color = (0.55, 0.70, 0.85)
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = os.path.join(OUT, "frames", "")
sc.frame_step = STEP
bpy.ops.render.render(animation=True)
print("SHOWREEL5 done", OUT)
