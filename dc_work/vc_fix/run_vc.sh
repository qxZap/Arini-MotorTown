#!/bin/bash
# after the user's OK, game closed: wire, cook and check the four materials (~2 min). Stages and installs NOTHING; prints the files to copy.   VC_ONLY="M_WL_Animal M_EX_VertexColor" bash run_vc.sh = only those
set -eo pipefail; cd /d/MTLiveMap; export MSYS_NO_PATHCONV=1; export VC_ONLY="${VC_ONLY:-M_BT_VC M_BT_Net M_WL_Animal M_EX_VertexColor}"
tasklist | grep -qiE "MotorTown-Win64|UnrealEditor" && { echo "game or Unreal running: not now"; exit 3; }; [ -f dc_work/BUILD_LOCK ] && { echo "a build is running"; exit 3; }
U=dc_work/UE_LOCK; ME="vc fix $$"; (set -C; echo "$ME" > $U) || exit 3; trap '[ "$(cat $U 2>/dev/null)" = "$ME" ] && rm -f $U' EXIT
nice -n 19 python dc_work/editor/ue_worker.py -f dc_work/vc_fix/w_fix_vc.py 2>&1 | grep -E "VCFIX|Error|Traceback"
COOKED=$(python -c "import mt_paths;print(str(mt_paths.COOKED_CONTENT).replace(chr(92),'/'))"); P=(); for m in $VC_ONLY; do case $m in M_BT_*) P+=(DC/BoaterTown/Fishing/$m);; M_WL_*) P+=(DC/Wildlife/$m);; M_EX_*) P+=(DC/Explore/$m);; *) echo "unknown $m"; exit 1;; esac; done
nice -n 19 python dc_work/editor/cook_dirs.py "${P[@]/#//Game/}" 2>&1 | tail -3
for p in "${P[@]}"; do [ "$COOKED/$p.uexp" -nt $U ] || { echo "$p was not cooked"; exit 1; }; python dc_work/weather_radar/check_vc.py "$COOKED/$p.uexp"; md5sum "$COOKED/$p".u*; done
