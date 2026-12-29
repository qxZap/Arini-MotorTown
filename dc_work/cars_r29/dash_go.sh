#!/bin/bash
# 29 Dec 2026: ShaleCoupe's dash alone into Unreal + cook, for an overlay (no boats build). Game closed. Prints DASH READY or STOP (exit 1).
cd /d/MTLiveMap; export MSYS_NO_PATHCONV=1; unset MTMI_MOD_NAME UE_LEVEL_WORKER_LEVEL; L=dc_work/cars_r29/dash_go.log; K=dc_work/UE_LOCK; ME="cars_r29 dash $$"; A=DC/Vehicles/ShaleCoupe/SM_ShaleCoupe_Dash
C="$(python -c 'import mt_paths; print(str(mt_paths.COOKED_CONTENT).replace(chr(92), "/"))')"; stop() { echo "STOP: $1 ($L)"; exit 1; }
tasklist | grep -qi "MotorTown-Win64\|UnrealEditor-Cmd" && { echo "STOP: the game or a worker is running"; exit 1; }
( set -C; echo "$ME" > $K ) 2>/dev/null || { echo "STOP: UE_LOCK held by $(cat $K)"; exit 1; }; trap 'rm -f $K' EXIT
python dc_work/editor/ue_worker.py "import os; os.environ['DC_DASH_ONLY']='ShaleCoupe'; exec(open(r'D:/MTLiveMap/dc_work/editor/import_car_dash.py').read()); exec(open(r'D:/MTLiveMap/dc_work/cars_r29/w_dash.py').read())" > $L 2>&1 || stop import
grep -aq "DASH .* ok" $L || stop "the mesh came in wrong"
T=$(date +%s); python dc_work/editor/cook_dirs.py /Game/$A >> $L 2>&1 || stop cook
for x in uasset uexp ubulk; do [ "$(stat -c %Y "$C/$A.$x" 2>/dev/null || echo 0)" -ge $T ] || stop "$x not cooked"; done
echo "DASH READY: $C/$A.uasset .uexp .ubulk"
