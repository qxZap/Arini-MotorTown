"""ride height of every car: how far the wheel sits above (+) its modelled place in the arch at rest, arch gap left over the tyre, bump room, belly clearance. python ride.py [config]"""
from lib import *
import ground, race_drive as r
if len(sys.argv) > 1: CARS[:] = [(KEY[e["new_id"]], e) for e in json.load(open(sys.argv[1], encoding="utf-8"))["vehicles"] if KEY.get(e["new_id"])]
for c, e in CARS:
    if c not in r.SUSP: continue
    i = k.info(c); a = json.load(open(kitdir(c) + "arch.json")) if os.path.exists(kitdir(c) + "arch.json") else {}
    W = ground.wheels(e); L = {}
    for m in e["modifications"]:
        for o in m.get("ops") or []:
            if o[0] == "set-component-props" and o[2][:5] == "Wheel" and o[2][5] in "02" and "--float" in o: L.setdefault(o[2][5], {}).update({q.split("=")[0]: float(q.split("=")[1]) for q in o[o.index("--float") + 1].split(",")})
    ax, body, sh = k.race_springs(c, i); out = []
    for n, w, key in (("0", "wheel_fl", "gap_f"), ("2", "wheel_rl", "gap_r")):
        K, ln = L[n]["SpringK"], L[n]["SpringLength"]; load = r.SUSP[c]["mass"] * (sh if n == "0" else 1 - sh) / 2
        rest = ln - load * r.G / K + L[n].get("DefaultRideHeightAdjust", 0); z = W[int(n)]["at"][2] - rest; up = z - i["wheels"][w][2]
        out.append(f"{'F' if n == '0' else 'R'} adj {L[n].get('DefaultRideHeightAdjust', 0):+.0f} hangs {rest:.1f} stroke {L[n].get('SpringStroke', 0):.1f} wheel {up:+.1f} from model, arch gap {(a.get(key) or 0) - up:+.1f}")
        g = z - W[int(n)]["s"] * 50
    print(f"{c:14s}", " | ".join(out), f"| ground {g:.1f} belly over it {i['body_min'][2] - g:.1f}")
