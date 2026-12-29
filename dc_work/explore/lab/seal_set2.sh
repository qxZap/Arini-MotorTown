# the second sealed set beside round4: lab/round5 = round4 with the new rock (mines), the Silent Submarine's meshes and the new DLL.   Nothing is installed.
set -e; cd /d/MTLiveMap/dc_work/explore; R=lab/round5; [ -e $R ] && { echo "$R is there already: never overwritten"; exit 1; }
export SET2=1; python sites/pak.py; python wreck/pak.py; bash /d/MTLiveMap/mt_loader/build_set2.sh | grep BUILT
cp -r lab/round4 $R; cp lab/ExploreSites_P.pak lab/ExploreWreck_P.pak ../../mt_loader/out_set2/mt_plugin_Explore.dll $R/; rm $R/mine49.png; grep -v '^mine49' lab/round4/maps.txt > $R/maps.txt || true
python - <<'P'
import json, os, hashlib; d = "lab/round5"; o = json.load(open(d + "/set.json")); h = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest(); o["files"] = {f: h(d + "/" + f) for f in sorted(os.listdir(d)) if f != "set.json"}; json.dump(o, open(d + "/set.json", "w"), indent=1); print("SEALED", len(o["files"]), "files")
P
mkdir -p lab/src_round5; cp ../../mt_loader/plugins/explore* ../../mt_loader/plugins/climb_winch.hpp ../../mt_loader/plugins/map_mark.hpp sites/*.py lab/src_round5/
# every mesh the DLL's tables name must be in one of the five paks
for p in $R/*.pak; do ../../tools/repak.exe list $p; done | grep -o 'DC/Explore/.*\.uasset' | sed 's/\.uasset//' | sort -u > lab/round5_have.txt
cat ../../mt_loader/plugins/explore_{pool,sites,tunnels,house,ghost,estate,wrecks_s2}.inc ../../mt_loader/plugins/explore_{house2,house_draw,ghost2_wip,wrecks2_wip,estate_wip}.hpp ../../mt_loader/plugins/explore_house_floors.inc | grep -oE 'DC/Explore/[A-Za-z]+/[A-Za-z0-9_]+' | sort -u | comm -23 - lab/round5_have.txt | sed 's/^/MISSING IN THE PAKS: /'
