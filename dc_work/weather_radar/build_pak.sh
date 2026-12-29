#!/bin/bash
# art -> import -> cook -> blueprint, item row, boat shop -> dc_work/weather_radar/lab/WeatherRadar_2_P.pak. Installs nothing.   build_pak.sh [items] = without Unreal
set -eo pipefail; cd /d/MTLiveMap; export MSYS_NO_PATHCONV=1; L=dc_work/weather_radar/lab/WeatherRadar_2_P; C=$L/MotorTown/Content
if [ "$1" != items ]; then
  tasklist | grep -qi MotorTown-Win64 && { echo "the game is running: not now"; exit 3; }
  python dc_work/weather_radar/art/make_art.py; python dc_work/weather_radar/art/make_icon.py; bash dc_work/weather_radar/model/sheet.sh
  U=dc_work/UE_LOCK; ME="weather radar $$ $(date +%T)"; until (set -C; echo "$ME" > $U) 2>/dev/null; do sleep 5; done; trap '[ "$(cat $U 2>/dev/null)" = "$ME" ] && rm -f $U' EXIT
  nice -n 19 python dc_work/editor/ue_worker.py -f dc_work/weather_radar/w_import.py 2>&1 | grep "WXIMPORT\|rror\|worker" | grep -v "^LogTemp: Display" | tail -15
  nice -n 19 python dc_work/editor/cook_dirs.py /Game/DC/BoaterTown/Radar 2>&1 | tail -4
fi
[ -f dc_work/BUILD_LOCK ] && { echo "a build is running"; exit 3; }
rm -rf $L; mkdir -p $C/DC/BoaterTown $C/Objects/Item/Vendor; COOKED=$(python -c "import mt_paths;print(str(mt_paths.COOKED_CONTENT).replace(chr(92),'/'))")
mkdir $C/DC/BoaterTown/Radar; cp "$COOKED"/DC/BoaterTown/Radar/{SM_BT_WeatherRadar,M_BT_RadarPaint,T_BT_WeatherRadarIcon,T_WX_Atlas,T_WX_Map,T_WX_Waves}.* $C/DC/BoaterTown/Radar/   # the folder also holds the boats' own radar screens: not ours to ship
python -X utf8 dc_work/weather_radar/check_vc.py $C/DC/BoaterTown/Radar/M_BT_RadarPaint.uexp
python -X utf8 - <<'P'
import sys, tempfile; sys.path.insert(0, "dc_work/fishing"); import fish_bp
with tempfile.TemporaryDirectory() as td: fish_bp.radar("dc_work/weather_radar/lab/WeatherRadar_2_P/MotorTown/Content", td, "BP_BT_WeatherRadar", "SM_BT_WeatherRadar", "/Game/DC/BoaterTown/Radar")
P
python -X utf8 dc_work/fishing/fish_items.py $C | tail -3
python -X utf8 dc_work/suits/suits.py --boatshop | tail -2
python - <<'P'
from pathlib import Path                      # = suits.py stage_shops(): the shop's own class
s, d = Path("dc_work/suits/stage/boatshop_src"), Path("dc_work/weather_radar/lab/WeatherRadar_2_P/MotorTown/Content/Objects/Item/Vendor")
for e in (".uasset", ".uexp"): (d / ("BoatShopStand01" + e)).write_bytes((s / ("Biker_Female_01" + e)).read_bytes().replace(b"Biker_Female_01_C", b"BoatShopStand01_C").replace(b"/Biker_Female_01", b"/BoatShopStand01"))
P
(cd dc_work/weather_radar/lab && ../../../tools/repak.exe pack WeatherRadar_2_P && ../../../tools/repak.exe list WeatherRadar_2_P.pak && stat -c "%s bytes = LastSeenFingerprint" WeatherRadar_2_P.pak && md5sum WeatherRadar_2_P.pak)
