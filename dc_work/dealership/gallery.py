"""gallery.py (26 Dec 2026, dealer27): the European house, "Altamonte". Same engine and checks as dealership.py (its helpers are borrowed), another
building: dark stone, walnut, bronze lines, frameless glass, a floating roof, one glass drum for the hero car, an espresso lounge, a rally corner.
Used when a config says "style": "gallery". Frame as in dealership.py (x along the front, d into the building, z up; from the street x grows to the LEFT)."""
import bpy, math, random, json, os, sys
from mathutils import Matrix, Vector
HX, HD, HR = 50.5, 3.2, 8.5                                            # the drum: centre, inner radius
ENT = (59.7, 63.0)                                                     # the people's entrance
RALLY = (64.2, 72.2, 1.9, 9.6)                                         # gravel bed x0, x1, d0, d1


def setup(m):
    m.W, m.D, m.H, m.CEIL, m.ROOF, m.PART = 73.0, 26.0, 5.16, 4.9, 5.16, 16.0
    m.FRONT = ((.5, 41.0), (64.0, 72.5)); m.DOORS = ((49.0, 53.6), (64.4, 69.0)); m.SIDEWIN = (1.2, 15.0, .35, 4.45); m.OH = 4.3
    m.WALK0 = (61.35, -4.4); m.RAY0, m.RAY_FRONT = 12, 15.5; m.CEIL_SKIP = lambda x, d: math.hypot(x - HX, d - HD) < HR + 1.4; m.PRINTS = "T_DLR_Prints_EU"; m.PB = json.load(open(os.path.join(m.HERE, "out", "prints_EU.json"))); m.STYLE = sys.modules[__name__]
    m.SPOTS = dict(reception=(31, 11.2), behind_reception=(31, 13.6), lounge=(3.2, 11.0), espresso=(11.9, 12.2), barista=(11.9, 14.6), studio=(9.4, 17.4), studio_in=(3.0, 19.0), office1=(19.7, 17.4), office2=(29.5, 17.4), stock=(38, 21.0), atelier=(55, 23.8), viewing=(52, 15.5),
                   hero_left=(53.6, 3.0), hero_right=(47.4, 3.0), hero_back=(50.5, 8.0), rally=(66.0, 10.4), entrance=(61.35, 3.0), back_gate=(51.3, 25.9), table1=(16.0, 11.3), table2=(26.0, 11.3), wheels=(40, 14.4))
    globals().update({k: v for k, v in vars(m).items() if not k.startswith("__") and k not in ("build", "SHOTS", "NAMES", "main")})


SHOTS = dict(
    front_day=((41, -47, 1.8), (40.5, 0, 3.8), 20, (1920, 1000), 0, 0), front_night=((30, -45, 1.8), (43, 0, 3.8), 21, (1920, 1000), 1, .2),
    corner=((101, -41, 7.5), (48, -2, 2.6), 26, (1920, 1000), 0, 0), hero_night=((44.0, -17.0, 1.7), (51.5, 2.5, 3.2), 20, (1920, 1000), 1, .1),
    hero_in=((41.8, 11.6, 1.9), (51.2, 2.6, 1.7), 17, (1920, 1080), 1, .3), inside_door=((61.4, .8, 1.8), (44, 12.0, 2.0), 15, (1920, 1080), 1, .3),
    showroom=((41.5, 10.0, 2.3), (14, 4.6, 1.2), 18, (1920, 1000), 1, .3), lounge=((9.6, 9.6, 2.0), (5.2, 15.5, 1.3), 17, (1920, 1080), 1, .3), espresso=((14.8, 10.2, 1.8), (10.6, 15.8, 1.5), 19, (1920, 1080), 1, .3),
    rally=((63.6, .5, 1.8), (69.6, 9.8, 1.2), 17, (1920, 1080), 1, .3), reception=((31.0, 6.2, 1.9), (32.5, 16, 2.0), 16, (1920, 1080), 1, .3), studio=((9.8, 17.2, 2.0), (3.6, 21.5, 1.3), 17, (1920, 1080), 1, .3),
    atelier=((46.4, 24.6, 2.4), (60, 19, 1.7), 16, (1920, 1080), 1, .3), outside=((19.0, -11.5, 2.0), (3.0, -23.5, 1.5), 19, (1920, 1000), 0, 0), outside_night=((18.0, -11.5, 2.0), (3.0, -23.5, 1.6), 19, (1920, 1000), 1, .3),
    back=((-16, 52, 9), (36, 22, 2.0), 26, (1920, 1000), 0, 0), roof=((92, -36, 30), (36, 6, 2), 26, (1920, 1000), 0, 0), top=(None, None, 0, (1920, 1500), 0, .5))
NAMES = (("LOUNGE", 5.0, 13.0), ("ESPRESSO", 12.2, 14.9), ("STUDIO", 5.5, 19.5), ("OFFICE", 16, 19.5), ("OFFICE", 26, 19.5), ("STOCK", 38, 21), ("ATELIER", 59, 21), ("RALLY CORNER", 68.2, 12.6), ("CUSTOMER PARKING", 27.5, -20.8), ("ENTRANCE", 61.4, -3.2), ("WAY OUT", 82.0, 19.6))


def palette():
    materials(); q = lambda n, c, r=.6, me=0.0, **k: mat(n, c, r, me, **k)
    C.update(wall=q("Stone", (.135, .138, .15), .62), main=q("StoneSoft", (.175, .17, .172), .5), accent=q("Bronze", (.60, .42, .24), .32, .9), wood=q("Walnut", (.40, .25, .14), .5), inside=q("Plaster", (.86, .84, .79), .85), ceil=q("CeilingWarm", (.84, .82, .78), .9),
             floor=q("Microcement", (.60, .585, .56), .22), floor2=q("Basalt", (.12, .12, .13), .16), grout=q("Joint", (.30, .29, .28), .8), conc2=q("Paving", (.50, .495, .48), .9), conc=q("PavingDark", (.31, .305, .30), .9), shopfl=q("AtelierFloor", (.72, .73, .74), .2), roof=q("RoofSlab", (.16, .16, .17), .85),
             sign=q("SignLight", (1.0, .95, .86), .4, emit=2.4), light=q("LightPanel", (1.0, .95, .86), .4, emit=5.0), neon=q("WarmLine", (1.0, .78, .48), .4, emit=5.0), neonb=q("WarmLine2", (1.0, .86, .62), .4, emit=3.0), carpet=q("Wool", (.56, .53, .48), .95), leather=q("Cognac", (.50, .26, .12), .5),
             water=q("Water", (.03, .10, .12), .04, .1), gravel=q("Gravel", (.50, .43, .34), .98), rock=q("Rock", (.36, .33, .30), .95), rosso=q("Rosso", (.66, .06, .06), .35), azure=q("Azure", (.05, .22, .60), .5), solar=q("Solar", (.03, .05, .13), .15, .3), glass=q("GlassClear", (.80, .88, .88), .03, 0, alpha=.10), walnut2=q("WalnutDark", (.24, .145, .08), .5))
    C["blue"], C["dark"], C["yellow"] = C["azure"], q("Graphite", (.075, .077, .085), .45, .3), q("Giallo", (.94, .72, .10), .45)


def sec(R0, R1, a0, a1, n=None):
    """plan outline of a ring sector about (0, 0); angles in degrees from straight out of the front, + toward larger x"""
    n = n or max(2, int(abs(a1 - a0) / 4)); p = lambda R, a: (R * math.sin(math.radians(a)), R * math.cos(math.radians(a))); A = [a0 + (a1 - a0) * k / n for k in range(n + 1)]
    return [p(R1, a) for a in A] + [p(R0, a) for a in A[::-1]]
