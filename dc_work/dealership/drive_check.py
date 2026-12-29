"""29 Dec 2026: street surface + forecourt mesh round both dealers, before (.bak_2026-12-29_drives / out_bak_2026-12-29) and now:
heights along the ways in, a map of them, and a picture. blender -b -P drive_check.py -- dump   then   python drive_check.py"""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); MET = os.path.join(os.path.dirname(HERE), "metropolis"); TMP = os.path.join(HERE, "out")
if "dump" in sys.argv:
    import bpy
    for n, d in (("old", "out_bak_2026-12-29"), ("new", "out")):
        for i in ("EU", "US"):
            bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=os.path.join(HERE, d, i, f"SM_DLR_{i}_Lot.fbx")); P, C = [], []
            for o in bpy.data.objects:
                if o.type != "MESH": continue
                me = o.data; me.calc_loop_triangles(); v = np.array([tuple(o.matrix_world @ q.co) for q in me.vertices]); t = np.array([q.vertices[:] for q in me.loop_triangles]); P.append(v[t]); C += [me.materials[q.material_index].name for q in me.loop_triangles]
            P = np.concatenate(P); P[..., 1] *= -1; np.savez_compressed(os.path.join(TMP, f"lot_{i}_{n}.npz"), P=P, C=np.array(C)); print("DUMP", i, n, P.shape, P.reshape(-1, 3).min(0), P.reshape(-1, 3).max(0))
    sys.exit()
CZ = 5.06; L = json.load(open(os.path.join(MET, "layout.json")))
def street(S, f):
    z = np.load(os.path.join(MET, f)); Q = math.radians(S["yaw"]); cu, cv = S["corner_uv"]; lot = np.array(L["parking"][S["lot"]]["poly"]); lo, hi = lot.min(0) - 25, lot.max(0) + 25; P, K = [], []
    for k in z.files:
        if k[0] != "V": continue
        T = z[k][z["T" + k[1:]]]; m = (T[..., 0].max(1) > lo[0]) & (T[..., 0].min(1) < hi[0]) & (T[..., 1].max(1) > lo[1]) & (T[..., 1].min(1) < hi[1]) & (T[..., 2].max(1) > 4.7); P.append(T[m]); K.append(z["C" + k[1:]][m])
    P, K = np.concatenate(P).astype(float), np.concatenate(K); a, b = P[..., 0] - cu, P[..., 1] - cv; return np.stack([a * math.cos(Q) + b * math.sin(Q) - S["offset"][0], -a * math.sin(Q) + b * math.cos(Q) - S["offset"][1], P[..., 2] - CZ], -1), K
def top(T, x, d, lim=1.0):
    s = T[(T[..., 0].min(1) <= x) & (T[..., 0].max(1) >= x) & (T[..., 1].min(1) <= d) & (T[..., 1].max(1) >= d)]
    if not len(s): return -9.
    a, b, c = s[:, 0], s[:, 1], s[:, 2]; ar = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]); g = abs(ar) > 1e-9; ar = np.where(g, ar, 1); w = ((x - a[:, 0]) * (c[:, 1] - a[:, 1]) - (d - a[:, 1]) * (c[:, 0] - a[:, 0])) / ar; v = ((b[:, 0] - a[:, 0]) * (d - a[:, 1]) - (b[:, 1] - a[:, 1]) * (x - a[:, 0])) / ar
    h = np.where(g & (w >= -1e-7) & (v >= -1e-7) & (w + v <= 1 + 1e-7), a[:, 2] + w * (b[:, 2] - a[:, 2]) + v * (c[:, 2] - a[:, 2]), -9.); h = h[h < lim]; return h.max() if len(h) else -9.
if __name__ == "__main__":
    CF = {i: json.load(open(os.path.join(HERE, f), encoding="utf8"))["site"] for i, f in (("EU", "dealership_bays_eu.json"), ("US", "dealership_bays.json"))}
    W = {}                                                      # triangles in the building frame, metres over the asphalt
    for i, S in CF.items():
        for n, f in (("old", "surface_mesh.npz.bak_2026-12-29_drives"), ("new", "surface_mesh.npz")):
            P, K = street(S, f); z = np.load(os.path.join(TMP, f"lot_{i}_{n}.npz")); q = z["P"].copy(); q[..., 2] += (S["ground_z"] - 312.0) / 100; W[i, n] = (P, K, q, z["C"])
    def line(i, n, a, b, st=.005):
        a, b = np.array(a, float), np.array(b, float); m = int(np.linalg.norm(b - a) / st); P, _, q, _ = W[i, n]; T = np.concatenate([P, q]); lo, hi = np.minimum(a, b) - .1, np.maximum(a, b) + .1; T = T[(T[..., 0].max(1) > lo[0]) & (T[..., 0].min(1) < hi[0]) & (T[..., 1].max(1) > lo[1]) & (T[..., 1].min(1) < hi[1])]
        return np.arange(m) * st, np.array([top(T, *(a + (b - a) * k / m), lim=.5) for k in range(m)])
    WAYS = [("EU", "the drive, middle", (99, 17), (80, 17)), ("EU", "the drive, near its side", (99, 14.2), (80, 14.2)), ("EU", "the drive, other side", (99, 19.6), (80, 19.6)), ("EU", "over the front pavement", (57, -41), (57, -24)),
            ("US", "the drive, middle", (-32, 26.9), (0, 26.9)), ("US", "the drive, side with the kerb", (-32, 24.2), (0, 24.2)), ("US", "the drive, other side", (-32, 29.8), (0, 29.8)), ("US", "over the front pavement", (27.5, -39), (27.5, -22)), ("US", "over the right pavement", (92, 5), (74, 5))]
    R = []
    for i, t, a, b in WAYS:
        r = [i, t]
        for n in ("old", "new"):
            s, h = line(i, n, a, b); st = abs(np.diff(h)).max() * 100; k = 60; sl = abs(h[k:] - h[:-k]).max() / (k * .005) * 100; r += [s, h, st, sl]
        R.append(r); print(f"{i} {t:32s} biggest step {r[4]:.1f} -> {r[8]:.1f} cm, steepest over 30 cm {r[5]:.0f} -> {r[9]:.0f} %")
        if "drive" in t: assert r[8] < 1.2 and r[9] < 4.5, r[1]
    import pickle; pickle.dump((R, {k: v for k, v in W.items()}, CF), open(os.path.join(TMP, "drive_check.pkl"), "wb"))
