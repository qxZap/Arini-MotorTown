#!/usr/bin/env python3
"""meshes.py (26 Dec 2026) -- every Electrician mesh as a list of closed convex solids (cm, UE axes: +x front, +y right, +z up).
Pure Python + numpy: mesh_blend.py turns the lists into FBX and pictures, positions.py reads the stair tower's frame.
    python meshes.py      -> the self-check (steps, headroom, widths; plugin constants -> mt_loader/plugins/electric_mesh.inc)
A solid: dict(v=[[x,y,z]..], f=[[i..]..] (outward, counter-clockwise seen from outside in a right-handed frame), c=rgb, lamp=0/1).
"""
import math, os
import numpy as np

STEEL, DARK, GREEN, YELLOW, BLACK, WHITE = (0.44, 0.47, 0.49), (0.13, 0.14, 0.16), (0.20, 0.33, 0.29), (0.90, 0.66, 0.05), (0.03, 0.03, 0.035), (0.80, 0.80, 0.76)
RED, BLUE, COPPER, CONC, CONC2, WET, RUST, WOOD, ORANGE = (0.62, 0.06, 0.05), (0.06, 0.16, 0.45), (0.55, 0.27, 0.12), (0.36, 0.35, 0.33), (0.27, 0.265, 0.25), (0.10, 0.13, 0.09), (0.30, 0.15, 0.07), (0.38, 0.22, 0.11), (0.85, 0.30, 0.04)


def hexa(p, c, lamp=0):
    """p: 8 corners, bottom ring 0-3 counter-clockwise seen from above, top ring 4-7 over them"""
    return dict(v=[list(map(float, q)) for q in p], f=[[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], c=c, lamp=lamp)


def box(x0, y0, z0, x1, y1, z1, c, lamp=0):
    assert x1 > x0 and y1 > y0 and z1 > z0, (x0, y0, z0, x1, y1, z1)
    return hexa([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], c, lamp)


def slope(x0, x1, y0, y1, za, zb, h, c):
    """a bar between (x0, za) and (x1, zb) (centre heights), h high, vertical ends"""
    return hexa([(x0, y0, za - h / 2), (x1, y0, zb - h / 2), (x1, y1, zb - h / 2), (x0, y1, za - h / 2),
                 (x0, y0, za + h / 2), (x1, y0, zb + h / 2), (x1, y1, zb + h / 2), (x0, y1, za + h / 2)], c)


def cyl(a, b, r, c, n=10, r2=None, lamp=0):
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    u = np.cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0)); u /= np.linalg.norm(u); w = np.cross(d, u)
    ring = lambda p, q: [list(p + q * (math.cos(t) * u + math.sin(t) * w)) for t in np.arange(n) * 2 * math.pi / n]
    return dict(v=ring(a, r) + ring(b, r if r2 is None else r2), f=[list(range(n))[::-1], list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)], c=c, lamp=lamp)


def plate(poly, x0, x1, c):
    """a convex polygon in (y, z), counter-clockwise seen from +x, extruded from x0 to x1"""
    n = len(poly)
    return dict(v=[[x0, y, z] for y, z in poly] + [[x1, y, z] for y, z in poly],
                f=[list(range(n))[::-1], list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)], c=c, lamp=0)


def bolt(y, z, s, x0, x1, c=BLACK):
    """a generic lightning mark: two convex halves"""
    return [plate([(y + 0.10 * s, z + 0.5 * s), (y - 0.28 * s, z - 0.06 * s), (y + 0.06 * s, z - 0.06 * s), (y + 0.16 * s, z + 0.5 * s)][::1], x0, x1, c),
            plate([(y - 0.06 * s, z + 0.08 * s), (y - 0.14 * s, z - 0.5 * s), (y + 0.28 * s, z + 0.08 * s)], x0, x1 + 0.05, c)]


def warning(y, z, s, x0, x1):
    return [plate([(y - s * 0.62, z - s * 0.42), (y + s * 0.62, z - s * 0.42), (y, z + s * 0.68)], x0, x1, BLACK),
            plate([(y - s * 0.50, z - s * 0.35), (y + s * 0.50, z - s * 0.35), (y, z + s * 0.54)], x0, x1 + 0.4, YELLOW)] + bolt(y, z - s * 0.05, s * 0.55, x0, x1 + 0.8)


# ---------------------------------------------------------------- the cabinet (front +x); its lamp is slot 1
CW, CD, CH = 58.0, 25.0, 168.0                     # half width, half depth, height of the body (cm)
DOOR_HINGE = (CD + 1.0, -CW + 1.0, 14.0)           # the door's pivot in the cabinet's frame


