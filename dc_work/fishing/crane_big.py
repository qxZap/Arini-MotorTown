"""crane_big.py (23 Dec 2026 c): the Big Trawler Net Crane's OWN arm meshes -- the user: "the small and the big crane still
show the same mesh, only the texture differs; they have different sizes and shapes".

Same kinematics as the small crane (fish_models: SLEW_Z, HINGE, L1-L3, HOOK_Y, the tip sheave and the gauge needle's axis,
so fishing.hpp and sim_plugin.py pose it unchanged), a heavier build: wider box sections in planes further apart, stiffener
bands, (24 Dec: the per-section rams are gone, fishing.hpp draws one per joint), a pedestal with four gussets and a wider slew ring, the gauge on a longer bracket.
The blueprint (fish_bp.py ARM_BIG) scales its Base component x2.5, so the shop shows it big; fishing.hpp reads that scale.

Used by fish_export.py (exports SM_BT_NetCrane*Big) and by crane_check.py with CC_BIG=1 (patch(fm) swaps these in).
Every piece a closed solid (fish_models.Part.finish asserts it).
"""
import math
from mathutils import Matrix

W = (0.19, 0.16, 0.13)            # section widths across (small: 0.16 / 0.14 / 0.12)
Y = (0.0, 0.22, 0.40)             # section planes (small: 0 / 0.20 / 0.38): they still fold flat beside each other, and the x4 net
                                  # bundle on the hook (HOOK_Y) keeps its clearance from S3
PIN_MAIN = 0.07
GAUGE_C = (0.0, -0.42, 0.75)      # the dial on a longer bracket off the thicker column (BP "Gauge" at 0,-42,75)
COL_R = 0.2


def patch(fm):
    """Turn fish_models into the big crane (crane_check CC_BIG=1): its pieces, its section planes, its gauge position."""
    fm.W1, fm.W2, fm.W3 = W
    fm.Y1, fm.Y2, fm.Y3 = Y
    fm.PIN_MAIN = PIN_MAIN
    fm.PIN1, fm.PIN2 = W[0] * 0.4, W[1] * 0.4
    fm.GAUGE_C = GAUGE_C
    b = build_fns(fm)
    fm.crane_base, fm.crane_slew, fm.crane_s1, fm.crane_s2, fm.crane_s3 = b
    return fm


