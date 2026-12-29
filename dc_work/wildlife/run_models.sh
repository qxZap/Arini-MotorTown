#!/bin/bash
# 29 Dec 2026: the new animal models into the lab pak: import, cook, check, pack (game closed). Installs NOTHING.   bash dc_work/wildlife/run_models.sh
set -eo pipefail; cd /d/MTLiveMap; export MSYS_NO_PATHCONV=1
tasklist | grep -qiE "MotorTown-Win64|UnrealEditor" && { echo "game or Unreal running: not now"; exit 3; }
[ -f dc_work/BUILD_LOCK ] && { echo "a build is running"; exit 3; }
U=dc_work/UE_LOCK; ME="wildlife models $$"; (set -C; echo "$ME" > $U) || { echo "Unreal is in use: $(cat $U)"; exit 3; }
trap '[ "$(cat $U 2>/dev/null)" = "$ME" ] && rm -f $U' EXIT
LOG=dc_work/wildlife/run_models.log
nice -n 19 python dc_work/editor/ue_worker.py -f dc_work/wildlife/w_import_wildlife.py > $LOG 2>&1 || { tail -30 $LOG; exit 1; }
grep "WILDLIFE" $LOG | grep -E "mesh|assets"
nice -n 19 python dc_work/editor/cook_dirs.py /Game/DC/Wildlife 2>&1 | tail -3
C=$(python -c "import mt_paths;print(str(mt_paths.COOKED_CONTENT).replace(chr(92),'/'))")/DC/Wildlife
for a in M_WL_Animal SK_WL_Horse SK_WL_Horse_Pinto SK_WL_Tiger; do [ "$C/$a.uexp" -nt $U ] || { echo "$a was not cooked"; exit 1; }; done
python dc_work/weather_radar/check_vc.py "$C/M_WL_Animal.uexp"      # 0 = the animals would be black again
python dc_work/wildlife/pack_lab.py
echo "NOT installed. The old animals sit inside qxZap_BoaterTown_P.pak, which beats a plain WildlifeLab_P: install as WildlifeLab_2_P.pak"
