#!/bin/bash
# 26 Dec 2026: the rig's zone, homes, workplaces and the three helicopter stops into testeziarna + Mangalia_Airport, both exports, then the
# configs that name them (zones.json, bus_routes.json, .env residents). "dry" as argument = place and check only.
cd /d/MTLiveMap; export MSYS_NO_PATHCONV=1 UE_LEVEL_WORKER_FLOOR_GB=5 UE_LEVEL_WORKER_TIMEOUT=1500 RIG_DRY=0; [ "$1" = dry ] && export RIG_DRY=1
unset MTMI_PARTS_DIR MTMI_UE_SHARD
[ -z "$RZ_HOLDS_LOCK" ] && [ -f dc_work/BUILD_LOCK ] && { echo locked; exit 1; }; grep -q "^perf" dc_work/GAME_LOCK 2>/dev/null && { echo "perf session"; exit 1; }
tasklist | grep -qiE "MotorTown-Win64|UnrealEditor.exe" && { echo "game or editor open"; exit 1; }
[ -z "$RZ_HOLDS_LOCK" ] && { echo "main | rig zone into the levels" > dc_work/BUILD_LOCK; trap 'rm -f dc_work/BUILD_LOCK' EXIT; }
for L in testeziarna:/Game/testeziarna:sm Mangalia_Airport:/Game/Mangalia/Mangalia_Airport:smmang_Airport; do
  IFS=: read N P S <<< "$L"; export UE_LEVEL_WORKER_LEVEL=$P
  rm -f dc_work/_rigzone_result.txt; python dc_work/editor/ue_level_worker.py dc_work/rig/r26/w_rigzone.py > dc_work/_lvl.tmp 2>&1; cat dc_work/_rigzone_result.txt >> dc_work/_lvl.tmp; grep -aE "RIGZONE|FAILED|Error:|Assertion|LEVELWORKER" dc_work/_lvl.tmp | cut -c1-250 | head -5
  if [ "$RIG_DRY" = 1 ]; then grep -aq "RIGZONE dry run" dc_work/_lvl.tmp || exit 1; continue; fi
  grep -aq "RIGZONE saved" dc_work/_lvl.tmp || exit 1
  sort static_meshes_parts/${S}_[0-9]*.jsonl > dc_work/rz_${S}_before.txt; [ $S = sm ] && unset MTMI_UE_SHARD || export MTMI_UE_SHARD=$S
  python dc_work/editor/ue_level_worker.py ue.py > dc_work/_exp.tmp 2>&1; echo "export exit $?"; [ $S = sm ] && python harbour_level.py | tail -2
  sort static_meshes_parts/${S}_[0-9]*.jsonl > dc_work/rz_${S}_after.txt
  echo "$S added $(comm -13 dc_work/rz_${S}_before.txt dc_work/rz_${S}_after.txt | wc -l), ours $(comm -13 dc_work/rz_${S}_before.txt dc_work/rz_${S}_after.txt | grep -cE '"(Zone_NorthOilRig_|Home_Rig_Crew_|Work_Rig_|WorkPlant_Rig_|BusStop_(North_Oil_Rig_Helideck|Jeju_Airport_Helipad|Mangalia_Airport_Helipad)")'), gone $(comm -23 dc_work/rz_${S}_before.txt dc_work/rz_${S}_after.txt | wc -l)"
  comm -3 dc_work/rz_${S}_before.txt dc_work/rz_${S}_after.txt | grep -vE 'NorthOilRig_|_Rig_|_Helideck|_Helipad' | cut -c1-200 | head
done
[ "$RIG_DRY" = 1 ] && exit 0
for K in North_Oil_Rig_Helideck Jeju_Airport_Helipad Mangalia_Airport_Helipad; do grep -hq "BusStop_$K\"" static_meshes_parts/sm_*.jsonl static_meshes_parts/smmang_Airport_*.jsonl || { echo "$K not exported, configs untouched"; exit 1; }; done
for f in zones.json bus_routes.json; do cmp -s $f $f.bak_2026-12-26_rigzone || { echo "$f changed meanwhile: merge dc_work/rig/r26/staged/$f by hand"; exit 1; }; cp dc_work/rig/r26/staged/$f $f; done
grep -q "^MTMI_POP_RESIDENTS" .env || printf '\n# 26 Dec 2026: residents of the whole map (build.bat default 750); 800 keeps every zone as it was with the oil rig in, which gets ~50.\nMTMI_POP_RESIDENTS=800\n' >> .env
echo "configs in"
