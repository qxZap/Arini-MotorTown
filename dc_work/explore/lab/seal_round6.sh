# round6 (29 Dec) = the user's review of mines and caves: the new DLL, the maps without the first cave, and paks (P=name=path given = a new one). Nothing is installed.
set -e; cd /d/MTLiveMap/dc_work/explore; R=lab/round6; [ -e $R ] && { echo "$R is there already: never overwritten"; exit 1; }
cp -r lab/round5c $R; rm $R/cave.png; sed -i '/^cave|/d' $R/maps.txt; cp lab/ExploreEstate_2_P.pak $R/ExploreEstate_P.pak; cp lab/plugin_files/climb.ini $R/; cp ../../mt_loader/out_review29/mt_plugin_Explore.dll $R/
for a in "$@"; do cp "${a#*=}" "$R/${a%%=*}"; done
python - <<'P'
import json, os, hashlib; d = "lab/round6"; o = json.load(open(d + "/set.json")); old = o["files"]; o["files"] = {f: hashlib.sha256(open(d + "/" + f, "rb").read()).hexdigest() for f in sorted(os.listdir(d)) if f != "set.json"}
print("changed:", [f for f in o["files"] if o["files"][f] != old.get(f)], "gone:", set(old) - set(o["files"])); o["protocol"] = "EXPL 2: both PCs need this DLL"; json.dump(o, open(d + "/set.json", "w"), indent=1)
P
grep -c '|' $R/maps.txt; md5sum $R/*.dll $R/*.pak
mkdir -p lab/src_round6; cp ../../mt_loader/plugins/explore*.{hpp,cpp,inc} ../../mt_loader/plugins/climb_*.hpp sites/*.py lab/src_round6/
