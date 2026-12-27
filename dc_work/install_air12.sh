#!/bin/bash
# waits for the game to be closed, then installs the air12 aircraft lab pak + plugin and its aircraft.ini lines. Never closes the game itself.
# Install it TOGETHER with an island build that has the plane hangar (the plane garage stands at its place).
cd /d/MTLiveMap; G="/d/SteamLibrary/steamapps/common/Motor Town/MotorTown"; P="$G/Content/Paks"; W="$G/Binaries/Win64/plugins"; I="$W/aircraft.ini"; S=dc_work/stage_air12
T=bak_2026-12-27_air11; D=dc_work/dll_backups_air; mkdir -p $D
(cd $S && md5sum -c md5.txt) && [ -f "$I" ] && [ ! -e "$G/Content/_disabled_paks/AircraftLab_1_P.pak.$T" ] || { echo "AIR12: staged files wrong, no aircraft.ini, or already installed"; exit 1; }
while tasklist | grep -qi MotorTown-Win64; do sleep 10; done
sleep 3
cp $S/AircraftLab_1_P.pak "$G/Content/_disabled_paks/air12.tmp" && cmp $S/AircraftLab_1_P.pak "$G/Content/_disabled_paks/air12.tmp" || { echo "AIR12 COPY FAILED (nothing changed)"; exit 1; }
cp "$W/mt_plugin_AircraftLab.dll" "$D/mt_plugin_AircraftLab.dll.$T" && cp "$I" "$I.$T" || { echo "AIR12 BACKUP FAILED (nothing changed)"; exit 1; }
mv "$P/AircraftLab_1_P.pak" "$G/Content/_disabled_paks/AircraftLab_1_P.pak.$T" && mv "$G/Content/_disabled_paks/air12.tmp" "$P/AircraftLab_1_P.pak" || { echo "AIR12 PAK SWAP FAILED"; exit 1; }
cp $S/mt_plugin_AircraftLab.dll "$W/" && cmp $S/mt_plugin_AircraftLab.dll "$W/mt_plugin_AircraftLab.dll" || { echo "AIR12 DLL FAILED"; exit 1; }
python dc_work/aircraft/balance.py --apply "$(cygpath -m "$I")" || { echo "AIR12 INI FAILED"; exit 1; }
python dc_work/fix_fingerprints.py AircraftLab_1_P.pak && echo "air12 installed $(date +%H:%M)" || echo "AIR12 FINGERPRINT FAILED"