def ARC(m, R0, R1, a0, a1, z0, z1, n="Arc", c=(HX, HD)): return PR(m, sec(R0, R1, a0, a1), z1 - z0, at(c[0], c[1], (z0 + z1) / 2), n)
def RING(m, c, R0, R1, z0, z1, seg=72, n="Ring"):
    o = Y(m, (c[0], c[1], (z0 + z1) / 2), R1, z1 - z0, seg=seg, n=n); boolean(o, [cyl("cut", C[m], (c[0], -c[1], (z0 + z1) / 2), R0, z1 - z0 + 1, seg=seg, export=False)]); return o
def pt(R, a): return HX + R * math.sin(math.radians(a)), HD - R * math.cos(math.radians(a))
def RECT(m, x, d, w, l, t, z0, z1, n="Rect"):
    """a rectangular frame lying flat, t wide, outer size w x l"""
    for s in (-1, 1): B(m, (x + s * (w / 2 - t / 2) - t / 2, d - l / 2, z0), (x + s * (w / 2 - t / 2) + t / 2, d + l / 2, z1), n); B(m, (x - w / 2 + t, d + s * (l / 2 - t / 2) - t / 2 + .0, z0 + .006), (x + w / 2 - t, d + s * (l / 2 - t / 2) + t / 2, z1 - .006), n)


def body():
    NOW[0] = "Building"; q = F - .06
    o = B("wall", (0, 0, -.30), (W, D, H), "Shell"); cuts = [cutter((WT, WT, q), (W - WT, D - WT, CEIL))]
    for a, b in FRONT + (ENT,): z = 4.6 if (a, b) != ENT else 3.4; cuts.append(cutter((a, -1, q), (b, 1, z))); CUTS.append(("front", a, b, q, z))
    cuts.append(cutter((42.5, -1, q), (58.5, 1, 6))); CUTS.append(("front", HX - HR - .5, HX + HR + .5, q, 4.75))
    for a, b in DOORS: cuts.append(cutter((a, D - 1, q), (b, D + 1, 4.2))); CUTS.append(("back", a, b, q, 4.2))
    for s, x in (("left", 0), ("right", W)): cuts.append(cutter((x - 1, SIDEWIN[0], SIDEWIN[2]), (x + 1, SIDEWIN[1], SIDEWIN[3]))); CUTS.append((s, *SIDEWIN))
    boolean(o, cuts); boolean(o, [cyl("cut", C["wall"], (HX, -HD, 4.0), HR + .15, 4.5, seg=72, export=False)])           # the drum goes up through the ceiling
    inn = lambda c, n: WT - .01 < c[0] < W - WT + .01 and WT - .01 < c[1] < D - WT + .01 and c[2] < CEIL + .01
    repaint(o, [(lambda c, n: inn(c, n) and n[2] < -.5, "ceil"), (inn, "inside")])
    # floors: large microcement plates, a basalt disc under the drum, plain floors behind
    B("grout", (WT - .02, WT - .02, F - .12), (W - WT + .02, PART + .05, F - .0055), "Grout"); nx, nd = 24, 5; tw, td = (W - 2 * WT) / nx, (PART - WT) / nd
    for i in range(nx):
        for j in range(nd): B("floor", (WT + i * tw + .006, WT + j * td + .006, F - .05), (WT + (i + 1) * tw - .006, WT + (j + 1) * td - .006, F), "Tile")
    Y("floor2", (HX, HD, F - .145), HR + .34, .306, seg=96, n="DrumFloor")
    B("floor", (WT - .02, PART + .06, F - .13), (45.05, D - WT + .02, F - .001), "BackFloor"); B("shopfl", (45.06, PART + .06, F - .14), (W - WT + .02, D - WT + .02, F - .002), "ShopFloor")
    for a, b in FRONT + (ENT,): B("accent", (a + .02, -.06, -.06), (b - .02, WT + .008, F + .0065), "Sill")
    for a, b in DOORS: B("steel", (a + .01, D - WT + .026, -.06), (b - .01, D + .08, F + .002), "Sill")
    # the wall behind the gallery, with the rooms' glass
    p = B("inside", (WT - .03, PART, F - .04), (W - WT + .03, PART + .2, CEIL + .03), "Partition"); win = ((1.0, 8.0, F + .02, 3.1), (14.2, 18.4, F + .02, 3.1), (23.4, 28.2, F + .02, 3.1), (48.4, 58.4, .55, 3.4)); drs = [(8.7, 10.1), (19.0, 20.4), (28.8, 30.2), (43.2, 44.6), (59.6, 61.2)]
    boolean(p, [cutter((a, PART - 1, z0), (b, PART + 1, z1)) for a, b, z0, z1 in win] + [cutter((a, PART - 1, F - .02), (b, PART + 1, 2.65)) for a, b in drs])
    for a, b, z0, z1 in win: B("glass", (a - .03, PART + .09, z0 - .03), (b + .03, PART + .11, z1 + .03), "PGlass"); frame(a, b, z0, z1, PART - .02, PART + .22, "dark", .05, mull=2)
    for a, b in drs: frame(a, b, None, 2.65, PART - .03, PART + .23, "wood", .07)
    for x in (11.0, 21.4, 31.6): B("inside", (x - .08, PART + .19, F - .03), (x + .08, D - WT + .02, CEIL + .02), "RoomWall")
    w = B("inside", (45.0, PART + .18, F - .045), (45.2, D - WT + .025, CEIL + .035), "ShopWall"); boolean(w, [cutter((44, 21.4, F - .02), (46, 23.0, 2.65))])
    for d in (21.4, 23.0): B("wood", (44.96, d - .04, F - .035), (45.24, d + .04, 2.69), "Jamb")
    B("wood", (44.95, 21.33, 2.62), (45.25, 23.07, 2.73), "Head")