def cabinet():
    s = [box(-CD - 4, -CW - 4, -30, CD + 4, CW + 4, 12, CONC),
         box(-CD, -CW, 12, -CD + 4, CW, CH, GREEN),                                               # back
         box(-CD + 4, -CW, 12, CD, -CW + 4, CH, GREEN), box(-CD + 4, CW - 4, 12, CD, CW, CH, GREEN),
         box(-CD + 4, -CW + 4, 12, CD, CW - 4, 16, GREEN),
         hexa([(-CD - 5, -CW - 5, CH), (CD + 8, -CW - 5, CH - 0.0), (CD + 8, CW + 5, CH), (-CD - 5, CW + 5, CH),
               (-CD - 5, -CW - 5, CH + 9), (CD + 8, -CW - 5, CH + 4), (CD + 8, CW + 5, CH + 4), (-CD - 5, CW + 5, CH + 9)], STEEL),
         box(-CD + 4, -CW + 6, 18, -CD + 7, CW - 6, CH - 2, STEEL)]                                # the mounting board
    X = -CD + 7
    s += [box(X, -46, 124, X + 9, -14, 156, DARK), box(X + 9, -34, 136, X + 15, -26, 152, RED)]    # main switch
    for y in (-2, 14, 30): s += [box(X, y, 128, X + 8, y + 11, 154, WHITE), box(X + 8, y + 3, 136, X + 10.5, y + 8, 146, DARK)]
    for i, z in enumerate((112, 105, 98)): s.append(box(X + 1, -48, z, X + 4, 48, z + 3.2, COPPER))      # bus bars
    for i, y in enumerate((-40, -20, 0, 20, 40)): s += [cyl((X, y, 84), (X + 8, y, 84), 6, DARK, 10), cyl((X + 8, y, 84), (X + 10, y, 84), 3, COPPER, 8)]
    for y, c in ((-36, RED), (-14, BLUE), (10, YELLOW), (34, WHITE)): s += [cyl((X + 4, y, 18), (X + 4, y + 4, 76), 2.4, c, 8)]
    s += [box(X, -44, 40, X + 12, 0, 62, DARK), box(X + 12, -40, 44, X + 13, -20, 58, WET)]
    for z in (30, 42, 54, 66): s += [box(-12, -CW - 0.8, z, 12, -CW, z + 5, DARK), box(-12, CW, z, 12, CW + 0.8, z + 5, DARK)]   # vents
    s += [cyl((-14, 30, CH + 8), (-14, 30, CH + 15), 4.5, DARK, 10), cyl((-14, 30, CH + 15), (-14, 30, CH + 24), 4.0, WHITE, 10, 3.0, lamp=1)]
    return s


def door():
    """pivot = the hinge line's foot; closed it covers the opening, +y along the door"""
    w, h = 2 * CW - 2, CH - 16
    return [box(0, 0, 0, 3.5, w, h, GREEN), box(3.5, 8, 8, 4.3, w - 8, h - 8, (0.23, 0.37, 0.33)), box(3.5, w - 9, h * 0.45, 7.5, w - 5.5, h * 0.45 + 16, STEEL)] + warning(w / 2, h * 0.68, 34, 4.3, 5.0) + \
           [box(-1.5, -1.5, 14, 2, 0, 26, STEEL), box(-1.5, -1.5, h - 26, 2, 0, h - 14, STEEL)]


# ---------------------------------------------------------------- the way down: a manhole with its working barrier
HOLE = 2                                            # the third material: black without any light, so a shallow well reads as a deep one


def turn(s, deg, at=(0, 0, 0)):
    c, n = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [dict(q, v=[[at[0] + c * x - n * y, at[1] + n * x + c * y, at[2] + z] for x, y, z in q["v"]]) for q in s]


def cone(x, y):
    r = lambda z: 14.5 - z * 0.23
    return [box(x - 19, y - 19, -3, x + 19, y + 19, 3.5, DARK)] + [cyl((x, y, a), (x, y, b), r(a), c, 12, r(b)) for a, b, c in ((3.0, 22, ORANGE), (22, 32, WHITE), (32, 40, ORANGE), (40, 47, WHITE), (47, 56, ORANGE))]


def work_lamp(x, y, h, yaw):
    """a lamp on three legs, shining along yaw; the light itself is the plugin's, in front of it"""
    s = [cyl((x, y, 22), (x, y, h), 2.2, DARK, 8)] + [cyl((x + 26 * math.cos(t), y + 26 * math.sin(t), -2), (x, y, 45), 1.6, DARK, 8) for t in (0.5, 2.6, 4.7)]
    return s + turn([box(-5, -20, 0, 5, 20, 26, YELLOW), box(5, -16, 4, 6.5, 16, 22, WHITE, 1)], yaw, (x, y, h - 1))


