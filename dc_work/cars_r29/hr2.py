"""python hr2.py dir car... : holes as (view, cm2, entry point on the car's skin seen from the camera, exit). skin = body fbx + parts by raster of its bbox"""
import sys, json, numpy as np; from holes_read import *
J = {n: (F, i) for n, F, i in json.load(open("hj.json"))}
for n in sys.argv[2:]:
    i = json.load(open(J[n][1])); lo, hi = np.array(i["body_min"][:3], float), np.array(i["body_max"][:3], float); s = spots(f"{sys.argv[1]}/{n}.npz"); print("==", n, len(s))
    for el, az, a, cm, p, d in s:
        with np.errstate(divide="ignore"): t = np.sort(np.stack([(lo - p) / d, (hi - p) / d]), 0); t0, t1 = t[0].max(), t[1].min()
        A, B = p + d * t1, p + d * t0; print(f" el{el} az{az} {cm}cm2 in {A.round().astype(int).tolist()} out {B.round().astype(int).tolist()}")
