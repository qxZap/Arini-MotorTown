"""29 Dec 2026 (user): yard bays 8, 9, 10 of the police station become real parking spaces (ParkingSmall, the city car parks' own public one).
    python dc_work/police/parking_plan.py  -> level_merge/level_merge_policeparking.json + Downloads/BT_police29b_parking.png
The bays as police.py paints them, building frame (x, d) m: line i at x = -.6 + 3.7 i, d 55.2..61.6, number i + 1 at d 54.3."""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(H)); BAYS = (8, 9, 10); W, D0, D1 = 3.7, 55.2, 61.6
rows = [json.loads(l) for l in open(R + "/static_meshes_parts/smmang_S_Mid_00000.jsonl", encoding="utf-8")]
B, = [r for r in rows if r["asset_key"] == "SM_POL_Building"]; t = math.radians(B["Yaw"]); c, s = math.cos(t), math.sin(t)
ed = lambda x, d: (B["X"] + 100 * (c * x - s * d), B["Y"] + 100 * (s * x + c * d))
fr = lambda X, Y: ((c * (X - B["X"]) + s * (Y - B["Y"])) / 100, (-s * (X - B["X"]) + c * (Y - B["Y"])) / 100)
assert not any(r["actor_label"].startswith("Mangalia_Police_Parking_") for r in rows), "the level has them already"
add, (P,) = [], [np.load(R + "/dc_work/dealership/grounds/lot_police.npz")["P"]]       # the lot mesh as built, same frame, z 0 = asphalt
for n in BAYS:
    x, d = -.6 + (n - .5) * W, (D0 + D1) / 2; X, Y = ed(x, d)
    # +X = the vehicle's front: out of the bay toward the yard, as the parked cars in the design; vanilla's box is 8 x 4 m, scaled onto the painted lines
    add.append(dict(asset_path="/Game/DC/Actors/ParkingSmall.ParkingSmall", asset_key="ParkingSmall", actor_label=f"Mangalia_Police_Parking_{n:02d}", X=round(X, 1), Y=round(Y, 1), Z=B["Z"] + 4.0,
                    Pitch=0.0, Roll=0.0, Yaw=round((B["Yaw"] - 90 + 180) % 360 - 180, 3), ScaleX=(D1 - D0) / 8, ScaleY=W / 4, ScaleZ=1.0, bp_scale=True, folder="Mangalia/PoliceStation/Parking"))
    box = [(x - W / 2, D0), (x + W / 2, D0), (x + W / 2, D1), (x - W / 2, D1)]
    for r in rows:                                                                      # nothing stands in the box (lamp 2 is on the line, at the fence)
        a, b = fr(r["X"], r["Y"]); assert not (x - W / 2 + .1 < a < x + W / 2 - .1 and D0 < b < D1) or "Terrain" in r["asset_key"] or r["asset_key"].startswith("SM_MP"), (r["actor_label"], a, b)
json.dump({"levels": {"S_Mid": {"move": [], "add": add, "remove": []}}, "conflicts": [], "inputs": {"generator": "dc_work/police/parking_plan.py"}}, open(R + "/dc_work/metropolis/level_merge/level_merge_policeparking.json", "w"), indent=1)
# ---- the picture: the painted faces of the built lot mesh, the boxes from the plan rows on top
K = 38; x0, x1, d0, d1 = -4.5, 41, 50, 63.5; im = Image.new("RGB", (int((x1 - x0) * K), int((d1 - d0) * K) + 60), (74, 76, 80)); dr = ImageDraw.Draw(im, "RGBA"); px = lambda x, d: ((x1 - x) * K, (d1 - d) * K + 60)      # seen standing in the yard
z = P[..., 2]; T = P[(z.max(1) > .035) & (z.max(1) < .06) & (z.min(1) > .035)]
for q in T:
    if (q[:, 0].min() < x1) and (q[:, 0].max() > x0) and (q[:, 1].max() > d0) and np.ptp(q[:, 0]) < 7 and np.ptp(q[:, 1]) < 7 and q[:, 2].mean() > .0445: dr.polygon([px(*v[:2]) for v in q], fill=(235, 235, 235, 255))
F = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 26)
for r in add:
    a = math.radians(r["Yaw"]); e = np.array([(math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))]); o = np.array([r["X"], r["Y"]]); g = lambda u, v: px(*fr(*(o + e[0] * u * 400 * r["ScaleX"] + e[1] * v * 200 * r["ScaleY"])))
    dr.polygon([g(-1, -1), g(1, -1), g(1, 1), g(-1, 1)], fill=(40, 190, 90, 90), outline=(60, 255, 120, 255), width=4); dr.line([g(-.6, 0), g(.6, 0)], fill=(255, 220, 60, 255), width=6); dr.polygon([g(.85, 0), g(.55, .3), g(.55, -.3)], fill=(255, 220, 60, 255))
dr.text((12, 14), "Police yard, painted lines and numbers from the shipped mesh. Green = the new parking spaces, arrow = front of the called-up vehicle", font=F, fill=(255, 255, 255, 255))
im.save(os.environ.get("POL_DST", "C:/Users/Milea/Downloads") + "/BT_police29b_parking.png"); print("plan", [(r["actor_label"], r["X"], r["Y"], r["Yaw"], r["ScaleX"], r["ScaleY"]) for r in add], len(T))
print("#tp", [(round(r["X"] - 512003), round(r["Y"] + 123148), round(r["Z"] - 22180 + 100)) for r in add])
