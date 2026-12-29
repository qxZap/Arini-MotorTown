# import + cook + pack the ghost ship (both plain asset work, never while another agent cooks):  bash ship.sh ["ONLY=['Upper'];"]
cd /d/MTLiveMap; export MSYS_NO_PATHCONV=1
if tasklist | grep -qi "UnrealEditor-Cmd"; then echo "another Unreal is running"; exit 1; fi
if [ -n "$1" ]; then python dc_work/editor/ue_worker.py "$1 exec(open(r'D:/MTLiveMap/dc_work/explore/ghost/w_import_ghost.py').read())"; else python dc_work/editor/ue_worker.py -f dc_work/explore/ghost/w_import_ghost.py; fi 2>&1 | grep -E "Traceback|Error:|GHOST|assert" | head
while tasklist | grep -qi MotorTown; do sleep 20; done   # nothing heavy while the user plays
python dc_work/editor/cook_dirs.py /Game/DC/Explore/Ghost | tail -2 && python dc_work/explore/ghost/pak.py