def manhole():
    """open: the ring, the black well with its ladder, the cover leaning at the side, a tripod with a hoist over it, a barrier on
    three sides and cones at the open one (+x). Solid ground cannot be cut, so the well stands 20 cm proud and is black inside."""
    s = [cyl((0, 0, -20), (0, 0, 1.2), 43, BLACK, 24, lamp=HOLE)]
    N = 20; p = lambda r, k, z: (r * math.cos(2 * math.pi * k / N), r * math.sin(2 * math.pi * k / N), z)
    for k in range(N): s.append(hexa([p(41, k, -20), p(54, k, -20), p(54, k + 1, -20), p(41, k + 1, -20), p(41, k, 20), p(52, k, 20), p(52, k + 1, 20), p(41, k + 1, 20)], (YELLOW, DARK)[k % 2]))
    for y in (-20, 20): s.append(cyl((-31, y, 1), (-31, y, 122), 2.4, YELLOW, 8))                         # the ladder's head: hold on, step over
    for z in (8, 34, 60, 86): s.append(cyl((-31, -20, z), (-31, 20, z), 1.8, STEEL, 8))
    a = math.radians(15); s += [cyl((0, 101, 37.5), (0, 101 - 5 * math.cos(a), 37.5 - 5 * math.sin(a)), 39, DARK, 20), cyl((0, 101.6, 37.7), (0, 104, 38.3), 30, STEEL, 20)]   # the cover, outside against the barrier
    for t in (60, 180, 300):
        c, n = math.cos(math.radians(t)), math.sin(math.radians(t)); s.append(cyl((66 * c, 66 * n, -4), (7 * c, 7 * n, 232), 2.6, STEEL, 8))
    s += [cyl((0, 0, 226), (0, 0, 240), 11, RED, 12), cyl((0, -3, 208), (0, 3, 208), 9, YELLOW, 14), cyl((0, 0, 216), (0, 0, 227), 1.6, DARK, 8), cyl((0, 9, 1), (0, 9, 206), 0.9, WHITE, 6)]    # head, pulley, rope down the well
    for sx, sy in ((-1, -1), (-1, 1), (1, -1), (1, 1)): s += [cyl((sx * 80, sy * 80, -10), (sx * 80, sy * 80, 104), 3, ORANGE, 8), cyl((sx * 80, sy * 80, 104), (sx * 80, sy * 80, 114), 5, WHITE, 10, 4, lamp=1)]
    for sy in (-80, 80):
        for z in (45, 88): s += [box(q, sy - 1.6, z, q + 30.8, sy + 1.6, z + 12, (ORANGE, WHITE)[i % 2]) for i, q in enumerate((-77, -46.2, -15.4, 15.4, 46.2))]
    for z in (45, 88): s += [box(-81.6, q, z, -78.4, q + 30.8, z + 12, (ORANGE, WHITE)[i % 2]) for i, q in enumerate((-77, -46.2, -15.4, 15.4, 46.2))]
    for t, d in ((0, -78.4), (90, 81.6), (180, 81.6), (270, 81.6)):                                      # the warning triangle on each barrier, outward, and inward at the back
        s += turn(warning(0, 74, 30, d, d + 0.8), t)
    return s + cone(112, -84) + cone(112, 84) + work_lamp(-56, -112, 190, 58)


# the same signs without a well: beside a cabinet (its frame, front +x), and at the foot of a stair tower (the tower's frame; the stairs start at -x)
def works_cabinet(): return cone(44, -86) + cone(44, 86) + work_lamp(-4, 94, 120, -40)


def works_stairs():
    s = cone(-410, 84) + cone(-410, 296) + work_lamp(-318, 120, 190, 100)
    for y in (182, 306): s.append(box(-296, y - 4, -10, -288, y + 4, 300, YELLOW))                       # a gate over the first step
    s += [box(-295, 186 + i * 19.33, 236, -289, 186 + (i + 1) * 19.33, 254, (YELLOW, BLACK)[i % 2]) for i in range(6)] + [box(-295, 186, 254.5, -289, 302, 300, DARK)]
    s += turn(warning(0, 0, 36, 0, 0.8), 180, (-295, 212, 276))
    for i in range(4): s.append(box(-296.2, 238 + i * 14, 260, -295, 252 + i * 14, 268 + i * 8, YELLOW))    # steps going up
    return s


WORKS_LIGHT = {"Manhole": (-30, -70, 205, 90), "WorksCabinet": (22, 72, 128, 45), "WorksStairs": (-322, 150, 205, 90)}   # x y z candela, just in front of each lamp
WAY_IN = {0: (75, 0), 1: (95, 0), 2: (-360, 245)}      # where the map's marker stands, in the frame of the way in: street, sewer, roof


# ---------------------------------------------------------------- the stair tower: origin on the wall plane at the ground,
# x along the wall, +y away from it. The building is SM_Bld_OfficeOld_Large_02: 25.25 m parapet, roof 23.75 m, a cornice 57 cm out.
TOWER_FOOT = (-280.0, 62.0, 280.0, 302.0)
FLIGHTS, RISERS, TREAD, FIRST, TOP = 11, 12, 27.0, 12.0, 2545.0
RISE = (TOP - FIRST) / (FLIGHTS * RISERS)
LAND = (560.0 - TREAD * (RISERS - 1)) / 2
IN_Y, ROOF_Z, DOWN = -120.0, 2375.0, 8
TOWER_SIDES = {"-x": (0.0, -750.0, 90.0), "+x": (1500.0, -750.0, -90.0), "-y": (750.0, -1500.0, 180.0)}   # tower origin in the building's frame + yaw


