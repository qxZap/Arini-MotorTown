"""wrecks_width.py [site ...]: how wide the narrowest spot is that a walker cannot avoid on the ships that float (../clearance.py), for the two drawn ships of each in work/mazes.txt; bulkheads open"""
import sys; A = sys.argv[1:]; sys.argv = sys.argv[:1] + ["none"]; import os; H0 = os.path.dirname(os.path.abspath(__file__)); s_ = open(H0 + "/wrecks_check.py", encoding="utf8").read(); exec(s_[s_.index("import sys"):s_.index("bad = 0")])
sys.path.insert(0, H0 + "/.."); import _clearance_ship as c0
for i, z in enumerate(L):
    s = SI[z["site"]]
    if s["sea"] is None or (A and s["id"] not in A): continue
    k = kits[s["kit"] == "L"]; P = [get("SM_EX_Wreck_" + s["name"] + p) for p in s["parts"]]; c = s["cfg"]
    if s["hall"]: v, t = get("SM_EX_Wreck_" + s["hall"]); h = c["hall"]; P.append((v + [c["x0"] + (h[2] + h[3] + 1) / 2 * 6, 0, c["z"][h[0]]], t))
    for u, x, y, q, yaw in z["put"]:
        if u != 12 and u < 14: v, t = get(k[u]); P.append((v @ rot(yaw).T + np.array([x, y, q]) / 100, t))
    R = np.array(z["rooms"], float); dry = [r[:3] / 100 for r in R if r[2] / 100 > s["sea"] and not r[3]]; D = np.array(dry); lo, hi = np.minimum(D.min(0) - [3.2, 4, .6], np.array(s["foot"]) - 3), np.maximum(D.max(0) + [3.2, 4, 6], np.array(s["foot"]) + 3)
    c0.check("%s_%d" % (s["id"], i % 2), P, lo, hi, s["foot"], {"room%d" % j: (tuple(p), 1.7) for j, p in enumerate(dry)}, st=.1, sea=s["sea"])
