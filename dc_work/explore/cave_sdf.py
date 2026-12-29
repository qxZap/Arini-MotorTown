"""The exploration site, round 4 (25 Dec 2026, explore3) on top of round 3 (25 Dec night, explore2).
Round 4, from the user's review of round 3: ONE readable route to the treasure, no maze (crack -> drop ledge -> a corridor
with a crevasse -> the plate hall -> its boulder door -> a long corridor -> the pillar chasm -> the treasure cave -> the ramp
out), torches only along that route; no passage lower than standing height (the game has no crouch or crawl animation:
every route point is checked for >= 2.35 m of air over a 70 cm wide band, and again on the decimated mesh in cave_blend);
no teleports: every pit has a catch floor 2.4-2.6 m down and a way back up (steps, or a ramp tunnel), the only reset left is
out of bounds (under the ground); the mesa sits SINK cm into the terrain with a broken rock apron round its foot, and its
sky-facing faces get a second material slot (the game's snowy triplanar stone).

Round 3 (25 Dec 2026 night, explore2): ONE procedural rock -- a steep mesa whose inside is the
underground: a crack in its top, a drop chamber with one narrow ledge over a sump, tunnels and a small maze with crevasses
to jump, a chasm of narrow rock pillars, a plate room, the treasure cave and a way out. User, after round 2: "rocks, not
square shit like 2008 Roblox"; no mistakes allowed (narrow ledges, gaps near the measured max jump, falls cost you);
the goal is underground, the surface is only the way in.

    python dc_work/explore/cave_sdf.py            -> dc_work/explore/cave3/{chunk_NN.npz, layout.json} + explore_layout.inc

How: a signed-distance field on a 20 cm grid (negative = rock): the mesa (superellipse walls, n = 6, noise-displaced,
climbing ledges unioned on) minus the carved air (arched tunnels and domed chambers with FLAT floors at exact heights --
the jumps are designed against them -- walls and ceilings noise-displaced), then marching cubes (skimage), split into
chunks. Blender (cave_blend.py) decimates and exports the FBX, ue_worker (w_import_cave.py) imports them with collision =
the mesh itself (complex as simple), the plugin draws them with the game's MI_Rock_Triplanar (world-projected: no UVs).

Player abilities (measured 24 Dec, see cave_layout.py): walking jump 555-656 cm takeoff-to-takeoff height, apex 184,
capsule r 39 / half 86, step 45, no fall damage. Here: jump gaps 390-445 cm (70-80 % of the shortest walking jump),
ledges/pillar tops 100-130 cm (a capsule is 78), every fall is caught by a zone that puts you back at that part's start.
"""
import json, math, os
import numpy as np
from scipy import ndimage
from skimage import measure

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "cave3")
R = 20.0                                                    # grid cell, cm
X0, X1, Y0, Y1, Z0, Z1 = -4600, 4600, -4000, 4000, -400, 3200
rng = np.random.default_rng(20261225)

# measured (24 Dec) and the rules (asserted on the layout below)
JUMP_MIN, APEX, CAP_R, CAP_H = 555, 184, 39, 172
GAP_LO, GAP_HI, TOP_MIN, TOP_MAX = 0.70 * JUMP_MIN, 0.80 * JUMP_MIN, 100, 140
DARK = True                                                  # round 5: no light inside at all
HEAD = 235                                                   # free air over every route point (capsule 172 + margin for decimation): no crawling

xs = np.arange(X0, X1 + R / 2, R, dtype=np.float32)
ys = np.arange(Y0, Y1 + R / 2, R, dtype=np.float32)
zs = np.arange(Z0, Z1 + R / 2, R, dtype=np.float32)
X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
SH = X.shape

def noise(cell):
    """value noise in [-1, 1] with features ~cell cm (a random lattice zoomed by cubic splines)"""
    n = [max(4, int(math.ceil(s * R / cell)) + 4) for s in SH]
    g = rng.uniform(-1, 1, n).astype(np.float32)
    z = ndimage.zoom(g, [SH[i] / n[i] * 1.0001 for i in range(3)], order=3)[:SH[0], :SH[1], :SH[2]]
    return np.clip(z / max(1e-6, np.abs(z).max()), -1, 1)
N_BIG, N_MID, N_FINE = noise(900), noise(280), noise(90)
N_CRAG = 1 - 2 * np.abs(noise(420))                          # ridged: sharp crests and creases, a rock face rather than a blob
ROCK_N = 0.45 * N_MID + 0.35 * N_FINE + 0.2 * N_CRAG          # carved surfaces
IN_N = 0.5 + 0.5 * ROCK_N                                     # 0..1: noise that only ever pushes a wall INTO the air
STRATA = np.sin(Z / 95.0 + 2.2 * N_MID)                       # horizontal bedding, bent

F = 600.0                                                    # the underground's floor level (local z; ground ~0)
PIT = -100.0                                                 # sump / chasm bottoms
RX, RY, HTOP = 3000.0, 2400.0, 2600.0
SINK = 400.0                                                 # the terrain is at local SINK: the mesa's foot is buried that deep
CATCH = F - 250.0                                            # pit catch floors: too deep to jump out (apex 184), shallow enough to walk out by steps

# ------------------------------------------------------------------------------------------------ the mesa (solid)
# The look (user, round 2: "rocks, not 2008 Roblox squares"; a noise-displaced blob read as cauliflower): a core plus a few
# hundred ROTATED rock blocks round its walls and over its top -- low-poly cliff facets with sharp edges and overhangs, the
# style of the game's own Synty rocks. Each block's SDF is evaluated only in its own bounding slab of the grid.
q = ((np.abs(X) / RX) ** 6 + (np.abs(Y) / RY) ** 6) ** (1 / 6)
top = HTOP + 60 * N_BIG
d_hill = np.maximum((q - 1) * min(RX, RY) + 150 + 40 * N_BIG, Z - top + 200)      # the core, ~1.5 m inside the walls (caves stay 2.2 m in)

def rot(yaw, pitch, roll):
    cy, sy, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
    Rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]]); Ry = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
    Rx = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
    return Rz @ Ry @ Rx