def _in_building(side, x, y):
    cx, cy, rot = TOWER_SIDES[side]; t = math.radians(rot)
    return cx + math.cos(t) * x - math.sin(t) * y, cy + math.sin(t) * x + math.cos(t) * y


EXIT_X = 280.0 - LAND / 2
ROOF_STEPS = {s: _in_building(s, EXIT_X, (62 + IN_Y - DOWN * 26) / 2) for s in TOWER_SIDES}
ROOF_PANEL = {s: _in_building(s, -120.0, -1040.0) for s in TOWER_SIDES}
ROOF_PANEL_YAW = {s: TOWER_SIDES[s][2] + 90.0 for s in TOWER_SIDES}        # its front (+x) looks along the tower's +y: at who comes up


def lane(k): return (188.0, 300.0) if k % 2 == 0 else (64.0, 176.0)


def tower():
    s = [box(-280, 62, -80, 280, 302, FIRST, CONC)]
    for x in (-276, -280 + LAND, 280 - LAND, 276):
        for y in (66, 298):
            s.append(box(x - 5, y - 4, FIRST, x + 5, y + 4, TOP + 108 if y > 100 or x < 100 else TOP - 14, STEEL))
    rail = lambda *a: s.append(box(*a, YELLOW))
    # an upright through both rails of a railing whose corner is (x, y) and whose rails are 4 cm thick, its foot 6 cm down in the steel
    up = lambda x, y, z, w=2.4, m=0.8, h=100: s.append(box(x - w / 2, y + m, z - 6, x + w / 2, y + 4 - m, z + h, YELLOW))
    side = lambda x, y, z, h=100: s.append(box(x + 0.8, y - 1.2, z - 6, x + 3.2, y + 1.2, z + h, YELLOW))      # the same for a rail along y
    along = lambda a, b: np.linspace(a, b, max(2, round((b - a) / 27)) + 1)[1:-1]
    for k in range(FLIGHTS):
        z0, (y0, y1), d = FIRST + k * RISERS * RISE, lane(k), 1 if k % 2 == 0 else -1
        x0 = -d * (280 - LAND)
        for i in range(RISERS - 1):
            a = x0 + d * i * TREAD; z = z0 + (i + 1) * RISE
            s.append(box(min(a, a + d * TREAD), y0 + 5, z - RISE - 3, max(a, a + d * TREAD), y1 - 5, z, CONC2 if i % 2 else CONC))
        zt = z0 + RISERS * RISE; run = TREAD * (RISERS - 1); xe = x0 + d * run
        A, Bx = (x0, xe) if d > 0 else (xe, x0); za, zb = (z0 + RISE, zt) if d > 0 else (zt, z0 + RISE)
        for y in (y0, y1 - 5): s.append(slope(A, Bx, y, y + 5, za - 14, zb - 14, 30, STEEL))
        for h in (52, 100):                                             # rails: outside / wall side of the flight, and between the lanes
            yo = y1 - 4 if k % 2 == 0 else y0
            s.append(slope(A, Bx, yo, yo + 4, za + h, zb + h, 5, YELLOW))
            yi = y0 if k % 2 == 0 else y1 - 4
            s.append(slope(A, Bx, yi, yi + 4, za + h, zb + h, 5, YELLOW))
        for i in range(RISERS - 1):                                     # one upright a step, from the stringer to the hand rail; a stout one at both ends and in the middle
            x = A + (i + 0.5) * TREAD; z = za + (zb - za) * (i + 0.5) / (RISERS - 1)
            for y in (y0, y1 - 4): up(x, y, z, *((5.0, 0.6) if i in (0, 5, 10) else ()))
        # the landing at the flight's end
        lx0, lx1 = (280 - LAND, 280) if d > 0 else (-280, -280 + LAND)
        s.append(box(lx0, 64, zt - 9, lx1, 300, zt, STEEL)); top = k == FLIGHTS - 1
        for h in (50, 98):
            xe0 = 276 if d > 0 else -280
            rail(xe0, 70, zt + h, xe0 + 4, 294, zt + h + 5)              # end
            rail(lx0, 296, zt + h, lx1, 300, zt + h + 5)                 # outside
            if not top: rail(lx0, 64, zt + h, lx1, 68, zt + h + 5)       # wall side
            else: rail(lx0, 182 - 118, zt + h, lx0 + 4, 180, zt + h + 5)  # the last landing: closed where a flight would go on up
        for y in along(70, 294): side(276 if d > 0 else -280, y, zt)
        for x in along(lx0, lx1): up(x, 296, zt); top or up(x, 64, zt)
        if top: [side(lx0, y, zt) for y in (*along(70, 178), 178)]
    # over the parapet and down to the roof
    X0, X1 = 280 - LAND, 280
    s.append(box(X0, IN_Y, TOP - 8, X1, 64, TOP, STEEL))
    dz = (TOP - ROOF_Z) / (DOWN + 0.0)
    for i in range(DOWN - 1):
        z = TOP - (i + 1) * dz
        s.append(box(X0 + 4, IN_Y - (i + 1) * 26, ROOF_Z + 1, X1 - 4, IN_Y - i * 26, z, CONC if i % 2 else CONC2))
    for x in (X0, X1 - 4):
        for h in (50, 98): rail(x, IN_Y, TOP + h, x + 4, 62, TOP + h + 5)
        for y in along(IN_Y + 5, 40): side(x, y, TOP)
        for y in (IN_Y, 40): s.append(box(x - 0.5, y, TOP, x + 4.5, y + 5, TOP + 104, STEEL))
    return s