def facade():
    NOW[0] = "Building"
    # the two glazed runs: a dark beam, bronze fins, a frameless pane between two openings
    for a, b in FRONT:
        xs = [s["x"] for s in SLOTS if a < s["x"] < b]; B("dark", (a - .02, .05, 4.40), (b + .02, .31, 4.64), "Beam"); B("neon", (a + .1, .02, 4.42), (b - .1, .06, 4.455), "BeamLine")
        ed = [a] + [e for x in xs for e in (x - OPEN / 2, x + OPEN / 2)] + [b]
        for e0, e1 in zip(ed[::2], ed[1::2]):
            for x in (e0 + .04, e1 - .04): B("accent", (x - .035, -.10, F - .03), (x + .035, .33, 4.43), "Fin")
            if e1 - e0 < .35: continue
            B("glass", (e0 + .07, .165, F - .02), (e1 - .07, .185, 4.42), "Pane"); B("dark", (e0 + .07, .15, F - .025), (e1 - .07, .20, F + .05), "Shoe")
            if e1 - e0 > 1.2: B("glass", (e0 + .16, .225, F + .015), (e1 - .16, .241, 4.39), "Leaf"); B("accent", (e0 + .30, .20, F + .85), (e0 + .335, .30, F + 2.25), "Pull")
        for x in xs: s = next(s for s in SLOTS if s["x"] == x); TX("sign", str(s["id"]), .20, at(x, .05, 4.545, FR), .02, "GOTHICB")
    # stone piers at the drum and the entrance
    for x0, x1 in ((41.0, 43.05), (57.95, 59.72), (62.98, 64.03)): B("main", (x0 - .02, -.42, -.12), (x1 + .02, .50, 4.99), "Pier")
    # the drum
    RING("wall", (HX, HD), HR, HR + .42, 4.60, 7.62, n="DrumWall"); RING("accent", (HX, HD), HR - .03, HR + .47, 4.52, 4.66, n="DrumLip"); RING("neon", (HX, HD), HR + .30, HR + .50, 4.70, 4.735, n="DrumLine")
    for k in range(36): a = k * 10 + 5; x, d = pt(HR + .43, a); B("walnut2", (x - .055, d - .055, 4.80), (x + .055, d + .055, 7.40), "Batten", rot=S.rotz(-a))
    RING("neonb", (HX, HD), HR + .10, HR + .36, 7.605, 7.66, n="DrumGlow"); Y("roof", (HX, HD, 7.93), 10.3, .40, seg=96, n="DrumRoof"); RING("accent", (HX, HD), 10.22, 10.36, 7.70, 8.16, 96, "DrumEdge"); RING("wood", (HX, HD), HR + .55, 10.0, 7.66, 7.745, 96, "DrumSoffit")
    for s in (-1, 1):
        for k in range(4): a0, a1 = 20 + k * 11.5, 20 + (k + 1) * 11.5; ARC("glass", HR + .10, HR + .125, s * a0 + s * .12, s * a1 - s * .12, F - .02, 4.56, "DrumGlass"); ARC("dark", HR + .06, HR + .17, s * a0, s * a1 - s * .02, F - .03 - .001 * k, F + .06 + .001 * k, "DrumShoe")
        for k in range(5): a = s * (20 + k * 11.5); x, d = pt(HR + .11, a); B("accent" if k == 0 else "dark", (x - (.045 if k == 0 else .012), d - (.12 if k == 0 else .05), F - .035), (x + (.045 if k == 0 else .012), d + (.12 if k == 0 else .05), 4.57), "DrumPost", rot=S.rotz(-a))
    # the entrance: a walnut-lined portal, doors parked open (2.3 m free)
    a, b = ENT; B("wood", (a - .30, -1.15, -.05), (a + .06, .42, 3.72), "Portal"); B("wood", (b - .06, -1.15, -.05), (b + .30, .42, 3.72), "Portal"); B("wood", (a - .32, -1.17, 3.38), (b + .32, .44, 3.80), "PortalTop"); B("light", (a + .3, -.9, 3.345), (b - .3, -.78, 3.40), "PortalLight"); B("light", (a + .3, .06, 3.345), (b - .3, .16, 3.40), "PortalLight")
    TX("sign", "ALTAMONTE", .27, at((a + b) / 2, -1.17, 3.60, FR), .03, "GOTHICB")
    for x0, x1, h in ((a + .08, a + .55, a + .46), (b - .55, b - .08, b - .46)): B("glass", (x0, -.32, F - .02), (x1, -.30, 3.40), "EGlass"); B("glass", (x0 + .02, -.25, F + .015), (x1 - .02, -.234, 3.36), "ELeaf"); TU("accent", [(h, -.38, .95), (h, -.38, 2.1)], .02); [TU("accent", [(h, -.385, z), (h, -.24, z)], .012) for z in (1.0, 2.05)]
    B("dark", (a + .55, -1.05, .05), (b - .55, -.45, F + .010), "Mat")
    # side glass, slim posts
    for x, s in ((0, -1), (W, 1)):
        a, b, z0, z1 = SIDEWIN; i0, i1 = (x + .16, x + .18) if s < 0 else (x - .18, x - .16); B("glass", (i0, a - .03, z0 - .03), (i1, b + .03, z1 + .03), "SGlass"); o0, o1 = (x - .11, x + .375) if s < 0 else (x - .375, x + .11)
        for z in (z0, z1): B("accent", (o0, a - .06, z - .035), (o1, b + .06, z + .04), "SRail")
        for i in range(6): d = a + (b - a) * i / 5; B("accent" if i in (0, 5) else "dark", (o0 + .012, d - .03, z0), (o1 - .012, d + .03, z1 + .02), "SFin")
    # the floating roof with its walnut soffit and light line; round bronze columns on the pavement
    o = B("roof", (-3, -3.5, 5.17), (W + 3, D + 1, 5.72), "Roof"); hole = lambda r: cyl("cut", C["roof"], (HX, -HD, 5.4), r, 3, seg=72, export=False); boolean(o, [hole(HR + .2)])
    for (a, b) in (((-3.05, -3.56), (W + 3.05, -3.44)), ((-3.05, D + .94), (W + 3.05, D + 1.06)), ((-3.06, -3.44), (-2.94, D + .94)), ((W + 2.94, -3.44), (W + 3.06, D + .94))):
        o = B("accent", (*a, 5.13), (*b, 5.78), "RoofEdge"); boolean(o, [hole(HR + .2)]) if a[1] < -3.5 else None
    o = B("wood", (-2.85, -3.35, 5.10), (W + 2.85, -.05, 5.20), "Soffit"); boolean(o, [hole(HR + .6)])
    for x0, x1 in ((-2.85, -.06), (W + .06, W + 2.85)): B("wood", (x0, -.04, 5.102), (x1, D + .85, 5.20), "Soffit")
    for x0, x1 in ((-2.6, 41.2), (59.8, W + 2.6)): B("light", (x0, -2.45, 5.065), (x1, -2.33, 5.11), "SoffitLine")
    for k, x in enumerate([.95] + [7.65 + 6.7 * i for i in range(5)] + [64.9, 71.7]): Y("accent", (x, -2.95, 2.55), .085, 5.2, seg=16); Y("dark", (x, -2.95, SLAB + .03), .17, .10, seg=16)
    # name in free-standing letters on the roof's edge, the peak emblem on the drum
    TX("sign", "ALTAMONTE", 2.3, at(20.5, -3.2, 6.92, FR), .12, "GOTHICB"); B("dark", (10.0, -3.24, 5.70), (31.0, -3.16, 5.86), "LetterRail"); B("dark", (10.0, -3.05, 6.62), (31.0, -3.0, 6.70), "LetterRail"); [B("dark", (x - .03, -3.18, 5.80), (x + .03, -3.02, 6.66), "LetterLeg") for x in (10.6, 14.5, 18.5, 22.5, 26.5, 30.4)]
    TX("neonb", BR["tag"], .33, at(20.5, -3.56, 5.455, FR), .03, "GOTHIC"); emblem(HX, HD - HR - .56, 6.15, 1.15, FR)


def emblem(x, d, z, s, M):
    """two peaks in a ring"""
    TO("accent", (x, d, z), 1.0 * s, .07 * s, axis="Y", seg=48); PR("sign", [(-.80 * s, -.42 * s), (-.22 * s, .52 * s), (.06 * s, .02 * s), (.30 * s, .34 * s), (.80 * s, -.42 * s), (.42 * s, -.42 * s), (.28 * s, -.14 * s), (.10 * s, -.42 * s), (-.12 * s, -.42 * s), (-.24 * s, -.06 * s), (-.44 * s, -.42 * s)], .10 * s, at(x, d, z, M), "Peaks")


