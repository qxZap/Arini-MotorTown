"""plot.py: from above, before | after, each entrance that had plants in it -> Downloads/BT_mine_foliage_<n>.png"""
import json, os
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import near, zones, clear
D = json.load(open("work/near.json")); G = {(e["X"], e["Y"], e["asset_key"]) for e in json.load(open("work/gone.json"))}; X = np.array([(e["X"], e["Y"]) for e in D]); P = near.places(); Z = zones.all_()
import sys, inject_foliage_cells as I
EX = lambda e: (e["X"], e["Y"], e["asset_key"]) not in G and I._excluded(e["X"], e["Y"], e["asset_key"])      # out of the build before this change already
COL = dict(Corn="#d99a00", wheat="#c8b45a", Grass="#7fae4a", bush="#3d7a3a", ree="#1f5a2a", Rock="#8a8a8a"); sites = list(dict.fromkeys(h["site"] for h in json.load(open("work/hits_before.json")))); R = 16
def draw(ax, k, after):
    p, yaw = P[k]; back = "Highland" in k; c0 = -36 if back else (0 if k == "estate2" else -4)       # the ramp's foot is the way in there
    r = 34 if k == "estate2" else R
    for x in Z[k]: ax.add_patch(Rectangle((x[3], x[1]), x[4] - x[3], x[2] - x[1], fc="#cfe3f5" if x[0] != "in the opening" else "#8db9e0", ec="#2f6fa8", lw=.6, zorder=0))
    n = 0
    for i in np.flatnonzero(np.hypot(*(X - p[:2]).T) < 6500):
        e = D[i]; g = (e["X"], e["Y"], e["asset_key"]) in G
        if "fol_" not in e["shard"] or e["shard"].startswith("sb") or (after and g) or EX(e): continue
        L = clear.local(p / 100, yaw, clear.xf(e, clear.shape(e["asset_path"]))); f = clear.local(p / 100, yaw, np.array([[e["X"], e["Y"], e["Z"]]]) / 100)[0]
        if abs(L[:, 1]).min() > r or abs(L[:, 0] - c0).min() > r: continue
        c = next((v for q, v in COL.items() if q in e["asset_key"]), "#888"); L = L[::max(1, len(L) // 1500)]; n += 1
        ax.scatter(L[:, 1], L[:, 0], s=.5, c="#d0271d" if g else c, lw=0, zorder=3 if g else 2, alpha=.8, rasterized=True); ax.plot(f[1], f[0], "x" if g else ".", c="#7a0f08" if g else c, ms=4, zorder=4)
    ax.annotate("", xy=(0, c0 + (0 if back else 3)), xytext=(0, c0 - 9), arrowprops=dict(arrowstyle="->", color="k", lw=1.6), zorder=5) if k != "estate2" else None
    ax.set_xlim(-r, r); ax.set_ylim(c0 - r, c0 + r); ax.set_aspect("equal"); ax.set_title(f"{k}  {'after' if after else 'before'}", fontsize=9); ax.tick_params(labelsize=6)
for n, S in enumerate((sites[:6], sites[6:12], sites[12:])):
    fig, A = plt.subplots(3, 4, figsize=(15, 11.6)); [a.axis("off") for a in A.flat[2 * len(S):]]
    for j, k in enumerate(S):
        for b in (0, 1): draw(A.flat[2 * j + b], k, b)
    fig.suptitle("Plants at the entrances, seen from above (metres). Blue = opening and way in, arrow = walking in. Red = goes. Yellow corn/wheat, light green grass, dark green trees and bushes stay.", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, .97)); f = rf"C:\Users\Milea\Downloads\BT_mine_foliage_{n + 1}.png"; fig.savefig(f, dpi=110); print(f, S, flush=True)
