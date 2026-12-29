"""write.py: work/hits.json -> "Entrance <place>" chains in dc_work/racetrack/foliage_exclusion.json: one 5 cm disc per plant, so only that
plant goes, from the build AND (level/) from the level. After new painting: near.py, clear.py, write.py again."""
import json, os, collections
H = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(H + "/../../.."); X = REPO + "/dc_work/racetrack/foliage_exclusion.json"
assert not os.path.exists(REPO + "/dc_work/BUILD_LOCK"), "a build is running"
R = collections.defaultdict(lambda: collections.defaultdict(list)); n = 0
for h in json.load(open(H + "/work/hits.json")):
    if h["key"].startswith("SM_Rock"): print("left standing:", h["site"], h["key"], h["why"]); continue      # beside estate2's terrace, in nobody's way
    R[h["site"]][h["key"]].append([h["X"], h["Y"], 5.0]); n += 1
d = json.load(open(X)); old = {c["name"]: c for c in d["chains"] if c["name"].startswith("Entrance ")}
new = {f"Entrance {s} {k}": dict(name=f"Entrance {s} {k}", keys=[k], pts=p) for s, r in R.items() for k, p in r.items()}
for k, c in old.items():       # clear.py leaves out what is excluded already: keep it
    if k in new: new[k]["pts"] += [p for p in c["pts"] if p not in new[k]["pts"]]
    else: new[k] = c
d["chains"] = [c for c in d["chains"] if c["name"] not in old] + list(new.values())
json.dump(d, open(X + ".tmp", "w")); os.replace(X + ".tmp", X); print(n, "new plants,", sum(len(c["pts"]) for c in new.values()), "in all,", len(new), "chains")