def cladding_eu():
    NOW[0] = "Building"; r = random.Random(5); gates = [(a - .2, b + .2) for a, b in DOORS] + [(38.9, 40.5)]
    def run(a0, a1, put, skip=lambda a, b, z0, z1: False):
        """stone courses: long plates in a running bond, each at its own depth"""
        for j in range(8):
            z0, z1 = -.10 + j * .645, -.10 + (j + 1) * .645 - .014; a = a0 - (j % 3) * 1.1
            while a < a1:
                w = r.choice((2.4, 3.0, 3.6)); u, v = max(a, a0), min(a + w - .014, a1); a += w
                if v - u < .25: continue
                for g0, g1 in skip(u, v, z0, z1) or [(u, v)]:
                    if g1 - g0 > .1: put(g0, g1, z0, z1, r.choice((.040, .052, .064)))
    def cut(gs, zt):
        def f(u, v, z0, z1):
            if z0 > zt: return [(u, v)]
            out, p = [], u
            for a, b in sorted(gs):
                if b <= u or a >= v: continue
                out.append((p, a)); p = b
            return out + [(p, v)] if p < v else out or [(0, 0)]
        return f
    run(-.03, W + .03, lambda a, b, z0, z1, t: B("wall" if t < .06 else "main", (a, D - .02, z0), (b, D + t, z1), "Plate"), cut(gates, 4.3))
    for x, s in ((0, -1), (W, 1)): run(15.12, D - .025, lambda a, b, z0, z1, t: B("wall" if t < .06 else "main", (x - (t if s < 0 else .02), a, z0), (x + (.02 if s < 0 else t), b, z1), "Plate"))
    for x, s in ((0, -1), (W, 1)): TX("sign", "ALTAMONTE", .62, at(x + s * .066, 20.6, 2.95, LF if s < 0 else RT), .05, "GOTHICB"); B("neon", (x + s * .05, 17.0, 2.40), (x + s * .085, 24.2, 2.43), "SideLine")
    for i, (a, b) in enumerate(DOORS): gate(i, a, b)
    B("wood", (38.95, D - .05, F - .02), (40.45, D + .09, 2.72), "BDoorFrame"); B("dark", (39.08, D - .04, F - .015), (40.32, D + .115, 2.58), "BDoor"); B("accent", (39.2, D + .10, .95), (39.24, D + .19, 1.75), "BHandle")
    TX("sign", "ATELIER", .42, at(59.0, D + .066, 3.5, BK), .04, "GOTHICB"); TX("sign", "DELIVERIES", .24, at(37.4, D + .066, 2.3, BK), .04, "GOTHIC")
    # a walnut screen on the back's long blank half
    B("dark", (6.0, D - .02, .55), (31.0, D + .085, 4.55), "ScreenBack"); [B("wood", (6.15 + k * .415, D + .05, .65), (6.15 + k * .415 + .20, D + .16, 4.45), "Slat") for k in range(60)]; B("neon", (6.0, D + .08, .50), (31.0, D + .13, .54), "ScreenLine")
    for x in (2.6, 34.0, W - 1.0): TU("dark", [(x, D + .13, 5.12), (x, D + .13, .25), (x, D + .32, .14)], .05, 8)
    # roof: panels to the sun, two quiet units behind a screen, skylights over the gallery
    for i in range(9):
        for j in range(2): x, d = 5.0 + i * 3.6, 17.2 + j * 4.2; B("solar", (x, d, 6.02), (x + 3.3, d + 2.0, 6.07), "PV", rot=Matrix.Rotation(math.radians(14), 3, "X")); [B("steel", (x + q - .04, d + e - .04, 5.70), (x + q + .04, d + e + .04, z), "PVLeg") for q in (.4, 2.9) for e, z in ((.25, 5.86), (1.75, 6.20))]
    for k, x in enumerate((43.5, 66.5)):
        d = 20.5; B("steel", (x - 1.5, d - .9, 5.84), (x + 1.5, d + .9, 6.85), "HVAC"); [B("dark", (x + s * 1.2 - .1, d - .95, 5.70), (x + s * 1.2 + .1, d + .95, 5.88), "Skid") for s in (-1, 1)]; [(Y("dark", (x + s, d, 6.88), .52, .10, seg=20), Y("black", (x + s, d, 6.925), .44, .05, seg=20)) for s in (-.7, .7)]
        [B("walnut2", (x - 2.1 + q * .30, d - 1.55, 5.70), (x - 2.0 + q * .30, d - 1.45, 7.05), "Louvre") for q in range(15)]
    for x in (7.65, 21.05, 34.45): B("dark", (x - 2.2, 7.0, 5.70), (x + 2.2, 9.2, 6.00), "SkyCurb"); B("neonb", (x - 2.05, 7.15, 5.97), (x + 2.05, 9.05, 6.06), "SkyLens")


def plinths():
    NOW[0] = "Interior"
    for s in SLOTS:
        x, d = s["x"], s["d"]
        if s["id"] == 7:                                                                # the hero's turntable, a halo over it
            RING("accent", (x, d), 3.42, 3.56, F - .02, F + .034, 72, "TurnRing"); RING("neon", (x, d), 3.60, 3.68, F - .02, F + .022, 72, "TurnLine"); Y("main", (x, d, F - .005), 3.40, .054, seg=72, n="Turntable")
            for R, z in ((5.6, 6.35), (3.9, 5.75), (2.3, 5.25)): RING("light", (x, d), R - .07, R + .07, z, z + .09, 72, "Halo"); RING("accent", (x, d), R - .10, R + .10, z + .085, z + .14, 72, "HaloTop"); [TU("dark", [(x + R * math.cos(q), d + R * math.sin(q), z + .10), (x + R * math.cos(q), d + R * math.sin(q), 7.74)], .008, 5) for q in (.5, 2.6, 4.7)]
        elif s["id"] != 8:
            B("accent", (x - 1.80, d - 3.10, F - .02), (x + 1.80, d + 3.10, F + .010), "PlinthEdge"); B("floor2", (x - 1.74, d - 3.04, F - .015), (x + 1.74, d + 3.04, F + .022), "Plinth"); [B("neon", (x + q * 1.90 - .02, d - 3.05, F - .02), (x + q * 1.90 + .02, d + 3.05, F + .014), "PlinthLine") for q in (-1, 1)]
            RECT("light", x, d, 2.7, 5.2, .09, 4.33, 4.40, "Frame"); RECT("accent", x, d, 2.76, 5.26, .15, 4.395, 4.45, "FrameTop"); [TU("dark", [(x + a * 1.28, d + b * 2.5, 4.43), (x + a * 1.28, d + b * 2.5, CEIL + .02)], .008, 5) for a in (-1, 1) for b in (-1, 1)]
            TX("accent", f"{s['id']}", .42, at(x, d - 2.62, F + .0225, rot(180, "Z")), .012, "GOTHICB")
        if s["id"] == 7: continue
        px, pd = x + 2.35, d + 3.55; B("accent", (px - .17, pd - .13, F - .01), (px + .17, pd + .13, F + .03), "StandFoot"); B("accent", (px - .015, pd - .05, F + .02), (px + .015, pd + .05, F + 1.05), "StandPole"); B("dark", (px - .21, pd - .15, F + 1.02), (px + .21, pd + .15, F + 1.05), "StandTop", rot=Matrix.Rotation(math.radians(-28), 3, "X")); B("sign", (px - .17, pd - .11, F + 1.045), (px + .17, pd + .11, F + 1.06), "Card", rot=Matrix.Rotation(math.radians(-28), 3, "X"), pivot=(px, -pd, F + 1.035))


def table(x, d, r=.62):
    Y("wood", (x, d, F + .735), r, .045, seg=40); Y("accent", (x, d, F + .36), .045, .74, seg=14); Y("accent", (x, d, F + .012), .30, .04, seg=28); B("dark", (x - .20, d - .02, F + .755), (x + .10, d + .19, F + .772), "Tablet", rot=S.rotz(12)); Y("white", (x + .30, d - .12, F + .80), .04, .10, seg=12)


