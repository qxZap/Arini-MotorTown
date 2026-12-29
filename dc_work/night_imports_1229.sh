#!/bin/bash
# 29 Dec: all imports before the builds, in order. Rerun resumes after the last DONE step (dc_work/night1229/done).
cd /d/MTLiveMap; O=dc_work/night1229; mkdir -p $O; touch $O/done
unset UE_LEVEL_WORKER_LEVEL LEVEL_MERGE_JSON LEVEL_MERGE_DISTRICT LEVEL_MERGE_DRY MTMI_PARTS_DIR MTMI_UE_SHARD MTMI_SKIP_BUS_ROUTES MTMI_DROP_KEYS MTMI_COURSES MTMI_SMA_CELLS MSYS_NO_PATHCONV VC_ONLY ONLY
step(){ n=$1; must=$2; shift 2; grep -qx "$n" $O/done && { echo "skip $n"; return; }
  tasklist | grep -qi "MotorTown-Win64" && { echo "STOP: game running before $n"; exit 1; }
  echo "== $n $(date +%T)"; ( set -o pipefail; bash -c "$*" ) > $O/$n.log 2>&1; r=$?
  if [ $r != 0 ] || { [ -n "$must" ] && ! grep -q "$must" $O/$n.log; }; then echo "FAILED $n (exit $r) $(date +%T)"; tail -15 $O/$n.log; exit 1; fi
  echo "$n" >> $O/done; echo "ok $n $(date +%T)"; }
step cars "CARS READY" 'bash dc_work/cars_r29/night.sh'
step forestay "" 'python dc_work/editor/ue_worker.py -f dc_work/ships_1224/w_trawler_forestay.py && MSYS_NO_PATHCONV=1 python dc_work/editor/cook_dirs.py /Game/DC/BoaterTown/Trawler/SM_Trawler_Walk'
step dealers "" 'bash dc_work/dealership/dealers_go.sh'
step doors "DOORS READY" 'bash dc_work/police/doors_go.sh'
step cage "" 'bash dc_work/cage/cage_go.sh'
step navalt "NAV ALT ok" 'python dc_work/editor/ue_worker.py -f dc_work/aircraft/air27/w_nav_alt.py && MSYS_NO_PATHCONV=1 python dc_work/editor/cook_dirs.py /Game/DC/Vehicles/Aircraft/M_Air_LitNav /Game/DC/Vehicles/Aircraft/M_Air_HaloNav'
step mapscreen "" 'bash dc_work/map_screen/build_pak.sh'
step wildlife "" 'bash dc_work/wildlife/run_models.sh'
step paint "" 'VC_ONLY="M_BT_VC M_BT_Net M_EX_VertexColor" bash dc_work/vc_fix/run_vc.sh'
step round6 "" 'bash dc_work/explore/lab/import_round6.sh'
echo "ALL IMPORTS DONE $(date +%T)"
