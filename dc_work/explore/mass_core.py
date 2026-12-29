"""mass_core.py: where a standing body fits on a 10 cm grid (0.78 m wide from 0.7 to 1.8 m over the floor, 1.72 m of air), and which of those places hang together by steps of up to 0.46 m"""
import numpy as np; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
DISK = [(a, b) for a in range(-4, 5) for b in range(-4, 5) if a * a + b * b <= 16]   # nothing within 0.4 m: a gap reads as at least 0.9 m
def standing(g):   # -> the floor cells (their top is z + 1), the number of the connected part each is in
    X, Y, Z = g.shape; fat = np.zeros((X + 8, Y + 8, Z), bool)
    for a, b in DISK: fat[4 + a:4 + a + X, 4 + b:4 + b + Y] |= g
    fat = fat[4:-4, 4:-4]; top = g[:, :, :Z - 20] & ~g[:, :, 1:Z - 19]
    for k in range(2, 18): top &= ~g[:, :, k:Z - 20 + k]
    for k in range(7, 18): top &= ~fat[:, :, k:Z - 20 + k]
    I = np.argwhere(top); key = (I[:, 0].astype(np.int64) * 4096 + I[:, 1]) * 4096 + I[:, 2]; E = []   # (argwhere is in that order already)
    for a, b in ((1, 0), (0, 1)):
        for dz in range(-4, 5): t = key + ((a * 4096 + b) * 4096 + dz); j = np.minimum(np.searchsorted(key, t), len(key) - 1); m = key[j] == t; E.append(np.c_[np.where(m)[0], j[m]])
    E = np.concatenate(E); return I, connected_components(coo_matrix((np.ones(len(E), np.int8), (E[:, 0], E[:, 1])), shape=(len(I),) * 2), directed=False)[1]
def swimming(g, top):   # -> the parts of the water (below cell `top`) a swimmer hangs in: 0.8 m wide, 1.1 m high; 0 = none
    from scipy.ndimage import label
    X, Y, _ = g.shape; g = g[:, :, :top + 11] if top + 11 < g.shape[2] else np.pad(g, ((0, 0), (0, 0), (0, max(0, top + 11 - g.shape[2])))); fat = np.zeros((X + 8, Y + 8, top + 11), bool)
    for a, b in DISK: fat[4 + a:4 + a + X, 4 + b:4 + b + Y] |= g
    free = ~fat[4:-4, 4:-4, :top]
    for k in range(1, 11): free &= ~fat[4:-4, 4:-4, k:top + k]
    return label(free)[0]
if __name__ == "__main__":   # a room, a door 0.9 m wide passes, one of 0.7 m does not; 1.7 m of air is not enough, a step of 0.5 m is too high
    def test(w=9, air=30, step=0):
        g = np.zeros((80, 40, 60), bool); g[:, :, 2] = True; g[40:, :, :3 + step] = True; g[39:41, :, 3:40] = True; g[39:41, 15:15 + w, 3 + step:3 + step + air] = False; I, l = standing(g); f = I[:, 2] < 12; a, b = set(l[f & (I[:, 0] < 30)]), set(l[f & (I[:, 0] > 50)]); return bool(a & b)
    assert test() and not test(7) and not test(air=16) and test(step=4) and not test(step=6); print("ok")