def rally(x, d):
    """gravel bed, a stage gate, rocks, the tyre wall, spare wheels, jerry cans, the trophy case"""
    x0, x1, d0, d1 = RALLY; r = random.Random(9)
    B("walnut2", (x0 - .10, d0 - .10, F - .02), (x1 + .10, d1 + .10, F + .012), "BedEdge"); B("gravel", (x0, d0, F - .015), (x1, d1, F + .021), "Bed")
    for k in range(120):
        a, b = r.uniform(x0 + .1, x1 - .1), r.uniform(d0 + .1, d1 - .1); s = r.uniform(.03, .07)
        if abs(a - x) < 1.55 and b < d + 3.0: continue                                  # nothing under the car or in its way out
        reg(S.finish(nm("Stone"), ico1((a, -b, F + .02), s, r), C["rock" if k % 3 else "gravel"]))
    for a, b, s in ((x0 + .75, d1 - .55, .52), (x0 + 1.65, d1 - .35, .30), (x1 - .65, d1 - .60, .58), (x1 - .60, d0 + 1.0, .34), (x0 + .45, d1 - 1.6, .28)): reg(S.finish(nm("Rock"), ico1((a, -b, F + s * .42), s, r), C["rock"]))
    for k in range(10):
        for j in range(4 if k not in (4, 5) else 3): TO("rosso" if (k + j) % 2 else "white", (x0 + .55 + k * .72, 11.0, F + .115 + j * .228), .235, .115, seg=20, rseg=8)
    for q in (x0 + .2, x1 - .2): B("rosso", (q - .06, 12.0, F - .01), (q + .06, 12.12, F + 3.55), "GatePost")
    B("rosso", (x0 + .1, 11.96, F + 3.0), (x1 - .1, 12.16, F + 3.75), "GateBeam"); TX("sign", "TAPPA  SEI", .50, at(x, 11.96, F + 3.375, FR), .04, "GOTHICB"); [B("white" if k % 2 else "black", (x0 + .3 + k * .31, 11.93, F + 2.92), (x0 + .3 + k * .31 + .29, 12.19, F + 3.03), "Check") for k in range(24)]
    PRINT("p_rally", 1.5, 2.25, at(x0 + 1.4, PART - .035, 2.55, FR), .03); B("dark", (x0 + .60, PART - .025, 1.38), (x0 + 2.20, PART + .01, 3.72), "PFrame")
    for k in range(3): wheel(x0 + 3.6 + k * 1.0, PART - .235, 2.9, ("white", "yellow", "accent")[k], 6); wheel(x0 + 3.6 + k * 1.0, PART - .235, 1.9, ("accent", "white", "yellow")[k], 8)
    for k in range(3): B("rosso" if k != 1 else "green", (x1 - .95 + k * .30, 13.2, F - .01), (x1 - .73 + k * .30, 13.6, F + .48), "Jerry"); TU("dark", [(x1 - .84 + k * .30, 13.25, F + .47), (x1 - .84 + k * .30, 13.27, F + .56), (x1 - .84 + k * .30, 13.50, F + .56), (x1 - .84 + k * .30, 13.52, F + .47)], .015, 6)
    B("walnut2", (x0 + .3, 14.0, F - .01), (x0 + 2.9, 14.55, F + .85), "Case"); B("neonb", (x0 + .35, 14.05, F + .845), (x0 + 2.85, 14.50, F + .862), "CaseGlow"); B("glass", (x0 + .32, 14.02, F + .84), (x0 + 2.88, 14.53, F + 1.55), "CaseGlass")
    for k in range(4): q = x0 + .75 + k * .56; h = (.30, .42, .26, .34)[k]; Y("dark", (q, 14.27, F + .885), .07, .06, seg=14); Y("accent", (q, 14.27, F + .90 + h * .35), .02, h * .6, seg=8); Y("accent", (q, 14.27, F + .90 + h * .85), .05, h * .45, seg=16, r2=.10); [TO("accent", (q + s * .10, 14.27, F + .92 + h * .85), .045, .010, axis="Y", seg=12, rseg=5) for s in (-1, 1)]


def ico1(c, s, r):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=s)
    for v in bm.verts: v.co *= r.uniform(.72, 1.12); v.co.z *= .75
    bmesh.ops.translate(bm, vec=c, verts=bm.verts); return bm


def gallery():
    NOW[0] = "Interior"
    # ceiling: long light lines past the drum, walnut baffles over the lounge
    drum = lambda x, d: math.hypot(x - HX, d - HD) < HR + .8
    for d in (1.6, 9.75, 12.2, 14.6):
        x = 1.6 if d < 10 else 15.2
        while x < W - 2.5:
            if not (drum(x, d) or drum(x + 1.95, d) or drum(x + 1, d)): B("light", (x, d - .05, CEIL - .035), (x + 1.95, d + .05, CEIL + .01), "Line"); B("dark", (x - .03, d - .09, CEIL - .02), (x + 1.98, d + .09, CEIL + .012), "LineTray")
            x += 2.3
    for k in range(34): B("wood", (.9 + k * .40, 10.6, CEIL - .24), (.98 + k * .40, 15.7, CEIL + .01), "Baffle")
    for x, d in ((3.4, 13.1), (6.6, 13.1), (11.9, 13.5)): TU("dark", [(x, d, CEIL - .1), (x, d, 3.0)], .01, 5); Y("accent", (x, d, 2.95), .22, .16, seg=28, r2=.06); Y("light", (x, d, 2.865), .19, .03, seg=28)
    # the hero's backdrop: walnut slats on stone, the name, a passage behind it
    B("main", (44.2, 13.7, F - .02), (56.8, 14.0, 4.35), "Back"); [B("wood", (44.35 + k * .305, 13.62, F + .02), (44.35 + k * .305 + .17, 13.72, 4.30), "BackSlat") for k in range(41) if not 13 <= k <= 27]; B("accent", (44.15, 13.58, 4.32), (56.85, 14.05, 4.42), "BackCap"); B("neon", (44.2, 13.56, F + .0), (56.8, 13.63, F + .035), "BackLine"); emblem(HX, 13.60, 3.05, .80, FR); TX("sign", "ALTAMONTE", .60, at(HX, 13.70, 1.62, FR), .05, "GOTHICB"); PRINT("tv", 4.4, 2.2, at(HX, 14.02, 2.3, BK), .05)
    for x in (45.0, 56.0): plant(x, 12.7, F - .005, 1.5)
    # lounge: rug, cognac couches (vanilla) and seats, a low stone table, a linear fire under the studio's glass
    B("carpet", (.9, 10.7, F - .02), (8.4, 15.2, F + .009), "Rug")
    PROP(PRO + "SM_Prop_Couch_01", 4.6, 14.7, F, 180); PROP(PRO + "SM_Prop_Couch_01", 1.6, 12.9, F, -90); PROP("SeatRow", 7.9, 12.9, F, 90)
    B("floor2", (3.6, 12.3, F + .24), (5.8, 13.4, F + .32), "LowTable"); B("accent", (3.9, 12.55, F - .01), (5.5, 13.15, F + .25), "LowFoot"); [B(m, (x - .11, d - .15, F + .31), (x + .11, d + .15, F + .33 + .004 * k), "Mag", rot=S.rotz(k * 28 - 20)) for k, (x, d, m) in enumerate(((4.0, 12.7, "rosso"), (4.5, 12.95, "azure")))]; Y("accent", (5.35, 12.65, F + .36), .14, .09, seg=20, r2=.18); [SP(("green2", "yellow", "rosso")[k], (5.35 + .07 * math.cos(k * 2.1), 12.65 + .07 * math.sin(k * 2.1), F + .43), .055, seg=10) for k in range(3)]
    plant(1.0, 15.3, F - .005, 1.35);
    # espresso bar: walnut front, stone top, machine, cups, stools, bottles on lit shelves
    B("walnut2", (10.3, 13.2, F - .01), (13.7, 13.9, F + 1.0), "Bar"); [B("wood", (10.34 + k * .24, 13.15, F + .06), (10.34 + k * .24 + .15, 13.22, F + .97), "BarSlat") for k in range(14)]; B("floor2", (10.2, 13.05, F + .99), (13.8, 13.98, F + 1.05), "BarTop"); B("neon", (10.3, 13.10, F + .955), (13.7, 13.14, F + .985), "BarLine")
    B("chrome", (12.5, 13.30, F + 1.04), (13.35, 13.80, F + 1.46), "Espresso"); B("rosso", (12.46, 13.27, F + 1.44), (13.39, 13.83, F + 1.52), "EspTop"); [Y("chrome", (x, 13.74, F + 1.18), .035, .07, seg=10) for x in (12.7, 12.95, 13.2)]; [TU("dark", [(x, 13.76, F + 1.25), (x, 13.96, F + 1.23)], .018, 6) for x in (12.7, 12.95, 13.2)]; [Y("white", (12.6 + k * .13, 13.55 + j * .13, F + 1.555), .042, .075, seg=10) for k in range(6) for j in range(2)]
    Y("glass", (11.0, 13.5, F + 1.17), .19, .26, seg=20); [TO("card", (11.0, 13.5, F + 1.075 + k * .05), .08, .024, seg=12, rseg=6) for k in range(3)]; [Y("white", (11.6 + k * .14, 13.32, F + 1.055), .06, .015, seg=14) for k in range(3)]
    for x in (10.8, 11.6, 12.4, 13.2): Y("accent", (x, 12.62, F + .012), .20, .04, seg=20); Y("accent", (x, 12.62, F + .36), .022, .70, seg=8); Y("leather", (x, 12.62, F + .73), .19, .07, seg=20)
    B("walnut2", (10.5, 15.55, F - .01), (13.9, 16.01, F + .92), "BackBar"); B("floor2", (10.45, 15.50, F + .91), (13.95, 16.012, F + .96), "BackTop")
    for z in (1.45, 1.95, 2.45): B("wood", (10.6, 15.72, F + z), (13.8, 16.01, F + z + .04), "Shelf"); B("neonb", (10.65, 15.735, F + z - .02), (13.75, 15.765, F + z + .006), "ShelfGlow")
    r = random.Random(2)
    for z in (1.49, 1.99, 2.49): [(Y(m, (x, 15.88, F + z + .12), .038, .25, seg=10), Y(m, (x, 15.88, F + z + .28), .014, .09, seg=8)) for x, m in ((10.75 + k * .165, r.choice(("green", "leather", "white", "accent", "rosso", "glass"))) for k in range(18))]
    PRINT("menu", 1.0, 1.0, at(12.2, PART - .02, 3.55, FR), .04)
    # reception: one block of stone with a walnut face
    B("floor2", (29.0, 12.2, F - .01), (33.0, 12.95, F + 1.03), "Desk"); B("accent", (28.95, 12.12, F + 1.02), (33.05, 13.0, F + 1.06), "DeskTop"); [B("wood", (29.1 + k * .272, 12.13, F + .10), (29.1 + k * .272 + .18, 12.22, F + .98), "DeskSlat") for k in range(14) if not 4 <= k <= 9]; TX("sign", "BENVENUTI", .24, at(31, 12.20, F + .60, FR), .03, "GOTHICB"); B("neon", (29.0, 12.14, F - .0), (33.0, 12.19, F + .03), "DeskLine")
    for x in (30.2, 31.8): B("dark", (x - .27, 12.62, F + 1.16), (x + .27, 12.65, F + 1.47), "Mon"); B("accent", (x - .015, 12.65, F + 1.05), (x + .015, 12.68, F + 1.30), "MonNeck")
    Y("accent", (32.6, 12.5, F + 1.16), .07, .22, seg=16, r2=.045); [PR("green2" if k % 2 else "green", [(0, -.012), (.22, -.03), (.42, 0), (.22, .03), (0, .012)], .008, at(32.6, 12.5, F + 1.25, rot(k * 51, "Z") @ rot(-62 + 6 * (k % 3), "Y")), "Sprig") for k in range(7)]
    PROP(PRO + "SM_Prop_Chair_01", 30.2, 13.55, F, 180); PROP(PRO + "SM_Prop_Chair_01", 31.8, 13.55, F, 180)
    # tables to talk at
    for x in (17.7, 24.4): table(x, 12.6); PROP(PRO + "SM_Prop_Chair_02", x - .95, 12.6, F, 90); PROP(PRO + "SM_Prop_Chair_02", x + .95, 12.6, F, -90); Y("carpet", (x, 12.6, F - .005), 1.75, .028, seg=48, n="RoundRug")
    for x in (14.6, 21.0, 27.6): plant(x, 14.9, F - .005, 1.25)
    # the picture wall and the engine on its stone
    for k, n in enumerate(("p_exotic", "p_apex", "p_vintage")): x = 33.6 + k * 2.75; B("accent", (x - .82, PART - .03, 1.23), (x + .82, PART + .01, 3.67), "PFrame"); PRINT(n, 1.56, 2.34, at(x, PART - .04, 2.45, FR), .02); B("light", (x - .6, PART - .22, 3.92), (x + .6, PART - .14, 3.97), "PicLight"); TU("dark", [(x, PART - .16, 3.96), (x, PART + .01, 4.02)], .015, 6)
    keep = C["accent"]; C["accent"] = C["rosso"]; engine(36.4, 12.9, "V10"); C["accent"] = keep
    B("floor2", (40.8, 14.2, F - .01), (43.2, 14.7, F + .92), "ModelPlinth"); B("neonb", (40.85, 14.25, F + .915), (43.15, 14.65, F + .932), "ModelGlow")
    for k, m in enumerate(("rosso", "yellow", "azure")): x = 41.3 + k * .72; B(m, (x - .28, 14.36, F + .97), (x + .28, 14.56, F + 1.04), "Model"); PR("dark", [(-.17, 0), (.15, 0), (.06, .075), (-.09, .075)], .15, at(x, 14.46, F + 1.035, rot(90, "X")), "ModelRoof"); [Y("rubber", (x + a * .18, 14.46 + b * .10, F + .965), .035, .03, axis="Y", seg=10) for a in (-1, 1) for b in (-1, 1)]
    for s, a, b in (("STUDIO", 8.7, 10.1), ("PRIVATO", 19.0, 20.4), ("PRIVATO", 28.8, 30.2), ("MAGAZZINO", 43.2, 44.6), ("ATELIER", 59.6, 61.2)): TX("accent", s, .17, at((a + b) / 2, PART - .005, 2.93, FR), .03, "GOTHICB")
    rally(68.2, 5.7)