def facet_set(k=11):
    """random face normals (a jittered sphere of k, with a flat-ish top and bottom kept) and their distances"""
    i = np.arange(k) + 0.5; phi = np.arccos(1 - 2 * i / k); th = math.pi * (1 + 5 ** 0.5) * i + brng.uniform(0, 6.3)
    n = np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], -1) + brng.normal(0, 0.18, (k, 3))
    n = np.concatenate([n, [[0, 0, 1], [0, 0, -1]]]); n /= np.linalg.norm(n, axis=1, keepdims=True)
    return n.astype(np.float32), brng.uniform(0.72, 1.0, len(n)).astype(np.float32)

def block(c, e, R3, target="hill", flat_top=None, facets=None):
    """a rotated box (centre c, half extents e) unioned into the mesa (target hill) or kept as rock inside the air
    (target keep); flat_top = a z it is cut at (a walkable top)"""
    global d_hill, air
    rr = float(np.linalg.norm(e)) + 2 * R
    sl = tuple(slice(max(0, int((c[k] - rr - o) // R)), min(SH[k], int((c[k] + rr - o) // R) + 2)) for k, o in enumerate((X0, Y0, Z0)))
    P = np.stack([X[sl] - c[0], Y[sl] - c[1], Z[sl] - c[2]], -1)
    L = P @ R3                                                   # world -> block frame (R3 orthonormal: inverse = transpose)
    if facets:   # an irregular convex rock: the max over ~11 random planes in the block's own (scaled) frame
        U = L / np.array(e, np.float32)
        nrm, off = facets
        d = (U @ nrm.T - off).max(-1) * float(min(e)) + 5 * N_FINE[sl]
    else:
        qq = np.abs(L) - np.array(e, np.float32)
        d = np.linalg.norm(np.maximum(qq, 0), axis=-1) + np.minimum(qq.max(-1), 0) + 6 * N_FINE[sl]
    if flat_top is not None: d = np.maximum(d, Z[sl] - flat_top)
    if target == "hill": d_hill[sl] = np.minimum(d_hill[sl], d)
    else: air[sl] = np.maximum(air[sl], -d)

brng = np.random.default_rng(7)
def ring_blocks():
    n = 0
    for zc in np.arange(80, HTOP - 100, 380):
        per = 2 * math.pi * min(RX, RY)
        for t in np.arange(0, 2 * math.pi, 430 / per * 2 * math.pi * 0.9):
            t += brng.uniform(-0.04, 0.04)
            cxx, cyy = math.cos(t), math.sin(t)
            k = (abs(cxx) ** 6 + abs(cyy) ** 6) ** (-1 / 6)              # the superellipse point in direction t
            bx, by = RX * cxx * k, RY * cyy * k
            nx, ny = bx / RX ** 2 * abs(cxx * k) ** 4, by / RY ** 2 * abs(cyy * k) ** 4   # outward normal (unnormalised)
            nl = math.hypot(nx, ny) or 1; nx, ny = nx / nl, ny / nl
            inset = brng.uniform(150, 380)
            c = (bx - nx * inset, by - ny * inset, zc + brng.uniform(-170, 170))
            sz = brng.uniform(0.7, 1.45)
            e = (sz * brng.uniform(200, 330), sz * brng.uniform(260, 460), sz * brng.uniform(200, 360))   # depth (out), along, height
            yaw = math.atan2(ny, nx) + brng.uniform(-0.35, 0.35)
            block(c, e, rot(yaw, brng.uniform(-0.25, 0.25), brng.uniform(-0.2, 0.2)), facets=facet_set())
            n += 1
    for k in range(70):                                            # the top: slabs, tilted a little, a broken plateau
        x, y = brng.uniform(-RX + 300, RX - 300), brng.uniform(-RY + 300, RY - 300)
        if abs(y - (-900)) < 260 and -1000 < x < 100: continue     # leave the crack open
        e = (brng.uniform(250, 520), brng.uniform(250, 520), brng.uniform(120, 220))
        block((x, y, HTOP - 160 + brng.uniform(-60, 90)), e, rot(brng.uniform(0, 6.3), brng.uniform(-0.12, 0.12), brng.uniform(-0.12, 0.12)), facets=facet_set())
        n += 1
    return n
NBLOCKS = ring_blocks()

def apron_blocks():
    """a broken rock apron round the foot (user, round 3: "sits on top of the ground, too obvious"): two rows of low slabs,
    half buried, tilted outward, lower further out -- the mesa grows out of the ground instead of standing on it. Not in
    front of the way out (south, x ~ EXIT_X)."""
    n = 0
    per = 2 * math.pi * min(RX, RY)
    # a scree slope: big blocks piled ~2.5 m up the wall, lower and smaller further out, flush with the ground by ~10 m
    for row, (d0, d1) in enumerate(((-150, 300), (250, 700), (650, 1050))):
        for t in np.arange(0, 2 * math.pi, 360 / per * 2 * math.pi):
            t += brng.uniform(-0.05, 0.05)
            cxx, cyy = math.cos(t), math.sin(t)
            k = (abs(cxx) ** 6 + abs(cyy) ** 6) ** (-1 / 6)
            bx, by = RX * cxx * k, RY * cyy * k
            nx, ny = bx / RX ** 2 * abs(cxx * k) ** 4, by / RY ** 2 * abs(cyy * k) ** 4
            nl = math.hypot(nx, ny) or 1; nx, ny = nx / nl, ny / nl
            d = brng.uniform(d0, d1)
            top = SINK + (TALUS + 80) * max(0.0, 1 - d / 950) ** 1.4 + brng.uniform(-40, 30)      # the scree's surface here
            sc = (1.25, 0.9, 0.6)[row]
            e = (sc * brng.uniform(180, 320), sc * brng.uniform(230, 420), sc * brng.uniform(100, 170))
            c = (bx + nx * d, by + ny * d, top - 0.55 * e[2])
            if (abs(c[0] - EXIT_X) < 420 and c[1] > 0) or math.hypot(c[0] - MOUTH[0], c[1] - MOUTH[1] - 300) < 750: continue
            block(c, e, rot(math.atan2(ny, nx) + brng.uniform(-0.4, 0.4), -brng.uniform(0.12, 0.32), brng.uniform(-0.12, 0.12)), facets=facet_set())
            n += 1
    return n
EXIT_X = -800.0
MOUTH = (700.0, -2850.0)                                     # the cave mouth at the foot (explore4), north side
# under the scree, a talus slope (round 4): the foot flares out -- TALUS cm up the wall, into the ground ~7.5 m out -- so
# the walls rise out of a slope instead of meeting flat ground at a line; noise-bent so its edge is not a ring
TALUS = 450.0
_dout = np.maximum(q - 1, 0) * min(RX, RY)
# (beyond ~9 m it dives under the terrain and on below the grid: a talus that stayed at ground level made a 92 x 80 m rock
# plate over the terrain, its edges showing)
_h = (SINK - 150 + (TALUS + 150) * np.clip(1 - _dout / 900, 0, 1) ** 1.4 - 0.6 * np.maximum(_dout - 900, 0)
      + (70 * N_BIG + 30 * N_MID) * np.clip(1 - _dout / 1100, 0, 1))
d_hill = np.minimum(d_hill, Z - _h)
del _dout, _h
NBLOCKS += apron_blocks()

# climbing ledges on the east face (flat tops, narrow), the way up: winch from one to the next; at 1450 two of them with a
# walking-jump gap between; the treasure ledge in front of an alcove at 1750
def x_face(y):   # the east face's nominal x at height-independent y
    return RX * max(0.0, 1 - (abs(y) / RY) ** 6) ** (1 / 6)
LEDGES = [  # y0, y1, top, depth out of the face
    (-250, 150, 700, 110), (-300, 100, 1150, 100), (-350, 50, 1450, 100), (50 + 0.75 * JUMP_MIN, 50 + 0.75 * JUMP_MIN + 320, 1450, 110),
    (900, 1250, 1750, 120), (700, 1050, 2150, 100)]
for (ya, yb, t, dep) in LEDGES:
    xf = x_face((ya + yb) / 2)
    # a slab sticking out of the face, turned a little, flat on top (stood on), its underside a wedge into the rock
    yaw = brng.uniform(-0.18, 0.18)
    block((xf + dep / 2 - 120, (ya + yb) / 2, t - 90), (dep / 2 + 170, (yb - ya) / 2 + 30, 130), rot(yaw, 0, 0), flat_top=t, facets=facet_set(9))
    block((xf - 80, (ya + yb) / 2, t - 190), (200, (yb - ya) / 2, 170), rot(yaw, 0.5, 0), flat_top=t - 30, facets=facet_set())

# ------------------------------------------------------------------------------------------------ the air (carved)
air = np.full(SH, 1e4, np.float32)
open_air = np.full(SH, 1e4, np.float32)                     # the intended openings to the outside (crack, alcove, way out)
def carve(d): global air; air = np.minimum(air, d)
def opening(d): global open_air; open_air = np.minimum(open_air, d)
def keep_rock(d_solid): global air; air = np.maximum(air, -d_solid)

TUNNELS = []
def eldist(u, a, v, b):
    """signed distance-ish to the ellipse (u/a)^2 + (v/b)^2 = 1: (E - 1) / |grad E| (a plain (E - 1) x a underestimates the
    headroom of a tall arch so much that the wall noise closed the tunnels)"""
    E = np.sqrt((u / a) ** 2 + (v / b) ** 2)
    g = np.sqrt((u / a ** 2) ** 2 + (v / b ** 2) ** 2) / np.maximum(E, 1e-6)
    return (E - 1) / np.maximum(g, 1.0 / max(a, b))

def tunnel(p0, p1, w=320, h=460, f=F, c=150, amp=26, f1=None, outside=False):   # round 5: roomier (floor ~2.4 m, top ~3.8 m)
    """a tube from p0 to p1 (xy): an ellipse w wide and h tall whose centre is c above the FLAT floor at f -- so the floor is
    narrower than the tube's waist (a capsule 78 cm wide fits where it stands, the floor stays a path, not a room)
    floor width = w * sqrt(1 - (c / (h/2))^2): the defaults give 171 cm, top at f + c + h/2 = 310. f1: the floor runs
    linearly from f at p0 to f1 at p1 (a ramp; keep it under 30 deg)"""
    (ax, ay), (bx, by) = p0, p1
    f1 = f if f1 is None else f1
    TUNNELS.append((p0, p1, f, f1))
    L = math.hypot(bx - ax, by - ay); ux, uy = (bx - ax) / L, (by - ay) / L
    assert math.degrees(math.atan2(abs(f1 - f), L)) <= 30, ("ramp too steep", p0, p1)
    s = (X - ax) * ux + (Y - ay) * uy; u = -(X - ax) * uy + (Y - ay) * ux
    fs = f + (f1 - f) * np.clip(s / L, 0, 1)
    hz = np.maximum(Z - fs, 0)
    ell = eldist(u, w / 2, Z - (fs + c), h / 2)
    d = np.maximum.reduce([ell + amp * IN_N * np.clip(hz / 50, 0.3, 1) + 14 * STRATA * np.clip(hz / 80, 0, 1), fs - Z, -s - w / 2, s - L - w / 2])
    carve(d)
    if outside: opening(d)   # it reaches the outside: not clipped by the 2.2 m envelope rule

def chamber(c, rx, ry, rz, f=F, amp=60):
    hz = np.maximum(Z - f, 0)
    dx, dy = X - c[0], Y - c[1]
    E = np.sqrt((dx / rx) ** 2 + (dy / ry) ** 2 + (hz / rz) ** 2)
    g = np.sqrt((dx / rx ** 2) ** 2 + (dy / ry ** 2) ** 2 + (hz / rz ** 2) ** 2) / np.maximum(E, 1e-6)
    ell = (E - 1) / np.maximum(g, 1.0 / max(rx, ry, rz))
    carve(np.maximum(ell + amp * IN_N * np.clip(hz / 60, 0.3, 1) + 0.4 * amp * STRATA * np.clip(hz / 100, 0, 1), f - Z))

def pit(x0, x1, y0, y1, amp=70, bottom=None):
    """the walls only ever move INTO the pit (a ledge beside it is never narrower than designed), deeper = rougher; a
    mid-frequency bend keeps its rim from reading as a straight box edge"""
    a = amp * (0.55 * IN_N + 0.45 * (0.5 + 0.5 * N_MID)) * (0.5 + 0.5 * np.clip((F - Z) / 300, 0, 1))
    carve(np.maximum.reduce([np.maximum(x0 - X, X - x1) + a, np.maximum(y0 - Y, Y - y1) + a, (PIT if bottom is None else bottom) - Z, Z - (F + 5)]))

def steps(x0, x1, ya, yb, bottom, top=F, tread=50):
    """a stair of rock steps inside a pit, the way back up after a fall: runs along y from ya (lowest step) to yb (the top
    step, flush-ish with the floor it leads to); each step <= 40 cm (MaxStepHeight 45)"""
    n = int(math.ceil((top - bottom) / 38.0)); rise = (top - bottom) / n
    sgn = 1 if yb > ya else -1
    for k in range(1, n + 1):
        y_lo = ya + sgn * tread * (k - 1)
        lo, hi = min(y_lo, yb + sgn * 40), max(y_lo, yb + sgn * 40)
        h = bottom + rise * k - 1
        keep_rock(np.maximum.reduce([np.maximum(x0 - X, X - x1), np.maximum(lo - Y, Y - hi), Z - h, (bottom - 40) - Z]))
    assert rise <= 40, ("steps too high", rise)
    STEPS.append(dict(x=(x0, x1), y=(ya, yb), bottom=bottom, top=top, n=n, rise=rise))

def pillar(cx, cy, r, t, amp=45):
    """a rock spire: flat top of radius r (stood on), flaring and craggy lower down"""
    rad = np.hypot(X - cx, Y - cy)
    flare = np.clip((t - 60 - Z) / 400, 0, 1)
    keep_rock(np.maximum(rad - r - amp * flare * (0.6 + 0.4 * N_CRAG) - 25 * flare * N_FINE, Z - t))

ZONES, LIGHTS, PIECES, LOOT, PLATES, STEPS, ROUTE = [], [], [], [], [], [], []
def torches(pts, every=650, f=F):
    """warm lights along the ROUTE only (round 4: the torches are the way; nothing off the route is lit)"""
    for (a, b) in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        for k in range(1, max(1, int(L // every)) + 1):
            t = k / (int(L // every) + 1)
            LIGHTS.append(dict(p=(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, f + 240), cd=16, r=650, rgb=(1.0, 0.58, 0.28), role="torch"))

# 1. the crack in the top, down into the drop chamber
CRACK = dict(x0=-900, x1=0, yc=-900)
hw = 75 + 25 * np.clip((top - Z) / 900, 0, 1) + 22 * N_MID        # half width: 0.95-1.2 m, wider lower down
opening(np.maximum.reduce([np.abs(Y - CRACK["yc"] - 35 * N_BIG) - hw, np.maximum(CRACK["x0"] - X, X - CRACK["x1"]) + 40 * N_MID, 1250 - Z]))
TOP_START = (-450, -1650)                                          # the hilltop by the crack: where a fall into the sump returns you

# 2. the drop chamber: everything but one narrow ledge along its north wall is a sump. A miss lands on the sump's catch floor
# (CATCH) and steps along its east wall lead back up to the ledge (round 4: no teleport)
DROP = dict(c=(-450, -900), rx=820, ry=640, rz=820)
chamber(DROP["c"], DROP["rx"], DROP["ry"], DROP["rz"])
LEDGE_Y = (-400, -230)                                             # (the niche's floor; the pit takes y < -400)
pit(-1300, 400, -1600, LEDGE_Y[0], bottom=CATCH)
steps(270, 400, -820, LEDGE_Y[0] - 30, CATCH)                      # up the sump's east wall to the ledge's east end
LIGHTS += [dict(p=(-450, -900, 1500), cd=35, r=1400, rgb=(0.75, 0.85, 1.0)), dict(p=(150, -330, F + 220), cd=22, r=650, rgb=(1.0, 0.6, 0.3), role="torch")]
LEDGE_END = (300, -300)

# 3. the corridor east, with a crevasse; under the crevasse a catch floor and a ramp tunnel back up to the corridor's start
tunnel((-1050, -300), (300, -300), 240, 380, c=150)               # the drop ledge: a niche, its floor ~130 cm wide
T1 = [(300, -300), (1800, -300)]
tunnel(*T1)
CREV = [((1150, -300), "x", 0.78)]                                 # centre, tunnel axis, gap as a fraction of the shortest walking jump
for (mx, my), ax, frac in CREV:
    gap = frac * JUMP_MIN
    x0, x1, y0, y1 = (mx - gap / 2, mx + gap / 2, my - 140, my + 140) if ax == "x" else (mx - 140, mx + 140, my - gap / 2, my + gap / 2)
    pit(x0, x1, y0, y1, amp=40, bottom=CATCH)                       # (narrows the gap by 0..40 cm in places)
    chamber((mx, my), max(x1 - x0, 300) / 2 + 160, max(y1 - y0, 300) / 2 + 160, 480, amp=40)
    PIECES.append(dict(kind="crev", gap=gap, box=(x0, x1, y0, y1)))
# the way back up from the crevasse's floor: north-west up a ramp, then back to the corridor before the jump
tunnel((mx, my + 60), (mx - 470, my + 470), f=CATCH, f1=F)
tunnel((mx - 470, my + 470), (mx - 700, my + 40))
torches([T1[0], (mx - 300, my)], 600); torches([(mx + 300, my), T1[1]], 600)
LIGHTS.append(dict(p=(mx - 470, my + 470, F + 200), cd=10, r=500, rgb=(1.0, 0.58, 0.28), role="torch"))

# 4. the plate hall north of the corridor's end (three plates: the lamp over the plate to step on k-th blinks k times); its
# boulder door (door 2) opens east once the plates are solved
PLATE_C = (1800, -1750)
T2 = [(1800, -300), (1800, -1450)]
tunnel(*T2); torches(T2)
chamber(PLATE_C, 760, 470, 650, amp=55)
PLATES = [(1450, -1800), (1800, -1680), (2150, -1820)]
ORDER = [1, 2, 0]
LIGHTS.append(dict(p=(1800, -1750, F + 330), cd=18, r=800, rgb=(0.9, 0.7, 0.5)))
DOOR_HALL = (2380, -1750)

# 5. the long corridor from the hall's door south to the chasm
T3 = [(2320, -1750), (2470, -1750), (2470, 1100), (2400, 1100)]
for a, b in zip(T3, T3[1:]): tunnel(a, b)
torches(T3[1:3], 700)
LIGHTS.append(dict(p=(2440, -1750, F + 200), cd=40, r=600, rgb=(1.0, 0.75, 0.35), role="door", idx=2))

# 6. the chasm: pillars over a pit, west to the far landing where the switch is; a miss lands on the catch floor and steps
# along the pit's east wall lead back to the entry strip
ENTRY = (2400, 1100); PX1 = 2350.0                                 # the pit's east edge (the takeoff)
def nextp(prev, dx, dy, gapfrac, r, rise):
    cx, cy, pr, t = prev
    n = math.hypot(dx, dy); dx, dy = dx / n, dy / n
    g = gapfrac * JUMP_MIN + pr + r
    return (cx + dx * g, cy + dy * g, r, t + rise)
PILL = [nextp((PX1, 1100, 0, F), -1, 0, 0.72, 60, 0)]
PILL.append(nextp(PILL[-1], -1, 1, 0.74, 55, 40))
PILL.append(nextp(PILL[-1], -1, -1, 0.76, 55, 40))
FAR = PILL[-1][0] - PILL[-1][2] - 0.72 * JUMP_MIN                  # the far landing's edge
CH = dict(x0=FAR, x1=PX1, y0=500, y1=1800)
chamber((1350, 1150), 1150, 750, 800)
pit(CH["x0"], CH["x1"], CH["y0"], CH["y1"], bottom=CATCH)
for (cx, cy, r, t) in PILL:
    pillar(cx, cy, r, t)
steps(PX1 - 110, PX1, CH["y1"] - 30, 1450, CATCH)                  # far from the first jump (the top step is 4.4 m from pillar 1)
SWITCH = (FAR - 230, 1150, 65, F)                                   # a stone in the far landing's floor
LIGHTS += [dict(p=(1500, 1150, F + 650), cd=30, r=1500, rgb=(1.0, 0.6, 0.3), role="torch"),
           dict(p=(SWITCH[0], SWITCH[1], F + 220), cd=25, r=420, rgb=(0.3, 0.6, 1.0), role="switch", idx=1)]

# 7. the treasure cave west of the far landing, behind a boulder (door 0); the way out south, behind another (door 1)
CAVE = (EXIT_X, 1300)
T4 = [(FAR - 260, 1150), (CAVE[0] + 520, 1260)]
tunnel(*T4)
chamber(CAVE, 720, 620, 880, amp=70)
DOOR_CAVE = (CAVE[0] + 700, 1245)
# round 5, the user's set piece: NO exit on the floor. The only way out is a shaft in the cave's ceiling, ~2.6 m wide, up to
# the mesa's top (a faint skylight is the clue): stand under it, hook the shaft's wall near the top (the winch reaches 30 m,
# the top is ~21 m up) and reel yourself out. Its walls are bent so a hook finds rock all the way up.
SHAFT = (CAVE[0] + 80, 1380, 130)                                  # x, y, radius
_sr = np.hypot(X - SHAFT[0] - 40 * N_MID, Y - SHAFT[1] - 40 * N_BIG)
opening(np.maximum(_sr - SHAFT[2] - 25 * IN_N, F + 600 - Z)); del _sr
DOOR_EXIT = (SHAFT[0], SHAFT[1])                                   # (no door: the probe's "way out" spot)
LIGHTS += [dict(p=(CAVE[0], 1300, F + 450), cd=120, r=1200, rgb=(1.0, 0.78, 0.35), role="door", idx=0), dict(p=(CAVE[0], 1100, F + 500), cd=25, r=900, rgb=(0.4, 0.7, 1.0))]
LOOT += [dict(p=(CAVE[0] - 90, 1330, F + 2), yaw=20.0, group=1), dict(p=(CAVE[0] + 80, 1360, F + 2), yaw=-35.0, group=1), dict(p=(CAVE[0], 1450, F + 2), yaw=80.0, group=1)]

# the treasure alcove on the climb (the ledge at 1750 in front of it)
ya, yb, t, dep = LEDGES[4]
xf = x_face((ya + yb) / 2)
opening(np.maximum.reduce([np.maximum(xf - 330 - X, X - (xf + 300)), np.maximum(ya + 40 - Y, Y - (yb - 40)) + 15 * ROCK_N, t - Z, Z - (t + 260) + 20 * ROCK_N]))
# (28 Dec: hooks reach 2 m and the climb's ledges are 3 m apart; its treasure lies at the back of the plate hall now)
LOOT.append(dict(p=(1800, -2050, F + 2), yaw=15.0, group=0))
LIGHTS.append(dict(p=(xf - 120, (ya + yb) / 2, t + 200), cd=25, r=500, rgb=(1.0, 0.75, 0.35)))
CLIMB_START = (x_face(0) + 600, 0)
# readable from outside: a lamp at the foot of the climb and a beacon over the crack, so the way up and the way in show
LIGHTS += [dict(p=(x_face(0) + 150, 0, SINK + TALUS + 250), cd=30, r=900, rgb=(1.0, 0.7, 0.35)),
           dict(p=(-450, CRACK["yc"], HTOP + 250), cd=60, r=1500, rgb=(1.0, 0.75, 0.35))]
# explore4 (user: "not sure how to get in, the material doesn't go through"): a cave mouth at ground level on the NORTH
# side (local -y = game north), plainly a dark opening in the scree, its tunnel rising gently to the corridor west of the crevasse. The crack on
# top stays as the rope way down.
tunnel(MOUTH, (700.0, -330.0), f=SINK + 25, f1=F, w=360, h=480, outside=True)
# a flared mouth: a broad arch 8 m wide and ~6 m high where the tunnel leaves the rock, so it reads from afar
_mf = SINK + 25 + (F - SINK - 25) * np.clip((Y - MOUTH[1]) / (-330.0 - MOUTH[1]), 0, 1)   # the tunnel's own rising floor
_hz = np.maximum(Z - _mf, 0)
_E = np.sqrt(((X - MOUTH[0]) / 420.0) ** 2 + ((Y - MOUTH[1] - 350) / 520.0) ** 2 + (_hz / 620.0) ** 2)
opening(np.maximum((_E - 1) * 420 + 45 * IN_N, _mf - Z)); del _hz, _E
# ------------------------------------------------------------------------------------------------ checks
def check():
    # jumps: the crevasse and every pillar step within the measured rules; pillar tops narrow
    for p in PIECES:
        assert GAP_LO - 1 <= p["gap"] <= GAP_HI + 1, ("crevasse gap", p)
    seq = [(PX1, 1100, 0, F)] + PILL + [(FAR, PILL[-1][1], 0, F)]
    for a, b in zip(seq, seq[1:]):
        gap = math.hypot(b[0] - a[0], b[1] - a[1]) - a[2] - b[2]
        if b is seq[-1]: gap = a[0] - a[2] - FAR
        assert GAP_LO - 1 <= gap <= GAP_HI + 1, ("pillar gap", a, b, gap)
        assert b[3] - a[3] <= APEX - 60, ("pillar rise", a, b)
    for p in PILL: assert TOP_MIN <= 2 * p[2] <= TOP_MAX, ("pillar top", p)
    assert LEDGE_Y[1] - LEDGE_Y[0] <= 180, "the drop ledge must be narrow"
    assert CRACK["yc"] + 130 < LEDGE_Y[0], "a free fall from the crack would land on the ledge"
    assert F - CATCH > APEX + 40, "a catch floor you can jump out of costs nothing"
    for s in STEPS: assert s["rise"] <= 40, s
    # the first pillar must not be easier from the top step than from the takeoff
    st = STEPS[-1]; d = math.hypot(PILL[0][0] - (st["x"][0] + st["x"][1]) / 2, PILL[0][1] - st["y"][1]) - PILL[0][2]
    assert d > 0.80 * JUMP_MIN, ("the chasm's steps shortcut the first jump", d)
    def at(x, y, z): return float(d_rock[int(round((x - X0) / R)), int(round((y - Y0) / R)), int(round((z - Z0) / R))])
    for (x, y, what) in [((-450), LEDGE_Y[0] + 60, "drop ledge"), (ENTRY[0], ENTRY[1], "chasm entry"), (FAR - 150, 1150, "far landing"),
                         (CAVE[0], CAVE[1], "cave"), (PLATE_C[0], PLATE_C[1], "plate room")]:
        assert at(x, y, F - 30) < 0 and at(x, y, F + 100) > 0 and at(x, y, F + 200) > 0, ("not a floor with headroom", what)
    for (cx, cy, r, t) in PILL:
        assert at(cx, cy, t - 30) < 0 and at(cx, cy, t + 100) > 0, ("pillar top", cx, cy)
    for (x, y) in [(-450, -1000), ((CH["x0"] + CH["x1"]) / 2, 1700)] + [((p["box"][0] + p["box"][1]) / 2, (p["box"][2] + p["box"][3]) / 2) for p in PIECES]:
        assert at(x, y, CATCH - 30) < 0 and at(x, y, CATCH + 60) > 0 and at(x, y, F + 60) > 0, ("catch floor", x, y)
    # every tunnel and route point: a floor, and HEAD cm of air over a 70 cm wide band (no crawling: the game has no crouch)
    bad = []
    for (a, b, f, f1) in TUNNELS:
        L = math.hypot(b[0] - a[0], b[1] - a[1]); ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        for k in range(1, int(L // 50)):
            x, y = a[0] + ux * k * 50, a[1] + uy * k * 50; ff = f + (f1 - f) * k * 50 / L
            if any(z[0] - 30 <= x <= z[1] + 30 and z[2] - 30 <= y <= z[3] + 30 for z in (p["box"] for p in PIECES)): continue   # a crevasse
            ROUTE.append((x, y, ff))
            for du in (-35, 0, 35):
                px, py = x - uy * du, y + ux * du
                if not (at(px, py, ff - 30) < 0 and all(at(px, py, ff + h) > 18 for h in range(40, HEAD + 1, 25))): bad.append((round(px), round(py), round(ff))); break
    assert not bad, f"{len(bad)} tunnel points without a floor or {HEAD} cm of headroom: {bad[:8]}"
    print(f"checks ok: {len(PIECES)} crevasse, {len(PILL)} pillars, {len(STEPS)} stairs, {len(ROUTE)} route points with >= {HEAD} cm of air")

# no cave reaches within 2.2 m of the mesa's outer envelope (round 3's first cut had sky showing through the chasm's floor);
# only the openings do
d_env = (q - 1) * min(RX, RY)
air = np.minimum(np.maximum(air, d_env + 220), open_air)
d_rock = np.maximum(d_hill, -air)
# a slight blur before marching cubes: sharp SDF creases alias into 20 cm stair-steps along every rock edge; a plane stays a
# plane (the floors and pillar tops keep their heights)
d_rock = ndimage.gaussian_filter(d_rock, 0.85)
check()

def plan(path):
    """the route from above (round 4): air at walking height (F + 120) over a section at the catch floors, the route, labels"""
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    k = lambda z: int(round((z - Z0) / R))
    walk, low = d_rock[:, :, k(F + 120)] > 0, d_rock[:, :, k(CATCH + 100)] > 0
    img = np.ones(walk.shape + (3,)) * 0.18
    img[low] = (0.35, 0.22, 0.18); img[walk] = (0.85, 0.83, 0.78)
    fig, ax = plt.subplots(figsize=(13, 10.5))
    ax.imshow(np.transpose(img, (1, 0, 2)), origin="lower", extent=(X0, X1, Y0, Y1))
    r = np.array(ROUTE); ax.plot(r[:, 0], r[:, 1], ".", ms=2, color="tab:orange")
    for l in ([] if DARK else LIGHTS):
        if l.get("role") == "torch": ax.plot(l["p"][0], l["p"][1], "*", color="gold", ms=9)
    lab = [((-450, CRACK["yc"]), "1 crack (rope down)"), ((-450, -315), "2 drop ledge"), ((-450, -1250), "sump: steps up"), (CREV[0][0], "3 crevasse (ramp back)"),
           (PLATE_C, "4 plate hall"), (DOOR_HALL, "door 2"), ((2470, -400), "5 corridor"), ((1600, 1150), "6 chasm (pillars, steps)"),
           (SWITCH[:2], "switch"), (DOOR_CAVE, "door 0"), (CAVE, "7 treasure cave"), (SHAFT[:2], "8 ceiling shaft out (winch up)"), (CLIMB_START, "climb the east face"), (MOUTH, "0 cave mouth (north)")]
    for (x, y), t in lab: ax.annotate(t, (x, y), color="k", fontsize=9, ha="center", bbox=dict(fc="w", alpha=0.75, lw=0))
    for (cx, cy, rr, t) in PILL: ax.add_patch(plt.Circle((cx, cy), rr, color="tab:blue"))
    ax.set_title("Explorer's Mesa, round 4: one route to the treasure (light = walkable at F+1.2 m, brown = catch floors)")
    ax.set_xlabel("local x cm (east)"); ax.set_ylabel("local y cm")
    fig.savefig(path, dpi=110, bbox_inches="tight"); plt.close(fig)
if os.environ.get("EX_PLAN"): plan(os.environ["EX_PLAN"])

# ------------------------------------------------------------------------------------------------ mesh
pad = np.pad(d_rock, 1, constant_values=1e4)
V, Fc, Nn, _ = measure.marching_cubes(pad, level=0.0, spacing=(R, R, R))
V += np.array([X0 - R, Y0 - R, Z0 - R], np.float32)
# outward normals point to + (air side): skimage orders faces so that the gradient points to the higher value side
print(f"marching cubes: {len(V):,} verts, {len(Fc):,} tris")
os.makedirs(OUT, exist_ok=True)
# chunks: 3 x 3 in xy (each a mesh of its own, for culling and cooking)
cxs, cys = np.array([X0, -1100, 1100, X1 + 1]), np.array([Y0, -900, 900, Y1 + 1])
cent = V[Fc].mean(1)
n = 0
for i in range(3):
    for j in range(3):
        m = (cent[:, 0] >= cxs[i]) & (cent[:, 0] < cxs[i + 1]) & (cent[:, 1] >= cys[j]) & (cent[:, 1] < cys[j + 1])
        f = Fc[m]
        if not len(f): continue
        used, inv = np.unique(f, return_inverse=True)
        np.savez_compressed(os.path.join(OUT, f"chunk_{n:02d}.npz"), v=V[used].astype(np.float32), f=inv.reshape(-1, 3).astype(np.int32))
        n += 1
json.dump(dict(zones=ZONES, lights=LIGHTS, loot=LOOT, plates=PLATES, order=ORDER, switch=SWITCH, pillars=PILL, crack=CRACK,
               top_start=TOP_START, hall=PLATE_C, entry=ENTRY, far=FAR, door_hall=DOOR_HALL, sink=SINK, catch=CATCH,
               route=ROUTE, steps=STEPS, exit_x=EXIT_X, cave=CAVE, door_cave=DOOR_CAVE, door_exit=DOOR_EXIT,
               climb_start=CLIMB_START, ledges=LEDGES, ledge_y=LEDGE_Y, F=F, chunks=n, x_face0=x_face(0), htop=HTOP),
          open(os.path.join(OUT, "layout.json"), "w"), indent=1)
print(f"wrote {n} chunks + layout.json to {OUT} ({NBLOCKS} rock blocks)")

# ------------------------------------------------------------------------------------------------ the plugin's layout
def write_inc():
    """explore_layout.inc for mt_plugin_Explore.dll: the chunks (drawn with MI_Rock_Triplanar, collision = their triangles),
    the boulder doors, the plates, lights, treasure, fall zones and the points the probe tours"""
    # 25 Dec 04:30: moved. The first clearing (editor -561818 43577) had no trees or props but two of Arini's scale-11 snow
    # ramps ran under it: the cave floors had terrain poking up 4-13 m inside them (the probe traced StaticMeshActor_MOD
    # surfaces in the sump). This one is the flattest 125 m square on the Arini surface survey (dc_work/seabed_v2/
    # survey_arini.json, first hit from above, so buildings and ramps count): 3.5 m spread, trees 104 m off, a snow road 72 m.
    SITE_EDITOR = (-338750.0, -123750.0); OFF = (-512003.0, 123148.0, -22180.0)
    site = (SITE_EDITOR[0] + OFF[0], SITE_EDITOR[1] + OFF[1]); ground = 23916 + OFF[2]
    meshes = [f"/Game/DC/Explore/SM_EX_Cave_{i:02d}.SM_EX_Cave_{i:02d}" for i in range(n)]
    BOULDER = "/Game/Models/PolygonNatureBiomes/Models/Environment/Rocks/SM_Env_Rock_04.SM_Env_Rock_04"; B_O, B_E = (17.2, 33.9, 95.1), (165.3, 174.6, 164.3)
    SLAB = "/Game/Models/PolygonWestern/Meshes/Environment/SM_Env_Rocks_01.SM_Env_Rocks_01"; S_O, S_E = (35.5, 0.4, 4.7), (136.3, 170.3, 9.9)
    meshes += [BOULDER, SLAB, "/Game/DC/Explore/Sites/SM_EX_K_Stage.SM_EX_K_Stage"]
    # round 4: the game's own Jeju stone (M_TriplanarMaster: world-projected, no UVs). Slot 0 of every chunk (faces with rock
    # over them: the caves) gets the plain one, slot 1 (sky-facing, cave_blend decides) the one with Use_Snow -- its master
    # lays T_Snow_BC on every face turned up, statically (no weather parameter), so ledges, the top and the apron read white
    mats = ["/Game/Env/Materials/MI_Dolharubang_01.MI_Dolharubang_01", "/Game/Env/Materials/MI_Dolharubang_01_Snow.MI_Dolharubang_01_Snow"]
    rows = []
    def row(x, y, z, s, yaw, mesh, mat, role=0, idx=0, vis=0, sz=None):
        rows.append("{%.1ff,%.1ff,%.1ff, %.4ff,%.4ff,%.4ff, 0.0f,%.1ff,0.0f, %d,%d,%d,%d,%d}" % (x, y, z, s, s, s if sz is None else sz, yaw, mesh, mat, role, idx, vis))
    for i in range(n): row(0, 0, 0, 1, 0, i, 0)
    def placed(o, e, s, x, y, zbase, yaw):   # the mesh placed with its bounds' bottom-centre at (x, y, zbase)
        c, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        return x - (o[0] * c - o[1] * sn) * s, y - (o[0] * sn + o[1] * c) * s, zbase - (o[2] - e[2]) * s
    # doors: a boulder jammed in the tunnel (it sinks 6 m when its door opens)
    for d, (x, y) in enumerate((DOOR_CAVE, DOOR_EXIT, DOOR_HALL)):   # 0 the cave, 1 the way out, 2 the plate hall's
        if d == 1: continue                                            # round 5: no exit door (the ceiling shaft)
        px, py, pz = placed(B_O, B_E, 0.95, x, y, F - 40, 25 + 40 * d)
        row(px, py, pz, 0.95, 25 + 40 * d, n, -1, role=2, idx=d)
    # 28 Dec: the pits' rock steps run into the chamber walls (1-1.6 m of air), so nobody got back up: two wooden ledges in each, 0.85 m apart
    for x, y, z, yaw in ((2325, 1310, CATCH + 83, 0), (2325, 1120, CATCH + 167, 0), (-150, -450, CATCH + 83, 90), (40, -450, CATCH + 167, 90)): row(x, y, z, 1, yaw, n + 2, -1)
    # plates and the switch: flat stones flush with the floor (drawn only; the floor under them carries you)
    for k, (x, y) in enumerate(PLATES):
        px, py, pz = placed(S_O, S_E, 0.42, x, y, F - 14, 30 * k)
        row(px, py, pz, 0.42, 30 * k, n + 1, -1, role=1, idx=k, vis=3)
        # round 5 (dark): the order is chiselled, not lit -- (rank + 1) small stones in a row 90 cm north of the plate
        rank = ORDER.index(k)
        for m in range(rank + 1):
            qx, qy, qz = placed(B_O, B_E, 0.09, x - 30 * rank + 60 * m, y - 90, F - 6, 15 * m + 7 * k)
            row(qx, qy, qz, 0.09, 15 * m + 7 * k, n, -1, vis=3)
    px, py, pz = placed(S_O, S_E, 0.3, SWITCH[0], SWITCH[1], SWITCH[3] - 14, 0)
    row(px, py, pz, 0.3, 0, n + 1, -1, role=4, idx=1, vis=3)
    # (explore4, user: the boulders on the top floated, in another texture -- gone; the top is the rock's own blocks)
    LROLE = {"fixed": 0, "plate": 1, "door": 2, "torch": 3, "switch": 4}
    # round 5 (user): pitch dark, no light at all -- a flashlight is required. One zero-strength entry (C++ has no empty array).
    lrows = ["{%.1ff,%.1ff,%.1ff, %.1ff,%.1ff, %.2ff,%.2ff,%.2ff, %d,%d}" % (*l["p"], l["cd"], l["r"], *l["rgb"], LROLE[l.get("role", "fixed")], l.get("idx", 0))
             for l in LIGHTS] if not DARK else ["{0.0f,0.0f,0.0f, 0.0f,1.0f, 0.00f,0.00f,0.00f, 0,0}"]
    trows = ["{%.1ff,%.1ff,%.1ff,%.1ff,%d}" % (*t["p"], t["yaw"], t["group"]) for t in LOOT]
    # round 4: no fall zones inside (every pit has a catch floor and a way up); only out of bounds -- under the ground, i.e.
    # through the rock or the terrain -- puts you back outside at the climb's foot
    zrows = ["{%.1ff,%.1ff,%.1ff,%.1ff, %.1ff, %.1ff,%.1ff,%.1ff,%.1ff}" % (-RX - 900, RX + 900, -RY - 900, RY + 900, SINK - 500, CLIMB_START[0], CLIMB_START[1], SINK + 150, 180.0)]
    out = ["// GENERATED by dc_work/explore/cave_sdf.py -- edit that, not this", "#pragma once",
           "static const double kSiteX = %.1f, kSiteY = %.1f, kGroundGuessZ = %.1f;" % (site[0], site[1], ground),
           "static const double kFoot[4] = {%.1f, %.1f, %.1f, %.1f};   // x0 x1 y0 y1 traced for the ground" % (-RX * 0.8, RX * 0.8, -RY * 0.8, RY * 0.8),
           "static const double kEntrance[2] = {%.1f, %.1f};" % CLIMB_START,
           "static const double kFloor = %.1f, kTop = %.1f;" % (F, HTOP),
           "static const int kOrder[3] = {%d, %d, %d};" % tuple(ORDER),
           "static const double kPlateXY[3][2] = {%s};" % ", ".join("{%.1f, %.1f}" % p for p in PLATES),
           "static const double kSwitchXYZ[3] = {%.1f, %.1f, %.1f};" % (SWITCH[0], SWITCH[1], SWITCH[3]),
           "static const double kCrack[3] = {%.1f, %.1f, %.1f};   // x0 x1 y centre" % (CRACK["x0"], CRACK["x1"], CRACK["yc"]),
           "static const double kTopStart[2] = {%.1f, %.1f}, kDropLedge[2] = {%.1f, %.1f}, kMazeIn[2] = {%.1f, %.1f}, kChasmEntry[2] = {%.1f, %.1f};"
               % (*TOP_START, -450.0, (LEDGE_Y[0] + LEDGE_Y[1]) / 2, *T2[1], *ENTRY),
           "static const double kCrev[2] = {%.1f, %.1f}, kSink = %.1f, kCatch = %.1f;" % (*CREV[0][0], SINK, CATCH),
           "static const double kMouth[2] = {%.1f, %.1f};   // the cave mouth at the foot (explore4)" % MOUTH,
           "static const double kCave[2] = {%.1f, %.1f}, kDoorCave[2] = {%.1f, %.1f}, kDoorExit[2] = {%.1f, %.1f}, kFaceX = %.1f;" % (*CAVE, *DOOR_CAVE, *DOOR_EXIT, x_face(0)),
           "static const double kLedges[%d][2] = {%s};   // y centre, top" % (len(LEDGES), ", ".join("{%.1f, %.1f}" % ((l[0] + l[1]) / 2, l[2]) for l in LEDGES)),
           "static const double kPillars[%d][4] = {%s};   // x y r top, then the switch" % (len(PILL) + 1, ", ".join("{%.1f, %.1f, %.1f, %.1f}" % p for p in PILL + [SWITCH])),
           "static const int kDoorNeed[3][2] = {{3, 0}, {0, 0}, {1, 0}};   // 0 the cave, 1 (gone: the way out is the ceiling shaft), 2 the plate hall's door",
           "static const double kDoorDrop[3] = {650.0, 650.0, 650.0};",
           "static const int kSnowMat = 1;   // chunk material slot 1 (sky-facing faces)",
           "static const wchar_t* kMeshPaths[] = {%s};" % ", ".join('L"%s"' % m for m in meshes),
           "static const wchar_t* kMatPaths[] = {%s};" % ", ".join('L"%s"' % m for m in mats),
           "static const EBox kBoxes[] = {\n  " + ",\n  ".join(rows) + "};",
           "static const ELight kLights[] = {\n  " + ",\n  ".join(lrows) + "};",
           "static const ELoot kLoot[] = {\n  " + ",\n  ".join(trows) + "};",
           "static const EZone kZones[] = {\n  " + ",\n  ".join(zrows) + "};"]
    open(os.path.join(REPO, "mt_loader", "plugins", "explore_layout.inc"), "w").write("\n".join(out) + "\n")
    print(f"explore_layout.inc: {len(rows)} pieces, {len(lrows)} lights, {len(trows)} treasure, {len(zrows)} out-of-bounds zone")
write_inc()
