#!/bin/bash
# 29 Dec 2026: glass in the police doors + solid leaves. Before the island build; needs the editor worker free (dc_work/UE_LOCK) and the game closed.
set -e; cd /d/MTLiveMap; export MSYS_NO_PATHCONV=1
python dc_work/editor/ue_worker.py -f dc_work/police/w_import_doors.py
python dc_work/editor/cook_dirs.py /Game/DC/Police/SM_POL_Door_01 /Game/DC/Police/SM_POL_Door_02 /Game/DC/Police/SM_POL_Door_03 /Game/DC/Police/SM_POL_Door_06
C=$(python -c "import mt_paths; print(str(mt_paths.COOKED_CONTENT).replace(chr(92), '/'))")
for n in 01 02 03 06; do for e in uasset uexp; do [ -s "$C/DC/Police/SM_POL_Door_$n.$e" ] || { echo "NOT COOKED: SM_POL_Door_$n.$e"; exit 1; }; done
  grep -aq "PolygonPoliceStation/Materials/Alts/MI_PolygonPoliceStation_01_A" "$C/DC/Police/SM_POL_Door_$n.uasset" && grep -aq "DC/Police/Materials/MI_POL_Glass" "$C/DC/Police/SM_POL_Door_$n.uasset" || { echo "WRONG MATERIALS: $n"; exit 1; }; done
[ ! -e "$C/Models/PolygonPoliceStation/Materials/Alts/MI_PolygonPoliceStation_01_A.uasset" ] || { echo "the stand-in material was cooked: remove it"; exit 1; }
python -c "import bp_registry"; echo "DOORS READY for the island build"