def back():
    NOW[0] = "Interior"; r = random.Random(7)
    # design studio: the colour wall, wheels, a big table with samples
    B("walnut2", (3.0, 19.8, F + .70), (7.6, 21.6, F + .78), "BigTable"); [B("dark", (a - .05, 19.9, F - .01), (a + .05, 21.5, F + .71), "TLeg") for a in (3.4, 7.2)]
    for i in range(8):
        for j in range(3): B(("rosso", "yellow", "azure", "white", "green", "accent", "leather", "dark", "steel", "main")[(i * 3 + j * 4) % 10], (3.3 + i * .50, 20.05 + j * .46, F + .775), (3.3 + i * .50 + .38, 20.05 + j * .46 + .32, F + .80), "Chip")
    B("dark", (.33, 19.62, F + 1.02), (.42, 21.98, F + 3.38), "ColourFrame"); PRINT("deal", 2.2, 2.2, at(.43, 20.8, F + 2.2, RT), .03); [PROP(PRO + "SM_Prop_Chair_01", 4.3 + k * 2.0, 22.3, F, 180) for k in range(2)]
    B("wood", (2.0, D - WT - .06, .75), (10.2, D - WT + .02, 3.9), "WheelWall"); [wheel(2.9 + k * 1.28, D - WT - .20, 1.6 + j * 1.2, ("chrome", "accent", "dark", "white", "steel", "rosso")[(k + j * 2) % 6], 5 + (k + j) % 4) for k in range(6) for j in range(2)]
    for k, m in enumerate(("leather", "rosso", "white", "dark", "carpet", "azure")): B(m, (10.86, 17.9 + k * .62, F + 1.1), (10.93, 18.4 + k * .62, F + 2.4), "Hide")
    # two private offices
    for x0, x1 in ((11.08, 21.32), (21.48, 31.52)):
        xm = (x0 + x1) / 2 - .6; desk(xm, 21.0, w=2.4); PROP(PRO + "SM_Prop_Chair_01", xm, 22.1, F, 180); [PROP(PRO + "SM_Prop_Chair_02", xm + s * .6, 20.0, F, 0) for s in (-1, 1)]; B("carpet", (xm - 2.2, 18.9, F - .02), (xm + 2.2, 22.9, F + .008), "ORug"); plant(x0 + .6, 24.9, F - .006, 1.3); PROP(PRO + "SM_Prop_Couch_01", x1 - 1.2, 24.9, F, 180)
        B("walnut2", (xm - 2.4, D - WT - .32, F - .01), (xm + 1.6, D - WT + .01, F + .75), "Sideboard"); [Y("accent", (xm - 2.0 + k * .8, D - WT - .16, F + .83), .06, .18, seg=14, r2=.03) for k in range(5)]; PRINT("mural" if x0 > 20 else "tv", 3.0 if x0 > 20 else 2.6, 1.12 if x0 > 20 else 1.3, at(xm - .4, D - WT - .035, 2.35, FR), .04)
    # stock: wheels and boxes on racks
    for row, d in enumerate((18.2, 23.9)):
        for i in range(3):
            x = 32.2 + i * 3.45
            for px in (x, x + 3.1): [B("dark", (px - .04, d + q - .04, F - .01), (px + .04, d + q + .04, F + 3.1), "Rack") for q in (-.38, .38)]
            for z in (.35, 1.25, 2.15, 3.0): B("steel", (x - .03, d - .40, F + z), (x + 3.13, d + .40, F + z + .05), "RackShelf")
            for z in (.35, 1.25, 2.15):
                if (i + row + int(z)) % 2 == 0: [TO("rubber", (x + .40 + j * .30, d, F + z + .05 + .335), .22, .115, axis="X", seg=18, rseg=8) for j in range(8)]
                else:
                    q = x + .15
                    while q < x + 2.5: w = r.uniform(.4, .7); B("card", (q, d - .32, F + z + .04), (q + w, d + .30, F + z + r.uniform(.40, .72)), "Carton"); q += w + .06
    # atelier: bright floor, hexagon lights, one lift, cabinets, a tool wall
    hexs = [(48.2 + i * 2.55, 18.6 + j * 2.94 + (1.47 if i % 2 else 0)) for i in range(9) for j in range(2)]
    for x, d in hexs: P = [(x + 1.12 * math.cos(math.radians(60 * k)), d + 1.12 * math.sin(math.radians(60 * k)), CEIL - .06) for k in range(6)]; [TU("light", [tuple(Vector(a).lerp(Vector(b), .04)), tuple(Vector(a).lerp(Vector(b), .96))], .028, 6) for a, b in zip(P, P[1:] + P[:1])]
    lift(66.7, 20.6); lift(51.3, 20.6)
    for a, b in DOORS: [B("rosso", (q - .05, 21.6, F - .02), (q + .05, D - .6, F + .008), "Lane") for q in (a + .2, b - .2)]
    B("main", (62.6, PART + .22, F + .06), (71.6, PART + .84, F + .90), "Cabinets"); B("wood", (62.55, PART + .205, F + .89), (71.65, PART + .90, F + .95), "CabTop"); [B("rosso" if k % 4 == 0 else "dark", (62.7 + k * .74, PART + .82, F + .12 + j * .26), (63.38 + k * .74, PART + .865, F + .34 + j * .26), "Drawer") for k in range(12) for j in range(3)]; [B("chrome", (62.85 + k * .74, PART + .86, F + .27 + j * .26), (63.23 + k * .74, PART + .885, F + .29 + j * .26), "Pull") for k in range(12) for j in range(3)]
    B("dark", (62.7, PART + .19, 1.25), (71.5, PART + .235, 2.75), "Peg"); [(B(m, (x - .02, PART + .23, z), (x + .02, PART + .255, z + h), "Tool"), Y("chrome", (x, PART + .245, z + h), .045, .040, axis="Y", seg=8)) for x, z, h, m in ((63.0 + k * .33, 1.45 + (k % 2) * .5, r.uniform(.25, .6), r.choice(("chrome", "rosso", "yellow", "steel"))) for k in range(25))]
    TX("sign", "ATELIER", .60, at(67.0, PART + .20, 3.75, rot(90, "X")), .05, "GOTHICB")
    for z in (.55, 1.45, 2.35): [TU("steel", [(q, 18.6, F + z), (q, 24.0, F + z)], .025, 6) for q in (71.95, 72.45)]; [TO("rubber", (72.2, 18.95 + j * .31, F + z + .30), .225, .115, axis="Y", seg=18, rseg=8) for j in range(16)]
    for d in (18.55, 21.3, 24.05): [B("dark", (q - .035, d - .035, F - .01), (q + .035, d + .035, F + 2.9), "RackPost") for q in (71.82, 72.58)]
    PROP(PRO + "SM_Prop_Front_Jack_01", 55.9, 19.6, F, 30); PROP(PRO + "SM_Prop_Tyre_Stack_05", 46.6, 24.4, F + .04, 0); PROP(AST + "StreetProps/SM_toolbox", 65.0, PART + .55, F + .95, 90)
    for x0, x1, ds in ((.6, 10.8, (18.4, 21.0, 23.6)), (11.3, 21.2, (18.6, 22.6)), (21.7, 31.4, (18.6, 22.6)), (31.9, 44.8, (21.0,))): [B("light", ((x0 + x1) / 2 - 2.2, d - .05, CEIL - .035), ((x0 + x1) / 2 + 2.2, d + .05, CEIL + .01), "Line") for d in ds]


