"""The animals' skins (29 Dec 2026), used by animals.py: closed low-poly lofts drawn as side silhouettes, on the SAME bones as before.

SKIN[name] = rings from rump to nose, each (top x, top z, bottom x, bottom z, half width, where it is widest 0 top..1 bottom, bone tag), metres, animal
facing +X. Torso, neck and head are one skin; legs, tail, ears, mane are their own closed shells that start inside it. Vertices at a joint share two bones."""
import bmesh, math
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

TAG = {"S": {"spine": 1}, "SN": {"spine": .5, "neck": .5}, "N": {"neck": 1}, "NH": {"neck": .5, "head": .5}, "H": {"head": 1}, "ST": {"spine": .5, "tail": .5}, "T": {"tail": 1}}
SKIN = {
 "Horse": [(-.87,1.36,-.87,1.20,.07,.5,"S"), (-.80,1.50,-.82,1.06,.19,.45,"S"), (-.62,1.585,-.66,.99,.265,.45,"S"), (-.36,1.57,-.38,.985,.27,.5,"S"), (-.08,1.50,-.08,.955,.285,.55,"S"),
           (.20,1.505,.20,.925,.275,.55,"S"), (.42,1.58,.42,.915,.24,.55,"S"), (.57,1.60,.66,.97,.22,.55,"S"), (.68,1.66,.82,1.11,.18,.55,"SN"), (.79,1.77,.905,1.31,.13,.55,"N"),
           (.92,1.90,.975,1.49,.10,.55,"N"), (1.03,2.00,1.045,1.63,.085,.5,"NH"), (1.13,2.04,1.075,1.635,.092,.45,"H"), (1.225,1.98,1.10,1.585,.10,.4,"H"), (1.31,1.845,1.175,1.515,.088,.4,"H"),
           (1.375,1.70,1.27,1.485,.062,.45,"H"), (1.425,1.575,1.325,1.43,.056,.5,"H"), (1.45,1.49,1.365,1.395,.05,.5,"H")],
 "Deer":  [(-.60,.97,-.60,.86,.04,.5,"S"), (-.55,1.035,-.56,.77,.11,.45,"S"), (-.42,1.075,-.44,.71,.155,.45,"S"), (-.20,1.06,-.20,.715,.158,.5,"S"), (.06,1.04,.06,.67,.165,.55,"S"),
           (.28,1.065,.28,.645,.158,.55,"S"), (.42,1.08,.46,.68,.138,.55,"S"), (.50,1.115,.585,.80,.105,.55,"SN"), (.57,1.20,.65,.97,.075,.5,"N"), (.635,1.295,.695,1.11,.06,.5,"N"),
           (.685,1.375,.735,1.20,.057,.5,"NH"), (.74,1.415,.765,1.21,.066,.4,"H"), (.82,1.395,.83,1.205,.068,.35,"H"), (.91,1.335,.90,1.215,.046,.4,"H"), (1.0,1.30,.985,1.22,.036,.5,"H"), (1.045,1.275,1.03,1.23,.028,.5,"H")],
 "Wolf":  [(-.56,.70,-.56,.58,.04,.5,"S"), (-.51,.765,-.52,.51,.10,.45,"S"), (-.38,.795,-.40,.49,.13,.45,"S"), (-.16,.78,-.18,.50,.125,.5,"S"), (.06,.785,.06,.435,.145,.55,"S"),
           (.26,.815,.26,.39,.16,.55,"S"), (.40,.85,.43,.41,.16,.55,"S"), (.50,.90,.56,.50,.155,.55,"SN"), (.59,.945,.655,.58,.14,.55,"N"), (.68,.965,.715,.645,.135,.6,"NH"),
           (.745,.955,.755,.70,.095,.45,"H"), (.83,.93,.83,.71,.085,.4,"H"), (.895,.87,.885,.715,.060,.45,"H"), (.97,.845,.96,.715,.048,.5,"H"), (1.035,.828,1.02,.728,.040,.5,"H")],
 "Fox":   [(-.315,.355,-.315,.295,.022,.5,"S"), (-.285,.39,-.29,.26,.056,.45,"S"), (-.21,.405,-.22,.245,.072,.45,"S"), (-.08,.395,-.09,.25,.068,.5,"S"), (.06,.40,.06,.225,.076,.55,"S"),
           (.17,.41,.17,.21,.084,.55,"S"), (.24,.425,.265,.225,.082,.55,"S"), (.295,.455,.325,.285,.074,.55,"SN"), (.34,.50,.365,.34,.07,.55,"N"), (.385,.53,.395,.375,.076,.6,"NH"),
           (.425,.535,.42,.38,.083,.6,"H"), (.475,.515,.47,.385,.062,.5,"H"), (.515,.470,.508,.388,.038,.5,"H"), (.56,.447,.553,.392,.026,.5,"H"), (.597,.434,.59,.397,.018,.5,"H")],
 "Bear":  [(-.80,.90,-.80,.66,.10,.5,"S"), (-.72,1.02,-.75,.50,.25,.5,"S"), (-.52,1.09,-.55,.43,.34,.5,"S"), (-.22,1.075,-.22,.40,.365,.55,"S"), (.10,1.085,.10,.39,.37,.55,"S"),
           (.34,1.18,.34,.40,.345,.55,"S"), (.52,1.185,.54,.44,.30,.55,"S"), (.66,1.12,.72,.54,.25,.55,"SN"), (.80,1.10,.84,.62,.205,.5,"N"), (.90,1.125,.915,.67,.195,.5,"NH"),
           (1.00,1.10,1.0,.685,.18,.45,"H"), (1.08,1.005,1.065,.70,.135,.5,"H"), (1.155,.935,1.14,.715,.085,.5,"H"), (1.25,.90,1.235,.735,.068,.5,"H")],
 "Tiger": [(-.84,.85,-.84,.71,.06,.5,"S"), (-.78,.925,-.79,.61,.15,.45,"S"), (-.60,.97,-.62,.55,.195,.45,"S"), (-.30,.94,-.30,.52,.21,.5,"S"), (0,.925,0,.48,.225,.55,"S"),
           (.30,.94,.30,.455,.23,.55,"S"), (.50,.99,.52,.47,.21,.55,"S"), (.64,.99,.70,.53,.185,.55,"SN"), (.78,.985,.82,.61,.16,.55,"N"), (.875,1.02,.90,.655,.165,.55,"NH"),
           (.95,1.065,.965,.67,.180,.55,"H"), (1.04,1.065,1.045,.675,.170,.5,"H"), (1.115,1.005,1.115,.685,.128,.5,"H"), (1.175,.945,1.175,.695,.105,.5,"H"), (1.245,.90,1.235,.725,.080,.5,"H")],
 "Boar":  [(-.56,.62,-.56,.49,.06,.5,"S"), (-.51,.69,-.52,.39,.14,.5,"S"), (-.36,.745,-.38,.315,.19,.5,"S"), (-.12,.775,-.12,.285,.215,.55,"S"), (.12,.825,.12,.27,.22,.55,"S"),
           (.30,.845,.30,.285,.205,.55,"S"), (.42,.82,.45,.325,.18,.55,"SN"), (.53,.77,.555,.37,.155,.55,"NH"), (.64,.71,.64,.385,.13,.55,"H"), (.74,.635,.73,.40,.095,.55,"H"),
           (.83,.57,.82,.42,.065,.5,"H"), (.895,.545,.88,.435,.055,.5,"H"), (.93,.545,.915,.425,.062,.5,"H")]}
