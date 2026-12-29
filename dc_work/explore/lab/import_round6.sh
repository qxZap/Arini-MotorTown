# round6: the 27 meshes mended after the user's review into Unreal, cooked, packed, sealed as lab/round6. Game closed. Installs nothing.   bash import_round6.sh [from step]
cd /d/MTLiveMap; X=dc_work/explore; L=$X/lab/import_round6.log; [ -z "$1" ] && : > $L; FROM=${1:-1}; export UE_IDLE=1 MSYS_NO_PATHCONV=1; N=0; G=/Game/DC/Explore
die() { echo "R6 STOP before $N: $1" | tee -a $L; exit 9; }
step() { N=$((N+1)); [ $N -lt $FROM ] && return
  [ -e dc_work/STOP_PERF ] && die STOP_PERF; tasklist | grep -qi MotorTown && die "the game runs"
  until (set -C; echo "explorer round6 $$" > dc_work/UE_LOCK) 2>/dev/null; do sleep 10; done; echo "== $N $1 $(date +%T)" >> $L; nice -n 19 "${@:3}" > $X/lab/import_round6_$N.txt 2>&1; rm -f dc_work/UE_LOCK
  grep -E "$2" $X/lab/import_round6_$N.txt | tail -2 | tee -a $L; grep -qE "$2" $X/lab/import_round6_$N.txt || { echo "R6 FAIL $N $1: $X/lab/import_round6_$N.txt" | tee -a $L; exit 1; }; }
imp() { step $1-import "$1 $3 imported, 0 wrong" python dc_work/editor/ue_worker.py "${4:+$4 }ONLY=[$(printf "'%s'," $5)]; exec(open(r'D:/MTLiveMap/$X/$2/w_import_$2.py').read())"; step $1-cook "$3/$3 cooked" python dc_work/editor/cook_dirs.py $(for m in $5; do echo $G/$6_$m; done); }
imp HOUSE house 4 "" "Attic Cellar Junk Upper" House/SM_EX_House
imp GHOST ghost 2 "" "Deck Hold" Ghost/SM_EX_Ghost
imp ESTATE estate 8 "" "Casks Rubble Ruin0 Ruin1 Ruin2 Ruin3 VaultWell Wheel" Estate/SM_EX_Estate
imp WRECK wreck 13 "WORK='work_s2';" "FerryDeck GiantHall LinerADeck LinerAHall LinerBDeck LinerBHall SilentDeck SilentHall SilentHull SubADeck SubAHull SubCHull TankerHall" Wreck/SM_EX_Wreck
cd $X; for p in House Ghost Estate_2 Wreck; do cp -n lab/Explore${p}_P.pak lab/Explore${p}_P.pak.bak_2026-12-29_review; done
for d in house ghost estate wreck; do SET2=1 python $d/pak.py >> lab/import_round6.log 2>&1 || { echo "R6 FAIL pack $d"; exit 1; }; done
bash lab/seal_round6.sh ExploreHouse_P.pak=lab/ExploreHouse_P.pak ExploreGhost_P.pak=lab/ExploreGhost_P.pak ExploreWreck_P.pak=lab/ExploreWreck_P.pak | tee -a lab/import_round6.log && echo "R6 DONE $(date +%T)" | tee -a lab/import_round6.log
