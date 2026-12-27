"""blender -b -P unplate.py: takes the licence plates (frame, digits, plate lamp) off the live kit FBXs -> plates27/kit/ (27 Dec 2026).
Every one was an added closed piece in front of the body, so whole pieces inside the plate's box go and nothing else."""
import bpy, sys, os, json, collections
sys.path.insert(0, "D:/MTLiveMap/dc_work/cars_1226n/B"); from edit27 import Kit
P = "D:/MTLiveMap/dc_work/plates27/"; JOB = {j["car"]: j for j in json.load(open("D:/MTLiveMap/dc_work/editor/kitcars_job.json"))}
# UE cm: x range, |y| max, z range -- plate + frame + lamp from isl.py, 1 cm round it
BOX = {"BlazeCoupe": [(-238, -221, 17.5, 31, 52.5)], "CrimsonBolt": [(-256.5, -247, 17.5, 45.8, 68.7)], "CrimsonStrike": [(-223, -212.8, 17.5, 39.8, 62.7)], "DrakeGTS": [(-229.8, -215, 17.5, 45.8, 68.4)],
       "CrewHauler": [(-353, -340.9, 17.2, 66.8, 89), (316.9, 322, 17.2, 70.5, 89)], "HarborBrute": [(-269, -257.8, 17.8, 47.8, 69.7)], "Sedan": [(-267.5, -254.8, 17.8, 82.8, 105.5)]}
BOX["SedanPolice"] = BOX["Sedan"]; os.makedirs(P + "kit", exist_ok=True); R = {}
for c, B in BOX.items():
    f = JOB[c]["body_fbx"].replace("\\", "/"); s = Kit(f); before = collections.Counter(s.sl(q) for q in s.bm.faces); ix = lambda lo, hi, b: b[0] <= lo[0] * 100 and hi[0] * 100 <= b[1] and -b[2] <= lo[1] * 100 and hi[1] * 100 <= b[2] and b[3] <= lo[2] * 100 and hi[2] * 100 <= b[4]
    gone = []
    for fs, lo, hi in s.islands():
        if any(ix(lo, hi, b) for b in BOX[c]):
            open_ = sum(len(e.link_faces) != 2 for q in fs for e in q.edges); gone += fs; print("OUT DROP", c, s.sl(fs[0]), len(fs), "faces", [round(v * 100, 1) for v in lo], [round((b - a) * 100, 1) for a, b in zip(lo, hi)], "open", open_)
    import bmesh; bmesh.ops.delete(s.bm, geom=gone, context="FACES"); after = collections.Counter(s.sl(q) for q in s.bm.faces); R[c] = {k: before[k] - after[k] for k in before if before[k] != after[k]}
    s.save(P + "kit/" + os.path.basename(f)); print("OUT SAVED", c, R[c], "ucx", len(s.ucx))
json.dump(R, open(P + "dropped.json", "w"))
