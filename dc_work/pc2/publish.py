"""Freeze the installed test set for the second PC: python publish.py -> game/ + manifest.json (same file list as zip_mptest.py, SyncTest 5)."""
import hashlib, json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import bridge as B
src = open(r"D:\MTLiveMap\dc_work\zip_mptest.py", encoding="utf8").read(); cut = src.index("print(len(files) + len(text)"); g = {}; exec(compile(src[:cut], "zip_mptest", "exec"), g)
TEST = ("PerfLab", "Probe")          # helper plugins of a running test session stay out
top = g["TOP"].rsplit("/", 1)[0] + "/"; old = {m["path"]: m for m in json.load(open(B.H + "/manifest.json"))} if os.path.exists(B.H + "/manifest.json") else {}; man = []
def add(rel, s=None, data=None):
    p = os.path.join(B.H, "game", rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    if data is not None: open(p, "wb").write(data)
    elif not (os.path.exists(p) and os.path.getsize(p) == os.path.getsize(s) and os.stat(p).st_mtime_ns == os.stat(s).st_mtime_ns):
        if os.path.exists(p): os.remove(p)
        os.link(s, p) if rel.endswith(".pak") else shutil.copy2(s, p)      # paks: no second 9 GB; a changed one fails its hash there and is published again
    k = f"{os.path.getsize(p)}|{os.stat(p).st_mtime_ns}"; o = old.get(rel)
    man.append(dict(path=rel, size=os.path.getsize(p), sha=o["sha"] if o and o.get("k") == k else B.sha(p), k=k))
for s, d in g["files"]:
    if d.startswith(top) and not any(t in d for t in TEST): add(d[len(top):], s.replace("out_synctest2", "out_synctest5"))
for d, t in g["text"].items():
    if d.startswith(top): add(d[len(top):], data=t.replace("AnyBoatTest=1", "AnyBoatTest=0").encode("utf8"))
add("MotorTown/Binaries/Win64/plugins/mt_plugin_PerfLab.dll", r"D:\MTLiveMap\mt_loader\out_cells\mt_plugin_PerfLab.dll")      # the rig on PC 2 drives the game through it
json.dump(man, open(B.H + "/manifest.json.tmp", "w")); os.replace(B.H + "/manifest.json.tmp", B.H + "/manifest.json")
print(len(man), "files", sum(m["size"] for m in man) >> 20, "MB,", len({m["path"] for m in man} - set(old)), "new; dlls:", *sorted(m["path"].split("mt_plugin_")[1][:-4] for m in man if "mt_plugin_" in m["path"]))
print("paks:", *sorted(os.path.basename(m["path"]) for m in man if m["path"].endswith(".pak")))
