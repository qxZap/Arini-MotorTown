#!/bin/bash
# 29 Dec 2026, round B: police bays 8-10 as parking spaces, the two shops out of Dasa harbour, new level exports, world map redrawn. Editor and game CLOSED, no build. Can be run again: finished steps are skipped.
cd /d/MTLiveMap; export MSYS_NO_PATHCONV=1; unset UE_LEVEL_WORKER_LEVEL LEVEL_MERGE_JSON LEVEL_MERGE_DISTRICT LEVEL_MERGE_DRY LEVEL_MERGE_FORCE MTMI_PARTS_DIR MTMI_UE_SHARD
powershell -NoProfile -c "(Get-Process -Id $(cat /proc/$$/winpid)).PriorityClass='BelowNormal'"
ME="map29b $$ $(date +%T)"; until (set -C; echo "$ME" > dc_work/UE_LOCK) 2>/dev/null; do sleep 30; done
trap '[ "$(cat dc_work/UE_LOCK 2>/dev/null)" = "$ME" ] && rm -f dc_work/UE_LOCK; [ "$(cat dc_work/BUILD_LOCK 2>/dev/null)" = "$ME" ] && rm -f dc_work/BUILD_LOCK' EXIT
tasklist | grep -qiE "MotorTown-Win64|UnrealEditor|MTBPInjector.exe" && { echo "game, editor or build running"; exit 1; }
(set -C; echo "$ME" > dc_work/BUILD_LOCK) 2>/dev/null || { echo "BUILD_LOCK: $(cat dc_work/BUILD_LOCK)"; exit 1; }
L=dc_work/_map29b; B=dc_work/metropolis/handedit_backup/levels_2026-12-29b_map; C="/c/Users/Milea/Documents/Unreal Projects/MTMapAddon/Content"; mkdir -p $B
cp -n "$C/testeziarna.umap" "$C/Mangalia/Mangalia_S_Mid.umap" $B/ && cp -n static_meshes_parts/sm_00000.jsonl static_meshes_parts/smmang_*_00000.jsonl static_meshes_parts/map.png T_WorldMap_Jeju.png $B/ || { echo "backup FAILED"; exit 1; }
if ! grep -q "S_Mid saved" ${L}_police.log 2>/dev/null; then
  LEVEL_MERGE_JSON='dc_work\metropolis\level_merge\level_merge_policeparking.json' LEVEL_MERGE_DISTRICT=S_Mid UE_LEVEL_WORKER_LEVEL=/Game/Mangalia/Mangalia_S_Mid python dc_work/editor/ue_level_worker.py dc_work/metropolis/level_merge_apply.py > ${L}_police.log 2>&1
  grep -aE "resolved|saved|FAILED|Error" ${L}_police.log | tail -3; grep -q "S_Mid saved" ${L}_police.log || { echo "S_Mid NOT saved"; exit 1; }
fi
if ! grep -q "DASASHOPS removed=5 saved=True" ${L}_dasa.log 2>/dev/null; then
  python dc_work/editor/ue_level_worker.py dc_work/editor/w_dasa_shops_out.py > ${L}_dasa.log 2>&1
  grep -aE "DASASHOPS|Error|LEVELWORKER:" ${L}_dasa.log | tail -3; grep -q "DASASHOPS removed=5 saved=True" ${L}_dasa.log || { echo "testeziarna NOT saved"; exit 1; }
fi
echo "[$(date +%H:%M)] levels done, export + world map"
python from_editor.py > ${L}_export.log 2>&1 || { tail -8 ${L}_export.log; echo "EXPORT FAILED"; exit 1; }
tail -4 ${L}_export.log; echo "MAP29B READY $(date +%H:%M)"
