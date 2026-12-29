"""29 Dec 2026 review: shared bits. kitdir(car), load(car) -> triangles (UE cm) + slots of body and the parts fitted from the factory"""
import sys, os, json, glob, numpy as np
R = "D:/MTLiveMap/"; sys.path[:0] = [R, R + "dc_work/cars_hood", R + "vehicle_mod"]; os.chdir(R)
import kit_cars as k, car_fixes as cf
from fbx import tris
CFG = json.load(open(R + "vehicles_boats_0721.json", encoding="utf-8")); KEY = {c["new_id"]: n for n, c in k.CARS.items()} | k.KEPT_SOCKETS
CARS = [(KEY[e["new_id"]], e) for e in CFG["vehicles"] if KEY.get(e["new_id"])]
def kitdir(car): return f"{k.KIT}/{k.frame_of(car)}_{k.preset_of(car)}/"
def parts(e):
    p = {}
    for m in e["modifications"]:
        if m["type"] == "row_parts": p |= m["parts"]
    return p
def load(car, e, only_body=False):
    d = kitdir(car); b = f"{k.frame_of(car)}_{k.preset_of(car)}"; F = [f"{d}SM_{b}_Body.fbx"]
    if not only_body: F += [f for v in parts(e).values() if isinstance(v, str) and v.startswith(car + "_") for f in [f"{d}parts/SM_{b}_{v[len(car) + 1:]}.fbx"] if os.path.exists(f)]
    T, S, W = [], [], []
    for f in F:
        t, s = tris(f, slots=True); T.append(t); S.append(s); W.append(np.full(len(s), os.path.basename(f)[len(b) + 4:-4]))
    return np.concatenate(T), np.concatenate(S), np.concatenate(W)
