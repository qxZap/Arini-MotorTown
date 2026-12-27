#!/bin/bash
# 27 Dec 2026: waits until the game is closed, then installs the Explorer DLL without Alt keys
P="/d/SteamLibrary/steamapps/common/Motor Town/MotorTown/Binaries/Win64/plugins"; B=/d/MTLiveMap/install_backups/2026-12-27_keys; mkdir -p "$B"
while tasklist | grep -qi motortown-win; do sleep 20; done; sleep 15
tasklist | grep -qi motortown-win && { echo "game open again, nothing installed"; exit 1; }
cp -n "$P/mt_plugin_Explore.dll" "$P/climb.ini" "$B/"
cp /d/MTLiveMap/mt_loader/out_explore10/mt_plugin_Explore.dll "$P/" && cmp /d/MTLiveMap/mt_loader/out_explore10/mt_plugin_Explore.dll "$P/mt_plugin_Explore.dll" || { echo "DLL COPY FAILED"; exit 1; }
sed -i --binary 's/^LeftHook=[0-9]*/LeftHook=0/; s/^RightHook=[0-9]*/RightHook=0/; s/^ReleaseBoth=[0-9]*/ReleaseBoth=66/' "$P/climb.ini"; sed -n '/Keys/,$p' "$P/climb.ini"; echo installed
