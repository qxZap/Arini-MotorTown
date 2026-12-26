"""Fishing-net attachment + fish-crate cargo meshes (20 Dec 2026, design: FISHING_DESIGN.md).

blender -b --python fish_models.py -- <out dir> [<species fbx dir>]          -> <out>/*.fbx + <out>/models.json (sizes, tris, closed check)
imported as a module by showreel.py (build() returns the objects without exporting).

Unreal axes in metres, Blender y = -UE y (the davit/tug convention). Every object is a set of CLOSED solids (asserted:
each edge has exactly two faces, consistent winding). Material slot names are what the import maps to game materials:
  Paint (the attachment's paintable steel, like Maja's AttachmentPaintSlots "Paint"), Steel, Rubber, Net, Float, Crate,
  Ice, Fish, Wood.

  The net crane (v3, 20 Dec 2026): a folding three-section crane on a slewing turret; folded a 3.4 m mast on a 0.9 m plate
  that fits any deck; +X = the boat's bow, it trawls over -X. Pivots and poses: HINGE, L1-L3, Y1-Y3, HOOK_Y, POSES,
  spot_pose() below (the plugin mirrors them). SM_BT_NetCraneBase (fixed), SM_BT_NetCraneSlew (yaw at SLEW_Z),
  SM_BT_NetCraneS1/S2/S3 (pitch at their heel pins); the hook hangs from S3's side bracket, HOOK_Y outboard.
  SM_BT_NetBagStowed    the net bundled under the tip when folded.
  SM_BT_TrawlNet        the rig in the water, origin = the tow point: warps, otter boards, headline floats, footrope, the
                        funnel to the cod end, 17.5 m aft and 5 m down; it pays out (scale X 0.04 -> 1, Y/Z 0.3 -> 1).
  SM_BT_FishCrates_<Coastal|Reef|Deep>  the catch rows' cargo: a 120 x 80 pallet, 2 x 2 x 2 blue crates, ice, and the Sea
                        plugin's own fish models on top (Coastal: Silver/White/Orange, Reef: Butterflyfish/Surgeonfish/
                        WrasseHumphead, Deep: Cod/GrouperRed/GrouperSaddle), 1.20 x 0.80 x 0.83 m, pivot bottom centre.
                        The fish keep the pack's own material slot (ocean-opaque*, the sea-life palette MI in game); they
                        are the pack meshes as shipped, not generated solids, so the closed check covers the rest only.
"""
import bpy, bmesh, sys, os, math, json
from mathutils import Vector, Matrix

U = lambda x, y, z: Vector((x, -y, z))          # UE metres -> Blender
COLORS = {"Paint": (0.95, 0.55, 0.08, 1), "Steel": (0.42, 0.44, 0.47, 1), "Rubber": (0.06, 0.06, 0.06, 1), "Rope": (0.70, 0.56, 0.34, 1),
          "Face": (0.93, 0.93, 0.89, 1), "Green": (0.10, 0.60, 0.15, 1), "Amber": (0.95, 0.60, 0.05, 1),
          "Red": (0.80, 0.08, 0.05, 1), "Needle": (0.85, 0.10, 0.05, 1),
          # AP gauge (an instrument, backlit): every "Glow*" slot gets M_BT_Glow (w_crane_mats: emissive vertex colour)
          "GlowFace": (0.92, 0.90, 0.80, 1), "GlowGreen": (0.10, 0.75, 0.20, 1), "GlowAmber": (1.00, 0.62, 0.05, 1),
          "GlowRed": (0.95, 0.08, 0.04, 1), "GlowNeedle": (1.00, 0.35, 0.02, 1), "Tick": (0.04, 0.04, 0.05, 1),
          "Net": (0.10, 0.30, 0.20, 1), "Float": (0.95, 0.35, 0.05, 1), "Crate": (0.08, 0.32, 0.75, 1),
          "Ice": (0.88, 0.94, 0.98, 1), "Strap": (0.85, 0.75, 0.10, 1), "Fish": (0.70, 0.74, 0.78, 1), "Wood": (0.55, 0.38, 0.20, 1)}


def mat(name):
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials.new(name)
        m.diffuse_color = COLORS[name]
    return m


