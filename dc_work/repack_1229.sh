#!/bin/bash
# side lamps + helicopter row -> new merged pak -> install over tonight's set. Game closed, GAME_LOCK free.
set -eo pipefail; cd /d/MTLiveMap; tasklist | grep -qi motortown-win64 && { echo "game runs"; exit 3; }
(set -C; echo "repack main" > dc_work/GAME_LOCK); (set -C; echo "repack" > dc_work/UE_LOCK); trap 'rm -f dc_work/GAME_LOCK dc_work/UE_LOCK' EXIT
python dc_work/editor/ue_worker.py -f dc_work/cars_r29/w_rearcam_mat.py > dc_work/night1229/rearcam.log 2>&1; grep "REARCAM MAT ok" dc_work/night1229/rearcam.log
MSYS_NO_PATHCONV=1 python dc_work/editor/cook_dirs.py /Game/DC/RearCam/M_DC_RearCam /Game/DC/RearCam/RT_DC_RearCam_SteelWedge /Game/DC/RearCam/RT_DC_RearCam_StaticBolt /Game/DC/RearCam/RT_DC_RearCam_CrimsonStrike | tail -1
python dc_work/aircraft/heli_row.py --check | tail -2
rm -f dc_work/mp_pack/qxZap_BoaterTown_P.pak; python dc_work/mp_pack/merge2.py | tail -3; python dc_work/tests/install_mp4.py again; python dc_work/pc2/publish.py | head -1; echo REPACK DONE
