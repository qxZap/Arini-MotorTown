#!/bin/bash
# import -> cook -> items -> dc_work/electrician/lab/ElectricianLab_P.pak. Installs nothing. Not while a perf run holds dc_work/GAME_LOCK.
set -e; cd /d/MTLiveMap; export MSYS_NO_PATHCONV=1
case "$(cat dc_work/GAME_LOCK 2>/dev/null)" in perf*) echo "perf run: not now"; exit 3;; esac
LAB=${EL_LAB:-lab}; L=dc_work/electrician/$LAB/ElectricianLab_P; C="$L/MotorTown/Content"
[ "$1" = items ] || { python dc_work/editor/ue_worker.py -f dc_work/electrician/w_import_electric.py; python dc_work/editor/ue_worker.py -f dc_work/electrician/w_import_shop.py; python dc_work/editor/cook_dirs.py /Game/DC/Electrician; }
rm -rf "$L"; mkdir -p "$C/DC"; COOKED=$(python -c "import mt_paths;print(str(mt_paths.COOKED_CONTENT).replace(chr(92),'/'))")
cp -r "$COOKED/DC/Electrician" "$C/DC/"
python -X utf8 dc_work/electrician/electric_items.py
(cd dc_work/electrician/$LAB && ../../../tools/repak.exe pack ElectricianLab_P && ../../../tools/repak.exe list ElectricianLab_P.pak && stat -c "%s bytes = LastSeenFingerprint" ElectricianLab_P.pak)
