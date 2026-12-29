#!/bin/bash
# 29 Dec 2026 night: levels export + boats + island. Staged only, NOT installed.
cd /d/MTLiveMap
for i in $(seq 120); do [ -f dc_work/BUILD_LOCK ] || break; sleep 10; done
export MTMI_JOBS=8; powershell -c "(Get-Process -Id $(cat /proc/$$/winpid)).PriorityClass=\"BelowNormal\""
unset LEVEL_MERGE_JSON LEVEL_MERGE_DISTRICT LEVEL_MERGE_DRY MTMI_PARTS_DIR MTMI_UE_SHARD UE_LEVEL_WORKER_LEVEL MTMI_SKIP_BUS_ROUTES MTMI_DROP_KEYS MTMI_COURSES MSYS_NO_PATHCONV
C="/d/SteamLibrary/steamapps/common/Motor Town/MotorTown/Content"; N=qxZap_BoaterTown_P.pak; L=dc_work/round_1229; mkdir -p $L
[ -f dc_work/BUILD_LOCK ] && { echo locked; exit 1; }; tasklist | grep -qiE "MTBPInjector.exe|UnrealEditor.exe" && { echo busy; exit 1; }
t() { echo "[$(date +%H:%M)] $*"; }
echo "main | island 1229" > dc_work/BUILD_LOCK; trap 'rm -f dc_work/BUILD_LOCK static_meshes_parts/mp_AircraftBays_00000.jsonl' EXIT
# our own loose paks would be read as "another mod's copy" and edited twice; the aircraft rows resolve only while their lab pak is installed
H="$C/_hold_1229"; mkdir -p "$H"
back() { rm -f "$C/Paks/AircraftLab_1_P.pak"; mv -n "$H"/*.pak "$C/Paks/" 2>/dev/null; rmdir "$H"; rm -f dc_work/BUILD_LOCK static_meshes_parts/mp_AircraftBays_00000.jsonl; }
trap back EXIT
for p in TrawlerArcs_3_P WeatherRadar_2_P StormSounds_2_P ExploreEstate_2_P ExploreSites_2_P ExploreWreck_2_P; do mv "$C/Paks/$p.pak" "$H/" || exit 1; done
cp "$C/_disabled_paks/merged_into_BoaterTown_2026-12-28/AircraftLab_1_P.pak" "$C/Paks/" || exit 1
cp dc_work/aircraft/mp_AircraftBays_00000.jsonl static_meshes_parts/
t island
MTMI_LAMP_CELLS=1 MTMI_SMA_CELLS=1 cmd //c "D:\MTLiveMap\build.bat --skip-pack" > $L/build.log 2>&1; R=$?; echo "build exit $R"
grep -aE "spawner:.*(dropped|skip)|not found|Traceback|ERROR" $L/build.log | head -12; grep -aE "LAMP_CELLS|routes? (added|resolved)" $L/build.log | cut -c1-200 | head; grep -aq "spawner:.*C0730.*skipped" $L/build.log && { echo "AIRCRAFT NOT PLACED"; exit 1; }; [ $R = 0 ] || exit 1
python dc_work/check_refs.py || { echo "REFS MISSING"; exit 1; }
t pack; mkdir -p "$C/_next_pak"; rm -f "$C/_next_pak/$N"
MTMI_LAYER=vanilla MTMI_PAK_PREFIX=qxZap_ MTMI_PAK_PREFIX_SET=1 MTMI_RELEASE_NAME=BoaterTown MTMI_GAME_PAKDIR='D:\SteamLibrary\steamapps\common\Motor Town\MotorTown\Content\_next_pak' cmd //c "D:\MTLiveMap\modp.bat Arini_P" > $L/pack.log 2>&1
[ -s "$C/_next_pak/$N" ] && cmp Arini_P.pak "$C/_next_pak/$N" && t "ready $(stat -c %s "$C/_next_pak/$N")" || { echo "PACK FAILED"; tail -4 $L/pack.log; exit 1; }
MTMI_VERIFY_PAK="D:\\SteamLibrary\\steamapps\\common\\Motor Town\\MotorTown\\Content\\_next_pak\\$N" MTMI_LAYER=vanilla MTMI_PAK_PREFIX=qxZap_ MTMI_PAK_PREFIX_SET=1 MTMI_RELEASE_NAME=BoaterTown python verify_build.py > $L/verify.log 2>&1; echo "verify exit $?"; tail -4 $L/verify.log
t done
