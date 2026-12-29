"""new kit fbx against the live one: triangles per slot, hulls, and that every untouched triangle is still there (Blender drops faces that share all points)"""
from lib import *
from collections import Counter
for f in sorted(glob.glob(R + "dc_work/cars_r29/kit/*/*.fbx")):
    o = f.replace("cars_r29/kit", "cars_r29/live_before").replace("cars_r29\\kit", "cars_r29\\live_before"); (A, a), (B, b) = tris(o, slots=True), tris(f, slots=True)
    key = lambda T, s: Counter((tuple(np.round(t.mean(0), 1)), m) for t, m in zip(T, s)); ka, kb = key(A, a), key(B, b); ca, cb = Counter(a), Counter(b)
    h = lambda p: len(tris(p, hulls=True)) if b"UCX_" in open(p, "rb").read() else 0
    print(os.path.basename(f), len(A), "->", len(B), "gone", sum((ka - kb).values()), "new", sum((kb - ka).values()), "hulls", h(o), h(f), "slots same", set(ca) <= set(cb), {str(m): (ca[m], cb[m]) for m in cb if ca[m] != cb[m]})
