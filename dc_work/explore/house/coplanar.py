"""coplanar.py: faces of two different pieces that lie in one plane, look the same way and overlap (they would flicker).   python coplanar.py <npz...>"""
import sys, numpy as np; from scipy.spatial import cKDTree; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
def check(files, show=25): return faces([(np.load(f)["v"], np.load(f)["t"]) for f in files], .003, [f[-14:-4] for f in files], show)
def faces(M, tol, names=None, show=0):   # M = [(v, t)]; -> [(pairs, area cm2, where, which way, mesh, mesh)]
    P, N, C, F, o = [], [], [], [], 0
    for fi, (v, t) in enumerate(M):
        _, w = np.unique(np.round(v, 4), axis=0, return_inverse=True); w = w.ravel(); n = len(v)
        # one piece = a run of triangles joined by shared vertices, split where consecutive triangles do not touch (two boxes may share corners)
        cut = np.r_[0, np.cumsum(~(t[1:, :, None] == t[:-1, None, :]).any((1, 2)))]; g = np.array([0]); cc = connected_components(coo_matrix((np.ones(3 * len(t)), (t.ravel(), t[:, [1, 2, 0]].ravel())), (n, n)))[1][t[:, 0]]
        for k in range(0, len(t), 3000):
            q = v[t[k:k + 3000]]; nn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); a = np.linalg.norm(nn, axis=1); ok = a > 1e-5; q, nn, a, c = q[ok], nn[ok] / a[ok, None], a[ok] / 2, cc[k:k + 3000][ok]
            m = np.minimum(400, np.ceil(a / .0009)).astype(int); i = np.repeat(np.arange(len(q)), m); r = np.random.default_rng(1).uniform(size=(len(i), 2)); s = np.sqrt(r[:, :1]); b = np.c_[1 - s, s * (1 - r[:, 1:]), s * r[:, 1:]]
            P.append(np.einsum("ij,ijk->ik", b, q[i])); N.append(nn[i]); C.append(c[i] + o); F.append(np.full(len(i), fi))
        o += n
    P, N, C, F = map(np.concatenate, (P, N, C, F)); T = cKDTree(P); pr = T.query_pairs(.012, output_type="ndarray"); a, b = pr.T; d = P[a] - P[b]
    ok = (C[a] != C[b]) & ((N[a] * N[b]).sum(1) > .9995) & (np.abs((d * N[a]).sum(1)) < tol); a, b = a[ok], b[ok]; k = np.c_[np.minimum(C[a], C[b]), np.maximum(C[a], C[b])]; u, i, n = np.unique(k, axis=0, return_index=True, return_counts=True); j = np.argsort(-n)
    op = (C[pr[:, 0]] != C[pr[:, 1]]) & ((N[pr[:, 0]] * N[pr[:, 1]]).sum(1) < -.9995) & (np.abs(((P[pr[:, 0]] - P[pr[:, 1]]) * N[pr[:, 0]]).sum(1)) < .004); hid = np.zeros(len(P), bool); hid[pr[op].ravel()] = True   # pressed against something: nobody sees it
    ok = ~(hid[a] | hid[b]); a, b, k = a[ok], b[ok], k[ok]; u, i, n = np.unique(k, axis=0, return_index=True, return_counts=True); j = np.argsort(-n)
    big = [q for q in j if n[q] >= 6]
    if names: print(len(big), "overlapping pairs"); [print(n[q], np.round(P[a[i[q]]], 2), np.round(N[a[i[q]]], 1), names[F[a[i[q]]]], names[F[b[i[q]]]]) for q in big[:show]]
    return [(int(n[q]), len(np.unique(np.floor(P[a[k_ == q]] / .02), axis=0)) * 4, np.round(P[a[i[q]]], 2), np.round(N[a[i[q]]], 1), int(F[a[i[q]]]), int(F[b[i[q]]])) for k_ in [np.unique(k, axis=0, return_inverse=True)[1].ravel()] for q in big]
if __name__ == "__main__": check(sys.argv[1:])
