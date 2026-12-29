"""python holes_read.py dir [car ...] : the see-through spots of holes.py's masks, joined over views: place (UE cm), cm2, views"""
import sys, glob, os, numpy as np
from scipy import ndimage as nd
S, H = 640, 427
def rot(q, v): w, u = q[0], np.array(q[1:]); return v + 2 * np.cross(u, np.cross(u, v) + w * v)
def spots(f, least=5):
    d = np.load(f); out = []
    for m, v in zip(d["M"], d["V"]):
        im = np.unpackbits(m)[:S * H].reshape(H, S); lb, n = nd.label(im, np.ones((3, 3))); edge = set(np.r_[lb[0], lb[-1], lb[:, 0], lb[:, -1]])
        for i, sl in enumerate(nd.find_objects(lb), 1):
            if i in edge: continue
            w = lb[sl] == i; a = w.sum()
            if a < least: continue
            y, x = nd.center_of_mass(w); y += sl[0].start; x += sl[1].start; L = v[9]; q = v[5:9]; p = v[2:5] + rot(q, np.array([(x - S / 2) / S * L, (y - H / 2) / S * L, 0])); t = rot(q, np.array([0, 0, 1.]))
            out.append((int(v[0]), int(v[1]), int(a), round(a * (L / S * 100) ** 2, 1), (p * [100, -100, 100]).round(), (t * [1, -1, 1]).round(3)))
    return out
if __name__ == "__main__":
    for f in sorted(glob.glob(sys.argv[1] + "/*.npz")):
        n = os.path.basename(f)[:-4]
        if sys.argv[2:] and n not in sys.argv[2:]: continue
        s = spots(f); print(n, len(s))
        if sys.argv[2:]:
            for q in s: print("  ", *q)
