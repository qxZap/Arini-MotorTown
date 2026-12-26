#!/bin/bash
# Boater Town: Beyond the Waves (13 Nov 2026) -- the boats' own mod, split out of Biceps with the same row names:
#   cook the boat meshes -> blueprints + Vehicles_BoaterTown -> VehicleParts_BoaterTown (winches, props) -> boat physics
#   -> nav-light colours -> boat bays (their own cell) -> BoaterTown_P.pak (deploys only if the game is closed)
#   bash build_boats.sh [--skip-cook]
# Editor side first when meshes change: dc_work/editor/import_tug.py / import_ship.py (+ the other import_* the boats use).
cd "$(dirname "$0")"
export MTMI_MOD_NAME=BoaterTown_P MSYS_NO_PATHCONV=1
UE="/d/Program Files/Epic Games/UE_5.5/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
PROJ="C:/Users/Milea/Documents/Unreal Projects/MTMapAddon/MTMapAddon.uproject"
COOKED="C:/Users/Milea/Documents/Unreal Projects/MTMapAddon/Saved/Cooked/Windows/MTMapAddon/Content"
OUT="D:/MTLiveMap/dc_work/cook_boats"
M="$(python -c 'import mt_paths;print(mt_paths.MAPPINGS)' 2>/dev/null | tail -1)"
INJ=MTBPInjector/bin/Release/net8.0/MTBPInjector.exe
PAK=BoaterTown_P

echo "== workbench dash"   # dash meshes whose content the user changed in the Vehicle Workbench: car_dash.json + car_dash.py + import (before the cook)
python -X utf8 workbench/apply_boats.py --dash || { echo "STOP: workbench/apply_boats.py --dash failed, nothing built"; exit 1; }

