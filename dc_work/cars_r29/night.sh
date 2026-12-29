#!/bin/bash
# 29 Dec 2026 review 2, before the boats build: the nine re-cut cars and the ShaleCoupe dash into Unreal, cooked, checked. Game closed. Prints CARS READY, or stops with exit code 1. The rest of the round is configs, picked up by build_boats_0721.sh.
cd /d/MTLiveMap; export MSYS_NO_PATHCONV=1
grep -q '"SherpaSix": (-253.8' car_fixes.py && grep -q 'REAR_SCREEN = ' car_fixes.py && grep -q 'DashboardMeshLocation=-3:0:5.3' vehicles_boats_0721.json && python -X utf8 car_fixes.py && python -X utf8 race_drive.py | tail -1 | grep -q ok || { echo "STOP: the sources are not the 29 Dec ones"; exit 1; }
CARS="SherpaSix SteelWedge ZenkiTourer HarborSport ShaleCoupe SableGTX OnyxRacer SunRoadster CrimsonStrike" DASH="ShaleCoupe" PARTS="SM_SherpaSix_Tailgate SM_SteelWedge_Tailgate" bash dc_work/cars_sig/ship.sh || exit 1
python dc_work/editor/ue_worker.py -f dc_work/cars_r29/w_gate.py > dc_work/cars_r29/gate.log 2>&1; grep -a "GATE" dc_work/cars_r29/gate.log
grep -aq "GATE CHECK ok" dc_work/cars_r29/gate.log && echo "[$(date +%H:%M)] CARS READY" || { echo "STOP: a tailgate came in wrong"; exit 1; }
