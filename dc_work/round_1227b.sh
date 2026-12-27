#!/bin/bash
# 27 Dec 2026 afternoon: cars r3 + fishing 9 + map3 + storm waves + freighter bay. Levels/export, DLL, boats build, island, pack into _next_pak. NOT installed here.
cd /d/MTLiveMap
unset LEVEL_MERGE_JSON LEVEL_MERGE_DISTRICT LEVEL_MERGE_DRY MTMI_PARTS_DIR MTMI_UE_SHARD UE_LEVEL_WORKER_LEVEL MTMI_SKIP_BUS_ROUTES MTMI_DROP_KEYS MTMI_COURSES MSYS_NO_PATHCONV
C="/d/SteamLibrary/steamapps/common/Motor Town/MotorTown/Content"; N=qxZap_BoaterTown_P.pak; L=dc_work/round_1227b; mkdir -p $L
[ -f dc_work/BUILD_LOCK ] && { echo locked; exit 1; }; tasklist | grep -qiE "MTBPInjector.exe|UnrealEditor.exe" && { echo busy; exit 1; }
echo "main | 1227b" > dc_work/BUILD_LOCK; trap 'rm -f dc_work/BUILD_LOCK static_meshes_parts/mp_AircraftBays_00000.jsonl' EXIT
t() { echo "[$(date +%H:%M)] $*"; }
t dll + level
(cd mt_loader && cmd //c '.\build_map3.bat' > ../$L/dll.log 2>&1; echo "dll exit $?") & D=$!
( export MSYS_NO_PATHCONV=1 UE_LEVEL_WORKER_FLOOR_GB=5 UE_LEVEL_WORKER_TIMEOUT=1500 UE_LEVEL_WORKER_LEVEL=/Game/testeziarna
  python dc_work/editor/ue_level_worker.py dc_work/carsr3/w_trackside.py > $L/lvl.log 2>&1; grep -aE "MARKER|FAILED" $L/lvl.log | cut -c1-250 | head -4; grep -aq "MARKER saved" $L/lvl.log || exit 1
  sort static_meshes_parts/sm_[0-9]*.jsonl > $L/sm_before.txt
  python dc_work/editor/ue_level_worker.py ue.py > $L/exp.log 2>&1 || { echo "EXPORT FAILED"; tail -5 $L/exp.log; exit 1; }
  sort static_meshes_parts/sm_[0-9]*.jsonl > $L/sm_after.txt
  echo "export: added $(comm -13 $L/sm_before.txt $L/sm_after.txt | wc -l) gone $(comm -23 $L/sm_before.txt $L/sm_after.txt | wc -l)" ) || exit 1
wait $D; [ -s mt_loader/out_map3/mt_plugin_BoaterTown.dll ] || exit 1
t boats + walk graph
(cd dc_work/metropolis/pedestrians_lights && python walk_graph.py > ../../round_1227b/walk.log 2>&1; echo "walk exit $?") & W=$!
bash dc_work/update_1222/build_boats_0721.sh > $L/boats.log 2>&1; R=$?; echo "boats exit $R"; grep -aE "STOP|FAIL|rejected|STAGED" $L/boats.log | cut -c1-200 | head -12; [ $R = 0 ] || exit 1
grep -aq "^STAGED" $L/boats.log || { echo "BOATS NOT STAGED"; exit 1; }; wait $W
cp dc_work/aircraft/mp_AircraftBays_00000.jsonl static_meshes_parts/
t island
MTMI_LAMP_CELLS=1 MTMI_SMA_CELLS=1 cmd //c "D:\MTLiveMap\build.bat --skip-pack" > $L/build.log 2>&1; R=$?; echo "build exit $R"
grep -aE "spawner:.*(dropped|skip)|not found|Traceback|ERROR" $L/build.log | head -12; grep -aE "LAMP_CELLS|routes? (added|resolved)" $L/build.log | cut -c1-200 | head; [ $R = 0 ] || exit 1
python dc_work/check_refs.py || { echo "REFS MISSING"; exit 1; }
t pack; mkdir -p "$C/_next_pak"; rm -f "$C/_next_pak/$N"
MTMI_LAYER=vanilla MTMI_PAK_PREFIX=qxZap_ MTMI_PAK_PREFIX_SET=1 MTMI_RELEASE_NAME=BoaterTown MTMI_GAME_PAKDIR='D:\SteamLibrary\steamapps\common\Motor Town\MotorTown\Content\_next_pak' cmd //c "D:\MTLiveMap\modp.bat Arini_P" > $L/pack.log 2>&1
[ -s "$C/_next_pak/$N" ] && cmp Arini_P.pak "$C/_next_pak/$N" && t "ready $(stat -c %s "$C/_next_pak/$N")" || { echo "PACK FAILED"; tail -4 $L/pack.log; exit 1; }
