#!/bin/bash
# 27 Dec 2026 afternoon: cars r3 + fishing 9 + map3 + storm waves + freighter bay. Levels/export, DLL, boats build, island, pack into _next_pak. NOT installed here.
cd /d/MTLiveMap
unset LEVEL_MERGE_JSON LEVEL_MERGE_DISTRICT LEVEL_MERGE_DRY MTMI_PARTS_DIR MTMI_UE_SHARD UE_LEVEL_WORKER_LEVEL MTMI_SKIP_BUS_ROUTES MTMI_DROP_KEYS MTMI_COURSES MSYS_NO_PATHCONV
C="/d/SteamLibrary/steamapps/common/Motor Town/MotorTown/Content"; N=qxZap_BoaterTown_P.pak; L=dc_work/round_1227c; mkdir -p $L
[ -f dc_work/BUILD_LOCK ] && { echo locked; exit 1; }; tasklist | grep -qiE "MTBPInjector.exe|UnrealEditor.exe" && { echo busy; exit 1; }
echo "main | 1227c" > dc_work/BUILD_LOCK; trap 'rm -f dc_work/BUILD_LOCK static_meshes_parts/mp_AircraftBays_00000.jsonl' EXIT
t() { echo "[$(date +%H:%M)] $*"; }
t dll
(cd mt_loader && cmd //c '.\build_map3.bat' > ../$L/dll.log 2>&1); R=$?; echo "dll exit $R"; [ $R = 0 ] || { tail -5 $L/dll.log; exit 1; }
t boats
cp dc_work/update_1222/build_boats_0721.sh ./_bb0721.sh && BOATS_NO_DEPLOY=1 bash _bb0721.sh --skip-cook > $L/boats.log 2>&1; R=$?; rm -f _bb0721.sh
echo "boats exit $R"; grep -aE "STOP|FAIL|rejected|STAGED" $L/boats.log | cut -c1-200 | head -12; [ $R = 0 ] && grep -aq "^STAGED" $L/boats.log || { echo "BOATS NOT STAGED"; tail -5 $L/boats.log; exit 1; }
cp dc_work/aircraft/mp_AircraftBays_00000.jsonl static_meshes_parts/
t island
MTMI_LAMP_CELLS=1 MTMI_SMA_CELLS=1 cmd //c "D:\MTLiveMap\build.bat --skip-pack" > $L/build.log 2>&1; R=$?; echo "build exit $R"
grep -aE "spawner:.*(dropped|skip)|not found|Traceback|ERROR" $L/build.log | head -12; grep -aE "LAMP_CELLS|routes? (added|resolved)" $L/build.log | cut -c1-200 | head; [ $R = 0 ] || exit 1
python dc_work/check_refs.py || { echo "REFS MISSING"; exit 1; }
t pack; mkdir -p "$C/_next_pak"; rm -f "$C/_next_pak/$N"
MTMI_LAYER=vanilla MTMI_PAK_PREFIX=qxZap_ MTMI_PAK_PREFIX_SET=1 MTMI_RELEASE_NAME=BoaterTown MTMI_GAME_PAKDIR='D:\SteamLibrary\steamapps\common\Motor Town\MotorTown\Content\_next_pak' cmd //c "D:\MTLiveMap\modp.bat Arini_P" > $L/pack.log 2>&1
[ -s "$C/_next_pak/$N" ] && cmp Arini_P.pak "$C/_next_pak/$N" && t "ready $(stat -c %s "$C/_next_pak/$N")" || { echo "PACK FAILED"; tail -4 $L/pack.log; exit 1; }