# ---------------------------------------------------------------- the sewer: origin = the floor under the ladder; the player arrives
# there and walks +x. Everything is inside one closed shell, spawned 800 m over the manhole while somebody is in it.
SW_H, SW_W, CHAN = 330.0, 250.0, 75.0               # tunnel height, half width, half width of the channel
SEWER_START, SEWER_EXIT = (0.0, 0.0, 95.0), (-150.0, 0.0)
SEWER_PANEL = (2050.0, 1950.0, 0.0, -90.0)          # x y z yaw: end chamber's far wall, front toward the tunnel (-y)
SEWER_LIGHTS = [(40, 0, 275, 70), (620, 120, 245, 45), (1200, 120, 245, 45), (1860, 60, 245, 60), (1900, 560, 245, 45), (1900, 1120, 245, 45), (2050, 1560, 290, 80), (2050, 1862, 250, 40)]   # x y z candela:
# each hangs just under its own lamp; the last is the arm over the panel
BED, WATER, GAP, STEP = -210.0, -42.0, -78.0, -36.0   # the channel's bed (1.7 m of water: he swims), the water, the wading place in the walkway's gap, its one step
UP, RUN, DEEP = 35.0, 34.0, -255.0                  # the stairs out of the channel; how far down the concrete goes
SEWER_WALK = [(0, 0), (260, 0), (300, 165), (900, 165), (1160, 165), (1330, 165), (1900, 165), (1900, 700), (1900, 1300), (2050, 1500), (2050, 1840)]


