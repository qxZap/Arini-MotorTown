#!/bin/bash
# waits for the game to be closed, then installs the air15 aircraft lab pak + plugin and its aircraft.ini lines. Never closes the game itself.
# bash dc_work/install_air15.sh        the normal pak
cd /d/MTLiveMap; G="/d/SteamLibrary/steamapps/common/Motor Town/MotorTown"; P="$G/Content/Paks"; W="$G/Binaries/Win64/plugins"; I="$W/aircraft.ini"; S=dc_work/stage_air15
T=bak_2026-12-27_air14; D=dc_work/dll_backups_air; mkdir -p $D; K=$S/AircraftLab_1_P.pak
(cd $S && md5sum -c md5.txt) && [ -f "$I" ] && [ ! -e "$G/Content/_disabled_paks/AircraftLab_1_P.pak.$T" ] || { echo "AIR15: staged files wrong, no aircraft.ini, or already installed"; exit 1; }
while tasklist | grep -qi MotorTown-Win64; do sleep 10; done
sleep 3
cp $K "$G/Content/_disabled_paks/air15.tmp" && cmp $K "$G/Content/_disabled_paks/air15.tmp" || { echo "AIR15 COPY FAILED (nothing changed)"; exit 1; }
cp "$W/mt_plugin_AircraftLab.dll" "$D/mt_plugin_AircraftLab.dll.$T" && cp "$I" "$I.$T" || { echo "AIR15 BACKUP FAILED (nothing changed)"; exit 1; }
mv "$P/AircraftLab_1_P.pak" "$G/Content/_disabled_paks/AircraftLab_1_P.pak.$T" && mv "$G/Content/_disabled_paks/air15.tmp" "$P/AircraftLab_1_P.pak" || { echo "AIR15 PAK SWAP FAILED"; exit 1; }
cp $S/mt_plugin_AircraftLab.dll "$W/" && cmp $S/mt_plugin_AircraftLab.dll "$W/mt_plugin_AircraftLab.dll" || { echo "AIR15 DLL FAILED"; exit 1; }
python dc_work/aircraft/balance.py --apply "$(cygpath -m "$I")" || { echo "AIR15 INI FAILED"; exit 1; }
python dc_work/fix_fingerprints.py AircraftLab_1_P.pak && echo "air15 installed $(date +%H:%M)" || echo "AIR15 FINGERPRINT FAILED"
