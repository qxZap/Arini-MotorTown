#!/bin/bash
# Like variant.sh, but stays in game for a while and keeps shooting (one shot per ~1 game hour), then closes.
# The game clock only runs while a session is hosted (~24x), so this is how to reach night without relaunching.
#   bash crisp_sky/hold.sh <name> <shots> [build.py flags...]
set -u
name=$1; n=$2; shift 2
S='C:\Users\Milea\AppData\Local\Temp\claude\31bf77a1938365c3\794a44e9-8c38-4be9-94a2-39032faec852\scratchpad'
cd /d/MTLiveMap || exit 1
python crisp_sky/build.py --no-deploy "$@" | tail -1 || exit 1
bash crisp_sky/cycle.sh "variants\\${name}_00" || exit 1
for i in $(seq -w 1 "$n"); do
  sleep 150
  powershell -NoProfile -ExecutionPolicy Bypass -File 'D:\MTLiveMap\crisp_sky\shot.ps1' "$S\\variants\\${name}_$i.jpg" | tail -1
done
powershell -NoProfile -ExecutionPolicy Bypass -File 'D:\MTLiveMap\crisp_sky\input.ps1' close >/dev/null
for i in $(seq 1 60); do tasklist | grep -qi MotorTown-Win64-Shipping || break; sleep 2; done
tasklist | grep -qi MotorTown-Win64-Shipping && echo "WARNING game still open" || echo "game closed"
