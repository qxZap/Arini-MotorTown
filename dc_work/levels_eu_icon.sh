#!/bin/bash
# 26 Dec 2026: the European dealer's own Car Dealer icon into Mangalia_S_West, then that one district's export
cd /d/MTLiveMap; export MSYS_NO_PATHCONV=1 UE_LEVEL_WORKER_FLOOR_GB=5 UE_LEVEL_WORKER_LEVEL=/Game/Mangalia/Mangalia_S_West
unset MTMI_PARTS_DIR LEVEL_MERGE_DRY LEVEL_MERGE_FORCE
[ -f dc_work/BUILD_LOCK ] && { echo locked; exit 1; }; tasklist | grep -qiE "MotorTown-Win64|UnrealEditor.exe" && { echo "game or editor open"; exit 1; }
echo "main | EU dealer icon" > dc_work/BUILD_LOCK; trap 'rm -f dc_work/BUILD_LOCK' EXIT
cp static_meshes_parts/smmang_S_West_00000.jsonl dc_work/smmang_S_West.before.jsonl
LEVEL_MERGE_JSON='dc_work\metropolis\level_merge\level_merge_dealer27_EU_icon.json' LEVEL_MERGE_DISTRICT=S_West python dc_work/editor/ue_level_worker.py dc_work/metropolis/level_merge_apply.py > dc_work/_lvl.tmp 2>&1
grep -aE "resolved|saved|FAILED|LEVELWORKER:|Error:" dc_work/_lvl.tmp | cut -c1-250; grep -aq " 0 not found" dc_work/_lvl.tmp || exit 1
MTMI_UE_SHARD=smmang_S_West python dc_work/editor/ue_level_worker.py ue.py > dc_work/_exp.tmp 2>&1; echo "export exit $?"
wc -l dc_work/smmang_S_West.before.jsonl static_meshes_parts/smmang_S_West_*.jsonl; diff <(sort dc_work/smmang_S_West.before.jsonl) <(sort static_meshes_parts/smmang_S_West_*.jsonl) | cut -c1-200 | head
