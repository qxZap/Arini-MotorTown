"""ram_check.py (24 Dec 2026): the joint rams fishing.hpp draws (kRam / kRamR), checked against the crane geometry.

    python dc_work/fishing/ram_check.py

The plugin poses the arm by lerp(P_FOLD, P_TRAWL, armK) and section i's relative pitch = -th_i (fish_models.joint_angles,
PitchSign -1). Each ram lies in a plane beside the boxes it joins, so only the hinge's pin / eye can meet it: the check
asserts (1) the ram plane +- the barrel radius sits in the free gap between the two boxes (or outside the slew cheek and
the main pin's cap), (2) every lug point lies on its box's face, (3) in the FOLD and TRAWL poses the ram keeps clear of the
hinge by the eye radius + barrel radius. Mid-sweep passes are printed, not failed (joint 2 sweeps 225 deg).
Keep the numbers in step with fishing.hpp kRam / kRamR.
"""
import math

L1, L2, L3 = 2.2, 2.0, 1.6          # fish_models L1..L3 (it imports bpy, so not imported here)


def joint_angles(phi):              # = fish_models.joint_angles
    a2 = phi[1] + 180.0
    return phi[0], a2 - phi[0], phi[2] - a2

# fishing.hpp kRam: plane[small, big], lower lug (x, z), upper lug (x, z), cm in each part's frame
KRAM = [((-23.5, -28.0), (-10, 12), (-3, 80)),
        ((10.5, 11.75), (-6, 140), (6, -60)),
        ((29.5, 31.75), (6, -120), (-6, 60))]
KRAMR = [(1.9, 1.0), (1.6, 0.85)]
HINGE_IN_LOWER = [(0, 25), (0, 220), (0, -200)]     # the joint's hinge in the lower part's frame (cm)
FOLD, TRAWL = (0, 180, 0), (-35, 285, -120)
GEOM = {0: dict(Y=(0.0, 0.20, 0.38), W=(0.16, 0.14, 0.12), dx=0.02, cheek=0.165, cap=0.206, pin=0.075),
        1: dict(Y=(0.0, 0.22, 0.40), W=(0.19, 0.16, 0.13), dx=0.03, cheek=0.215, cap=0.251, pin=0.09)}


def ths(k):
    phi = [a + (b - a) * k for a, b in zip(FOLD, TRAWL)]
    return list(joint_angles(phi))


def rot(P, x, z):
    c, s = math.cos(math.radians(P)), math.sin(math.radians(P))
    return x * c - z * s, x * s + z * c


def chord(j, k):
    """distance (cm) of the ram's segment from the hinge, and its length, at sweep k"""
    hx, hz = HINGE_IN_LOWER[j]
    (_, (ax, az), (bx, bz)) = KRAM[j]
    A = (ax - hx, az - hz)
    B = rot(-ths(k)[j], bx, bz)
    dx, dz = B[0] - A[0], B[1] - A[1]
    L = math.hypot(dx, dz)
    t = max(0.0, min(1.0, -(A[0] * dx + A[1] * dz) / (L * L)))
    return math.hypot(A[0] + dx * t, A[1] + dz * t), L


def main():
    for big, g in GEOM.items():
        Y, W, rb = g["Y"], g["W"], KRAMR[big][0] / 100
        box = [(Y[i] - W[i] / 2, Y[i] + W[i] / 2) for i in range(3)]
        eye = [max(W[i] * 0.62, 0.075) for i in range(3)]
        # (1) planes in free space
        y0 = KRAM[0][0][big] / 100
        assert y0 + rb < -max(g["cheek"], g["cap"]), ("joint 0 ram meets the cheek / main pin", big)
        for j in (1, 2):
            y = KRAM[j][0][big] / 100
            assert box[j - 1][1] < y - rb and y + rb < box[j][0], ("ram in no gap", big, j, y, box[j - 1], box[j])
        # (2) lugs on the box faces (|x| within the box, z along it)
        for j in range(3):
            (_, (ax, az), (bx, bz)) = KRAM[j]
            for i, x in ((j, bx), (j - 1, ax)):
                if i >= 0:
                    assert abs(x / 100) <= (W[i] + g["dx"]) / 2, ("lug off its box", big, j)
            assert 0 < bz / (1 if j != 1 else -1) and abs(bz) / 100 < [L1, L2, L3][j], ("upper lug off the section", big, j)
        # (3) clearance in the poses the player sees
        for j in range(3):
            need = (eye[j] + rb) * 100 if j else 0
            for name, k in (("fold", 0.0), ("trawl", 1.0)):
                c, L = chord(j, k)
                assert c >= need, ("ram through the hinge", big, j, name, c, need)
            sweep = [chord(j, i / 100) for i in range(101)]
            print(f"{'big' if big else 'small'} joint {j}: length {min(L for _, L in sweep):.0f}..{max(L for _, L in sweep):.0f} cm, "
                  f"hinge clearance fold {sweep[0][0]:.0f} / trawl {sweep[-1][0]:.0f} cm (need {need:.0f}), "
                  f"closest mid-sweep {min(c for c, _ in sweep):.0f} cm")
    print("RAMCHECK OK")


if __name__ == "__main__":
    main()
