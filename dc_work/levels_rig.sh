#!/bin/bash
# 26 Dec 2026: the oil rig's life layer into testeziarna, then that level's export (Mangalia's exports stay as they are)
cd /d/MTLiveMap; export MSYS_NO_PATHCONV=1 UE_LEVEL_WORKER_FLOOR_GB=5 UE_LEVEL_WORKER_LEVEL=/Game/testeziarna UE_LEVEL_WORKER_TIMEOUT=1500
unset MTMI_PARTS_DIR MTMI_UE_SHARD
[ -f dc_work/BUILD_LOCK ] && { echo locked; exit 1; }; tasklist | grep -qiE "MotorTown-Win64|UnrealEditor.exe" && { echo "game or editor open"; exit 1; }
echo "main | oil rig into the level" > dc_work/BUILD_LOCK; trap 'rm -f dc_work/BUILD_LOCK' EXIT
sort static_meshes_parts/sm_*.jsonl > dc_work/sm_before.txt
python dc_work/editor/ue_level_worker.py ue.py > dc_work/_exp.tmp 2>&1; echo "export exit $?"; python harbour_level.py | tail -2
sort static_meshes_parts/sm_*.jsonl > dc_work/sm_after.txt; wc -l dc_work/sm_before.txt dc_work/sm_after.txt
comm -13 dc_work/sm_before.txt dc_work/sm_after.txt | cut -c1-170 | head -25; echo "--- gone"; comm -23 dc_work/sm_before.txt dc_work/sm_after.txt | cut -c1-170 | head
