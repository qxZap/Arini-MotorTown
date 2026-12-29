cd /d/MTLiveMap/dc_work/explore; L=/d/MTLiveMap/dc_work/UE_LOCK; B=$(ls -d "/c/Program Files/Blender Foundation/"*/blender.exe | tail -1)
(cd estate; nice -n 15 "$B" -b -P export.py 2>&1 | grep -E "Error|Traceback|meshes")
until ! tasklist | grep -qiE "UnrealEditor-Cmd" && (set -C; echo "estate pak $$ $(date +%T)" > $L) 2>/dev/null; do sleep 5; done; trap "rm -f $L" EXIT
nice -n 15 bash estate/ship_now.sh; cp "$TEMP/mtla_cook_dirs_0.log" estate/work/cook.log; echo RESHIPPED
