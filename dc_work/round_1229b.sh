#!/bin/bash
# 29 Dec 2026 noon: aircraft lab pak + boats + island + merge. Levels are exported already. Nothing is installed; works with the game open.
cd /d/MTLiveMap
jobs_() { tasklist | grep -qi motortown-win64 && export MTMI_JOBS=3 || export MTMI_JOBS=8; }
powershell -NoProfile -c "(Get-Process -Id $(cat /proc/$$/winpid)).PriorityClass='BelowNormal'"
unset LEVEL_MERGE_JSON LEVEL_MERGE_DISTRICT LEVEL_MERGE_DRY MTMI_PARTS_DIR MTMI_UE_SHARD UE_LEVEL_WORKER_LEVEL MTMI_SKIP_BUS_ROUTES MTMI_DROP_KEYS MTMI_COURSES MSYS_NO_PATHCONV
C="/d/SteamLibrary/steamapps/common/Motor Town/MotorTown/Content"; N=qxZap_BoaterTown_P.pak; L=dc_work/round_1229b; A=dc_work/aircraft/AircraftLab_1_P.pak; mkdir -p $L
t() { echo "[$(date +%H:%M)] $*"; }
tasklist | grep -qiE "MTBPInjector.exe|UnrealEditor.exe" && { echo busy; exit 1; }; [ -e "$C/Paks/AircraftLab_1_P.pak" ] && { echo "a lab pak is installed"; exit 1; }
(set -C; echo "main | round 1229b" > dc_work/BUILD_LOCK) || exit 1
trap 'rm -f "$C/Paks/AircraftLab_1_P.pak" dc_work/BUILD_LOCK static_meshes_parts/mp_AircraftBays_00000.jsonl' EXIT
if [ "$1" != island ]; then      # island = the aircraft pak and the boats are staged already
t aircraft lab; jobs_; tools/repak.exe list $A | sort > $L/lab_old.txt; cp -n $A $A.bak_2026-12-29b
python dc_work/aircraft/build_lab.py > $L/lab.log 2>&1 || { echo "LAB FAILED"; tail -8 $L/lab.log; exit 1; }
tools/repak.exe list $A | sort > $L/lab_new.txt; diff $L/lab_old.txt $L/lab_new.txt; diff $L/lab_old.txt $L/lab_new.txt | grep "^[<>]" | grep -v 0MGM0D && { echo "LAB LOST OR GAINED OTHER FILES"; exit 1; }
t boats
cp dc_work/update_1222/build_boats_0721.sh ./_bb0721.sh && BOATS_NO_DEPLOY=1 bash _bb0721.sh > $L/boats.log 2>&1; R=$?; rm -f _bb0721.sh
echo "boats exit $R"; grep -aE "STOP|FAIL|rejected|STAGED" $L/boats.log | cut -c1-200 | head -12; [ $R = 0 ] && grep -aqE "^STAGED|staged only" $L/boats.log || { echo "BOATS NOT STAGED"; tail -5 $L/boats.log; exit 1; }
fi
cp $A "$C/Paks/" || exit 1        # the aircraft rows resolve only while their pak is installed; the trap takes it out again
cp dc_work/aircraft/mp_AircraftBays_00000.jsonl static_meshes_parts/
t island; jobs_
MTMI_LAMP_CELLS=1 MTMI_SMA_CELLS=1 cmd //c "D:\MTLiveMap\build.bat --skip-pack" > $L/build.log 2>&1; R=$?; echo "build exit $R"
grep -aE "spawner:.*(dropped|skip)|not found|Traceback|ERROR" $L/build.log | head -12; grep -aE "LAMP_CELLS|routes? (added|resolved)" $L/build.log | cut -c1-200 | head; grep -aq "spawner:.*C0730.*skipped" $L/build.log && { echo "AIRCRAFT NOT PLACED"; exit 1; }; [ $R = 0 ] || exit 1
python dc_work/check_refs.py || { echo "REFS MISSING"; exit 1; }
rm -f "$C/Paks/AircraftLab_1_P.pak"
t pack; mkdir -p "$C/_next_pak"; rm -f "$C/_next_pak/$N"
MTMI_LAYER=vanilla MTMI_PAK_PREFIX=qxZap_ MTMI_PAK_PREFIX_SET=1 MTMI_RELEASE_NAME=BoaterTown MTMI_GAME_PAKDIR='D:\SteamLibrary\steamapps\common\Motor Town\MotorTown\Content\_next_pak' cmd //c "D:\MTLiveMap\modp.bat Arini_P" > $L/pack.log 2>&1
[ -s "$C/_next_pak/$N" ] && cmp Arini_P.pak "$C/_next_pak/$N" && t "ready $(stat -c %s "$C/_next_pak/$N")" || { echo "PACK FAILED"; tail -4 $L/pack.log; exit 1; }
MTMI_VERIFY_PAK="D:\\SteamLibrary\\steamapps\\common\\Motor Town\\MotorTown\\Content\\_next_pak\\$N" MTMI_LAYER=vanilla MTMI_PAK_PREFIX=qxZap_ MTMI_PAK_PREFIX_SET=1 MTMI_RELEASE_NAME=BoaterTown python verify_build.py > $L/verify.log 2>&1; echo "verify exit $?"; tail -4 $L/verify.log
t merge; rm -f dc_work/mp_pack/$N; python dc_work/mp_pack/merge2.py > $L/merge.log 2>&1; R=$?; echo "merge exit $R"; tail -4 $L/merge.log
t done; exit $R