def sewer():
    s = []; W, H, C, T = SW_W, SW_H, CHAN, 40
    # arrival chamber x -250..300, y -300..300
    s += [box(-250, -300, -T, 300, 300, 0, CONC2), box(-250 - T, -300 - T, -T, -250, 300 + T, 420, CONC), box(-250, -300 - T, -T, 300, -300, 420, CONC), box(-250, 300, -T, 300, 300 + T, 420, CONC),
          box(-250 - T, -300 - T, 420, 300 + T, 300 + T, 460, CONC2), box(300, -300 - T, -T, 300 + T, -W, 420, CONC), box(300, W, -T, 300 + T, 300 + T, 420, CONC), box(300, -W, H, 300 + T, W, 420, CONC)]
    for z in range(20, 420, 32): s.append(cyl((-228, -24, z), (-228, 24, z), 2.2, RUST, 8))
    for y in (-26, 26): s.append(cyl((-228, y, 0), (-228, y, 420), 3, RUST, 8))
    # tunnel 1: x 300..2150 along y -250..250; the channel runs in the middle, walkways both sides
    X1, X2 = 340, 1650
    s += [box(X1, -W, DEEP, X2, -C, 0, CONC2), box(X1, C, DEEP, 1150, W, 0, CONC2), box(1310, C, DEEP, X2, W, 0, CONC2),            # a 1.6 m break in the right walkway
          box(X1 - 40, -W, DEEP, X1, W, 0, CONC2), box(X1, -C, DEEP, X2, C, BED, CONC), box(1150, C, DEEP, 1310, W, GAP, CONC),
          box(1150, C, GAP - 4, 1182, W, STEP, CONC2), box(1278, C, GAP - 4, 1310, W, STEP, CONC2)]                                     # one step down and up again
    for i in range(1, 6):                                                                                                               # stairs out of the channel at both ends
        s += [box(X1 + (i - 1) * RUN, -C, BED - 4, X1 + i * RUN, C, -UP * i, CONC2), box(X2 - i * RUN, -C, BED - 4, X2 - (i - 1) * RUN, C, -UP * i, CONC2)]
    for i in (1, 2, 3): s.append(box(1150, C - i * RUN, BED - 4, 1310, C - (i - 1) * RUN, GAP - 33 * i, CONC2))                          # and up to the wading place
    s += [box(X1, -W - T, -T - 60, 2150 + T, -W, H, CONC), box(X1, W, -T - 60, X2, W + T, H, CONC), box(X1, -W - T, H, 2150 + T, W + T, H + T, CONC2)]
    # the bend and tunnel 2: x 1650..2150, y -250..1300
    s += [box(X2, -W, DEEP, 2150, W, 0, CONC2), box(2150, -W - T, -T - 60, 2150 + T, 1300, H, CONC), box(X2 - T, W + T, -T - 60, X2, 1300, H, CONC),
          box(X2, W, -T - 60, 1825 - 0, 1300, 0, CONC2), box(1975, W, -T - 60, 2150, 1300, 0, CONC2), box(1825, W, -T - 60, 1975, 1300, -34, CONC), box(X2 - T, W + T, H, 2150 + T, 1300 + T, H + T, CONC2)]
    # end chamber: x 1550..2550, y 1300..2000, 4.6 m high
    s += [box(1550, 1300, -T, 2550, 2000, 0, CONC2), box(1550 - T, 1300, -T, 1550, 2000 + T, 460, CONC), box(2550, 1300, -T, 2550 + T, 2000 + T, 460, CONC), box(1550, 2000, -T, 2550, 2000 + T, 460, CONC),
          box(1550 - T, 1300 - T, 460, 2550 + T, 2000 + T, 500, CONC2), box(1550 - T, 1300 - T, -T, X2 - T, 1300, 460, CONC), box(2150 + T, 1300 - T, -T, 2550 + T, 1300, 460, CONC), box(X2 - T, 1300 - T, H + T, 2150 + T, 1300, 460, CONC)]
    # ribs, pipes, cables, rubble
    for x in range(500, 1650, 280): s += [box(x, -W, 0, x + 22, -W + 14, H, CONC2), box(x, W - 14, 0, x + 22, W, H, CONC2), box(x, -W + 14, H - 14, x + 22, W - 14, H, CONC2)]
    for y in range(420, 1300, 280): s += [box(X2, y, 0, X2 + 14, y + 22, H, CONC2), box(2136, y, 0, 2150, y + 22, H, CONC2), box(X2 + 14, y, H - 14, 2136, y + 22, H, CONC2)]
    s += [cyl((X1, -W + 34, 250), (2140, -W + 34, 250), 16, RUST, 12), cyl((X1, -W + 66, 282), (2140, -W + 66, 282), 7, BLUE, 10)]
    s += [cyl((2120, -W + 60, 285), (2120, 1290, 285), 4, BLACK, 8), cyl((X1, W - 22, 295), (X2 + 20, W - 22, 295), 4, BLACK, 8)]
    for x in range(420, 1650, 240): s += [cyl((x, -W + 34, 250), (x + 9, -W + 34, 250), 20, DARK, 12)]
    for i, (x, y, r) in enumerate(((760, -140, 30), (820, -170, 22), (1420, -150, 34), (1760, -190, 38), (2090, 900, 30), (2470, 1390, 46), (2420, 1470, 28))):
        s.append(hexa([(x - r, y - r * .8, -4), (x + r * .9, y - r, -4), (x + r, y + r * .7, -4), (x - r * .8, y + r, -4), (x - r * .5, y - r * .5, r * .9), (x + r * .4, y - r * .6, r * .7), (x + r * .6, y + r * .3, r), (x - r * .4, y + r * .5, r * .6)], CONC if i % 2 else CONC2))
    for x, y in ((1620, 1900), (1700, 1930), (2480, 1920)): s += [cyl((x, y, 0), (x, y, 88), 28, BLUE if x < 1700 else RUST, 14), cyl((x, y, 88), (x, y, 91), 26, DARK, 14)]
    for i, (x, y, z, _) in enumerate(SEWER_LIGHTS):
        s += [cyl((x, y, z + 8), (x, y, z + 17), 7, WHITE, 12, lamp=1), cyl((x, y, z + 15), (x, y, z + 27), 19, DARK, 14, 6)]      # bulb, shade
        roof = 420 if x < 300 else 460 if y > 1300 else H
        s.append(cyl((x, y, z + 26), (x, y, roof + 5), 1.6, BLACK, 8) if i < len(SEWER_LIGHTS) - 1 else box(x - 2.5, y - 2, z + 22, x + 2.5, 2005, z + 30, BLACK))
    return s


def sewer_water():
    """its own mesh without collision: he wades on the bed under it"""
    C, W = CHAN + 3, SW_W + 3
    return [box(337, -C, WATER - 6, 1653, C, WATER, WET), box(1147, C, WATER - 6, 1313, W, WATER, WET), box(1822, SW_W - 3, -14, 1978, 1303, -8, WET)]


# ---------------------------------------------------------------- the shop: a stand on the paving; front +x, the electrician in front
STAND_VENDOR = (18.0, -95.0)
# where the game's water tests answer: x0 y0 x1 y1, bed, level (the wide box holds the walkway's gap too: a bed is a bed)
WET_BOX = [(340, -CHAN, 1650, CHAN, BED, WATER), (1150, CHAN, 1310, SW_W, GAP, WATER), (1825, SW_W, 1975, 1300, -34, -8)]


