L=/d/MTLiveMap/dc_work/UE_LOCK; until (set -C; echo "estate door pictures $$ $(date +%T)" > $L) 2>/dev/null; do sleep 10; done; trap "rm -f $L" EXIT
nice -n 19 "$(ls -d "/c/Program Files/Blender Foundation/"*/blender.exe | tail -1)" -b -P door_view.py -- > work/door/log.txt 2>&1; grep -E "Error|line " work/door/log.txt
