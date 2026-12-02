#!/bin/bash
# One overnight variant (10 Nov 2026): build it, run the game, screenshot, close the game again.
#   bash crisp_sky/variant.sh <name> [build.py flags...]
# Shots land in scratchpad/variants/<name>__<HHMM>.jpg (HHMM = wall clock; the in-game clock is on the shot).
set -u
name=$1; shift
cd /d/MTLiveMap || exit 1
python crisp_sky/build.py --no-deploy "$@" | tail -1 || exit 1
cp crisp_sky/stage/CrispSky_P.pak "crisp_sky/stage/$name.pak"
bash crisp_sky/cycle.sh "variants\\${name}__$(date +%H%M)" || exit 1
powershell -NoProfile -ExecutionPolicy Bypass -File 'D:\MTLiveMap\crisp_sky\input.ps1' close >/dev/null
for i in $(seq 1 60); do tasklist | grep -qi MotorTown-Win64-Shipping || break; sleep 2; done
tasklist | grep -qi MotorTown-Win64-Shipping && echo "WARNING game still open" || echo "game closed"
