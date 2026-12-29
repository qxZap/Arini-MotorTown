"""rock_check.py <door>:<code> ...: drawn mines (mt_loader/out_s2/explore_rock_test.exe json) put together from the pieces that ship: no hole in the rock anywhere but the door, and a standing body
(clearance.py) gets from the door to every hiding place and into every cell, without a spot it cannot leave."""
import sys, json, subprocess, os; import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, H + "/.."]
import parts, rock, clearance as cl; from kit import rot; from scipy.ndimage import label, binary_dilation
W = H + "/work/rock/"; G = {}
def geo(n):
    if n not in G:
        if n in parts.PARTS: S = parts.PARTS[n]; G[n] = np.concatenate(S.v), np.concatenate(S.t)
        else: d = np.load(W + "low_" + n + ".npz"); G[n] = d["v"], d["t"]
    return G[n]
def draw(door, code): return json.loads(subprocess.run([H + "/../../../mt_loader/out_s2/explore_rock_test.exe", "json", door, code], capture_output=True, text=True, check=True).stdout)
def put(q): v, t = geo(q[0]); return v * q[5:8] @ rot(q[4]).T + np.array(q[1:4]) / 100, t
def one(door, code, st=.14):
    m = draw(door, code); shell = [put(q) for q in m["put"] if q[0] in rock.PIECE or q[0] == "Collar"]; P = [put(q) for q in m["put"] if q[8] and not (q[0].startswith("Set"))] + [put(q) for q in m["put"] if q[0].startswith("Set")]; V = np.concatenate([v for v, _ in shell]); lo, hi = V.min(0) - .8, V.max(0) + .8; links, to = [], {}
    for q in m["put"]:
        if q[0] not in rock.PIECE or q[0] == "Cap": continue
        c, R = np.array(q[1:4]) / 100, rot(q[4]); p = rock.PIECE[q[0]]; to["%s %s" % (q[0], c.round().astype(int).tolist())] = (tuple(c + (R @ (6, 6, 0) if p["size"] > 1 else (0, 0, 0))), 3.5 if p["size"] > 1 else 2.6 if p["flat"] else 5.)
        if q[0].startswith("Pit"): L = [s for s in p["solid"] if s[0] == "sector"]; s = [np.array((2.75 * np.cos(a[1]), 2.75 * np.sin(a[1]), a[5])) for a in L]; s = [s[0] * [.35, .35, 0] + [0, 0, -5.5], *s]; s = [tuple(c + R @ x) for x in s]; links += list(zip(s[:-1], s[1:]))
    to.update({"hide%d" % i: (tuple(np.array(h) / 100), 1.7) for i, h in enumerate(m["hide"])}); from walkcheck import Walk; w = Walk(lo, hi, st); g = binary_dilation(w.solid(shell), np.ones((2, 2, 2), bool)); lab, _ = label(~g); ix = tuple(((np.array((12., 0, 1.8)) - lo) / st).astype(int)); inside = lab == lab[ix]; x0 = int((10. - lo[0]) / st); edge = inside.copy(); edge[1:-1, 1:-1, 1:-1] = False
    shut = g.copy(); shut[:x0 + 1] = True; l2, _ = label(~shut); body = l2 == l2[ix]; b = body.copy(); b[x0 + 1:-1, 1:-1, 1:-1] = False; b[:x0 + 2] = False; print("%s:%s %d pieces, hollow %.0f m3, %s" % (door, code, len(m["put"]), body.sum() * st ** 3, "TIGHT" if not b.any() else "LEAK at %s" % (np.argwhere(b)[0] * st + lo).round(1)))
    o = cl.check("rock_%s_%s" % (door, code), P, lo, hi, (12.5, 0, .1), to, links, st=.125, sea=m["level"] / 100 if m["water"] else -1e9, mouth=10.3); return not b.any(), [k for k, q in o.items() if not q], min(q["wide"] for q in o.values() if q)
if __name__ == "__main__": print([one(*a.split(":")) for a in sys.argv[1:]])
