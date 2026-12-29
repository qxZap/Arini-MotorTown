#!/bin/bash
# 29 Dec 2026: both dealers. Forecourts (stray bars gone, flat joints, gentle ramps, level with the pavement), 18 street tiles (no kerb strip
# across the car park entrances), Steel Wedge + Static Bolt to the American house. Game and editor CLOSED, no build. Replaces ramps_go.sh.
cd /d/MTLiveMap; export MSYS_NO_PATHCONV=1 UE_LEVEL_WORKER_FLOOR_GB=5; unset UE_LEVEL_WORKER_LEVEL LEVEL_MERGE_JSON LEVEL_MERGE_DISTRICT LEVEL_MERGE_DRY LEVEL_MERGE_FORCE MTMI_PARTS_DIR MTMI_UE_SHARD
ls dc_work/GAME_LOCK dc_work/BUILD_LOCK 2>/dev/null && { echo "locked"; exit 1; }
tasklist | grep -qiE "MotorTown|UnrealEditor|MTBPInjector.exe" && { echo "game, editor or build running"; exit 1; }
ME="dealers $$ $(date +%T)"; (set -C; echo "$ME" > dc_work/UE_LOCK) 2>/dev/null || { echo "UE_LOCK held: $(cat dc_work/UE_LOCK)"; exit 1; }
trap '[ "$(cat dc_work/UE_LOCK)" = "$ME" ] && rm -f dc_work/UE_LOCK' EXIT
python dc_work/dealership/cars_move.py > dc_work/_dealers_plan.log 2>&1 || { tail -3 dc_work/_dealers_plan.log; echo "the levels changed since the plan: STOP"; exit 1; }
T="03_02 03_03 03_04 03_05 05_06 05_08 06_02 06_03 07_03 07_05 08_04 08_05 08_06 10_07 11_03 11_05 12_07 15_05"
P="/c/Users/Milea/Documents/Unreal Projects/MTMapAddon/Content/DC"; B=dc_work/dealership/uasset_bak_2026-12-29; mkdir -p $B
for i in EU US; do cp -n "$P/Dealership/SM_DLR_${i}_Lot.uasset" $B/ || exit 1; done; for t in $T; do cp -n "$P/Metropolis/Surface/SM_MP_Surf_$t.uasset" $B/ || exit 1; done
for i in EU US; do
  python dc_work/editor/ue_worker.py "ID='$i'; ONLY='_Lot'; exec(open(r'D:/MTLiveMap/dc_work/dealership/w_import_dealer.py',encoding='utf8').read())" > dc_work/_dealers_$i.log 2>&1 \
    && grep -q "DEALERIMPORT done $i" dc_work/_dealers_$i.log || { tail -5 dc_work/_dealers_$i.log; echo "import $i FAILED"; exit 1; }
done; echo "forecourts in $(date +%H:%M)"
N=$(for t in $T; do printf "'SM_MP_Surf_%s'," $t; done)
python dc_work/editor/ue_worker.py "ONLY='surface'; NAMES={$N}; exec(open(r'D:/MTLiveMap/dc_work/metropolis/w_import_city.py').read())" > dc_work/_dealers_surf.log 2>&1 && grep -q "Surface done 18" dc_work/_dealers_surf.log || { tail -5 dc_work/_dealers_surf.log; echo "street import FAILED"; exit 1; }
python dc_work/editor/cook_dirs.py /Game/DC/Dealership $(for t in $T; do echo /Game/DC/Metropolis/Surface/SM_MP_Surf_$t; done) > dc_work/_dealers_cook.log 2>&1 || { tail -5 dc_work/_dealers_cook.log; echo "cook FAILED"; exit 1; }; echo "street in, cooked $(date +%H:%M)"
for d in N_Mid S_West; do
  LEVEL_MERGE_JSON='dc_work\metropolis\level_merge\level_merge_dealers29.json' LEVEL_MERGE_DISTRICT=$d UE_LEVEL_WORKER_LEVEL=/Game/Mangalia/Mangalia_$d python dc_work/editor/ue_level_worker.py dc_work/metropolis/level_merge_apply.py > dc_work/_dealers_$d.log 2>&1
  grep -aE "resolved|saved|FAILED|Error" dc_work/_dealers_$d.log | tail -3; grep -q "$d saved" dc_work/_dealers_$d.log || { echo "level $d NOT saved: STOP (put the first one back from handedit_backup if it was saved)"; exit 1; }
done
echo "DEALERS READY $(date +%H:%M): now the level export (from_editor.py) and a full build"
