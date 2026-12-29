#!/bin/bash
# waits until the game is closed, then swaps in: Storm Weather out_map33 (Map Screen without F), Explore out_lens32 (mine lamps dark without power). Old ones: mt_loader/<out>/installed.bak_2026-12-29.dll
P="/d/SteamLibrary/steamapps/common/Motor Town/MotorTown/Binaries/Win64/plugins"; M=/d/MTLiveMap/mt_loader; I=/d/MTLiveMap/dc_work/tests/install_mp4.py
while tasklist | grep -qi "MotorTown-Win64" || [ -e /d/MTLiveMap/dc_work/GAME_LOCK ]; do sleep 5; done; sleep 3
sw(){ local s=$M/$2/mt_plugin_$1.dll t="$P/mt_plugin_$1.dll"; cp -n "$t" $M/$2/installed.bak_2026-12-29.dll && cp "$s" "$t" && cmp "$s" "$t" && h=$(md5sum "$t" | cut -c1-8) && sed -i -E "s/\"$1\": \(\"[a-z0-9_]+\", \"[0-9a-f]+\"\)/\"$1\": (\"$2\", \"$h\")/" $I && echo "IN $1 $2 $h"; }
sw StormWeather out_map33; sw Explore out_lens32
cd /d/MTLiveMap && python -X utf8 dc_work/pc2/publish.py 2>&1 | tail -2; echo SWAP DONE; tasklist | grep -i motortown
