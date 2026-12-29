#!/bin/bash
# swap.sh: my test server and this PC get the BoaterTown / Explore of install_mp4.py's table, the set is published for PC 2, the server and my client start again and join as loadtest. Client closed first (perf_lab stop).
cd /d/MTLiveMap; P="/d/SteamLibrary/steamapps/common/Motor Town/MotorTown/Binaries/Win64/plugins"; W=/d/MTTestServer_BT/server/MotorTown/Binaries/Win64/plugins
python -X utf8 dc_work/perf/perf_lab.py stop 2>&1 | tail -1; tasklist | grep -qi "MotorTown-Win64" && { echo "game still open"; exit 1; }
python dc_work/pc2/rig/host.py stop | head -1
for n in BoaterTown Explore RealRope; do d=$(grep -oE "\"$n\": \(\"[a-z0-9_]+\"" dc_work/tests/install_mp4.py | grep -oE 'out_[a-z0-9_]+'); cp mt_loader/$d/mt_plugin_$n.dll "$P/"; cp mt_loader/$d/mt_plugin_$n.dll $W/; md5sum $W/mt_plugin_$n.dll | cut -c1-8; done
python -X utf8 dc_work/pc2/publish.py | head -1 | cut -c1-24
nohup python dc_work/pc2/rig/host.py server > dc_work/round_1229b/server_now.log 2>&1 &
python -X utf8 dc_work/perf/perf_lab.py start ded$(date +%H%M) mode=menu 'dll=D:\MTLiveMap\mt_loader\out_synctest6\mt_plugin_SyncTest.dll' 2>&1 | tail -1
python -X utf8 dc_work/pc2/rig/rig.py addr 7879 27119 2>&1 | tail -1 > dc_work/round_1229b/addr.txt; echo "address written"
python -X utf8 dc_work/pc2/rig/rig.py join $(cat dc_work/round_1229b/addr.txt) 2>&1 | tail -1