# legs in shoulder heights H, x from the foot: (z, front x, back x, half width, share of [spine, upper, lower])
FRONT = [(.93,-.01,-.11,.030,(1,0,0)), (.80,.08,-.12,.055,(.5,.5,0)), (.66,.085,-.085,.062,(0,1,0)), (.54,.066,-.045,.045,(0,1,0)), (.46,.060,-.012,.034,(0,1,0)), (.40,.058,-.008,.035,(0,.5,.5)),
         (.33,.040,-.014,.026,(0,0,1)), (.17,.028,-.018,.022,(0,0,1)), (.10,.032,-.028,.028,(0,0,1)), (.06,.036,-.014,.025,(0,0,1))]
HIND = [(.95,.05,-.09,.04,(1,0,0)), (.82,.12,-.135,.070,(.5,.5,0)), (.68,.135,-.125,.072,(0,1,0)), (.56,.072,-.088,.05,(0,1,0)), (.47,-.005,-.097,.033,(0,1,0)), (.41,-.02,-.092,.032,(0,.5,.5)),
        (.34,-.016,-.062,.026,(0,0,1)), (.17,.008,-.040,.023,(0,0,1)), (.10,.020,-.032,.029,(0,0,1)), (.06,.030,-.014,.026,(0,0,1))]
