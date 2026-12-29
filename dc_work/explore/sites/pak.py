"""pak.py: the cooked /Game/DC/Explore/{Sites, Tunnels, Pool, ...} -> lab/ExploreSites_P.pak (only what the imports made), checked against the plugin's lists.
Another folder: one more row in SETS (its manifest and its .inc)."""
import os, re, glob, json, shutil, subprocess
R = "D:/MTLiveMap"; LAB = R + "/dc_work/explore/lab"; C = os.path.expanduser("~/Documents/Unreal Projects/MTMapAddon/Saved/Cooked/Windows/MTMapAddon/Content/DC/Explore"); W = R + "/dc_work/explore/sites/work"
SETS = [("Sites", W + "/fbx/manifest.json", "explore_sites.inc"), ("Tunnels", W + "/tun/fbx/manifest.json", "explore_tunnels.inc"), ("Pool", W + "/pool/fbx/manifest.json", "explore_pool.inc"),
        ("House", R + "/dc_work/explore/house/work/fbx/manifest.json", "explore_house.inc")]
if os.environ.get("SET2"): SETS.append(("Rock", W + "/rock/fbx/manifest.json", ""))   # the pieces the mines are put together from (second set)
have, need = set(), set(); shutil.rmtree(LAB + "/ExploreSites_P", ignore_errors=True)
for d, man, inc in SETS:
    if not os.path.exists(man) or not os.path.isdir(f"{C}/{d}"): print("not made yet:", d); continue
    man = set(json.load(open(man))); T = f"{LAB}/ExploreSites_P/MotorTown/Content/DC/Explore/{d}"; os.makedirs(T)
    for f in glob.glob(f"{C}/{d}/*"):
        b = os.path.basename(f).split(".")[0]
        if b in man or b.startswith(("M_", "T_", "S_EX_")): shutil.copy2(f, T)
    have |= {f"{d}/{os.path.basename(f)[:-7]}" for f in glob.glob(T + "/*.uasset")}; ref = {f"{d}/{n}" for n in man} if not inc else set(re.findall(r"/Game/DC/Explore/((?:" + "|".join(x[0] for x in SETS) + r")/SM_EX_\w+)", open(f"{R}/mt_loader/plugins/{inc}").read())); assert ref; need |= ref | {f"{d}/{n}" for n in man}
assert not need - have, sorted(need - have)[:9]
print(subprocess.run([R + "/tools/repak.exe", "pack", "--compression", "Oodle", LAB + "/ExploreSites_P"], capture_output=True, text=True).stdout.strip(), os.path.getsize(LAB + "/ExploreSites_P.pak"))