def lot_eu():
    NOW[0] = "Lot"; Z = SLAB; d0, L, R, line = slab()
    # a basalt promenade along the front, light studs in it, a stone walk to the entrance
    for a, b in ((-2.6, 41.3), (63.6, W + 2.6)): B("floor2", (a, -3.35, Z - .03), (b, -.50, Z + .0055), "Promenade")
    B("floor2", (59.7, d0 + .1, Z - .03), (63.0, -1.05, Z + .0055), "Walk"); [B("accent", (x - .05, d0 + .08, Z - .03), (x + .05, -1.06, Z + .011), "Walk") for x in (59.65, 63.05)]; [B("neon", (q - .04, d - .25, Z - .02), (q + .04, d + .25, Z + .011), "WalkLight") for d in range(-26, -2, 3) for q in (59.95, 62.75)]
    for s in SLOTS: [line("accent", (s["x"] + q * 2.5 - .04, -6.6), (s["x"] + q * 2.5 + .04, -3.45 if s["id"] != 7 else -5.75), .011) for q in (-1, 1)]
    for x in (-2, 20, 40, 70): PR("white", [(-1.3, -.09), (.4, -.09), (.4, -.34), (1.2, 0), (.4, .34), (.4, .09), (-1.3, .09)], .04, at(x, SITE["lane_d"], Z - .008), "Arrow")
    ST = []
    for x0, n in ((17.0, 7), (65.7, 4)):                                                  # customers
        for i in range(n): x = x0 + i * 2.95; ST.append(x); line("white", (x - .05, d0 + .6), (x + .05, d0 + 5.8), .011); B("conc", (x + .55, d0 + .72, Z - .02), (x + 2.40, d0 + .90, Z + .11), "WheelStop")
        x = x0 + n * 2.95; line("white", (x - .05, d0 + .6), (x + .05, d0 + 5.8), .011)
    # the pool on the hero's axis, a wall of water in the middle, five flags behind it
    p0, p1, q0, q1 = 42.4, 58.6, d0 + 2.0, -18.6; B("main", (p0, q0, Z - .04), (p1, q1, Z + .34), "PoolRim"); RECT("accent", (p0 + p1) / 2, (q0 + q1) / 2, p1 - p0 + .06, q1 - q0 + .06, .10, Z + .30, Z + .375, "PoolEdge"); B("water", (p0 + .45, q0 + .45, Z + .30), (p1 - .45, q1 - .45, Z + .36), "Water"); B("neon", (p0 + .2, q1 - .02, Z + .22), (p1 - .2, q1 + .02, Z + .25), "PoolLine")
    B("wall", (47.0, -23.4, Z + .2), (54.0, -22.9, Z + .98), "WaterWall"); B("water", (47.3, -22.92, Z + .3), (53.7, -22.86, Z + .94), "Fall"); B("accent", (46.95, -23.45, Z + .95), (54.05, -22.82, Z + 1.03), "WaterCap"); TX("sign", "ALTAMONTE", .46, at(50.5, -23.4, Z + .67, FR), .05, "GOTHICB")
    FL = ((("azure", 0, 1 / 3), ("white", 1 / 3, 2 / 3), ("rosso", 2 / 3, 1)), (("green", 0, 1 / 3), ("white", 1 / 3, 2 / 3), ("rosso", 2 / 3, 1)), (("black", 0, 1 / 3), ("rosso", 1 / 3, 2 / 3), ("yellow", 2 / 3, 1)), (("azure", 0, 1 / 3), ("yellow", 1 / 3, 2 / 3), ("rosso", 2 / 3, 1)), (("black", 0, 1 / 3), ("yellow", 1 / 3, 2 / 3), ("rosso", 2 / 3, 1)))
    for k, bands in enumerate(FL):                                                       # France, Italy, Germany (lying), Romania, Belgium: three plain bands each
        x, d = 44.5 + k * 3.0, d0 + 1.0; Y("steel", (x, d, Z + 4.4), .05, 8.9, seg=12); Y("conc", (x, d, Z + .12), .22, .32, seg=16); SP("accent", (x, d, Z + 8.88), .09, seg=10)
        for m, a, b in bands:
            if k == 2: B(m, (x - 1.95, d - .012, Z + 8.65 - 1.3 * b), (x - .05, d + .012, Z + 8.65 - 1.3 * a), "Flag", rot=S.rotz(4), pivot=(x, -d, 0))
            else: B(m, (x - .05 - 1.9 * b, d - .012, Z + 7.35), (x - .05 - 1.9 * a, d + .012, Z + 8.65), "Flag", rot=S.rotz(4), pivot=(x, -d, 0))
    # cypresses in stone tubs
    for x, d in ((41.3, -26.2), (41.3, -19.6), (15.9, -26.2), (-9.9, -26.0), (-9.6, -14.5), (-8.6, 2.0), (-8.4, 9.0), (-8.2, 16.0)): cypress(x, d)
    pylon(80.6, d0 + 2.4); court(d0)
    # back yard: a stone bin store
    x, d = 4.0, D + 3.1; B("wall", (x, d + 1.9, Z - .03), (x + 5.2, d + 2.0, 1.9), "Store"); [B("wall", (q, d - .02, Z - .031), (q + .1, d + 1.95, 1.88), "Store") for q in (x + .01, x + 5.09)]; [(B(m, (x + .4 + k * 2.3, d + .4, .20), (x + 2.3 + k * 2.3, d + 1.6, 1.38), "Bin"), B("black", (x + .35 + k * 2.3, d + .35, 1.36), (x + 2.35 + k * 2.3, d + 1.65, 1.46), "Lid"), [Y("rubber", (x + .6 + k * 2.3 + a * 1.5, d + .6 + b * .8, Z + .08), .09, .08, axis="Y", seg=10) for a in (0, 1) for b in (0, 1)]) for k, m in enumerate(("dark", "green"))]
    for x in (15.5, 40.4, 64.4): LAMPS.append(["LampStreet", x, d0 + 5.9, Z, 0])
    for s in SLOTS: LAMPS.append(["LampWall", s["x"], s["d"], (CEIL if s["id"] != 7 else 7.7) - .02, 0, 90])
    LAMPS.append(["LampWall", 9.3, 12.0, CEIL - .02, 0, 90]); LAMPS.append(["LampWall", 31, 11.4, CEIL - .02, 0, 90]); LAMPS.append(["LampWall", 57.0, 20.0, CEIL - .02, 0, 90]); LAMPS.append(["LampWall", 3.3, -23.0, Z + 3.02, 0, 90]); LAMPS.append(["LampFlood", 34.0, D + 4.2, Z, 180]); return ST


