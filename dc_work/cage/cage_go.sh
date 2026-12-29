#!/bin/bash
# game closed (~2 min): the cage's solid roof and ropes -> mt_loader/out_cage29/RescueCage_2_P.pak (only SM_RescueCage, over the one in qxZap_BoaterTown_P). Installs NOTHING.
# The cooked mesh also lands in the editor's cooked output, so the next Boater Town build ships it by itself: then this pak can go.
set -eo pipefail; cd /d/MTLiveMap; export MSYS_NO_PATHCONV=1; R=DC/Vehicles/RescueCage; O=mt_loader/out_cage29
tasklist | grep -qiE "MotorTown-Win64|UnrealEditor" && { echo "game or Unreal running: not now"; exit 3; }; [ -f dc_work/BUILD_LOCK ] && { echo "a build is running"; exit 3; }
U=dc_work/UE_LOCK; ME="rescue cage $$"; (set -C; echo "$ME" > $U) || exit 3; trap '[ "$(cat $U 2>/dev/null)" = "$ME" ] && rm -f $U' EXIT
nice -n 19 python dc_work/editor/ue_worker.py "ONLY={'SM_RescueCage'}; exec(open(r'D:/MTLiveMap/dc_work/cage/w_import_cage.py').read())" 2>&1 | grep -E "CAGEIMP|Error|Traceback|Assert" | tee /dev/stderr | grep "CAGEIMP SM_RescueCage .*convex 13" >/dev/null || { echo "import failed"; exit 1; }
nice -n 19 python dc_work/editor/cook_dirs.py /Game/$R/SM_RescueCage 2>&1 | tail -3
C=$(python -c "import mt_paths;print(str(mt_paths.COOKED_CONTENT).replace(chr(92),'/'))"); [ "$C/$R/SM_RescueCage.uexp" -nt $U ] || { echo "not cooked"; exit 1; }
rm -rf $O/pak; D=$O/pak/RescueCage_2_P/MotorTown/Content/$R; mkdir -p $D; cp "$C/$R"/SM_RescueCage.u* $D/
tools/repak.exe pack $O/pak/RescueCage_2_P; cp $O/pak/RescueCage_2_P.pak $O/; tools/repak.exe list $O/RescueCage_2_P.pak; stat -c "%s bytes = LastSeenFingerprint" $O/RescueCage_2_P.pak; md5sum $O/RescueCage_2_P.pak $O/mt_plugin_BoaterTown.dll