LEG = {"Horse": (1.05, 1.05), "Deer": (.95, .85), "Boar": (1.75, 1.5), "Wolf": (1.3, 1.35), "Fox": (1.3, 1.25), "Tiger": (1.7, 2.0), "Bear": (2.3, 2.9)}   # thickness of the upper and lower leg
HOOFED = ("Horse", "Deer", "Boar")
DARK = (.07, .06, .06)
COATS = {   # horse: body, belly, lower legs, mane and tail, muzzle, blaze or None, socks or None
 "": dict(c=(.47,.24,.11), belly=(.42,.22,.11), leg=(.11,.08,.07), mane=(.09,.07,.06), muz=(.20,.12,.08), blaze=(.93,.90,.85), sock=None),       # bay
 "Chestnut": dict(c=(.62,.31,.13), belly=(.58,.30,.14), leg=(.58,.29,.13), mane=(.70,.40,.18), muz=(.50,.28,.17), blaze=(.95,.92,.87), sock=(.93,.90,.85)),
 "Black": dict(c=(.15,.14,.15), belly=(.13,.12,.13), leg=(.11,.10,.11), mane=(.07,.07,.08), muz=(.10,.09,.10), blaze=None, sock=None),
 "Grey": dict(c=(.72,.72,.73), belly=(.80,.80,.80), leg=(.42,.42,.44), mane=(.88,.88,.87), muz=(.35,.34,.36), blaze=None, sock=None),
 "Palomino": dict(c=(.83,.62,.32), belly=(.86,.68,.42), leg=(.83,.63,.34), mane=(.96,.92,.80), muz=(.55,.40,.28), blaze=None, sock=(.95,.92,.87)),
 "Pinto": dict(c=(.45,.24,.12), belly=(.94,.92,.88), leg=(.94,.92,.88), mane=(.16,.10,.07), muz=(.40,.27,.22), blaze=(.95,.93,.89), sock=None, patch=(.94,.92,.88))}

def mul(c, k): return tuple(min(1, v * k) for v in c)
def lerp(a, b, t): return tuple(p + (q - p) * t for p, q in zip(a, b))

class Mesh:
    def __init__(self):
        self.bm = bmesh.new(); self.col = self.bm.loops.layers.color.new("Col"); self.w = []; self.marks = {}   # marks: first vertex of the body, legs and tail (model_check.py gaps).  w: one {bone: share} per vertex, in order
    def shell(self, pts, faces, weights, col):
        """one closed shell; col(centre, normal, tag) or a colour; faces = (indices, tag)"""
        vs = [self.bm.verts.new(p) for p in pts]; self.w += weights
        fs = [self.bm.faces.new([vs[i] for i in f]) for f, _ in faces]
        bmesh.ops.recalc_face_normals(self.bm, faces=fs)
        vol = 0
        for f in fs:
            c = f.calc_center_median(); vol += c.dot(f.normal) * f.calc_area()
        if vol < 0: bmesh.ops.reverse_faces(self.bm, faces=fs)
        for f, (_, tag) in zip(fs, faces):
            f.normal_update(); rgb = col(f.calc_center_median(), f.normal, tag) if callable(col) else col
            for l in f.loops: l[self.col] = (*rgb, 1)
            assert all(len(e.link_faces) == 2 for e in f.edges), "open shell"
        return fs
    def loft(self, rings, weights, col, n=10, y=None, split=()):
        """rings of (a, b, half width, widest): a loop through a (seg 0) and b in the plane of a-b and Y; ends closed. split: (band, seg) quads cut into two triangles"""
        pts, faces, ws = [], [], []
        for i, (a, b, w, f) in enumerate(rings):
            a, b = Vector((a[0], 0, a[1])), Vector((b[0], 0, b[1])); e = math.log(f) / math.log(.5)
            for k in range(n):
                th = 2 * math.pi * k / n; p = a.lerp(b, ((1 - math.cos(th)) / 2) ** e); s = math.sin(th)
                p.y = (y[i] if y else 0) + w * math.copysign(abs(s) ** .85, s); pts.append(p); ws.append(weights[i])
        for i in range(len(rings) - 1):
            for k in range(n):
                q = (i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k)
                if (i, k) in split:   # the tag's third entry says which half
                    u = k < n / 2     # seg runs down on one side and up on the other: the upper corner pair is first / last
                    faces += [((q[0], q[1], q[3]) if u else (q[0], q[1], q[2]), (i, k, 0)), ((q[1], q[2], q[3]) if u else (q[0], q[2], q[3]), (i, k, 1))]
                else: faces.append((q, (i, k, 0)))
        faces += [(tuple(range(n)), (-1, 0, 0)), (tuple(range((len(rings) - 1) * n, len(rings) * n)), (len(rings) - 1, 0, 0))]
        return self.shell(pts, faces, ws, col)
    def tube(self, path, bone, col, n=6):
        """round tube through (point, radius); bone a name or a weight per point"""
        pts, faces, ws = [], [], []; P = [Vector(p) for p, _ in path]
        for i, (p, r) in enumerate(path):
            d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); u = d.cross(Vector((0, 1, 0)))
            u = (u if u.length > .1 else d.cross(Vector((1, 0, 0)))).normalized(); v = d.cross(u)
            r = r if isinstance(r, tuple) else (r, r)
            pts += [P[i] + u * (r[0] * math.cos(2 * math.pi * k / n)) + v * (r[1] * math.sin(2 * math.pi * k / n)) for k in range(n)]
            ws += [bone[i] if isinstance(bone, list) else {bone: 1}] * n
        for i in range(len(P) - 1): faces += [((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k), (i, k, 0)) for k in range(n)]
        faces += [(tuple(range(n)), (0, 0, 0)), (tuple(range((len(P) - 1) * n, len(P) * n)), (len(P) - 1, 0, 0))]
        self.shell(pts, faces, ws, col)
    def blob(self, c, r, bone, col, rot=None):
        t = bmesh.new(); bmesh.ops.create_icosphere(t, subdivisions=1, radius=1)
        m = Matrix.Translation(c) @ (rot.to_matrix().to_4x4() if rot else Matrix()) @ Matrix.Diagonal((*r, 1)); t.verts.index_update()
        self.shell([m @ v.co for v in t.verts], [(tuple(v.index for v in f.verts), 0) for f in t.faces], [{bone: 1}] * len(t.verts), col); t.free()
    def ear(self, base, tip, wide, thick, out, col, inner, round_=False):
        """leaf-shaped cup: base, widest at 35 %, tip; `out` = the way its opening faces"""
        b, t, o = Vector(base), Vector(tip), Vector(out).normalized(); d = t - b; s = d.cross(o).normalized(); o = s.cross(d).normalized()
        if round_: L = [(0, .75), (.45, 1), (.85, .75), (1, .35)]
        else: L = [(0, .55), (.35, 1), (.75, .5), (1, .04)]
        pts, faces = [], []
        for u, w in L:
            m = b + d * u; pts += [m - s * wide * w + o * thick * .5, m + s * wide * w + o * thick * .5, m - o * thick * (1 - u * .7), m + o * thick * .05]   # rim, rim, back, cup
        for i in range(len(L) - 1):
            a, c = i * 4, i * 4 + 4
            faces += [((a, a + 2, c + 2, c), "b"), ((a + 2, a + 1, c + 1, c + 2), "b"), ((a + 1, a + 3, c + 3, c + 1), "i"), ((a + 3, a, c, c + 3), "i")]
        faces += [((0, 2, 1, 3), "b"), (tuple(len(pts) - 4 + k for k in (0, 2, 1, 3)), "b")]
        self.shell(pts, faces, [{"head": 1}] * len(pts), lambda c_, n_, g: inner if g == "i" else col)
    def crest(self, st, col):
        """hair along a ridge: stations (base point, tip point, half thickness, weights) -> closed wedge"""
        pts, faces, ws = [], [], []
        for b, t, h, w in st:
            b, t = Vector(b), Vector(t); pts += [b + Vector((0, h, 0)), t + Vector((0, h * .15, 0)), t - Vector((0, h * .15, 0)), b - Vector((0, h, 0))]; ws += [w] * 4
        for i in range(len(st) - 1): faces += [((i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k), k) for k in range(4)]
        faces += [((0, 1, 2, 3), 0), (tuple(len(pts) - 4 + k for k in range(4)), 0)]
        self.shell(pts, faces, ws, col)