def cypress(x, d):
    z = SLAB; B("main", (x - .55, d - .55, z - .04), (x + .55, d + .55, z + .62), "Tub"); B("soil", (x - .47, d - .47, z + .60), (x + .47, d + .47, z + .655), "PSoil"); r = random.Random(int(x * 10 + d)); h = r.uniform(3.9, 4.6); Y("walnut2", (x, d, z + .80), .07, .4, seg=8)
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
    for v in bm.verts: q = r.uniform(.90, 1.10); t = (v.co.z + 1) / 2; w = .62 * (1 - .55 * t); v.co = Vector((v.co.x * w * q + x, v.co.y * w * q - d, z + .85 + h * t))
    reg(S.finish(nm("Cypress"), bm, C["green"]))


def pylon(x, d):
    z = SLAB; B("main", (x - 1.1, d - .75, z - .04), (x + 1.1, d + .75, z + .30), "PyFoot"); B("wall", (x - .85, d - .22, z + .25), (x + .85, d + .22, z + 7.6), "Pylon"); B("wood", (x - .95, d - .26, z + .28), (x - .72, d + .26, z + 7.7), "PySide"); B("neon", (x - .70, d - .24, z + .32), (x - .665, d + .24, z + 7.56), "PyLine")
    for M, s in ((FR, -1), (BK, 1)):
        emblem(x + .12, d + s * .235, z + 6.65, .55, M)
        for k, c in enumerate("ALTAMONTE"): TX("sign", c, .52, at(x + .12, d + s * .22, z + 5.45 - k * .56, M), .04, "GOTHICB")


def court(d0):
    """the outside court: four numbered stone spots under a walnut pergola, noses to the lane"""
    Z = SLAB; xs = [s["x"] for s in OUTS]; d = OUTS[0]["d"]; a, b = xs[0] - 2.6, xs[-1] + 2.6; dp = d0 + .85; zc = Z + 3.10
    for s in OUTS:
        x = s["x"]; B("floor2", (x - 1.95, d - 3.72, Z - .03), (x + 1.95, d + 4.0, Z + .0055), "Spot"); RECT("accent", x, d + .14, 4.02, 7.86, .06, Z - .03, Z + .011, "SpotEdge"); TX("accent", str(s["id"]), .70, at(x, d + 3.40, Z + .002), .02, "GOTHICB")
        B("wall", (x - 1.35, dp - .07, Z - .02), (x + 1.35, dp + .07, Z + 1.75), "Stele"); B("accent", (x - 1.38, dp - .09, Z + 1.72), (x + 1.38, dp + .09, Z + 1.78), "SteleCap"); B("sign", (x - .95, dp + .06, Z + .70), (x + .95, dp + .085, Z + 1.04), "SteleCard"); TX("dark", "PRICE AT THE CAR", .15, at(x, dp + .085, Z + .87, BK), .015, "GOTHICB"); TX("sign", f"POSTO {s['id']}", .32, at(x, dp + .07, Z + 1.38, BK), .03, "GOTHICB"); TX("sign", "ALTAMONTE", .26, at(x, dp - .07, Z + 1.15, FR), .03, "GOTHICB")
        B("light", (x - 1.3, d - .06, zc - .045), (x + 1.3, d + .06, zc + .01), "CourtLight")
    for x in [a] + [(u + v) / 2 for u, v in zip(xs, xs[1:])] + [b]: B("accent", (x - .07, dp - .12, Z - .02), (x + .07, dp + .12, zc + .02), "CPost"); B("accent", (x - .06, dp - .30, zc - .002), (x + .06, d + 2.6, zc + .24), "CRib")
    n = 24; [B("wood", (a - .25, dp - .20 + k * (d + 2.5 - dp) / n, zc + .235), (b + .25, dp - .08 + k * (d + 2.5 - dp) / n, zc + .40), "CSlat") for k in range(n + 1)]; B("dark", (a - .3, d + 2.55, zc - .06), (b + .3, d + 2.68, zc + .46), "CFascia"); B("dark", (a - .3, dp - .42, zc - .06), (b + .3, dp - .29, zc + .46), "CFascia"); B("neon", (a - .2, d + 2.66, zc - .03), (b + .2, d + 2.70, zc + .0), "CLine")
    B("glass", (a - .22, dp - .25, zc + .43), (b + .22, d + 2.52, zc + .45), "CGlass"); TX("sign", "IL  CORTILE", .30, at((a + b) / 2, d + 2.68, zc + .20, BK), .03, "GOTHICB"); TX("sign", "IL  CORTILE", .30, at((a + b) / 2, dp - .42, zc + .20, FR), .03, "GOTHICB")


def build():
    palette(); body(); facade(); cladding_eu(); plinths(); gallery(); back(); return lot_eu()
