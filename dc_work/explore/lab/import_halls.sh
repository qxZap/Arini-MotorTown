# second set: rock pieces, Silent Submarine, six richer finds into Unreal and cooked, one piece at a time, idle priority.   bash import_set2.sh [from step]
cd /d/MTLiveMap; X=dc_work/explore; L=$X/lab/import_halls.log; [ -z "$1" ] && : > $L; FROM=${1:-1}; export UE_IDLE=1 MSYS_NO_PATHCONV=1; N=0
free() { powershell -NoProfile -c "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB)"; }
step() { N=$((N+1)); [ $N -lt $FROM ] && return
  [ -e dc_work/STOP_PERF ] && { echo "SET2 STOP before $N: STOP_PERF" >> $L; exit 9; }; [ $(date +%H%M) -gt 1626 ] && [ $(date +%H%M) -lt 1720 ] && { echo "SET2 STOP before $N: FPS session" >> $L; exit 9; }
  M=$(free); [ $M -lt 30 ] && { echo "SET2 STOP before $N: only $M GB free" >> $L; exit 9; }
  until (set -C; echo "explorer set2 $$" > dc_work/UE_LOCK) 2>/dev/null; do sleep 10; done; echo "== $N $1 $(date +%T) $M GB free" >> $L; nice -n 19 "${@:3}" > $X/lab/import_halls_$N.txt 2>&1; rm -f dc_work/UE_LOCK
  grep -E "$2" $X/lab/import_halls_$N.txt | tail -3 >> $L; grep -qE "$2" $X/lab/import_halls_$N.txt || { echo "SET2 FAIL $N" >> $L; exit 1; }; }
W=dc_work/editor/ue_worker.py; C=dc_work/editor/cook_dirs.py; ids="JewelledChalice RoyalSceptre GoldenCat JewelCasket EnamelledEgg GreatSapphire"
step hall-import "WRECK 5 imported, 0 wrong" python $W "WORK='work_s2'; ONLY=['GiantHall', 'TankerHall', 'FerryHall', 'LinerAHall', 'LinerBHall']; exec(open(r'D:/MTLiveMap/$X/wreck/w_import_wreck.py').read())"
step hall-cook "5/5 cooked" python $C /Game/DC/Explore/Wreck/SM_EX_Wreck_GiantHall /Game/DC/Explore/Wreck/SM_EX_Wreck_TankerHall /Game/DC/Explore/Wreck/SM_EX_Wreck_FerryHall /Game/DC/Explore/Wreck/SM_EX_Wreck_LinerAHall /Game/DC/Explore/Wreck/SM_EX_Wreck_LinerBHall
echo "SET2 DONE" >> $L