echo "== workbench wheel"   # the steering wheel socket the user moved in the Workbench -> the hull mesh (needs the editor + a cook)
python -X utf8 dc_work/editor/ue_worker.py -f dc_work/editor/boat_sockets_workbench.py 2>&1 | grep -a "WBWHEEL" || echo "  (no wheel move)"
if [ "$1" != "--skip-cook" ]; then
echo "== cook"
L=$(python -c "
import json, os
c = json.load(open('vehicles_boats.json'))
a = [x for e in c['vehicles'] for m in e['modifications'] if m['type'] == 'ship_assets' for x in m['assets']]
src = os.path.dirname('$PROJ') + '/Content/'; cooked = '$COOKED/'
def stale(p):
    r = p[len('/Game/'):] + '.uasset'
    return not os.path.exists(cooked + r) or os.path.getmtime(src + r) > os.path.getmtime(cooked + r)
print('+'.join(x for x in dict.fromkeys(a) if os.path.exists(src + x[len('/Game/'):] + '.uasset') and stale(x)))")
if [ -z "$L" ]; then echo "  nothing changed since the last cook"
else
  rm -rf "$OUT/MTMapAddon/Content/DC"
  "$UE" "$PROJ" -run=cook -targetplatform=Windows -unversioned "-OutputDir=$OUT" -cooksinglepackagenorefs "-MAP=$L" -unattended > "$OUT.log" 2>&1 || true
  echo "  $(grep -oE 'Cooked packages [0-9]+ Packages Remain 0 Total [0-9]+' "$OUT.log" | tail -1)"
  [ -d "$OUT/MTMapAddon/Content/DC" ] && cp -r "$OUT/MTMapAddon/Content/DC/." "$COOKED/DC/"
fi
fi

echo "== restage"
rm -rf "$PAK/MotorTown/Content/DC" "$PAK/MotorTown/Content/Cars" "$PAK/MotorTown/Content/DataAsset" "$PAK/MotorTown/Content/Objects"
python -X utf8 dc_work/fishing/fish_stage.py   # 21 Dec 2026: the restage wipes DC/ and DataAsset/ -- the fishing net's staged assets go back in

echo "== workbench"   # positions the user moved in the Vehicle Workbench (workbench/vehicles/<boat>.json) win over every entry script
python -X utf8 workbench/apply_boats.py || { echo "STOP: workbench/apply_boats.py failed, nothing built"; exit 1; }
echo "== detail + prop ops"   # 24 Nov 2026: the radar/stack/rudder meshes (dc_work/factory/details) and the propellers'
python -X utf8 dc_work/factory/details/add_details_ops.py > dc_work/build_boats_details.log 2>&1 || { echo "STOP: add_details_ops.py failed, nothing built"; exit 1; }
python -X utf8 dc_work/factory/details/add_prop_spin.py > dc_work/build_boats_propspin.log 2>&1 || { echo "STOP: add_prop_spin.py failed, nothing built"; exit 1; }
python -X utf8 dc_work/factory/details/add_cabin_lights.py > dc_work/build_boats_cabin.log 2>&1 || { echo "STOP: add_cabin_lights.py failed, nothing built"; exit 1; }
grep -E "PROPSPIN|already done|no prop wheel" dc_work/build_boats_details.log dc_work/build_boats_propspin.log | tail -4
grep -E "CABINSPOT" dc_work/build_boats_cabin.log | tail -5
echo "== vehicles"
python build_vehicles.py --config vehicles_boats.json > dc_work/build_boats_vehicles.log 2>&1
grep -E 'missing|unset|rror|no export|not found|refusing' dc_work/build_boats_vehicles.log | grep -v Mirror || true
for T in $PAK/MotorTown/Content/DataAsset/Vehicles/Vehicles_*.uasset; do
  "$INJ" unlock-vehicles --uasset "$T" --output "$T" --mappings "$M" --ai-mult 1 --ai-mult-offroad 1 | tail -1
done
python -X utf8 dc_work/factory/cargoship/apply_ship_part_types.py || { echo "STOP: ship part types"; exit 1; }   # 27 Nov: unlock-vehicles empties NotSupportedPartTypes
echo "== parts + physics"
BOATS=1 python biceps_parts.py 2>&1 | grep -E 'rows ->|Traceback|FAIL'
python boat_rows.py
[ -f $PAK/MotorTown/Content/DataAsset/VehicleParts/VehicleParts_BoaterTown.uasset ] || { echo "STOP: no VehicleParts_BoaterTown, nothing packed"; exit 1; }
for c in Tugboat_DC_Kuda1 Ship_Container01 Ship_OilTanker01 Ship_GrainBulk01 Ship_OreCarrier1 Boat_Tender_Kd01 Boat_Fisher_Kd01 Boat_Speedy_Kd01 Helicopter_Mi8Kd Boat_SuperYacht1 Sub_Explorer_Kd1 Ferry_Catamaran1 Ship_CoasterBox1 Ship_CoasterCtr1; do
  [ -f $PAK/MotorTown/Content/Cars/Models/Kuda/$c.uasset ] || { echo "STOP: blueprint $c missing (a failed op drops it), nothing packed"; exit 1; }
done
mkdir -p $PAK/MotorTown/Content/DC/Lights && cp dc_work/cooked_lights/DC/Lights/* $PAK/MotorTown/Content/DC/Lights/   # nav-light colours (set-mi-vector)
mkdir -p $PAK/MotorTown/Content/DC/UI && cp dc_work/cooked_ui/DC/UI/* $PAK/MotorTown/Content/DC/UI/   # round 10: the boats' nav-map tablet widget (same file as Biceps ships)
python boat_dps.py || { echo "STOP: boat_dps failed"; exit 1; }      # delivery-point classes + the spawner manifest + point A's pontoon tiles
python harbour_level.py > /dev/null || { echo "STOP: harbour_level failed"; exit 1; }   # the harbour shard Arini reads (static_meshes_parts/hb_00000.jsonl), from the manifest just written
echo "== bays + pack"
python kit_cars.py bays 2>&1 | tail -1
python mt_loader/tools/boat_points_from_editor.py   # BoatPoint_S1/G1 arrows in the editor -> seller/garage in the installed plugin ini
# parts the game would reject (wrong slot, keys, gates, slot query): check_boat_parts.py, 19 Nov 2026
python check_boat_parts.py --pak-dir ./$PAK | grep -E "^FAIL|rejected"
# 23 Dec 2026: the dive suits right before the pack (the 17:46 pak shipped their tables but not one SK_BT_ mesh, so no
# suit ever showed). Fatal: a suit row without its mesh is a costume that does nothing.
python -X utf8 dc_work/suits/suits.py --stage || { echo "STOP: dive suits not staged (dc_work/suits/w_import_suits.py + cook_dirs.py /Game/DC/BoaterTown/Suits), nothing packed"; exit 1; }
tools/repak.exe pack ./$PAK 2>&1 | tail -1
if tasklist | grep -qi "MotorTown-Win64-Shipping"; then echo "GAME RUNNING - staged only: $PAK.pak"
elif [ "$BOATS_NO_DEPLOY" = "1" ]; then echo "STAGED (BOATS_NO_DEPLOY): $PAK.pak"
elif grep -qE '^MTMI_RELEASE_NAME=.' .env; then   # 15 Dec 2026: one mod -- modp.bat folds ./$PAK into the island pak
  echo "STAGED: ./$PAK goes into the one mod pak at the island's next pack (build.bat --only-pack), not deployed alone"
else cp $PAK.pak "D:/SteamLibrary/steamapps/common/Motor Town/MotorTown/Content/Paks/" && echo "DEPLOYED $PAK.pak"; fi
