"""black faces: corners whose stored normal points away from the face (>75 deg off) on what the game shows. python normals.py"""
from lib import *
import fbx, struct
def corners(path):
    """(n,3,3) triangles, (n,3,3) their stored corner normals, slots"""
    b = open(path, "rb").read(); p, top = 27, []
    while True:
        q, p = fbx._node(b, p)
        if q is None: break
        top.append(q)
    root = (b"", [], top); obj = fbx._find(root, b"Objects")[0]; out = []
    for g in fbx._find(obj, b"Geometry"):
        if g[1][1].startswith(b"UCX"): continue
        V = fbx._find(g, b"Vertices")[0][1][0].reshape(-1, 3); I = fbx._find(g, b"PolygonVertexIndex")[0][1][0]
        L = fbx._find(g, b"LayerElementNormal")
        if not L: continue
        N = fbx._find(L[0], b"Normals")[0][1][0].reshape(-1, 3); q = fbx._find(L[0], b"NormalsIndex")
        if q: N = N[q[0][1][0]]
        if len(N) != len(I): continue
        M = fbx._find(g, b"LayerElementMaterial"); M = fbx._find(M[0], b"Materials")[0][1][0] if M else np.zeros(1, int)
        s = 0; T, NN, F = [], [], []
        for f, e in enumerate(np.nonzero(I < 0)[0]):
            ix = I[s:e + 1].copy(); ix[-1] = ~ix[-1]
            for j in range(1, len(ix) - 1): T.append(V[ix[[0, j, j + 1]]]); NN.append(N[[s, s + j, s + j + 1]]); F.append(M[f % len(M)])
            s = e + 1
        out.append((np.array(T), np.array(NN), np.array(F)))
    return out
if __name__ == "__main__":
    for c, e in CARS:
        d = kitdir(c); b = f"{k.frame_of(c)}_{k.preset_of(c)}"; R_ = []
        for f in [f"{d}SM_{b}_Body.fbx"] + sorted(glob.glob(d + "parts/*.fbx")) + glob.glob(d + "*_Tailgate.fbx"):
            for T, N, M in corners(f):
                g = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); a = np.linalg.norm(g, axis=1); ok = a > 1e-9
                u = g[ok] / a[ok, None]; cs = np.einsum("nij,nj->ni", N[ok], u) / np.maximum(np.linalg.norm(N[ok], axis=2), 1e-9)
                bad = (cs < .25).any(1); ar = a[ok] / 2
                if bad.any(): R_.append(f"{os.path.basename(f)[len(b) + 4:-4]} {bad.sum()} of {len(bad)} tris, area {ar[bad].sum() / ar.sum() * 100:.2f}%")
        print(f"{c:14s}", "; ".join(R_) or "ok", flush=True)
