"""zones.py: where each entrance is and what may stand in it. Boxes in the place's own frame, metres: (what, x0, x1, y0, y1, z0, z1, over)
over: None = z counts from the place's floor; a number t = from the ground there, the plane z = x * t; "own" = from the plant's own foot."""
import json, os, re, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(H + "/../../.."); PL = REPO + "/mt_loader/plugins/"
SIDE, OUT, SOFT, BODY = .7, 5., 1., 2.3          # clear beside the opening, the way in front, the soft edge round it, a standing body + air
def mines():
    """the slope at each pool door (work/pool/doors.json, same order-free: matched by spot = mineNN); porch.dims: the way in is x 0 .. XE, 2 x 1.85 m wide where the hill is cut"""
    r = {}
    for q in json.load(open(REPO + "/dc_work/explore/sites/work/pool/doors.json")):
        t = q["face"][1]; XF = float(np.clip(1.25 / t, 1.7, 2.7)); XE = 4.35 / t + .75
        r["mine%02d" % q["spot"]] = [("in the opening", -.75, XE, -1.85, 1.85, -.3, 4.1, None), ("front of the door", -.75, XF, -1.85 - SIDE, 1.85 + SIDE, 0., 4.1, None), ("the way in", -.75 - OUT, -.75, -1.85 - SIDE, 1.85 + SIDE, .08, BODY, t)]
    return r
def estates():
    r = {}; t = open(PL + "explore_estate.inc", encoding="utf-8").read(); M = re.findall(r"\{(-?\d+)\.f, \d+, \{([^}]*)\}, \{([^}]*)\}, \{([^}]*)\}\}", t); assert len(M) == 4
    for k, m in enumerate(M):
        w, f, g = [np.array([float(q.rstrip("f")) for q in s.split(",")]) / 100 for s in m[1:]]
        r[f"estate{k + 1}"] = [("in the stairs down", -2.7, 2.7, -2.7, 2.7, -4., 2.3, None), ("before the stairs", -2.7, 2.7, 2.7, 2.7 + OUT, 0., BODY, None), ("on the terrace", -20, 20, -11, 16, 0., 3., None),
                               ("the front steps", -1.8 - SIDE, 1.8 + SIDE, f[1] - 2.5, -11., .08, BODY, "own"), ("the garden gate", -2.2 - SIDE, 2.2 + SIDE, -30 - OUT, -30 + OUT, .08, BODY, "own"), ("the well", w[0] - 1.65 - SIDE, w[0] + 1.65 + SIDE, w[1] - 1.65 - SIDE, w[1] + 1.65 + SIDE, w[2] - 3., w[2] + 2.8, None)]
    return r
HOUSE = [("in the house", -8.2, 8.2, -5.7, 5.7, -.4, 9.8, None), ("the front steps", -1.7 - SIDE, 1.7 + SIDE, -9.2, -5.7, -.4, 5.4, None), ("the way in", -1.7 - SIDE, 1.7 + SIDE, -9.2 - OUT, -9.2, .08, BODY, "own")]
def tunnel(wall): return [("in the mouth", -1., 14., -4.5, 4.5, -.5, 5.5, None), ("the way in", -1. - OUT, -1., -4.5 - SIDE, 4.5 + SIDE, .08, 4.4, "own")]
def highland(s):
    foot = float(np.hypot(*(np.array(s["foot"]) - s["editor_m"][:2])))
    return [("on the pad", -16.5, 16.5, -16.5, 16.5, -.5, 5., None), ("the ramp", -foot, -16., -5.5, 5.5, .08, 4., "own"), ("the way in", -foot - OUT, -foot, -4., 4., .08, 4., "own")]
def all_():
    Z = {**mines(), **estates(), "house": HOUSE, **{f"tunnel{i}": tunnel(i == 4) for i in range(5)}}
    for k, s in json.load(open(REPO + "/dc_work/restaurants/highland_sites.json")).items():
        if "entrance_yaw" in s: Z["Highland_" + k] = highland(s)
    return Z
