"""rock_out.py (28 Dec 2026): the rock pieces that ship -> work/rock/gen/out_SM_EX_R_*.npz for `export_sites.py -- rock fbx` and w_import_sites.py TUN='rock' (/Game/DC/Explore/Rock)."""
import os, glob, json, numpy as np
W = os.path.dirname(os.path.abspath(__file__)) + "/work/rock"; G = W + "/gen"; os.makedirs(G, exist_ok=True); [os.remove(p) for p in glob.glob(G + "/out_*.npz")]; n = 0
for p in sorted(glob.glob(W + "/low_*.npz")):
    a = os.path.basename(p)[4:-4]; d = np.load(p); n += len(d["t"]); np.savez_compressed(f"{G}/out_SM_EX_R_{a}.npz", v=d["v"], t=d["t"], c=d["c"], slots=np.array(["Water" if a == "Water" else "Rock"]))
json.dump(["SM_EX_R_Water"], open(G + "/nocol.json", "w")); print(len(glob.glob(G + "/out_*.npz")), "meshes", n, "triangles")