def build_fns(fm):
    U = fm.U

    def base():
        p = fm.Part("SM_BT_NetCraneBaseBig")
        p.box(U(0, 0, 0.03), (0.45, 0.9, 0.06), "Paint")                       # same footprint as the small one: it fits the same decks
        for y in (-0.33, 0.33):
            p.box(U(0.235, y, -0.10), (0.03, 0.14, 0.26), "Paint")
            for x in (-0.16, 0.16):
                p.cyl(U(x, y, 0.05), U(x, y, 0.09), 0.032, "Steel", seg=6)
        p.cyl(U(0, 0, 0.045), U(0, 0, 0.955), COL_R, "Paint", seg=20)         # heavier column
        p.cyl(U(0, 0, 0.05), U(0, 0, 0.17), COL_R + 0.05, "Paint", seg=20)    # pedestal collar (its top 12 cm up)
        for k in range(4):                                                   # four gussets column -> plate
            a = math.radians(45 + 90 * k)
            c, s = math.cos(a), math.sin(a)
            p.box(U(c * (COL_R + 0.06), s * (COL_R + 0.06), 0.30), (0.16, 0.024, 0.49), "Paint",
                  rot=Matrix.Rotation(-a, 4, "Z"))
        for z in (0.42, 0.72):
            p.cyl(U(0, 0, z), U(0, 0, z + 0.035), COL_R + 0.025, "Steel", seg=28)
        p.cyl(U(0, 0, 0.935), U(0, 0, fm.SLEW_Z - 0.005), 0.30, "Steel", seg=24)   # wide slew ring, fixed half
        p.box(U(-0.26, 0, 0.55), (0.14, 0.26, 0.30), "Steel")                 # valve block, sunk 1 cm into the column
        # crane2 round 3: no hoses up the column (the user: no straight cables near the arm)
        y0, y1 = -(COL_R - 0.01), GAUGE_C[1] + fm.GAUGE_R - 0.01                 # bracket: 1 cm into the column and the dial plate
        p.box(U(0, (y0 + y1) / 2, 0.75), (0.016, y0 - y1, 0.07), "Steel")
        fm.gauge_dial(p, GAUGE_C)
        return p

    def slew():
        p = fm.Part("SM_BT_NetCraneSlewBig")
        p.cyl(U(0, 0, 0.0), U(0, 0, 0.07), 0.32, "Steel", seg=24)
        for y in (-0.185, 0.185):
            p.box(U(0, y, 0.165), (0.38, 0.06, 0.30), "Paint")                 # hinge cheeks, clear of S1's eye (+-0.13)
        p.cyl(U(0, -0.235, fm.HINGE - fm.SLEW_Z), U(0, 0.235, fm.HINGE - fm.SLEW_Z), PIN_MAIN, "Steel", seg=16)
        for y in (-0.235, 0.235):
            d = 1 if y > 0 else -1                                              # retaining caps, 4 mm over the pin's end
            p.cyl(U(0, y - 0.004 * d, fm.HINGE - fm.SLEW_Z), U(0, y + 0.016 * d, fm.HINGE - fm.SLEW_Z), PIN_MAIN + 0.02, "Steel", seg=12)
        p.box(U(-0.24, 0, 0.13), (0.20, 0.26, 0.15), "Steel")                  # slew motor
        p.box(U(0.21, 0, 0.12), (0.10, 0.22, 0.12), "Steel")                   # counter block
        return p

    def section(name, L, y, w, sign, heel_pin_r, end=None, tip=False):
        p = fm.Part(name)
        z = lambda t: sign * t
        r_in, r_out = fm.eye_dims(w, heel_pin_r)
        z0 = r_in + 0.012
        p.box(U(0, y, z((z0 + L - 0.03) / 2)), (w + 0.03, w, L - 0.03 - z0), "Paint")
        p.tube(U(0, y - w / 2 - 0.02, 0), U(0, y + w / 2 + 0.02, 0), r_out, r_in, "Paint", seg=20)
        hx = (w + 0.03) / 2
        for t in [L * k for k in (0.35, 0.55, 0.75)]:                           # stiffener bands round the box
            if t > z0 + 0.05 and t < L - 0.1:
                p.box(U(0, y, z(t)), (w + 0.05, w + 0.016, 0.035), "Steel")
        if tip:
            p.box(U(0, y, z(L + 0.055)), (0.22, 0.18, 0.18), "Steel")
            p.box(U(0, (y + fm.HOOK_Y) / 2 + 0.03, z(L + 0.05)), (0.13, fm.HOOK_Y - y + 0.10, 0.11), "Paint")
            p.cyl(U(0, fm.HOOK_Y - 0.05, z(L + 0.05)), U(0, fm.HOOK_Y + 0.05, z(L + 0.05)), 0.11, "Rubber", seg=20)
        else:
            pr, reach = end
            p.cyl(U(0, y - w / 2 - 0.02, z(L)), U(0, reach, z(L)), pr, "Steel", seg=16)
            p.cyl(U(0, reach - 0.012, z(L)), U(0, reach + 0.004, z(L)), pr + 0.012, "Steel", seg=12)
        # 24 Dec 2026: the twin rams on each section bridged no joint -- gone; fishing.hpp draws a ram per joint (ram_check.py)
        return p

    pin1, pin2 = W[0] * 0.4, W[1] * 0.4
    s1 = lambda: section("SM_BT_NetCraneS1Big", fm.L1, Y[0], W[0], +1, PIN_MAIN, end=(pin1, Y[1] + W[1] / 2 + 0.04))
    s2 = lambda: section("SM_BT_NetCraneS2Big", fm.L2, Y[1], W[1], -1, pin1, end=(pin2, Y[2] + W[2] / 2 + 0.04))
    s3 = lambda: section("SM_BT_NetCraneS3Big", fm.L3, Y[2], W[2], +1, pin2, tip=True)
    return base, slew, s1, s2, s3


def parts(fm):
    """The five finished Big meshes (fish_export.py), without touching fish_models' own state."""
    return [f().finish() for f in build_fns(fm)]
