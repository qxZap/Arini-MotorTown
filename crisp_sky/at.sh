#!/bin/bash
# Run variant.sh at a wall-clock time, so the screenshot lands at a chosen in-game time (10 Nov 2026).
# The game clock is tied to real time: game minutes = (real minute * 24 + real second * 0.4 - 251) mod 1440,
# i.e. one game day per real hour (fitted from the overnight shots). A cycle takes ~3.5 min to reach its shot.
#   bash crisp_sky/at.sh HH:MM:SS <name> [build.py flags...]
t=$1; shift
target=$(date -d "$t" +%s); now=$(date +%s)
[ "$target" -gt "$now" ] && sleep $((target - now))   # already past (previous run overran): go now
bash /d/MTLiveMap/crisp_sky/variant.sh "$@"
