#!/bin/bash
# The Biceps mod (later "DC"), end to end after the editor imports:
#   cook every mesh the mod ships -> restage -> vehicles + unlock -> parts, wheels, characters ->
#   one table per composite (dc_tables.py) -> dealer bays -> Biceps_P.pak
# Editor side first: import_biceps_kit.py and import_kitcars.py (scratchpad) via dc_work/editor/ue_worker.py.
#   bash build_dc.sh            build + pack (deploys only if the game is closed)
# no set -e: a grep finding nothing (exit 1) silently ended the build after the vehicle step
cd "$(dirname "$0")"
export MTMI_MOD_NAME=Biceps_P MSYS_NO_PATHCONV=1
UE="/d/Program Files/Epic Games/UE_5.5/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
PROJ="C:/Users/Milea/Documents/Unreal Projects/MTMapAddon/MTMapAddon.uproject"
COOKED="C:/Users/Milea/Documents/Unreal Projects/MTMapAddon/Saved/Cooked/Windows/MTMapAddon/Content"
SCRATCH="D:/MTLiveMap/dc_work"
OUT="$SCRATCH/cook_dc"
M="$(python -c 'import mt_paths;print(mt_paths.MAPPINGS)' 2>/dev/null | tail -1)"
INJ=MTBPInjector/bin/Release/net8.0/MTBPInjector.exe

# every body car-sized with its hulls, every pop-up rig lamp-sized: a 100x-small import shipped once
SC=$(python dc_work/editor/ue_worker.py -f dc_work/editor/ue_size_check.py 2>&1 | grep SIZECHECK)   # headless, editor open or not
echo "$SC"
case "$SC" in *"all good"*) ;; *) echo "STOP: editor assets failed the size check"; exit 1;; esac

if [ "$1" != "--skip-cook" ]; then        # --skip-cook: meshes unchanged since the last cook
echo "== cook"
# only what changed: an editor asset newer than its cooked copy (all 409 every time was most of a build).
# --cook-all forces everything.
L=$(python -c "
import json, os, sys
c = json.load(open('vehicles_biceps.json'))
a = [x for e in c['vehicles'] for m in e['modifications'] if m['type'] == 'ship_assets' for x in m['assets']]
a += json.load(open('dc_work/extra_assets.json')) if os.path.exists('dc_work/extra_assets.json') else []   # characters etc.
src = os.path.dirname('$PROJ') + '/Content/'; cooked = '$COOKED/'
def stale(p):
    r = p[len('/Game/'):] + '.uasset'
    return not os.path.exists(cooked + r) or os.path.getmtime(src + r) > os.path.getmtime(cooked + r)
print('+'.join(x for x in dict.fromkeys(a) if '$1' == '--cook-all' or not os.path.exists(src + x[len('/Game/'):] + '.uasset') or stale(x)))")
if [ -z "$L" ]; then echo "  nothing changed since the last cook"
else
rm -rf "$OUT/MTMapAddon/Content/DC"
# in batches: a full re-kit stales every body, and one -MAP list then overflows Windows' 32K command line (11 Nov 2026)
printf '%s' "$L" | python -c "
import sys; L = sys.stdin.read().strip().split('+'); out, cur = [], []
for x in L:
    if cur and len('+'.join(cur + [x])) > 24000: out.append('+'.join(cur)); cur = []
    cur.append(x)
out.append('+'.join(cur)); print(chr(10).join(out))" > "$OUT.batches"
n=0
while IFS= read -r B; do
  n=$((n+1))
  "$UE" "$PROJ" -run=cook -targetplatform=Windows -unversioned "-OutputDir=$OUT" -cooksinglepackagenorefs "-MAP=$B" -unattended > "$OUT.$n.log" 2>&1 || true
  echo "  batch $n: $(grep -oE 'Cooked packages [0-9]+ Packages Remain 0 Total [0-9]+' "$OUT.$n.log" | tail -1)"
  [ -d "$OUT/MTMapAddon/Content/DC" ] && cp -r "$OUT/MTMapAddon/Content/DC/." "$COOKED/DC/"
done < "$OUT.batches"
fi
fi

echo "== restage (only what the config ships survives)"
STALE="$SCRATCH/dc_stale_$(date +%H%M%S)"; mkdir -p "$STALE"
[ -d Biceps_P/MotorTown/Content/DC/Vehicles ] && mv Biceps_P/MotorTown/Content/DC/Vehicles "$STALE/"

echo "== vehicles"
python build_vehicles.py --config vehicles_biceps.json > "$SCRATCH/build_dc_vehicles.log" 2>&1
grep -E 'missing|unset|rror|no export|not found|refusing' "$SCRATCH/build_dc_vehicles.log" | grep -v Mirror || true
for T in Biceps_P/MotorTown/Content/DataAsset/Vehicles/Vehicles_*.uasset; do
  "$INJ" unlock-vehicles --uasset "$T" --output "$T" --mappings "$M" --ai-mult 1 --ai-mult-offroad 1 --include-police | tail -1   # our police car is ours to sell
done

# assets no vehicle ships (the Pro Racer characters): dc_work/extra_assets.json, cooked above, staged here
python -c "
import json, os, import_meshes as im
for a in json.load(open('dc_work/extra_assets.json')) if os.path.exists('dc_work/extra_assets.json') else []:
    st = im.copy_asset_to_mod(a[len('/Game/'):], '.')
    if st in ('missing', 'unset'): print('  extra asset', a, st)
"
echo "== parts, wheels, characters, merge"
python biceps_parts.py 2>&1 | grep -E 'rows ->|Traceback|FAIL'
python pack_wheels.py 2>&1 | tail -1
python pack_characters.py 2>&1 | tail -1
python dc_tables.py

# a pak without its parts table strips every car's kits in game: never ship one
[ -f Biceps_P/MotorTown/Content/DataAsset/VehicleParts/VehicleParts_Biceps.uasset ] || { echo "STOP: no VehicleParts_Biceps, nothing packed"; exit 1; }
# our own UMG widgets (nav tablet), cooked in D:/MT/NativeUI (Suzie classes) by DCWidgetTools: DC.NavTablet + cook
mkdir -p Biceps_P/MotorTown/Content/DC/UI && cp dc_work/cooked_ui/DC/UI/* Biceps_P/MotorTown/Content/DC/UI/
echo "== bays + pack"
python kit_cars.py bays 2>&1 | tail -1
tools/repak.exe pack ./Biceps_P 2>&1 | tail -1
if tasklist | grep -qi "MotorTown-Win64-Shipping"; then echo "GAME RUNNING - staged only: Biceps_P.pak"
elif [ "$NO_DEPLOY" = "1" ]; then echo "STAGED (NO_DEPLOY): Biceps_P.pak"
else cp Biceps_P.pak "D:/SteamLibrary/steamapps/common/Motor Town/MotorTown/Content/Paks/" && echo "DEPLOYED Biceps_P.pak"; fi
