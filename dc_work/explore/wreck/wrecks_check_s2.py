"""wrecks_check.py [site ...]: two drawn ships of each site (work/mazes.txt from explore_decks_test.cpp maze), bulkheads open: a swimmer's body gets from the open sea into
every room, to both wheels and to every hiding place; on the ships that float a walker also gets from the landing stage to every dry room. The rooms stay inside the hull."""
import sys, json, re; from kit_path import *; W = H_ + "/work_s2"; from walkcheck import Walk; from scipy.ndimage import label, distance_transform_edt
SI = {s["id"]: s for s in json.load(open(W + "/sites.json"))}; L = [json.loads(l[5:]) for l in open(W + "/mazes.txt") if l.startswith("MAZE")]; inc = open(REPO + "/dc_work/explore/wreck/work_s2/explore_wrecks.inc").read(); kits = [re.findall(r"\.(SM_EX_\w+)\"", k) for k in re.search(r"kKit.*?= \{\{(.*?)\};", inc, re.S)[1].split("},\n {")]
mesh = {}
def get(n):
    if n not in mesh: d = np.load((H_ + "/../ghost/work/" if "Ghost" in n else W + "/") + "out_" + n + ".npz"); mesh[n] = d["v"], d["t"]
    return mesh[n]
bad = 0
for z in L:
    s = SI[z["site"]]
    if sys.argv[1:] and z["site"] not in sys.argv[1:]: continue
    shut = []; k = kits[s["kit"] == "L"]; parts = [get("SM_EX_Wreck_" + s["name"] + p) for p in s["parts"]]; c = s["cfg"]
    if s["hall"]: v, t = get("SM_EX_Wreck_" + s["hall"]); h = c["hall"]; parts.append((v + [c["x0"] + (h[2] + h[3] + 1) / 2 * 6, 0, c["z"][h[0]]], t))
    for u, x, y, q, yaw in z["put"]:
        if u in (12,): continue
        v, t = get(k[u]); (shut if u >= 14 else parts).append((v @ rot(yaw).T + np.array([x, y, q]) / 100, t))
    R = np.array(z["rooms"], float); lo, hi = R[:, :3].min(0) / 100 - [14, 14, 3], R[:, :3].max(0) / 100 + [14, 14, 14]; f = np.array(s["foot"]); lo, hi = np.minimum(lo, f - 3) if s["sea"] is not None else lo, np.maximum(hi, f + 3) if s["sea"] is not None else hi; st = .13; w = Walk(lo, hi, st); g = w.solid(parts)
    d = distance_transform_edt(~g, sampling=(st / .33, st / .33, st / .5)) > 1; lab, _ = label(d); sea = lab[2, 2, -3]; ix = lambda p: tuple(np.clip(((np.array(p) - lo) / st).astype(int), 0, np.array(g.shape) - 1)); 
    def swim(p, r):
        a, b = ix(np.array(p) - r), ix(np.array(p) + r); return (lab[a[0]:b[0] + 1, a[1]:b[1] + 1, a[2]:b[2] + 1] == sea).any()
    no = [r[:3].tolist() for r in R if not swim(r[:3] / 100 + [0, 0, 1.2], np.array([1.2, 1., .5]))]; what = [p for p in z["hide"] + z["wheel"] if not swim(np.array(p) / 100 + [0, 0, 1.0 if p in z["wheel"] else .7], np.array([1.0, 1.0, .5]))]; out = ""
    if s["sea"] is not None:
        w.flood(g, s["foot"]); dry = [r for r in R if r[2] / 100 > s["sea"] and not r[3]]; nw = [r for r in dry if not w.reach(r[:3] / 100, 1.9)]
        for u, x, y, q, yaw in z["put"]:   # a part of the dry decks may have its only stair up from the flooded one: a swimmer walks out of the water there
            if u == 2 and q / 100 < s["sea"] and nw: w.flood(g, [x / 100, y / 100, min(v for v in {r[2] for r in R} if v > q) / 100]) ; nw = [r for r in nw if not w.reach(r[:3] / 100, 1.9)]
        nw = [r[:3].tolist() for r in nw]; out = f"; {len(dry)} dry rooms, on foot out of reach {nw[:4] or 'none'}"; bad += len(nw)
    lab, _ = label(distance_transform_edt(~w.solid(shut, g), sampling=(st / .33, st / .33, st / .5)) > 1); sea = lab[2, 2, -3]; leak = [r[:3].tolist() for r in R if swim(r[:3] / 100 + [0, 0, 1.2], np.array([1.2, 1., .5])) != bool(r[5])]; bad += len(leak); out += f"; bulkheads shut: {int((R[:, 5] == 0).sum())} rooms closed off, wrong {leak[:4] or 'none'}"
    print(s["id"], len(R), "rooms; swimming out of reach", len(no), no[:4], "; things", what or "none", out, flush=True); bad += len(no) + len(what)
print("ALL GOOD" if not bad else f"{bad} FAULTS")
