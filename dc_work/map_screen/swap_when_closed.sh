#!/bin/bash
# waits until the game is closed, then swaps in out_map33's Storm Weather (Map Screen without F). Undo: copy the .bak_2026-12-29_nof back.
P="/d/SteamLibrary/steamapps/common/Motor Town/MotorTown/Binaries/Win64/plugins"; S=/d/MTLiveMap/mt_loader/out_map33/mt_plugin_StormWeather.dll; T="$P/mt_plugin_StormWeather.dll"; B=/d/MTLiveMap/mt_loader/out_map33/installed.bak_2026-12-29_nof.dll
while tasklist | grep -qi "MotorTown-Win64" || [ -e /d/MTLiveMap/dc_work/GAME_LOCK ]; do sleep 5; done; sleep 3
cp -n "$T" "$B" && cp "$S" "$T" && cmp "$S" "$T" && md5sum "$T" && cd /d/MTLiveMap && sed -i 's/"StormWeather": ("out_map32", "fa83e148")/"StormWeather": ("out_map33", "b081ea0d")/' dc_work/tests/install_mp4.py && python -X utf8 dc_work/pc2/publish.py 2>&1 | tail -2; echo SWAP DONE; tasklist | grep -i motortown