def skin(name, S, bones, coat=""):
    L, H, W = S["L"], S["H"], S["W"]; M = Mesh(); C, belly, leg = S["c"], S["belly"], S["leg"]; K = COATS[coat] if name == "Horse" else None
    if K: C, belly, leg = K["c"], K["belly"], K["leg"]
    R = [((a, b), (c, d), w, f, t) for a, b, c, d, w, f, t in SKIN[name]]; stripes, split = {}, set(); n = 10
    if name not in HOOFED:   # a rounded end to the muzzle, not a sawn-off one
        (a, b), (c, d), w, f, t = R[-1]; h = b - d; R.append(((a + h * .16, b - h * .20), (c + h * .20, d + h * .22), w * .62, f, t))
    if name == "Tiger":   # a stripe = its own narrow band of the skin, running down to a point
        n = 12; out = [R[0]]
        for i in range(len(R) - 1):
            A, B = R[i], R[i + 1]; ln = B[0][0] - A[0][0]; k = 0 if i == 0 or i > 10 else max(1, round(ln / .125)); hw = .017 if i < 9 else .011
            for j in range(k):
                for sg in (-1, 1):
                    t = (j + .5) / k + sg * hw / ln; mix = lambda p, q: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
                    out.append((mix(A[0], B[0]), mix(A[1], B[1]), A[2] + (B[2] - A[2]) * t, A[3] + (B[3] - A[3]) * t, (A if t < .5 else B)[4]))
                stripes[len(out) - 2] = (4, 3, 5, 4, 3)[(i + j) % 5] if i < 9 else 2 + (i + j) % 2
            out.append(B)
        # weights of an inserted ring are its neighbours' mix; the tag of the nearer one is close enough for 3 cm bands inside one tag
        R = out; split = {(i, k) for i, m in stripes.items() for k in (m, n - 1 - m)}
    noseX = SKIN[name][-1][0]; eyeX = {"Horse": 1.245, "Deer": .835, "Wolf": .865, "Fox": .487, "Bear": 1.055, "Tiger": 1.095, "Boar": .675}[name]
    def body(c, nr, tag):
        i, k, half = tag; x, z = c.x, c.z; r = R[max(0, min(i, len(R) - 2))]; zt, zb = r[0][1], r[1][1]; v = (zt - z) / max(.01, zt - zb); head = R[min(max(i, 0) + 1, len(R) - 1)][4] == "H"
        if name in ("Wolf", "Fox", "Tiger") and i >= len(R) - 2: return belly
        if i in stripes:
            m = stripes[i]; kk = min(k, n - 1 - k)
            if kk < m or (kk == m and half == 0): return DARK
        if name == "Horse":
            if head and x > 1.36: return K["muz"]
            if head and K["blaze"] and nr.x > .5 and nr.z > .2 and k in (0, n - 1) and x > 1.15: return K["blaze"]
            px = x + (.16 if min(k, n - 1 - k) >= 2 else 0)              # the patches step sideways half way down
            if K.get("patch") and not head and (.02 < px < .33 or -.62 < px < -.36 and v < .6 or .84 < x < 1.0): return K["patch"]
            return belly if v > .82 and not head and x < .7 else mul(C, .86) if nr.z > .8 and not head else C
        if name == "Deer":
            if x < -.54: return belly
            if head: return (.16, .12, .10) if x > 1.02 else belly if v > .72 else mul(C, .72) if nr.z > .5 and x > .86 else C
            if .57 < x < .74 and v > .62: return belly          # throat patch
            return belly if min(k, n - 1 - k) == 4 or min(k, n - 1 - k) == 3 and x < .3 else mul(C, .78) if nr.z > .75 else C
        if name == "Wolf":
            if head: return belly if v > .55 or (x > .9 and v > .4) else mul(C, .72) if nr.z > .6 else C
            if v > .8 or (x > .55 and v > .62): return belly
            return mul(C, .62) if nr.z > .45 else lerp(C, belly, .35) if v > .55 else C
        if name == "Fox":
            if head: return belly if v > .5 and x > .4 or v > .72 else C
            return belly if min(k, n - 1 - k) == 4 or (x > .24 and v > .6) else mul(C, .85) if nr.z > .75 else C
        if name == "Bear":
            if head: return S["muz"] if x > 1.1 else C
            return belly if v > .8 else mul(C, .82) if nr.z > .8 else mul(C, 1.12) if x > .25 and v < .4 else C
        if name == "Tiger":
            if head: return belly if v > .6 or (x > 1.17 and v > .3) else C
            return belly if v > .74 else mul(C, .92) if nr.z > .8 else C
        if i == len(R) - 1: return (.62, .42, .38)              # boar: the snout's disc
        if head: return mul(C, .85) if x > .78 else mul(C, 1.35) if v > .6 else C
        return belly if v > .8 else mul(C, .7) if nr.z > .6 else C
    M.marks["body"] = (0, len(R) * n); M.loft([r[:4] for r in R], [TAG[r[4]] for r in R], body, n, split=split)
    M.bm.normal_update(); tree = BVHTree.FromBMesh(M.bm)
    def on(x, z, s):   # the skin's side at (x, z)
        p, nr, _, _ = tree.ray_cast(Vector((x, s * 2, z)), Vector((0, -s, 0))); assert p, (name, x, z); return p, nr
    def spot(x, z, r, col, s, flat=.35, bone="head"):
        p, nr = on(x, z, s); M.blob(p, (r[0], r[0] * flat, r[1]), bone, col, Vector((0, 1, 0)).rotation_difference(nr))
    # ---- legs
    up, lo = LEG[name]; hoofed = name in HOOFED; hoof = (.13, .11, .10) if K is None or not coat in ("Palomino", "Chestnut", "Pinto") else (.45, .36, .28)
    for fb, T in (("F", FRONT), ("B", HIND)):
        for sd, s in (("L", 1), ("R", -1)):
            b = f"leg_{fb}{sd}"; hip, knee, foot = bones[b + "_up"][0], bones[b + "_up"][1], bones[b + "_lo"][1]; x0, y0 = foot[0], foot[1]
            rings, ws, ys = [], [], []
            zt, zb = tree.ray_cast(Vector((x0 - .02 * H, .001, 5)), Vector((0, 0, -1)))[0].z, tree.ray_cast(Vector((x0 - .02 * H, .001, -1)), Vector((0, 0, 1)))[0].z
            hz = (zb + (zt - zb) * .80) / H, (zb + (zt - zb) * .56) / H    # the thigh starts buried high in the flank, comes out below its middle
            for z, xf, xb, w, sh in T:
                g = up if z > .5 else lo if z < .44 else (up + lo) / 2 * .85; zz = z if z <= .47 else hz[0] if z > .9 else hz[1] if z > .75 else .47 + (z - .47) * (hz[1] - .47) / .34
                if not hoofed and z < .12: xf, xb, w = xf * .9 , xb, w * .95
                if not hoofed and name != "Bear" and .3 < z < .5: g *= 1.15                                     # no stick below the thigh
                cx = (xf + xb) / 2; hx = (xf - xb) / 2 * (g if z < .6 else 1 + (g - 1) * .45)
                rings.append(((x0 + (cx + hx) * H, zz * H), (x0 + (cx - hx) * H, zz * H), w * g * H, .5)); ws.append({q: v for q, v in zip(("spine", b + "_up", b + "_lo"), sh) if v})
                if z > .75:   # hug the flank: the first ring just inside it, the second just outside
                    hits = [tree.ray_cast(Vector((x0 + (cx + q * hx) * H, s * 2, zz * H)), Vector((0, -s, 0)))[0] for q in (-.7, 0, .7)]; ey = [abs(h.y) for h in hits if h] or [abs(y0)]
                    out = min(ey) - .02 * H if z > .9 else ey[len(ey) // 2] + .008 * H
                    ys.append(s * max(.01, out - w * g * H))
                else: ys.append(y0)
            if hoofed:
                g = {"Horse": 1.1, "Deer": .85, "Boar": 1.2}[name]
                for z, xf, xb, w in ((.05, .042, -.024, .030), (.0, .062, -.034, .039)):
                    rings.append(((x0 + xf * g * H, z * H), (x0 + xb * g * H, z * H), w * g * H, .5)); ws.append({b + "_lo": 1}); ys.append(y0)
            def lc(c, nr, tag, s=s):
                z = c.z / H; inner = nr.y * s < -.5
                if hoofed and tag[0] >= len(T) - 1: return hoof
                if K:
                    if K["sock"] and z < .22: return K["sock"]
                    if K.get("patch"): return K["patch"] if z < .55 else C
                    return leg if z < .44 else C
                if name == "Tiger":
                    if tag[0] in (1, 3, 5) and not inner: return DARK
                    return belly if inner and z < .7 else C if z > .1 else belly
                if name == "Fox": return leg if z < .44 else C
                if name == "Wolf": return belly if inner and z > .1 else lerp(C, belly, .45) if z < .42 else C
                if name == "Deer": return belly if inner and z > .44 else leg if z < .44 else C
                return leg if z < .46 else C
            rings2, w2, y2 = rings, ws, ys
            if name == "Tiger":   # thin bands for the leg stripes
                rings2, w2, y2 = [], [], []
                for i in range(len(rings)):
                    rings2.append(rings[i]); w2.append(ws[i]); y2.append(ys[i])
                    if i in (1, 2, 3):
                        a, c = rings[i], rings[i + 1]
                        t = .3; rings2.append((tuple(p + (q - p) * t for p, q in zip(a[0], c[0])), tuple(p + (q - p) * t for p, q in zip(a[1], c[1])), a[2] + (c[2] - a[2]) * t, .5)); w2.append(ws[i]); y2.append(ys[i] + (ys[i + 1] - ys[i]) * t)
            M.marks[b] = (len(M.w), 8); M.loft(rings2, w2, lc, 8, y=y2)
            if not hoofed:   # paw: low, wider at the toes
                g = lo * H; ph = .062 * H * (1 + (lo - 1) * .35); pw = .036 * g; pl = {"Bear": .10, "Tiger": .09}.get(name, .085) * H * (1 + (lo - 1) * .25); bk = -.035 * H * (1 + (lo - 1) * .5)
                pc = belly if name == "Tiger" else leg if name in ("Fox", "Bear") else lerp(C, belly, .45)
                M.loft([((x0 + bk, ph * 1.0), (x0 + bk, 0), pw * .75, .55), ((x0 + bk * .2, ph * 1.35), (x0 + bk * .2, 0), pw, .6), ((x0 + pl * .55, ph * 1.0), (x0 + pl * .55, 0), pw * 1.12, .6),
                        ((x0 + pl * .92, ph * .72), (x0 + pl * .92, 0), pw * 1.0, .6), ((x0 + pl * 1.04, ph * .4), (x0 + pl * 1.02, ph * .05), pw * .8, .5)], [{b + "_lo": 1}] * 5, pc, 8, y=[y0] * 5)
                for q in (-.66, -.22, .22, .66):   # claws (bear) or the dark gaps between toes
                    if name == "Bear": M.tube([((x0 + pl * .92, y0 + q * pw, ph * .42), .012), ((x0 + pl * 1.17, y0 + q * pw, .008), .003)], b + "_lo", (.75, .68, .55), 4)
    # ---- face
    ez = {"Horse": 1.80, "Deer": 1.33, "Wolf": .85, "Fox": .468, "Bear": .915, "Tiger": .935, "Boar": .60}[name]; er = {"Horse": .026, "Deer": .021, "Wolf": .015, "Fox": .011, "Bear": .023, "Tiger": .020, "Boar": .014}[name]
    nose = SKIN[name][-1]
    for s in (1, -1):
        if name in ("Wolf", "Tiger"): spot(eyeX, ez, (er * 1.45, er * 1.25), (.90, .70, .25) if name == "Wolf" else (.95, .93, .86), s, .3)
        spot(eyeX, ez, (er, er), (.03, .03, .03), s, .6)
        if name == "Horse":
            spot(1.415, 1.505, (.013, .017), DARK, s, .5)
            M.ear((1.115, s * .05, 2.01), (1.12, s * .075, 2.19), .036, .03, (.8, s * .6, 0), C, mul(C, .55))
        elif name == "Deer": M.ear((.73, s * .045, 1.375), (.665, s * .20, 1.47), .042, .028, (.9, s * .1, .1), C, belly)
        elif name == "Wolf": M.ear((.765, s * .055, .925), (.75, s * .082, 1.055), .040, .035, (1, s * .35, 0), mul(C, .75), belly)
        elif name == "Fox": M.ear((.432, s * .045, .51), (.418, s * .068, .608), .033, .026, (1, s * .35, 0), C, (.95, .86, .76)); M.blob(Vector((.416, s * .0685, .596)), (.010, .011, .020), "head", DARK)
        elif name == "Bear": M.ear((.945, s * .125, 1.06), (.935, s * .165, 1.175), .060, .05, (1, s * .3, 0), C, mul(C, .6), True)
        elif name == "Tiger": M.ear((.965, s * .10, 1.02), (.955, s * .145, 1.13), .052, .04, (1, s * .3, 0), DARK, belly, True)
        elif name == "Boar":
            M.ear((.585, s * .085, .70), (.55, s * .15, .82), .045, .035, (1, s * .5, 0), mul(C, .8), (.45, .33, .29))
            M.tube([((.815, s * .052, .45), .014), ((.835, s * .082, .475), .013), ((.825, s * .092, .535), .004)], "head", (.93, .90, .80), 5)
            M.blob(Vector((.927, s * .022, .487)), (.008, .010, .013), "head", (.2, .12, .11))
        if name not in HOOFED:   # the mouth: a thin dark line from the chin back to the cheek
            P = [on(q[0] * .3 + q[2] * .7 - (.004 if i == 0 else 0), q[1] * .30 + q[3] * .70, s)[0] for i, q in enumerate(SKIN[name][:-4:-1])]
            t = SKIN[name][-1][4] * .10; M.tube([(P[0], t), (P[1], t), (P[1].lerp(P[2], .6), t * .5)], "head", DARK, 4)
    if name in ("Wolf", "Fox", "Bear", "Tiger"):
        r = {"Wolf": .022, "Fox": .0125, "Bear": .046, "Tiger": .034}[name]; M.blob(Vector((nose[0] + r * .15, 0, nose[1] - r * .35)), (r * .8, r * 1.15, r * .75), "head", (.45, .24, .22) if name == "Tiger" else DARK)
    # ---- hair, antlers
    if name == "Horse":
        cr = [(SKIN[name][i], TAG[SKIN[name][i][6]]) for i in range(7, 13)]; st = []
        for i in range(len(cr) - 1):
            for t in (0, .5):
                a, wa = cr[i]; b, wb = cr[i + 1]; x, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t; dx, dz = a[2] - a[0], a[3] - a[1]; q = math.hypot(dx, dz)
                w = wa if t == 0 else {k: (wa.get(k, 0) + wb.get(k, 0)) / 2 for k in {**wa, **wb}}
                up_ = (-.055 if t else -.035); st.append(((x + dx / q * .02, 0, z + dz / q * .02), (x + dx / q * up_, 0, z + dz / q * up_), .030, w))
                st[-1] = (*st[-1][:3], w)
        M.crest(st, K["mane"])
        # the locks: pointed tongues that hang on one side of the neck
        for i in range(len(st) - 2):
            b0, w = Vector(st[i][0]), st[i][3]; b1 = Vector(st[i + 1][0]); d = (b1 - b0); mid = (b0 + b1) / 2; ln = .24 if i % 2 else .19
            low = mid + Vector((-.045, 0, -ln)); p, _ = tree.ray_cast(Vector((low.x, 2, low.z)), Vector((0, -1, 0)))[:2]; y = (p.y if p else .08) + .012
            hm = mid + Vector((-.015, 0, -ln * .45)); p2 = tree.ray_cast(Vector((hm.x, 2, hm.z)), Vector((0, -1, 0)))[0]; y2_ = (p2.y if p2 else .08) + .016
            M.tube([(mid + Vector((0, .012, .02)), (.022, .080)), (Vector((hm.x, y2_, hm.z)), (.020, .078)), (Vector((low.x, y, low.z)), (.008, .022))], [w] * 3, mul(K["mane"], 1 if i % 2 else .88), 6)
        M.tube([((1.10, 0, 2.045), (.022, .040)), ((1.215, 0, 2.015), (.020, .038)), ((1.285, 0, 1.915), (.005, .010))], "head", K["mane"], 6)
    if name == "Boar":
        st = []
        for i in range(3, 9):
            a = SKIN[name][i]; b = SKIN[name][i + 1]
            for t in (0, .5):
                x, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t; h = (.035 if t else .06) * (1 if 3 < i < 8 else .45); wa, wb = TAG[a[6]], TAG[b[6]]
                st.append(((x, 0, z - .02), (x - .03, 0, z + h), .028, wa if t == 0 else {k: (wa.get(k, 0) + wb.get(k, 0)) / 2 for k in {**wa, **wb}}))
        M.crest(st, mul(C, .5))
    if name == "Deer":
        horn = (.72, .62, .46)
        for s in (1, -1):
            V = lambda x, y, z: Vector((x, s * y, z)); beam = [V(.755, .032, 1.39), V(.72, .075, 1.50), V(.665, .145, 1.62), V(.665, .205, 1.74), V(.73, .225, 1.85)]
            M.tube(list(zip(beam, (.019, .017, .015, .012, .004))), "head", horn, 6)
            for a, m, b in ((V(.748, .045, 1.42), V(.81, .06, 1.455), V(.86, .065, 1.53)), (V(.70, .10, 1.55), V(.755, .125, 1.585), V(.79, .13, 1.67)), (V(.663, .175, 1.68), V(.61, .20, 1.73), V(.585, .205, 1.81))):
                M.tube([(a, .012), (m, .010), (b, .003)], "head", horn, 5)
    # ---- tail
    t0, t1 = Vector(bones["tail"][0]), Vector(bones["tail"][1]); d = t1 - t0; X = lambda u, back=0: t0 + d * u + Vector((-back, 0, 0))
    ST, T_ = TAG["ST"], TAG["T"]; tail = {
        "Horse": ([(X(-.06, -.05), .035), (X(.10, .05), (.065, .055)), (X(.40, .10), (.10, .085)), (X(.80, .085), (.115, .085)), (X(1.2, .03), (.075, .055)), (X(1.5, -.01), .01)], lambda c, nr, t: K["mane"]) if K else None,
        "Deer": ([(X(-.25, -.04), .025), (X(.25, .025), (.03, .045)), (X(.75, .035), (.026, .042)), (X(1.2, .01), .008)], lambda c, nr, t: belly if nr.x > -.3 or t[0] == 2 else mul(C, .75)),
        "Wolf": ([(X(-.08, -.05), .035), (X(.15), .05), (X(.45, .02), .073), (X(.75, .02), .066), (X(1.02), .012)], lambda c, nr, t: mul(C, .45) if t[0] >= 3 else mul(C, .7) if nr.x < -.3 else lerp(C, belly, .3)),
        "Fox": ([(X(-.05, -.03), .020), (X(.15), .032), (X(.45, .01), .058), (X(.72, .015), .056), (X(.86, .01), .043), (X(1.06), .006)], lambda c, nr, t: S["tip"] if t[0] >= 3 else C),
        "Bear": ([(X(-.6), .06), (X(.5, .02), .055), (X(1.3, .02), .02)], lambda c, nr, t: C),
        "Tiger": ([(X(-.05, -.05), .045), (X(.10), .040), (X(.24, .02), .036), (X(.30, .025), .036), (X(.44, .02), .033), (X(.50, .015), .033), (X(.64, 0), .032), (X(.70, 0) + Vector((0, 0, .01)), .032), (X(.82, .02) + Vector((0, 0, .03)), .031), (X(.95, .06) + Vector((0, 0, .075)), .027), (X(1.02, .10) + Vector((0, 0, .11)), .010)],
                  lambda c, nr, t: DARK if t[0] in (2, 4, 6) or t[0] >= 8 else C),
        "Boar": ([(X(-.35, -.03), .018), (X(.4, .03), .012), (X(1.1, .035), .010), (X(1.35, .035), .020), (X(1.9, .03), .004)], lambda c, nr, t: mul(C, .5) if t[0] >= 2 else C)}[name]
    M.marks["tail"] = (len(M.w), 7); M.tube(tail[0], [TAG["S"], ST] + [T_] * (len(tail[0]) - 2), tail[1], 7)
    return M
