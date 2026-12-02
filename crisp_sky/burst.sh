#!/bin/bash
# Build, enter the game, take <n> shots <gap> s apart, close (10 Nov 2026; for the --spin sky test).
#   bash crisp_sky/burst.sh <name> <n> <gap> [build.py flags...]
set -u
name=$1; n=$2; gap=$3; shift 3
S='C:\Users\Milea\AppData\Local\Temp\claude\31bf77a1938365c3\794a44e9-8c38-4be9-94a2-39032faec852\scratchpad'
cd /d/MTLiveMap || exit 1
python crisp_sky/build.py --no-deploy "$@" | tail -1 || exit 1
bash crisp_sky/cycle.sh "variants\\${name}_00" || exit 1
sleep "${WAIT:-0}"   # let the game clock run first (2 game hours per 150 s), e.g. WAIT=600 to reach night
for i in $(seq -w 1 "$n"); do
  sleep "$gap"
  powershell -NoProfile -ExecutionPolicy Bypass -File 'D:\MTLiveMap\crisp_sky\shot.ps1' "$S\\variants\\${name}_$i.jpg" >/dev/null
done
powershell -NoProfile -ExecutionPolicy Bypass -File 'D:\MTLiveMap\crisp_sky\input.ps1' close >/dev/null
for i in $(seq 1 60); do tasklist | grep -qi MotorTown-Win64-Shipping || break; sleep 2; done
tasklist | grep -qi MotorTown-Win64-Shipping && echo "WARNING game still open" || echo "game closed"
