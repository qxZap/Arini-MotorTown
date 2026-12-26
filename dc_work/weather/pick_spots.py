"""Camera spots for the fog shots: open ground (12 m clear of trees) in the snow zone low / middle / high, plus views from afar."""
import json, re, numpy as np
R = r"D:/MTLiveMap/"; OX, OY, OZ, SEA = -512003, 123148, -22180, -22374
import sys; T = np.load(sys.argv[1]); T = T[:, :2] if T.ndim == 2 else None
d = json.load(open(R + "dc_work/seabed_v2/survey_arini.json")); z = np.array([[np.nan if v is None else v for v in r] for r in d["z"]], float)
inc = open(R + "mt_loader/plugins/storm_fog_data.inc").read(); g = lambda n: float(re.search(rf"{n}\s*=\s*(-?[\d.]+)", inc)[1])
snow = np.load(R + "dc_work/weather/fog_data_plan.npz")["w"]
from scipy.spatial import cKDTree
if abs(T[:, 0]).max() < 2e4: T = T * 100     # metres
print("trees", T.min(0), T.max(0), "z", np.nanmin(z), np.nanmax(z))
tree = cKDTree(T)
yy, xx = np.mgrid[0:d["ny"], 0:d["nx"]]; X = d["x0"] + xx * d["step"]; Y = d["y0"] + yy * d["step"]
def sn(x, y): return snow[int((y + OY - g("kSnowY0")) // g("kSnowCell")), int((x + OX - g("kSnowX0")) // g("kSnowCell"))] if 0 <= (y + OY - g("kSnowY0")) // g("kSnowCell") < snow.shape[0] and 0 <= (x + OX - g("kSnowX0")) // g("kSnowCell") < snow.shape[1] else 0
alt = (z + OZ - SEA) / 100; S = np.vectorize(sn)(X, Y)
gy, gx = np.gradient(np.nan_to_num(alt), 25.0); slope = np.hypot(gx, gy)
for name, a, b in (("low", 15, 240), ("mid", 330, 430), ("high", 660, 720), ("peak", 860, 1000)):
    m = (S > (.25 if name == "low" else .8) * snow.max()) & (alt > a) & (alt < b) & (slope < .25)
    c = np.c_[X[m], Y[m]]; dist = tree.query(c)[0] / 100
    n = np.array([len(q) for q in tree.query_ball_point(c, 15000)])   # some trees within 150 m to judge depth by
    o = np.argsort(-(np.minimum(n, 150) - 1e6 * (dist < 14)))[:6]
    print(name, m.sum()); [print("   world", int(c[i][0] + OX), int(c[i][1] + OY), "alt %.0f" % alt[m][i], "tree %.0f m, %d in 150 m, downhill yaw %.0f" % (dist[i], n[i], np.degrees(np.arctan2(-gy[m][i], -gx[m][i])))) for i in o]
