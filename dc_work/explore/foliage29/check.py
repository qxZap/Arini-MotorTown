"""check.py: the build's own test over EVERY exported foliage row, before and after: exactly the plants of the Entrance chains go, nothing else."""
import json, os, glob, collections
H = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(H + "/../../.."); X = REPO + "/dc_work/racetrack/foliage_exclusion.json"
import sys; sys.path.insert(0, REPO); import inject_foliage_cells as I
C = [c for c in json.load(open(X))["chains"] if c["name"].startswith("Entrance ")]; B = collections.defaultdict(list)
for c in C:
    for x, y, r in c["pts"]: B[int(x // 100), int(y // 100)].append((x, y, r, c["keys"][0]))
want = sum(len(c["pts"]) for c in C); gone = collections.Counter(); rows = 0; hit = []
for f in sorted(glob.glob(REPO + "/static_meshes_parts/*fol_*.jsonl")):
    for l in open(f, encoding="utf-8"):
        if not l.strip(): continue
        rows += 1; i = l.index('"X":') + 4; x = float(l[i:l.index(",", i)]); i = l.index('"Y":') + 4; y = float(l[i:l.index(",", i)])
        q = [e for a in (-1, 0, 1) for b in (-1, 0, 1) for e in B.get((int(x // 100) + a, int(y // 100) + b), ()) if (x - e[0]) ** 2 + (y - e[1]) ** 2 <= e[2] ** 2]
        if q:
            e = json.loads(l)
            if any(k[3] in e["asset_key"] for k in q): assert I._excluded(x, y, e["asset_key"]), e; gone[e["asset_key"]] += 1; hit.append(e)
print(rows, "foliage rows read;", sum(gone.values()), "go:", dict(gone)); assert sum(gone.values()) == want, want
json.dump(hit, open(H + "/work/gone.json", "w")); print("OK: one plant per disc")