def stand():
    s = [box(-70, -185, -25, 72, 185, 6, CONC2), box(-70, -180, 6, -62, 180, 250, GREEN), box(-62, -180, 6, 30, -172, 250, GREEN), box(-62, 172, 6, 30, 180, 250, GREEN),
         hexa([(-76, -188, 250), (72, -188, 236), (72, 188, 236), (-76, 188, 250), (-76, -188, 262), (72, -188, 246), (72, 188, 246), (-76, 188, 262)], STEEL),
         box(66, -188, 214, 71, 188, 235, YELLOW)]
    for y in (-184, 178): s.append(box(62, y, 6, 68, y + 6, 238, STEEL))
    for z in (60, 110, 160, 205):                                             # shelves behind, right half
        s.append(box(-62, -20, z, -26, 170, z + 4, WOOD))
    for i, y in enumerate(range(-12, 165, 22)):
        s += [cyl((-44, y + 6, 64), (-44, y + 6, 80), 5, WHITE, 10), cyl((-44, y + 6, 80), (-44, y + 6, 83), 5.4, COPPER, 10), box(-54, y, 114, -34, y + 14, 134, ORANGE if i % 3 else DARK), box(-52, y + 2, 164, -38, y + 11, 174, BLACK), box(-54, y, 209, -34, y + 16, 219, WOOD)]
    for i, (y, c) in enumerate(((20, RED), (62, BLUE), (104, YELLOW), (142, BLACK))):   # cable drums under the shelves
        r = 21 - i; s += [cyl((-58, y, 6 + r), (-55, y, 6 + r), r, WOOD, 16), cyl((-55, y, 6 + r), (-33, y, 6 + r), r - 7, c, 16), cyl((-33, y, 6 + r), (-30, y, 6 + r), r, WOOD, 16)]
    s += [box(-4, 40, 6, 46, 165, 86, GREEN), box(-8, 36, 86, 50, 169, 91, WOOD), box(4, 60, 91, 34, 88, 112, DARK)]                # the counter, right side
    return s + warning(-100, 170, 60, -62, -60.5)


# ---------------------------------------------------------------- the spares (pivot in the middle)
def fuse(burnt=False):
    c = (0.12, 0.10, 0.09) if burnt else WHITE
    return [cyl((-9, 0, 0), (9, 0, 0), 4.2, c, 14), cyl((-14, 0, 0), (-8, 0, 0), 4.8, COPPER, 14), cyl((8, 0, 0), (14, 0, 0), 4.8, COPPER, 14), box(-5, -1.6, 4.0, 5, 1.6, 4.5, RED)]


def relay():
    s = [box(-9, -7, -6, 9, 7, 12, ORANGE), box(-10, -8, -9, 10, 8, -6, DARK), box(-6, -7.6, -2, 6, -7, 8, WHITE), box(-6, 7, -2, 6, 7.6, 8, WHITE)]
    return s + [box(x - 0.8, y - 1.6, -15, x + 0.8, y + 1.6, -9, COPPER) for x in (-6, 0, 6) for y in (-4, 4)]


def transistor():
    return [box(-2.5, -8, 6, 0, 8, 16, STEEL), box(-2.5, -8, -6, 3.5, 8, 6, BLACK), box(3.5, -5, -2, 3.8, 5, 3, WHITE)] + [box(-0.6, y - 0.8, -18, 0.6, y + 0.8, -6, COPPER) for y in (-5, 0, 5)]


MESHES = dict(Cabinet=cabinet, CabinetDoor=door, Manhole=manhole, WorksCabinet=works_cabinet, WorksStairs=works_stairs, StairTower=tower, Sewer=sewer, SewerWater=sewer_water, Stand=stand, Fuse=fuse, Relay=relay, Transistor=transistor)


