"""tyre against the arch: how deep the body reaches into the tyre at rest and at full bump, wheels straight and at full steer (30 deg). python arch.py Car..  + every indicator light: is something in front of it within 60 cm
Deep = cm from the tyre's outside; steered corners are where a tyre rubs first."""
from lib import *
import ground, re, race_drive as r
def cloud(T, n=1.5):
    out = [T.reshape(-1, 3)]
    for t in T:
        m = int(min(60, max(np.linalg.norm(t[1] - t[0]), np.linalg.norm(t[2] - t[0]), np.linalg.norm(t[2] - t[1])) // n + 1))
        if m > 1: a, b = np.meshgrid(np.arange(m + 1) / m, np.arange(m + 1) / m); q = a + b <= 1; out.append(t[0] + a[q][:, None] * (t[1] - t[0]) + b[q][:, None] * (t[2] - t[0]))
    return np.concatenate(out)
def ray(T, o, d):
    a, e1, e2 = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; h = np.cross(d, e2); D = (e1 * h).sum(1); D[abs(D) < 1e-9] = 1e-9; s = o - a; u = (s * h).sum(1) / D; q = np.cross(s, e1); v = q @ d / D; t = (e2 * q).sum(1) / D
    t = t[(u >= 0) & (v >= 0) & (u + v <= 1) & (t > .5)]; return t.min() if len(t) else 999.
bad = 0
if __name__ != "__main__": CARS = []
for c, e in CARS:
    T, S, W = load(c, e); L = {}
    for m in e["modifications"]:
        for o in m.get("ops") or []:
            s = " ".join(map(str, o)).split("--name ")[-1] if o[0] == "vehicle-clone-component" else " ".join(map(str, o)); q = re.search(r"(BlinkerLight_0\d|TurnLight_\w+)", s)
            if not q: continue
            w = L.setdefault(q[1], {})
            if o[0] == "remove-scs-node": w["gone"] = 1
            if (a := re.search(r"RelativeLocation=([-\d.:]+)", s) or re.search(r"--loc ([-\d.,]+)", s)): w["at"] = np.array([float(x) for x in re.split("[:,]", a[1])])
            if (a := re.search(r"RelativeRotation=([-\d.:]+)", s)): w["rot"] = [float(x) for x in a[1].split(":")]
    for n, w in sorted(L.items()):
        if "at" not in w or w.get("gone"): continue
        p, y = np.radians(w.get("rot", [0, 0 if w["at"][0] > 0 else 180])[:2]); d = np.array([np.cos(p) * np.cos(y), np.cos(p) * np.sin(y), np.sin(p)]); t = ray(T, w["at"], d)
        if t < 60: print(f"LIGHT {c} {n} at {w['at']} blocked after {t:.0f} cm"); bad += 1
    if c not in sys.argv[1:]: continue
    i = k.info(c); w = ground.wheels(e); ax, _, sh = k.race_springs(c, i)
    for n, key in ((0, "wheel_fl"), (2, "wheel_rl")):
        x, y, z, D, B = i["wheels"][key][:5]; ln, K = ax[n // 2][3], ax[n // 2][0]
        for tag, adj in (("before", 0), ("now", cf.HEIGHTS[c][n // 2])):
            rest = ln - r.SUSP[c]["mass"] * (sh if n == 0 else 1 - sh) / 2 * r.G / K + adj; z0 = w[n]["at"][2] - rest; near = T[(abs(T - [x, y, z]).min(1) < [D, D, D]).all(1)]; P_ = cloud(near); out = []
            for up in (0, 4, 8):
                for st in ((0, 15, 30, -30) if n == 0 else (0,)):
                    a = np.radians(st); q = P_ - [x, y, z0 + up]; X = q[:, 0] * np.cos(a) + q[:, 1] * np.sin(a); Y = -q[:, 0] * np.sin(a) + q[:, 1] * np.cos(a); R_ = np.hypot(X, q[:, 2])
                    m = (abs(Y) < B / 2 - 1) & (R_ > D * .3); dep = np.minimum(D / 2 - R_[m], B / 2 - abs(Y[m])); out.append(f"{max(0, dep.max()) if m.any() else 0:.1f}")
            print(f"{c:12s} {key} {tag:6s} adj {adj:+} deep at rest/+4/+8 x steer {'0,15,30,-30' if n == 0 else '0'}: {' '.join(out)}")
if __name__ == "__main__": print("lights blocked:", bad)
