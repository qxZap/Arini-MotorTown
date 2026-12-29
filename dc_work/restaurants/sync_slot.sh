#!/bin/bash
# waits for 1227d and the game, then makes the level Mangalia_Highland and exports it (27 Dec 2026)
cd /d/MTLiveMap; [ "$1" = clear ] || { echo "only after the coordinator says clear: sync_slot.sh clear"; exit 1; }; S=dc_work/restaurants/sync; mkdir -p $S; say(){ echo "[$(date +%H:%M)] $*"; }
busy(){ [ -e dc_work/STOP_PERF ] || tasklist | grep -qiE "MotorTown-Win64|UnrealEditor|MTBPInjector.exe"; }
until grep -qE "ready|FAILED|exit [1-9]|MISSING|NOT STAGED|busy|locked" dc_work/round_1227d.log && [ ! -e dc_work/BUILD_LOCK ]; do sleep 20; done; say "1227d over: $(tail -1 dc_work/round_1227d.log)"
while :; do
  if [ ! -e dc_work/BUILD_LOCK ] && ! busy && (set -C; echo "levels | $(date +%H:%M:%S) | Highland" > dc_work/GAME_LOCK) 2>/dev/null; then
    sleep 10; grep -q "^levels" dc_work/GAME_LOCK && ! busy && [ ! -e dc_work/BUILD_LOCK ] && break; grep -q "^levels" dc_work/GAME_LOCK && rm -f dc_work/GAME_LOCK
  fi; sleep 20
done
echo "levels | Highland" > dc_work/BUILD_LOCK; trap 'grep -q "^levels" dc_work/GAME_LOCK && rm -f dc_work/GAME_LOCK; grep -q "^levels" dc_work/BUILD_LOCK && rm -f dc_work/BUILD_LOCK' EXIT
say slot; export MSYS_NO_PATHCONV=1 UE_LEVEL_WORKER_FLOOR_GB=5
python dc_work/restaurants/after_1227d.py || exit 1
cp dc_work/metropolis/level_owned.json dc_work/metropolis/level_owned.json.bak_2026-12-27_mines
python dc_work/editor/ue_worker.py -f dc_work/restaurants/w_highland_assets.py > $S/assets.log 2>&1; say "assets exit $?"; grep -E "made:|Error|assert" $S/assets.log | tail -20
UE_LEVEL_WORKER_LEVEL=/Game/AddonMap python dc_work/editor/ue_level_worker.py dc_work/restaurants/w_highland_level.py > $S/level.log 2>&1; say "level exit $?"; grep -E "saved|owns|Error|assert|changed" $S/level.log | tail
[ -n "$HL_NOEXPORT" ] && exit 0     # 28 Dec 2026: levels_t3.sh follows with the full export
LEVEL_MERGE_DRY=1 LEVEL_MERGE_DISTRICT=S_East LEVEL_MERGE_JSON='dc_work\metropolis\level_merge\level_merge_restaurants.json' UE_LEVEL_WORKER_LEVEL=/Game/Mangalia/Mangalia_S_East python dc_work/editor/ue_level_worker.py dc_work/metropolis/level_merge_apply.py > $S/dry.log 2>&1; grep -E "resolved|Error" $S/dry.log
MTMI_FROM_EDITOR_NO_MAP=1 python from_editor.py > $S/export.log 2>&1; say "export exit $?"; tail -4 $S/export.log
