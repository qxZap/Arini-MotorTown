#!/usr/bin/env python3
"""Can a car's factory tyres tip it over (28 Dec 2026, sport and track tyres)?   python tyres.py old.json new.json   -> old tyre, new tyre, and the grip at which it tips

On level ground, rigid body: sideways at half track / centre height, over the back wheels under power at (centre to rear axle) / height, over the front ones
under braking at (front axle to centre) / height. The tyre's friction has to stay under all three. Not covered: bumps, kerbs, slopes, jacking springs, downforce."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..")); sys.path[:0] = [HERE, ROOT]
import check_hulls, ground, kit_cars as k, race_drive
MU = {"BasicTire_65": 1.1, "BasicTire_45": 1.1, "PerformanceTire_46": 1.15, "Offroad": 1.4, "PerformanceTire_15": 1.8, "PerformanceTire_25": 1.5, "DragTire": 2.5, None: 1.1}      # the higher of static, sliding and off-road, from the tyre assets
check_hulls.JOB.setdefault("Biceps", None)
A, B = ({e["new_id"]: (car, row, e) for car, row, e in check_hulls.rows(json.load(open(p, encoding="utf-8")))} for p in sys.argv[1:3]); bad = []
print(f"{'car':15}{'old tyre':20}{'new tyre':20} grip   tips sideways / power / brakes   centre cm")
for i, (car, row, e) in B.items():
    if car == "PaddockHauler": continue
    w = [q for q in ground.wheels(e).values() if "at" in q]; x = [q["at"][0] for q in w]; c = json.load(open(os.path.join(k.KIT, f"{k.frame_of(car)}_{k.preset_of(car)}", "hull.json")))["centroid"]
    com = next((list(map(float, o[o.index("--com") + 1].split(":"))) for m in e["modifications"] if m["type"] == "injector_ops" for o in m["ops"] if o[0] == "set-body-mass"), (45, 0, -34))      # 45:0:-34 = Stinger's own
    X, Z = c[0] * 100 + com[0], c[2] * 100 + com[2]; h = float(Z - check_hulls.plane(e)(X)); t = min(abs(q["at"][1]) for q in w); lim = t / h, (X - min(x)) / h, (max(x) - X) / h
    old, new = A[i][1].get("Tire0") if i in A else None, row.get("Tire0"); mu = MU[new]; ok = mu * 1.05 < min(lim); bad += [car] * (new != old and not ok)
    print(f"{car:15}{str(old):20}{str(new):20}{mu:5.2f}   {lim[0]:.1f} / {lim[1]:.1f} / {lim[2]:.1f}   {h:5.0f}{'' if ok else '   <--'}")
assert not bad, bad