def check():
    for name, fn in MESHES.items():
        for q in fn():                                                         # closed and outward
            e = {}
            for f in q["f"]:
                for a, b in zip(f, f[1:] + f[:1]): e[(a, b)] = e.get((a, b), 0) + 1
            assert all(n == 1 and (b, a) in e for (a, b), n in e.items()), name
            V = np.array(q["v"]); vol = 0
            for f in q["f"]:
                for i in range(1, len(f) - 1): vol += np.dot(V[f[0]], np.cross(V[f[i]], V[f[i + 1]])) / 6
            assert vol > 0, (name, q["c"], vol, q["v"][:4])
    assert RISE < 22 and (TOP - ROOF_Z) / DOWN < 25 and TREAD >= 26 and LAND >= 120, (RISE, LAND)
    assert 2 * RISERS * RISE - 30 - 14 > 210, "headroom under the next flight in the same lane"
    lo, hi = lane(0); assert hi - lo - 10 >= 95 and lane(1)[1] <= lo - 8                       # clear width against a 78 cm capsule
    assert TOP - 8 > 2525.1 * 1.0045, "the bridge must clear the parapet of a slightly scaled building"
    S = sewer(); R = 40.0                                                                      # the walk: floor under every point, nothing between knee and head
    P = []
    for a, b in zip(SEWER_WALK, SEWER_WALK[1:]):
        n = max(2, int(math.dist(a, b) / 15)); P += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
    boxes = [(np.min(q["v"], 0), np.max(q["v"], 0)) for q in S]; last = 0.0
    for x, y in P:
        fl = max(h[2] for l, h in boxes if l[0] <= x <= h[0] and l[1] <= y <= h[1] and h[2] <= last + 45)
        assert fl >= GAP and abs(fl - last) <= 45, (x, y, fl, last)
        last = fl
        for l, h in boxes:
            if l[0] < x + R - 8 and h[0] > x - R + 8 and l[1] < y + R - 8 and h[1] > y - R + 8 and h[2] > fl + 45 and l[2] < fl + 205: raise AssertionError(("blocked", x, y, l, h))
    for x, y, z, _ in SEWER_LIGHTS:                                                            # no light inside anything
        for l, h in boxes: assert not all(l[i] - 4 < v < h[i] + 4 for i, v in enumerate((x, y, z))), ("light in a solid", x, y, z)
    far = 0
    for x, y in P + [(SEWER_PANEL[0], SEWER_PANEL[1] - 26)]:                                   # every spot of the walk, and the panel's front, sees a lamp close by
        see = [math.dist((x, y, 100), q[:3]) for q in SEWER_LIGHTS if not any(all(l[i] < 0.02 * k * q[i] + (1 - 0.02 * k) * (x, y, 100)[i] < h[i] for i in range(3)) for l, h in boxes for k in range(1, 50))]
        assert see and min(see) < 420, ("dark", x, y, see); far = max(far, min(see))
    assert BED < WATER - 25 and all(h[2] <= WATER - 25 for l, h in boxes if l[0] < 1000 < h[0] and l[1] < 0 < h[1] and h[2] < 0), "something solid at the water's surface"
    for path in ([(500, 0), (300, 0)], [(1500, 0), (1700, 0)], [(1230, -20), (1230, 160)], [(1230, 160), (1100, 165)]):   # out of the deep water: never more than one step at a time
        last = max(h[2] for l, h in boxes if l[0] <= path[0][0] <= h[0] and l[1] <= path[0][1] <= h[1] and h[2] < -20); n = 60
        for i in range(n + 1):
            x, y = (path[0][j] + (path[1][j] - path[0][j]) * i / n for j in (0, 1)); fl = max(h[2] for l, h in boxes if l[0] <= x <= h[0] and l[1] <= y <= h[1] and h[2] <= last + 45)
            assert fl >= last - 1 or path[0][0] == 1230, ("a hole", x, y); assert fl - last <= 42.1, ("a wall", x, y, fl, last); last = fl
        assert last == (0 if path[1][0] != 1230 else GAP), path
    for x0, y0, x1, y1, bed, lev in WET_BOX: assert max(h[2] for l, h in boxes if l[0] <= (x0 + x1) / 2 <= h[0] and l[1] <= (y0 + y1) / 2 <= h[1] and h[2] < -5) == bed and lev - bed > 25
    print(f"lamps ok: never more than {far / 100:.1f} m from the one that lights him")
    print(f"meshes ok: {FLIGHTS * RISERS} steps of {RISE:.1f} cm to {TOP / 100:.2f} m, sewer walk {sum(math.dist(a, b) for a, b in zip(SEWER_WALK, SEWER_WALK[1:])) / 100:.0f} m")


def write_inc():
    f = lambda t: "{" + ", ".join("%.1f" % v for v in t) + "}"
    out = ["// GENERATED by dc_work/electrician/meshes.py -- edit that, not this", "#pragma once",
           f"static const double kHinge[3] = {f(DOOR_HINGE)};", f"static const double kSewerStart[3] = {f(SEWER_START)}, kSewerExit[2] = {f(SEWER_EXIT)}, kSewerPanel[4] = {f(SEWER_PANEL)};",
           "static const double kSewerLights[][4] = {" + ", ".join(f(q) for q in SEWER_LIGHTS) + "};", f"static const double kStandVendor[2] = {f(STAND_VENDOR)};",
           "static const double kWet[][6] = {" + ", ".join(f(q) for q in WET_BOX) + "};   // x0 y0 x1 y1 bed level",
           "static const double kWorksLight[3][4] = {" + ", ".join(f(WORKS_LIGHT[k]) for k in ("WorksCabinet", "Manhole", "WorksStairs")) + "};   // by the site's type",
           "static const double kWayIn[3][2] = {" + ", ".join(f(WAY_IN[k]) for k in (0, 1, 2)) + "};"]
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "mt_loader", "plugins", "electric_mesh.inc")
    open(p, "w").write("\n".join(out) + "\n")


if __name__ == "__main__":
    check(); write_inc()
