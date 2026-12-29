#!/bin/bash
# art + model -> import -> cook -> blueprint, item row, boat shop -> dc_work/map_screen/lab/ZMapScreen_2_P.pak. Installs nothing. Needs the game closed.   build_pak.sh [items] = without Unreal
# It carries the same item table and boat shop as WeatherRadar_2_P (both items in them) and sorts after it, so both paks stay installed.
set -eo pipefail; cd /d/MTLiveMap; export MSYS_NO_PATHCONV=1; N=ZMapScreen_2_P; L=dc_work/map_screen/lab/$N; C=$L/MotorTown/Content; F=DC/BoaterTown/MapScreen
[ -f dc_work/BUILD_LOCK ] && { echo "a build is running"; exit 3; }
if [ "$1" != items ]; then
  tasklist | grep -qi MotorTown-Win64 && { echo "the game is running: not now"; exit 3; }
  python dc_work/map_screen/art/map_art.py; bash dc_work/map_screen/model/sheet.sh; [ dc_work/map_screen/out/model/SM_BT_MapScreen.fbx -nt dc_work/map_screen/art/T_BT_MapScreenIcon.png ]
  U=dc_work/UE_LOCK; ME="map screen $$ $(date +%T)"; until (set -C; echo "$ME" > $U) 2>/dev/null; do sleep 5; done; trap '[ "$(cat $U 2>/dev/null)" = "$ME" ] && rm -f $U' EXIT
  nice -n 19 python dc_work/editor/ue_worker.py -f dc_work/map_screen/w_import.py 2>&1 | grep "MSIMPORT\|rror\|worker" | grep -v "^LogTemp: Display" | tail -15
  nice -n 19 python dc_work/editor/cook_dirs.py /Game/$F 2>&1 | tail -4
fi
rm -rf $L; mkdir -p $C/$F $C/Objects/Item/Vendor; COOKED=$(python -c "import mt_paths;print(str(mt_paths.COOKED_CONTENT).replace(chr(92),'/'))")
for a in SM_BT_MapScreen M_BT_MapFace T_BT_MapScreenIcon T_MS_Kinds T_MS_Map; do cp "$COOKED"/$F/$a.* $C/$F/; done
grep -aq MapFace $C/$F/SM_BT_MapScreen.uasset
python -X utf8 - <<'P'
import sys, tempfile; sys.path.insert(0, "dc_work/fishing"); import fish_bp, fish_items; assert fish_items.MAP_ON
with tempfile.TemporaryDirectory() as td: fish_bp.radar("dc_work/map_screen/lab/ZMapScreen_2_P/MotorTown/Content", td, "BP_BT_MapScreen", "SM_BT_MapScreen", "/Game/DC/BoaterTown/MapScreen")
P
python -X utf8 dc_work/fishing/fish_items.py $C | tail -3
python -X utf8 dc_work/suits/suits.py --boatshop | tail -2
python - <<'P'
from pathlib import Path                      # = suits.py stage_shops(): the shop's own class
C = Path("dc_work/map_screen/lab/ZMapScreen_2_P/MotorTown/Content"); s, d = Path("dc_work/suits/stage/boatshop_src"), C / "Objects/Item/Vendor"
for e in (".uasset", ".uexp"): (d / ("BoatShopStand01" + e)).write_bytes((s / ("Biker_Female_01" + e)).read_bytes().replace(b"Biker_Female_01_C", b"BoatShopStand01_C").replace(b"/Biker_Female_01", b"/BoatShopStand01"))
for n in ("DataAsset/Items/Items_BoaterTown.uasset", "Objects/Item/Vendor/BoatShopStand01.uasset"):
    b = (C / n).read_bytes(); assert b"Attachment_BT_MapScreen" in b and b"Attachment_BT_WeatherRadar" in b, n      # both items, in the table and in the shop
P
(cd dc_work/map_screen/lab && ../../../tools/repak.exe pack $N && ../../../tools/repak.exe list $N.pak && stat -c "%s bytes = LastSeenFingerprint" $N.pak && md5sum $N.pak)
