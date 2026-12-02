#!/bin/bash
# One unattended look test (10 Nov 2026, user-approved overnight runs): quit the game politely, install the
# pak build.py just made, launch, host a session, click through the mod popups, look up, screenshot.
#   bash crisp_sky/cycle.sh <shot name> [look dy]
# Never taskkill the game: it wedges Steam. WM_CLOSE only.
set -u
I='D:\MTLiveMap\crisp_sky\input.ps1'; SH='D:\MTLiveMap\crisp_sky\shot.ps1'
S='C:\Users\Milea\AppData\Local\Temp\claude\31bf77a1938365c3\794a44e9-8c38-4be9-94a2-39032faec852\scratchpad'
ps() { powershell -NoProfile -ExecutionPolicy Bypass -File "$@"; }
running() { tasklist | grep -qi MotorTown-Win64-Shipping; }
if running; then
  ps "$I" close
  for i in $(seq 1 60); do running || break; sleep 2; done
  running && { echo "GAME DID NOT CLOSE"; exit 1; }
  sleep 5
fi
cp /d/MTLiveMap/crisp_sky/stage/CrispSky_P.pak "/d/SteamLibrary/steamapps/common/Motor Town/MotorTown/Content/Paks/CrispSky_P.pak" || exit 1
powershell -NoProfile -Command '$s=(Get-ItemProperty HKCU:\Software\Valve\Steam).SteamExe; Start-Process $s -ArgumentList "-applaunch 1369670"'
for i in $(seq 1 60); do ps "$SH" "$S\_probe.jpg" >/dev/null 2>&1 && break; sleep 3; done
sleep 45
# mod warning OK: the menu can take longer to come up than the window, so keep clicking it for a while
for i in 1 2 3 4 5 6; do ps "$I" click 960 713 >/dev/null; sleep 5; done
ps "$I" click 201 194 >/dev/null      # Drive
sleep 4
ps "$I" click 960 700 >/dev/null      # Start
sleep 75
for i in $(seq 1 60); do ps "$I" click 960 713 >/dev/null; done   # "Invalid vehicle type" popups (one per vehicle)
sleep 2
ps "$I" look 0 "${2:--450}" >/dev/null
sleep 3
ps "$SH" "$S\\$1.jpg"