class Part:
    """One output mesh: closed pieces added with a material each."""
    def __init__(self, name):
        self.name, self.bm, self.mats = name, bmesh.new(), []

    def _mi(self, m):
        if m not in self.mats: self.mats.append(m)
        return self.mats.index(m)

    def _tag(self, geom, m):
        i = self._mi(m)
        for f in [g for g in geom if isinstance(g, bmesh.types.BMFace)]: f.material_index = i

    def box(self, c, s, m, rot=None):
        mtx = Matrix.Translation(c) @ (rot or Matrix.Identity(4)) @ Matrix.Diagonal((*s, 1))
        r = bmesh.ops.create_cube(self.bm, size=1.0, matrix=mtx)
        self._tag(list({f for v in r["verts"] for f in v.link_faces}), m)

    def cyl(self, p0, p1, r, m, seg=12, r1=None):
        d = Vector(p1) - Vector(p0)
        rot = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        mtx = Matrix.Translation((Vector(p0) + Vector(p1)) / 2) @ rot
        res = bmesh.ops.create_cone(self.bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r1 is None else r1,
                                    depth=d.length, matrix=mtx)
        self._tag(list({f for v in res["verts"] for f in v.link_faces}), m)

    def tube(self, p0, p1, r_out, r_in, m, seg=16):
        """A closed bored cylinder (an eye with its bore): outer and inner walls and two annular ends."""
        d = Vector(p1) - Vector(p0)
        rot = d.normalized().to_track_quat("Z", "Y").to_matrix()
        i = self._mi(m)
        ring = lambda z, r: [self.bm.verts.new(Vector(p0) + rot @ Vector((math.cos(a) * r, math.sin(a) * r, z)))
                             for a in [2 * math.pi * k / seg for k in range(seg)]]
        L = d.length
        o0, o1, i0, i1 = ring(0, r_out), ring(L, r_out), ring(0, r_in), ring(L, r_in)
        for k in range(seg):
            n = (k + 1) % seg
            for q in ((o0[k], o0[n], o1[n], o1[k]), (i0[n], i0[k], i1[k], i1[n]), (o0[n], o0[k], i0[k], i0[n]), (o1[k], o1[n], i1[n], i1[k])):
                self.bm.faces.new(q).material_index = i

    def sweep(self, pts, radii, m, seg=10, closed=False):
        """One continuous tube along a path (rings, eyes, the hook's bend): no joints, so no shared faces between pieces.
        Open paths are capped at both ends."""
        pts = [Vector(q) for q in pts]; n = len(pts); i = self._mi(m)
        rings, prev_x = [], None
        for k in range(n):
            if closed: t = (pts[(k + 1) % n] - pts[k - 1]).normalized()
            else: t = (pts[min(k + 1, n - 1)] - pts[max(k - 1, 0)]).normalized()
            x = (prev_x - t * prev_x.dot(t)) if prev_x is not None else t.orthogonal()
            x.normalize(); y = t.cross(x); prev_x = x
            r = radii[k] if isinstance(radii, (list, tuple)) else radii
            rings.append([self.bm.verts.new(pts[k] + (x * math.cos(a) + y * math.sin(a)) * r) for a in [2 * math.pi * j / seg for j in range(seg)]])
        for k in range(n if closed else n - 1):
            A, B = rings[k], rings[(k + 1) % n]
            for j in range(seg):
                self.bm.faces.new((A[j], A[(j + 1) % seg], B[(j + 1) % seg], B[j])).material_index = i
        if not closed:
            self.bm.faces.new(list(reversed(rings[0]))).material_index = i
            self.bm.faces.new(rings[-1]).material_index = i

    def sphere(self, c, s, m, seg=10):
        res = bmesh.ops.create_uvsphere(self.bm, u_segments=seg, v_segments=max(4, seg // 2), radius=0.5,
                                        matrix=Matrix.Translation(c) @ Matrix.Diagonal((*s, 1)))
        self._tag(list({f for v in res["verts"] for f in v.link_faces}), m)

    def loft(self, rings, m, thick):
        """A closed thin-walled funnel: `rings` = [(centre Vector, ry, rz)], mouth open, the last ring closed (cod end).
        Outer and inner skins `thick` apart, bridged at the mouth, both capped at the end."""
        seg = 16
        def ring(c, ry, rz):
            return [self.bm.verts.new(c + Vector((0, math.cos(a) * ry, math.sin(a) * rz)))
                    for a in [2 * math.pi * k / seg for k in range(seg)]]
        outer = [ring(c, ry, rz) for c, ry, rz in rings]
        inner = [ring(c, max(ry - thick, 0.01), max(rz - thick, 0.01)) for c, ry, rz in rings]
        i = self._mi(m)
        def quad(a, b, cc, d):
            f = self.bm.faces.new((a, b, cc, d)); f.material_index = i
        for R in (outer, inner):
            for j in range(len(R) - 1):
                for k in range(seg):
                    quad(R[j][k], R[j][(k + 1) % seg], R[j + 1][(k + 1) % seg], R[j + 1][k])
        for k in range(seg):                                   # mouth lip
            quad(outer[0][k], outer[0][(k + 1) % seg], inner[0][(k + 1) % seg], inner[0][k])
        for R in (outer[-1], inner[-1]):                       # cod-end caps
            f = self.bm.faces.new(R); f.material_index = i

    def finish(self, collection=None):
        bm = self.bm
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bad = [e for e in bm.edges if len(e.link_faces) != 2]
        assert not bad, f"{self.name}: {len(bad)} open/non-manifold edges"
        for e in bm.edges:                                     # consistent winding: a shared edge runs opposite ways
            a, b = e.link_faces
            la = [l for l in a.loops if l.edge == e][0]; lb = [l for l in b.loops if l.edge == e][0]
            assert la.vert != lb.vert, f"{self.name}: inconsistent winding"
        for f in bm.faces: f.smooth = False
        me = bpy.data.meshes.new(self.name); bm.to_mesh(me); bm.free()
        for m in self.mats: me.materials.append(mat(m))
        o = bpy.data.objects.new(self.name, me)
        (collection or bpy.context.scene.collection).objects.link(o)
        return o


FISH_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sealife", "static")
REGIONS = {"Coastal": ["Silver", "White", "Orange"], "Reef": ["Butterflyfish", "Surgeonfish", "WrasseHumphead"],
           "Deep": ["Cod", "GrouperRed", "GrouperSaddle"]}
HINGE = 1.25
L1, L2, L3 = 2.2, 2.0, 1.6                     # three sections, the tip one shortest
Y1, Y2, Y3 = 0.0, 0.20, 0.38                   # each section in its own plane beside the last: they fold flat, never touch
W1, W2, W3 = 0.16, 0.14, 0.12                  # section widths across (y)
HOOK_Y = 0.90                                  # the tip's side bracket: the hook hangs outboard of every section, so a
                                               # hanging load can never meet the arm, whatever the pose
# poses as absolute section directions phi (deg from +Z, + = forward/+X), in the vertical XZ plane:
#   S1 points along +Z of its frame, S2 along -Z (it folds down beside S1), S3 along +Z (it folds up beside S2)
POSES = {"folded": (0.0, 180.0, 0.0), "trawl": (-35.0, 285.0, -120.0),
         "lift": (-15.0, 320.0, -20.0),       # the catch comes up high, aft, clear of the transom and the outboards
         "over": (-5.0, 360.0, 40.0),         # tip high over the column: the sack passes above every section
         "inboard": (-5.0, 390.0, 170.0),     # tip 1.1 m forward of the mount, over the deck: set-down
         "stow": (-5.0, 390.0, 0.0)}          # S3 folds up first, then S2 swings down beside S1


def joint_angles(phi):
    """Section directions -> the three hinge rotations about Y (Blender: +theta tips +Z toward +X)."""
    p1, p2, p3 = phi
    a2 = p2 + 180.0
    return p1, a2 - p1, p3 - a2


def tip_of(phi):
    """The S3 tip (tow point) in attachment metres (x forward, z up) for a pose."""
    p1, p2, p3 = [math.radians(a) for a in phi]
    x = L1 * math.sin(p1) + L2 * math.sin(p2) + L3 * math.sin(p3)
    z = HINGE + L1 * math.cos(p1) + L2 * math.cos(p2) + L3 * math.cos(p3)
    return x, z


SLEW_Z = 1.0                                   # the slew ring: the arm turns about the column from here up


def crane_base():
    """Fits on a bulkhead/divider top 0.45 m deep: a 0.45 x 0.9 m plate with two clamp lugs down its forward face."""
    p = Part("SM_BT_NetCraneBase")
    p.box(U(0, 0, 0.03), (0.45, 0.9, 0.06), "Paint")                        # deck plate (pieces below sink into it:
                                                                            # no two faces ever share a plane, 21 Dec AD)
    for y in (-0.33, 0.33):
        p.box(U(0.235, y, -0.10), (0.03, 0.14, 0.26), "Paint")             # clamp lugs on the forward face
        p.cyl(U(0.16, y, 0.05), U(0.16, y, 0.085), 0.03, "Steel", seg=6)   # bolt heads
        p.cyl(U(-0.16, y, 0.05), U(-0.16, y, 0.085), 0.03, "Steel", seg=6)
    p.cyl(U(0, 0, 0.045), U(0, 0, 0.955), 0.16, "Paint", seg=16)            # column
    for z in (0.25, 0.6):
        p.cyl(U(0, 0, z), U(0, 0, z + 0.03), 0.18, "Steel", seg=24)         # column bands (24 sides: no face shares the column's planes)
    p.cyl(U(0, 0, 0.94), U(0, 0, SLEW_Z - 0.005), 0.24, "Steel", seg=20)    # slew ring, fixed half
    p.box(U(-0.15, 0, 0.45), (0.12, 0.20, 0.26), "Steel")                   # valve block (aft side)
    # crane2 round 3: the two hoses up the column are gone (the user: no straight cables near the arm)
    gauge_dial(p)
    return p


# AP (user, 22 Dec: "no sense of depth, doesn't point where it should, reads as a model"): an INSTRUMENT. On each face
# (the dial faces fore and aft): a backplate, a backlit face (emissive) sunk 2.4 cm inside a bezel, a printed green /
# amber / red arc band, black ticks every 5 % (long at 0/25/50/75/100 %), a pivot boss, and the needle (separate mesh).
# One angle law for everything: a = -135 + 270 * fill (deg, 0 = up, + toward +Y; UE roll about +X), so the arc and the
# plugin's needle agree exactly: 0 % = -135, 70 % = 54, 90 % = 108, 100 % = +135.
GAUGE_C = (0.0, -0.31, 0.75)      # dial centre (UE m, base frame); the BP's "Gauge" needle component sits here
GAUGE_R = 0.15                    # housing / bezel outer radius
G_PLATE, G_FACE0, G_FACE, G_BEZ0, G_LIP = 0.012, 0.008, 0.016, 0.010, 0.040   # |x| of: plate top, face bottom/top, bezel foot, lip
G_FACE_R, G_BEZ_IN = 0.125, 0.127
G_ARC = (0.088, 0.108)            # arc band radii
G_NEEDLE_X = (0.0255, 0.0295)     # needle plate |x|; hub 0.0245..0.034 -- 6 mm over the scale, 6 mm under the lip
GAUGE_FACE = G_FACE               # (old name, kept for callers)


def gauge_angle(fill): return -135.0 + 270.0 * fill


def _arc_band(p, side, a0, a1, r0, r1, x0, x1, m, steps=24, C=None):
    """A closed flat annular sector on the face (printed scale): x0..x1 = |x| span on that side."""
    cx, cy, cz = C or GAUGE_C
    bm, mi = p.bm, p._mi(m)
    def ring(r, x): return [bm.verts.new(U(cx + side * x, cy + r * math.sin(math.radians(a)), cz + r * math.cos(math.radians(a))))
                            for a in [a0 + (a1 - a0) * k / steps for k in range(steps + 1)]]
    i0, o0, i1, o1 = ring(r0, x0), ring(r1, x0), ring(r0, x1), ring(r1, x1)
    for k in range(steps):
        for q in ((i0[k], o0[k], o0[k + 1], i0[k + 1]), (i1[k + 1], o1[k + 1], o1[k], i1[k]),
                  (o0[k], o1[k], o1[k + 1], o0[k + 1]), (i0[k + 1], i1[k + 1], i1[k], i0[k])):
            bm.faces.new(q).material_index = mi
    bm.faces.new((i0[0], i1[0], o1[0], o0[0])).material_index = mi
    bm.faces.new((o0[-1], o1[-1], i1[-1], i0[-1])).material_index = mi


def gauge_dial(p, C=None):
    """C: the dial centre (UE m, the part's frame); the crane's is GAUGE_C with a bracket to the column, others bring
    their own support. The faces look along +-X."""
    cx, cy, cz = C or GAUGE_C
    X = lambda x: cx + x
    p.cyl(U(X(-G_PLATE), cy, cz), U(X(G_PLATE), cy, cz), GAUGE_R, "Steel", seg=32)                 # backplate
    if C is None: p.box(U(0, (cy - GAUGE_R) / 2 + 0.005, cz), (0.014, abs(cy) - GAUGE_R + 0.03, 0.06), "Steel")   # bracket: column -> plate
    for side in (-1, 1):
        p.cyl(U(X(side * G_FACE0), cy, cz), U(X(side * G_FACE), cy, cz), G_FACE_R, "GlowFace", seg=32)    # backlit face, sunk in the plate
        p.tube(U(X(side * G_BEZ0), cy, cz), U(X(side * G_LIP), cy, cz), GAUGE_R + 0.003, G_BEZ_IN, "Rubber", seg=32)   # bezel: 2.4 cm deep recess
        p.cyl(U(X(side * (G_PLATE - 0.002)), cy, cz), U(X(side * (G_FACE + 0.0015)), cy, cz), 0.008, "Steel", seg=12)   # pivot boss
        # the scale: overlapping 1 deg, each a little thicker than the one before, so no two caps share a plane
        # bands overlap 4 deg round 70 % / 90 % (caps 2 deg off the ticks there), bottoms and tops 0.8-1 mm apart
        o = 2 / 270
        for (f0, f1, col, k) in ((0.0, 0.70 + o, "GlowGreen", 0), (0.70 - o, 0.90 + o, "GlowAmber", 1), (0.90 - o, 1.0, "GlowRed", 2)):
            _arc_band(p, side, gauge_angle(f0), gauge_angle(f1), G_ARC[0] + 0.0008 * k, G_ARC[1] - 0.0008 * k, G_FACE - 0.001 - 0.0008 * k, G_FACE + 0.0015 + 0.001 * k, col, C=(cx, cy, cz))
        for k in range(21):                                                                        # ticks every 5 %
            a = gauge_angle(k / 20); major = k % 5 == 0
            r0, r1 = (0.110, 0.123) if major else (0.114, 0.123)
            rm = (r0 + r1) / 2
            p.box(U(X(side * (G_FACE + 0.0010)), cy + rm * math.sin(math.radians(a)), cz + rm * math.cos(math.radians(a))),
                  (0.004, 0.006 if major else 0.003, r1 - r0), "Tick", rot=Matrix.Rotation(math.radians(a), 4, "X"))


def gauge_needle():
    """The needle (origin = the dial's axis; pointing up = roll 0 = 50 %): a tapered pointer to the arc's middle radius and
    a hub, on each face, 5 mm clear of the ticks/boss and inside the bezel lip (crane_check)."""
    p = Part("SM_BT_GaugeNeedle")
    for side in (-1, 1):
        x0, x1 = G_NEEDLE_X
        xs = sorted((side * x0, side * x1))
        p.box(U((xs[0] + xs[1]) / 2, 0, 0.045), (x1 - x0, 0.009, 0.090), "Tick")                  # pointer: black on the backlit face, to r 0.09
        p.box(U((xs[0] + xs[1]) / 2, 0, 0.095), (x1 - x0 - 0.001, 0.004, 0.014), "GlowNeedle")    # fine tip to r 0.102 (into the pointer)
        p.box(U((xs[0] + xs[1]) / 2, 0, -0.018), (x1 - x0 - 0.001, 0.012, 0.030), "Tick")         # counterweight tail
        h0, h1 = (x0 - 0.001, 0.032) if side > 0 else (-0.032, -(x0 - 0.001))
        p.cyl(U(h0, 0, 0), U(h1, 0, 0), 0.012, "Tick", seg=16)                                     # hub cap
    return p


# ---- AP: the Roll Net (user GO on proposal item 3): a side-mounted net drum, no arm ----
# Frame (UE m): origin on the deck under the drum's middle, drum axis along X (fore and aft), the net pays out over the
# fairlead roller on +Y (place the drum with +Y outboard). The plugin's hook point is the roller's top (ROLL_OUT).
ROLL_AXLE_Z, ROLL_CORE, ROLL_FLANGE, ROLL_HALF = 0.75, 0.30, 0.52, 0.60
ROLL_OUT = (0.0, 0.80, 1.00)      # fairlead roller top, where the rope leaves (fishing.hpp kRollOut, cm x100)
ROLL_GAUGE = (0.74, -0.10, 1.40)  # the gauge on a post over the +X stand (BP "Gauge" at 74,-10,140)
ROLL_DROP = (0.0, -0.95, 0.25)    # inboard of the drum on the deck: where a released sack goes (no boat drop point)


def roll_drum():
    p = Part("SM_BT_RollNetDrum")
    for y in (-0.42, 0.42):                                                 # skid rails on the deck
        p.box(U(0, y, 0.04), (1.70, 0.10, 0.08), "Paint")
    for x in (-0.72, 0.72):                                                 # A-frame stands, sunk into the rails
        for y in (-0.36, 0.36):
            p.box(U(x, y * 0.5, 0.42), (0.08, 0.08, 0.78), "Paint", rot=Matrix.Rotation(math.radians(-20 if y > 0 else 20), 4, "X"))
        p.box(U(x, 0, ROLL_AXLE_Z), (0.10, 0.20, 0.16), "Paint")            # bearing block
    p.cyl(U(-0.80, 0, ROLL_AXLE_Z), U(0.80, 0, ROLL_AXLE_Z), 0.05, "Steel", seg=12)   # axle through both bearings
    p.cyl(U(-ROLL_HALF + 0.03, 0, ROLL_AXLE_Z), U(ROLL_HALF - 0.03, 0, ROLL_AXLE_Z), ROLL_CORE, "Paint", seg=24)   # drum core
    for x in (-ROLL_HALF, ROLL_HALF - 0.04):                                # flanges
        p.cyl(U(x, 0, ROLL_AXLE_Z), U(x + 0.04, 0, ROLL_AXLE_Z), ROLL_FLANGE, "Paint", seg=32)
    p.cyl(U(-0.98, 0, ROLL_AXLE_Z), U(-0.78, 0, ROLL_AXLE_Z), 0.13, "Steel", seg=16)   # hydraulic drive motor (-X end)
    for x in (-0.66, 0.66):                                                 # fairlead arms out to +Y, outside the flanges
        p.box(U(x, 0.48, 0.92), (0.06, 0.70, 0.06), "Paint", rot=Matrix.Rotation(math.radians(-12), 4, "X"))
    p.cyl(U(-0.70, ROLL_OUT[1], ROLL_OUT[2] - 0.07), U(0.70, ROLL_OUT[1], ROLL_OUT[2] - 0.07), 0.07, "Rubber", seg=16)   # fairlead roller
    p.box(U(ROLL_GAUGE[0], ROLL_GAUGE[1], 1.04), (0.016, 0.06, 0.44), "Steel")   # gauge post from the stand top into the dial plate
    gauge_dial(p, ROLL_GAUGE)
    return p


def roll_wrap():
    """The net wound on the drum (BP "Bag": shown while the net is home): a bored wrap between the flanges, floats on it."""
    p = Part("SM_BT_RollNetWrap")
    p.tube(U(-ROLL_HALF + 0.055, 0, ROLL_AXLE_Z), U(ROLL_HALF - 0.055, 0, ROLL_AXLE_Z), ROLL_FLANGE - 0.06, ROLL_CORE + 0.01, "Net", seg=32)
    for k in range(6):
        a = k * math.pi / 3 + 0.3
        p.sphere(U(-0.30 + 0.12 * k, math.sin(a) * (ROLL_FLANGE - 0.02), ROLL_AXLE_Z + math.cos(a) * (ROLL_FLANGE - 0.02)), (0.09, 0.09, 0.09), "Float")
    return p


def crane_slew():
    """The turret: pivot = the slew axis at SLEW_Z (it yaws); carries the main hinge."""
    p = Part("SM_BT_NetCraneSlew")
    p.cyl(U(0, 0, 0.0), U(0, 0, 0.06), 0.26, "Steel", seg=20)               # slew ring, turning half
    for y in (-0.14, 0.14):
        p.box(U(0, y, 0.16), (0.30, 0.05, 0.28), "Paint")                   # hinge cheeks
    p.cyl(U(0, -0.19, HINGE - SLEW_Z), U(0, 0.19, HINGE - SLEW_Z), PIN_MAIN, "Steel", seg=16)   # main pin
    p.box(U(-0.18, 0, 0.115), (0.16, 0.20, 0.13), "Steel")                  # slew motor, sunk 5 mm into the ring
    return p


def spot_pose(sx, sy, p1=-5.0, p3=170.0):
    """Inverse kinematics for a set-down spot (crane-space metres, UE axes): the slew yaw psi (deg, UE: +x toward +y)
    and the inboard pose whose hook lands over (sx, sy). The hook sits HOOK_Y to the side of the arm's plane."""
    rr = sx * sx + sy * sy - HOOK_Y * HOOK_Y
    assert rr > 0.05, ("spot too close to the column", sx, sy)
    r = math.sqrt(rr)
    psi = math.degrees(math.atan2(sy, sx) - math.atan2(HOOK_Y, r))
    s2 = (r - L1 * math.sin(math.radians(p1)) - L3 * math.sin(math.radians(p3))) / L2
    assert -1 <= s2 <= 1, ("spot out of reach", sx, sy, r)
    return psi, (p1, 360.0 + math.degrees(math.asin(s2)), p3)


CLEAR = 0.008                                  # radial clearance of every pin in its bore (>= 5 mm everywhere)
PIN_MAIN = 0.055                               # the slew's main pin


def eye_dims(w, pin_r):
    """A section's heel eye: bored for the pin it turns on, with clearance, and a wall of at least 20 mm."""
    r_in = pin_r + CLEAR
    return r_in, max(w * 0.62, r_in + 0.02)


def _section(name, L, y, w, sign, heel_pin_r, end=None, tip=False):
    """A boom section: pivot at its heel pin (turning in a BORED eye, 21 Dec AD: no pin ever touches its bore), running
    `sign` along Z for L. `end` = (pin radius, y the pin reaches) for the pin into the next section's eye."""
    p = Part(name)
    z = lambda t: sign * t
    r_in, r_out = eye_dims(w, heel_pin_r)
    z0 = r_in + 0.012                                                       # the box starts clear of the bore
    p.box(U(0, y, z((z0 + L - 0.03) / 2)), (w + 0.02, w, L - 0.03 - z0), "Paint")         # box section
    p.tube(U(0, y - w / 2 - 0.02, 0), U(0, y + w / 2 + 0.02, 0), r_out, r_in, "Paint", seg=20)   # heel eye, bored
    hx = (w + 0.02) / 2                                                     # the box's side face
    if tip:
        p.box(U(0, y, z(L + 0.06)), (0.20, 0.16, 0.16), "Steel")            # tip block (sunk 1 cm into the box's end)
        p.box(U(0, (y + HOOK_Y) / 2 + 0.03, z(L + 0.05)), (0.12, HOOK_Y - y + 0.10, 0.10), "Paint")   # side bracket
        p.cyl(U(0, HOOK_Y - 0.05, z(L + 0.05)), U(0, HOOK_Y + 0.05, z(L + 0.05)), 0.11, "Rubber", seg=20)   # hook sheave
    else:
        pr, reach = end
        p.cyl(U(0, y - w / 2 - 0.02, z(L)), U(0, reach, z(L)), pr, "Steel", seg=16)     # end pin into the next eye
        p.cyl(U(0, reach - 0.012, z(L)), U(0, reach + 0.004, z(L)), pr + 0.012, "Steel", seg=12)   # its retaining cap
    # 24 Dec 2026: no rams (gone from the plugin too) and, crane2 round 3 (user: "straight cables with rectangular or round
    # extensions near the arms"), no hose run and clamps along the box: a plain section
    return p


PIN1, PIN2 = W1 * 0.4, W2 * 0.4                 # S1 -> S2 and S2 -> S3 pins
def crane_s1(): return _section("SM_BT_NetCraneS1", L1, Y1, W1, +1, PIN_MAIN, end=(PIN1, Y2 + W2 / 2 + 0.02 + 0.02))
def crane_s2(): return _section("SM_BT_NetCraneS2", L2, Y2, W2, -1, PIN1, end=(PIN2, Y3 + W3 / 2 + 0.02 + 0.02))
def crane_s3(): return _section("SM_BT_NetCraneS3", L3, Y3, W3, +1, PIN2, tip=True)


def bag_stowed():
    """Folded: the empty net bundled and strapped, hanging from the hook (origin = the hook ring)."""
    p = Part("SM_BT_NetBagStowed")
    p.sphere(U(0, 0, -0.42), (0.40, 0.34, 0.62), "Net", seg=12)
    for z in (-0.25, -0.58):                                                # two straps round the bundle
        p.cyl(U(0, 0, z - 0.02), U(0, 0, z + 0.02), 0.205 if z < -0.4 else 0.19, "Strap", seg=16)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        p.sphere(U(math.cos(a) * 0.17, math.sin(a) * 0.14, -0.20), (0.10, 0.10, 0.10), "Float")
    p.cyl(U(0, 0, 0), U(0, 0, -0.14), 0.012, "Steel", seg=6)              # strop to the hook
    return p


RING_C, RING_R, RING_BAR = -0.8165, 0.075, 0.016   # the towing ring: centre z, radius, bar radius (UE m, hook frame)
# 21 Dec AG: under the ring a swivel (a link round the ring's bottom bar + a delta plate) with one eye per warp, so the two
# warps leave 11 cm apart instead of from one point (fishing.hpp kWarpAt / kWarpSide)
LINK_C, LINK_R, LINK_BAR = RING_C - RING_R, 0.035, 0.012    # link in the XZ plane, centred on the ring's bottom bar
PLATE_Z0, PLATE_Z1 = -0.932, -1.000
EYE_Y, EYE_Z, EYE_R, EYE_BAR = 0.055, -1.005, 0.014, 0.006   # warp eyes (YZ plane); a warp leaves at EYE_Z - EYE_R


def towing_ring(p=None):
    """The ring the warps hang from, in the YZ plane: it passes AROUND the hook's bar at the throat (the bend's lowest point,
    bar radius ~0.026 at z -0.79), its top bar 5 mm above that bar -- linked, never through it. Its bottom is 0.8775 m down
    (fishing.hpp kShackle = 35 + 87.5)."""
    p = p or Part("SM_BT_TowRing")   # (a bigger ring than AE's: its bottom bar hangs clear of the hook for the swivel)
    p.sweep([U(0, RING_R * math.cos(2 * math.pi * k / 28), RING_C + RING_R * math.sin(2 * math.pi * k / 28)) for k in range(28)],
            RING_BAR, "Steel", seg=8, closed=True)
    return p


def towing_swivel(p=None):
    """The connector under the ring: a link passing round the ring's bottom bar (5+ mm clear all round, crane_check), a
    delta plate welded to the link, and two small eyes the warps run from."""
    p = p or Part("SM_BT_TowSwivel")
    p.sweep([U(LINK_R * math.cos(2 * math.pi * k / 24), 0, LINK_C + LINK_R * math.sin(2 * math.pi * k / 24)) for k in range(24)],
            LINK_BAR, "Steel", seg=8, closed=True)
    p.box(U(0, 0, (PLATE_Z0 + PLATE_Z1) / 2), (0.03, 0.15, PLATE_Z0 - PLATE_Z1), "Paint")      # delta plate (top in the link's bar)
    for y in (-EYE_Y, EYE_Y):
        p.sweep([U(0, y + EYE_R * math.cos(2 * math.pi * k / 16), EYE_Z + EYE_R * math.sin(2 * math.pi * k / 16)) for k in range(16)],
                EYE_BAR, "Steel", seg=6, closed=True)
    return p


def hook_block(ring=True):
    """The hook block on the whip line, origin = where the line enters it (the swivel eye's top), UE metres, -Z down.
    Deploy AC (21 Dec): the old one (29 cm, a few boxes) read as "an L of boxes". Now 0.85 m: swivel eye, swivel, a
    snatch block with round cheeks, sheave and pin, and a forged hook with its safety latch; the throat is 0.80 m under the
    origin on the load line (fishing.hpp kThroat - kHookAt), the towing shackle's bottom 0.92 m (kShackle - kHookAt)."""
    p = Part("SM_BT_NetHook")
    p.sweep([U(0.055 * math.cos(2 * math.pi * k / 24), 0, -0.065 + 0.055 * math.sin(2 * math.pi * k / 24)) for k in range(24)],
            0.014, "Steel", seg=8, closed=True)                                # swivel eye (one closed ring)
    p.cyl(U(0, 0, -0.115), U(0, 0, -0.20), 0.04, "Steel", seg=12)             # swivel barrel (into the collar)
    p.cyl(U(0, 0, -0.19), U(0, 0, -0.215), 0.06, "Steel", seg=12)             # swivel collar
    for y in (-0.065, 0.065):                                                 # the block: two round cheek plates
        p.cyl(U(0, y - 0.0125, -0.37), U(0, y + 0.0125, -0.37), 0.16, "Paint", seg=20)
        p.box(U(0, y, -0.29), (0.14, 0.021, 0.16), "Paint")                   # cheek neck (thinner than the disc: no shared face)
    p.box(U(0, 0, -0.226), (0.13, 0.17, 0.034), "Paint")                     # top crosshead joining the cheeks
    p.cyl(U(0, -0.045, -0.37), U(0, 0.045, -0.37), 0.13, "Steel", seg=20)     # sheave
    p.cyl(U(0, -0.10, -0.37), U(0, 0.10, -0.37), 0.025, "Steel", seg=8)       # centre pin
    for y in (-0.10, 0.10):
        p.cyl(U(0, y - 0.012, -0.37), U(0, y + 0.012, -0.37), 0.04, "Steel", seg=6)   # pin nuts
    p.box(U(-0.03, 0, -0.545), (0.22, 0.17, 0.034), "Paint")                  # bottom crosshead
    p.cyl(U(-0.09, 0, -0.56), U(-0.09, 0, -0.70), 0.031, "Steel", seg=10)     # hook shank, so the throat sits on the load line
    cx, cz, R = 0.0, -0.70, 0.09                                              # the bend: from the shank round to the point
    angs = list(range(180, 421, 10))
    pts = [(cx + R * math.cos(math.radians(a)), cz + R * math.sin(math.radians(a))) for a in angs]
    p.sweep([U(-0.09, 0, -0.69)] + [U(x, 0, z) for x, z in pts[1:]],
            [0.035] + [0.035 - 0.02 * k / (len(pts) - 1) for k in range(1, len(pts))], "Steel", seg=12)   # one forged piece
    # 21 Dec AE: the safety latch read as "a rod from the hook's tip to its shank" -- gone; the towing ring is its own piece
    # (towing_ring), linked through the throat like a chain link
    if ring: towing_ring(p); towing_swivel(p)
    return p


def hoist_wire():
    """the whip line from S3's tip sheave down to the hook block: 35 cm along -Z (the plugin stretches it)."""
    p = Part("SM_BT_HoistWire")
    p.cyl(U(0, 0, 0), U(0, 0, -0.35), 0.016, "Steel", seg=8)
    return p


def wire():
    """A 1 m line along -Z from its origin: scaled per frame for warps, droppers, headline and the whip line."""
    p = Part("SM_BT_WireRope")
    p.cyl(U(0, 0, 0), U(0, 0, -1.0), 0.5, "Steel", seg=6)                  # radius set by x/y scale
    return p


def net_float():
    p = Part("SM_BT_NetFloat")
    p.sphere(U(0, 0, 0), (0.24, 0.24, 0.20), "Float", seg=12)
    p.cyl(U(-0.15, 0, 0), U(0.15, 0, 0), 0.03, "Steel", seg=6)              # the headline through it
    return p


MOUTH_RY, MOUTH_RZ, NET_LEN = 1.9, 1.1, 7.0
NET_TOP = -0.06                                  # the netting's top, under the headline (origin, on the sea)
FOOT_Z = NET_TOP - 2 * (MOUTH_RZ + 0.24) + 0.06  # the footrope along the mouth's bottom


def net_ring(t):
    """centre x, ry, rz, centre z of the funnel at t (0 mouth .. 1 cod end), origin = the headline's middle."""
    # 21 Dec AG: the net's TOP stays 6 cm under the headline all the way back (it dived to -2.5 m at the cod end, x4 = -10 m,
    # where the sea hides it from the boat); the belly hangs below. The mouth's top no longer pokes 24 cm over the headline.
    rz = MOUTH_RZ * (1 - t) ** 1.3 + 0.24
    return (-NET_LEN * t, MOUTH_RY * (1 - t) ** 1.3 + 0.28, rz, NET_TOP - rz)


def net_grid(name="SM_BT_TrawlNetGrid", seg=56):
    """The netting as one skin (diamond quads); the preview turns it into cords (Wireframe). Origin = the middle of the
    headline, which floats at the surface. Shape key 'Full' = the cod end swollen and sagging with the catch."""
    n = 36
    me = bpy.data.meshes.new(name)
    verts, faces, full = [], [], []
    for j in range(n):
        t = j / (n - 1)
        x, ry, rz, cz = net_ring(t)
        swell = 1 + 1.7 * max(0, (t - 0.55) / 0.45) ** 1.5
        sag = 0.25 * math.sin(math.pi * t) + 1.1 * max(0, t - 0.6)
        for k in range(seg):
            a = 2 * math.pi * (k + 0.5 * (j % 2)) / seg
            verts.append(U(x, math.cos(a) * ry, cz + math.sin(a) * rz))
            full.append(U(x + 0.6 * t, math.cos(a) * ry * swell, cz - sag + math.sin(a) * rz * swell))
    for j in range(n - 1):
        for k in range(seg):
            a, b = j * seg + k, j * seg + (k + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    me.from_pydata(verts, [], faces)
    me.materials.append(mat("Net"))
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.shape_key_add(name="Basis")
    k = o.shape_key_add(name="Full")
    for i, v in enumerate(full): k.data[i].co = v
    return o


def headline_points(n=11):
    """Net-space points along the mouth's top edge, where the floats ride."""
    out = []
    for k in range(n):
        a = math.pi * (0.15 + 0.7 * k / (n - 1))
        out.append(U(0.0, math.cos(a) * MOUTH_RY, -MOUTH_RZ + math.sin(a) * MOUTH_RZ))
    return out


DOORS = [U(3.0, y, -2.0) for y in (-2.4, 2.4)]          # otter boards, net space: the warps run from the hook to these


def net_deployed():
    """The game mesh: netting shell (closed, thin-walled; masked net material in game) + otter boards, bridles, the
    headrope along the mouth's top (the floats ride on it) and the footrope. Origin = the headline's middle at the surface.
    21 Dec AD: the footrope and its bobbins were black rubber ("the black collar must be ROPE"); now manila rope, and the
    headrope exists (the floats hung on nothing)."""
    # 24 Dec 2026 (user approved BT_net_*.png): the v2 net -- mouth frame, straight funnel, hoops, cod-end ring (net_v2.py)
    import net_v2
    return net_v2.net_v2()


def net_deployed_v1():
    """The net before 24 Dec 2026 (the "bulb"), kept for net_v2.py's comparison shot."""
    p = Part("SM_BT_TrawlNet")
    rings = [(lambda r: (U(r[0], 0, r[3]), r[1], r[2]))(net_ring(k / 8)) for k in range(9)]
    p.loft(rings, "Net", 0.03)
    rig_parts(p)
    return p


def rig_parts(p):
    for d, y in zip(DOORS, (-2.4, 2.4)):
        p.box(d, (0.9, 0.10, 0.65), "Paint", rot=Matrix.Rotation(math.radians(-18 if y < 0 else 18), 4, "Z"))   # otter board
        p.cyl(d + Vector((0, 0, 0.2)), U(0, y * 0.79, -MOUTH_RZ), 0.02, "Rope", seg=6)       # upper bridle to the wing
        p.cyl(d + Vector((0, 0, -0.2)), U(0, y * 0.79, FOOT_Z + 0.25), 0.02, "Rope", seg=7)  # lower bridle (own door
                                                                                             # point: no shared faces)
    hl = headline_points(13)                                                        # headrope: the mouth's top edge
    hl = [U(0, 1.9 * 0.79, -MOUTH_RZ)] + hl + [U(0, -1.9 * 0.79, -MOUTH_RZ)]     # from wing to wing (the arc runs +y -> -y)
    p.sweep(hl, 0.03, "Rope", seg=8)                                                 # one continuous rope
    p.cyl(U(0, -2.0, FOOT_Z), U(0, 2.0, FOOT_Z), 0.05, "Rope", seg=8)   # footrope
    for k in range(9):                                                              # rope lashings on the footrope
        y = -1.8 + 0.45 * k
        p.cyl(U(-0.04, y, FOOT_Z), U(0.04, y, FOOT_Z), 0.08, "Rope", seg=10)


def rig_deployed():
    """The preview's static rig (the netting is net_grid): net_deployed minus the shell."""
    p = Part("SM_BT_TrawlRig")
    rig_parts(p)
    return p


def sack(name="SM_BT_NetSack"):
    """The cod end hauled up: a full net sack, origin = its lifting ring (the hook)."""
    p = Part(name)
    p.sphere(U(0, 0, -0.80), (0.85, 0.80, 1.15), "Net", seg=14)
    p.cyl(U(0, -0.06, -0.06), U(0, 0.06, -0.06), 0.06, "Steel", seg=10)    # lifting ring
    for k in range(4):                                                      # bridle from the ring to the gathered top
        a = k * math.pi / 2 + math.pi / 4
        p.cyl(U(0, 0, -0.10), U(math.cos(a) * 0.22, math.sin(a) * 0.20, -0.34), 0.012, "Strap", seg=6)
    p.cyl(U(0, 0, -0.30), U(0, 0, -0.40), 0.24, "Strap", seg=16)            # the purse line band round the neck
    # 25 Dec 2026 (user: "an oval bubble with a flat net at the bottom joined only by netting -- add the structure that holds
    # them together"): eight lengthwise ropes over the bag from the neck band to the base, a hoop round its belly and a
    # steel ring round the base, all 1.5 cm outside the netting (closed tubes, no shared faces)
    A, B, C, ZC, OFF = 0.425, 0.40, 0.575, -0.80, 0.015
    def on_bag(th, ph):                                                     # th from the top, ph round the bag
        return U(math.sin(th) * math.cos(ph) * (A + OFF), math.sin(th) * math.sin(ph) * (B + OFF), ZC + math.cos(th) * (C + OFF))
    th0, th1 = math.acos(-(0.36 + ZC) / C), math.acos(-(1.33 + ZC) / C)     # from just under the band to just over the base
    for k in range(8):
        ph = 2 * math.pi * (k + 0.5) / 8
        p.sweep([on_bag(th0 + (th1 - th0) * j / 14, ph) for j in range(15)], 0.012, "Rope", seg=6)
    p.sweep([on_bag(math.pi / 2, 2 * math.pi * j / 32) for j in range(32)], 0.014, "Rope", seg=6, closed=True)   # belly hoop
    zr = -1.30
    t = math.acos(-(zr - ZC) / C)
    p.sweep([U(math.sin(t) * math.cos(2 * math.pi * j / 28) * (A + OFF + 0.01), math.sin(t) * math.sin(2 * math.pi * j / 28) * (B + OFF + 0.01), zr)
             for j in range(28)], 0.018, "Steel", seg=8, closed=True)        # base ring
    return p


def sack_cargo(region, fish_dir=FISH_DIR, collection=None):
    """The catch as cargo: one full sack of the region's fish, origin = its bottom (cargo actors sit on their pivot).
    The sack shell takes the masked net material in game, so the fish inside show through the mesh."""
    p = sack(f"SM_BT_FishSack_{region}")
    p.box(U(0, 0, -1.355), (0.50, 0.46, 0.04), "Net")                    # flat bottom where it sits on a deck
    spots = []
    for i in range(14):                                                    # fish packed inside the sack
        a = 2 * math.pi * ((i * 41) % 14) / 14
        rr = 0.18 + 0.12 * ((i * 7) % 3) / 2
        spots.append((math.cos(a) * rr * 0.8, math.sin(a) * rr * 0.8, -1.22 + 0.62 * ((i * 5) % 14) / 13))
    o = p.finish(collection)
    # the Sea plugin's own fish on the ice: imported, laid on their flank, scaled to ~85% of the crate's width
    parts = [o]
    names = REGIONS[region]
    for i, (fx, fy, fz) in enumerate(spots):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=os.path.join(fish_dir, names[i % len(names)] + ".fbx"))
        new = [x for x in bpy.data.objects if x not in before and x.type == "MESH"]
        for x in bpy.data.objects:
            if x not in before and x.type != "MESH": bpy.data.objects.remove(x)
        f = new[0]
        dims = f.dimensions
        L = max(dims)
        target = (0.30 if region != "Deep" else 0.34) * (0.9 + 0.2 * ((i * 7) % 5) / 4)
        f.scale = [target / L] * 3
        ax = list(dims).index(L)                        # lay the length along the crate's X, flank down
        # roll a quarter turn about the length (flank down), then turn the length onto X
        f.rotation_euler = (0, math.pi / 2, math.pi / 2) if ax == 1 else ((math.pi / 2, 0, 0) if ax == 0 else (0, math.pi / 2, 0))
        bpy.context.view_layer.update()
        lo = min((f.matrix_world @ Vector(c)).z for c in f.bound_box)
        f.location = (fx, -fy, f.location.z + fz - lo)
        parts.append(f)
    bpy.ops.object.select_all(action="DESELECT")
    for x in parts: x.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.join()
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    for v in o.data.vertices: v.co.z += 1.375                              # pivot at the bottom
    # one fish slot: every pack material is the same palette material (ocean-opaque, numbered by the importer)
    slots = [m.name for m in o.data.materials]
    first = next(i for i, n in enumerate(slots) if n.startswith("ocean"))
    for pl in o.data.polygons:
        if slots[pl.material_index].startswith("ocean"): pl.material_index = first
    fm_ = o.data.materials[first]
    fm_.name = "FishPalette"
    pal = os.path.join(os.path.dirname(fish_dir), "T_DC_OceanPalette.png")   # the sea-life palette, for previews
    if os.path.exists(pal):
        fm_.use_nodes = True
        nt = fm_.node_tree
        for n in [n for n in nt.nodes if n.type == "TEX_IMAGE"]: nt.nodes.remove(n)   # the pack's missing texture path
        img = nt.nodes.new("ShaderNodeTexImage"); img.image = bpy.data.images.load(pal, check_existing=True)
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        nt.links.new(img.outputs["Color"], bsdf.inputs["Base Color"])
    bpy.ops.object.material_slot_remove_unused()
    return o


def build(collection=None, sack_regions=("Coastal",)):
    objs = [f().finish(collection) for f in (crane_base, crane_slew, crane_s1, crane_s2, crane_s3, bag_stowed, hook_block,
                                             wire, net_float, net_deployed, sack)]
    return objs + [sack_cargo(r, collection=collection) for r in sack_regions]


def stats(o):
    import mathutils
    bb = [mathutils.Vector(c) for c in o.bound_box]
    mn = [min(v[i] for v in bb) for i in range(3)]; mx = [max(v[i] for v in bb) for i in range(3)]
    tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
    return {"size_m": [round(mx[i] - mn[i], 3) for i in range(3)], "tris": tris, "materials": [m.name for m in o.data.materials]}


if __name__ == "__main__":
    out = sys.argv[-1]
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs = build(sack_regions=tuple(REGIONS))
    info = {}
    for o in objs:
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True)
        bpy.ops.export_scene.fbx(filepath=os.path.join(out, o.name + ".fbx"), use_selection=True, object_types={"MESH"},
                                 mesh_smooth_type="FACE", add_leaf_bones=False)
        info[o.name] = stats(o)
        print("FISHMODEL", o.name, info[o.name])
    json.dump(info, open(os.path.join(out, "models.json"), "w"), indent=1)
