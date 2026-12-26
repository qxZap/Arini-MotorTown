"""hook_ring.py (25 Dec 2026, crane7): the net crane's new end gear, SM_BT_NetHookRing.

The user: "from the last arm's tip ONE rope goes down to a ring/block, the hook hangs from it, and the two net lines extend
from that point". So, top to bottom, in the gear's own frame (UE metres, -Z down, origin = where the whip enters it):
  a swivel eye the whip is spliced into (its bar's top at the origin), a swivel barrel, the MASTER RING (the YZ plane, so
  it faces fore-aft) with two thimbles on its lower sides -- the two net lines' eyes, EYE_Y / EYE_Z (fishing.hpp kGeoNew) --
  and, linked through the ring's bottom bar, a short link, a swivel and the forged hook; its throat (where the bundle and
  the catch sack hang) is THROAT under the origin (fishing.hpp kGeoNew.throat - at).
Every piece is a closed solid (fish_models.Part.finish asserts it). The same numbers are in fishing.hpp kGeoNew and in
hook_check.py, which fails if they drift apart.

    blender -b --python dc_work/fishing/hook_ring.py -- <fbx dir>      exports SM_BT_NetHookRing.fbx (fish_export's way)
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fish_models as fm

U = fm.U
EYE_TOP_R, EYE_TOP_BAR = 0.045, 0.012           # the swivel eye the whip enters (XZ plane), its bar's top at z 0
RING_C, RING_R, RING_BAR = -0.22, 0.10, 0.02    # the master ring (YZ plane)
EYE_ANG = 40.0                                  # deg below the horizontal: where the net lines leave the ring
EYE_Y = RING_R * math.cos(math.radians(EYE_ANG))            # 0.0766
EYE_Z = RING_C - RING_R * math.sin(math.radians(EYE_ANG))   # -0.2843: fishing.hpp kGeoNew.eyeZ = 28.43 cm
BEND_C, BEND_R = -0.66, 0.08                    # the hook's bend: its lowest centreline point is the throat
THROAT = BEND_C - BEND_R                        # -0.74: fishing.hpp kGeoNew.throat - kGeoNew.at = 74 cm


def hook_ring():
    p = fm.Part("SM_BT_NetHookRing")
    ring = lambda cx, cy, cz, r, bar, plane, m, seg=24, bseg=8: p.sweep(
        [U(cx + (r * math.cos(2 * math.pi * k / seg) if plane == "XZ" else 0),
           cy + (r * math.cos(2 * math.pi * k / seg) if plane == "YZ" else 0),
           cz + r * math.sin(2 * math.pi * k / seg)) for k in range(seg)], bar, m, seg=bseg, closed=True)
    ring(0, 0, -EYE_TOP_R, EYE_TOP_R, EYE_TOP_BAR, "XZ", "Steel")                       # the whip's eye
    p.cyl(U(0, 0, -0.080), U(0, 0, -0.128), 0.026, "Steel", seg=12)                    # swivel barrel (into the eye and the ring's top bar)
    p.cyl(U(0, 0, -0.098), U(0, 0, -0.106), 0.036, "Steel", seg=12)                    # its collar
    ring(0, 0, RING_C, RING_R, RING_BAR, "YZ", "Paint", seg=32, bseg=10)               # the master ring
    for s in (-1, 1):                                                                   # the net lines' thimbles, round the ring's bar
        a = math.radians(EYE_ANG)
        cy, cz = s * EYE_Y, EYE_Z
        # a thimble: a short fat collar round the bar, along its tangent there (s sin a, cos a), centred on the eye point
        p.cyl(U(0, cy - 0.022 * math.sin(a) * s, cz - 0.022 * math.cos(a)), U(0, cy + 0.022 * math.sin(a) * s, cz + 0.022 * math.cos(a)),
              RING_BAR + 0.008, "Steel", seg=12)
    link_c, link_r, link_bar = RING_C - RING_R - 0.032, 0.035, 0.011                  # a link through the ring's bottom bar (XZ plane)
    ring(0, 0, link_c, link_r, link_bar, "XZ", "Steel")
    p.cyl(U(0, 0, link_c - link_r + 0.005), U(0, 0, -0.455), 0.026, "Steel", seg=12)   # swivel
    p.cyl(U(0, 0, -0.425), U(0, 0, -0.445), 0.042, "Steel", seg=12)                    # its collar
    p.box(U(-0.035, 0, -0.457), (0.14, 0.064, 0.034), "Steel")                        # crosshead: swivel -> the offset shank
    p.cyl(U(-BEND_R, 0, -0.45), U(-BEND_R, 0, BEND_C + 0.005), 0.03, "Steel", seg=10)  # hook shank, the throat on the load line
    angs = list(range(180, 421, 10))
    pts = [(BEND_R * math.cos(math.radians(a_)), BEND_C + BEND_R * math.sin(math.radians(a_))) for a_ in angs]
    p.sweep([U(-BEND_R, 0, BEND_C + 0.01)] + [U(x, 0, z) for x, z in pts[1:]],
            [0.032] + [0.032 - 0.018 * k / (len(pts) - 1) for k in range(1, len(pts))], "Steel", seg=12)   # the forged bend
    return p


if __name__ == "__main__":
    import bpy
    # fish_export takes its output folder from sys.argv[-1] when it is imported
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import fish_export as fe
    o = hook_ring().finish()
    if not o.data.color_attributes: fe.bake_colours(o)
    fe.uv_all(o)
    fe.export([o], o.name)
    print("HOOKRING", o.name, fm.stats(o), "eye", round(EYE_Y, 4), round(EYE_Z, 4), "throat", THROAT)
