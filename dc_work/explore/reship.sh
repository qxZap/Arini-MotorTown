# reship.sh: export, import, cook, pack each of these again, one after the other:  bash reship.sh house ghost estate wreck
# Unreal is shared by all agents through dc_work/UE_LOCK (28 Dec 2026); Blender may run beside anything; nothing starts while the game runs.
B=$(ls -d "/c/Program Files/Blender Foundation/"*/blender.exe | tail -1); cd /d/MTLiveMap/dc_work/explore; L=/d/MTLiveMap/dc_work/UE_LOCK; ME="reship $$ $(date +%T)"
drop() { [ "$(cat $L 2>/dev/null)" = "$ME" ] && rm -f $L; }; trap drop EXIT; trap 'exit 1' INT TERM
for w in "$@"; do
  while tasklist | grep -qi MotorTown; do sleep 5; done
  (cd $w; nice -n 10 "$B" -b -P export.py 2>&1 | grep -E "Error|Traceback|meshes")
  until ! tasklist | grep -qiE "MotorTown|UnrealEditor-Cmd" && (set -C; echo "$ME" > $L) 2>/dev/null; do sleep 5; done
  nice -n 10 bash $w/ship.sh; cp "$TEMP/mtla_cook_dirs_0.log" $w/work/cook.log; drop
done; echo RESHIPPED
