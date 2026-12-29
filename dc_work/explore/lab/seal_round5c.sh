# round5c = round5b with map_mark.hpp of 28 Dec 16:51 = round5 with the DLL of build_set2b.bat: top payout to 5M with the six rich finds, current map_mark.hpp. The paks are the same files. Nothing is installed.
set -e; cd /d/MTLiveMap/dc_work/explore; R=lab/round5c; [ -e $R ] && { echo "$R is there already: never overwritten"; exit 1; }
cp -r lab/round5 $R; cp ../../mt_loader/out_set2b/mt_plugin_Explore.dll $R/
python - <<'P'
import json, os, hashlib; d = "lab/round5c"; o = json.load(open(d + "/set.json")); h = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest(); old = o["files"]
o["files"] = {f: h(d + "/" + f) for f in sorted(os.listdir(d)) if f != "set.json"}; changed = [f for f in o["files"] if o["files"][f] != old.get(f)]; assert changed == ["mt_plugin_Explore.dll"] and set(old) == set(o["files"]), changed
o["needs"] = "island build with the six rows of treasure2/rich_rows.json for payouts up to 5M; without them the DLL leaves the six out by itself"
json.dump(o, open(d + "/set.json", "w"), indent=1); print("SEALED", len(o["files"]), "files, changed:", changed)
P
mkdir -p lab/src_round5c; cp ../../mt_loader/plugins/explore*.{hpp,cpp,inc} ../../mt_loader/plugins/climb_winch.hpp ../../mt_loader/plugins/map_mark.hpp sites/*.py lab/src_round5c/
