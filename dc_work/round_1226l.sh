#!/bin/bash
# 26 Dec 2026 evening: suit lamps + breath bar, plain dealer icons, oil rig, plugin savings
cd /d/MTLiveMap
unset LEVEL_MERGE_JSON LEVEL_MERGE_DISTRICT LEVEL_MERGE_DRY MTMI_PARTS_DIR UE_LEVEL_WORKER_LEVEL MTMI_SKIP_BUS_ROUTES MTMI_DROP_KEYS MTMI_COURSES MSYS_NO_PATHCONV
C="/d/SteamLibrary/steamapps/common/Motor Town/MotorTown/Content"; P="$C/../Binaries/Win64/plugins"; N=qxZap_BoaterTown_P.pak; T=1226l; DLL=${DLL:-out_shark}
while [ -f dc_work/BUILD_LOCK ] || tasklist | grep -qi MTBPInjector.exe; do sleep 5; done
echo "main | 1226l" > dc_work/BUILD_LOCK; trap 'rm -f dc_work/BUILD_LOCK static_meshes_parts/mp_AircraftBays_00000.jsonl' EXIT
echo "[$(date +%H:%M)] walk graph + boats"
(cd dc_work/metropolis/pedestrians_lights && python walk_graph.py > ../../walk_1226l.log 2>&1; echo "walk exit $?") & W=$!
cp dc_work/update_1222/build_boats_0721.sh ./_bb0721.sh && BOATS_NO_DEPLOY=1 bash _bb0721.sh --skip-cook > build_boats_2026-12-26l.log 2>&1 || { echo "BOATS FAILED"; tail -5 build_boats_2026-12-26l.log; exit 1; }
grep -hE "wheel rows folded|cars into" build_boats_2026-12-26l.log
python dc_work/ships_1226/spawn_fit_check.py --built > dc_work/ships_1226/built_check.txt 2>&1; grep -vE "^ok" dc_work/ships_1226/built_check.txt | head -8
wait $W
cp dc_work/aircraft/mp_AircraftBays_00000.jsonl dc_work/cage/mp_CageBay_00000.jsonl static_meshes_parts/
[ -s static_meshes_parts/smmang_Airport_00000.jsonl ] && grep -q CageBay static_meshes_parts/smmang_Airport_*.jsonl && rm -f static_meshes_parts/mp_CageBay_00000.jsonl
echo "[$(date +%H:%M)] island"
MTMI_SMA_CELLS=1 cmd //c "D:\MTLiveMap\build.bat --skip-pack --skip-build" > build_2026-12-26_l.log 2>&1
grep -aE "spawner:.*(dropped|skip)|not found|Traceback|ERROR" build_2026-12-26_l.log | head -12
python dc_work/check_refs.py || { echo "REFS MISSING"; exit 1; }
echo "[$(date +%H:%M)] pack"; mkdir -p "$C/_next_pak"
MTMI_LAYER=vanilla MTMI_PAK_PREFIX=qxZap_ MTMI_PAK_PREFIX_SET=1 MTMI_RELEASE_NAME=BoaterTown MTMI_GAME_PAKDIR='D:\SteamLibrary\steamapps\common\Motor Town\MotorTown\Content\_next_pak' cmd //c "D:\MTLiveMap\modp.bat Arini_P" > build_2026-12-26l_pack.log 2>&1
[ -s "$C/_next_pak/$N" ] && cmp Arini_P.pak "$C/_next_pak/$N" || { echo "PACK FAILED"; tail -4 build_2026-12-26l_pack.log; exit 1; }
rm -f dc_work/BUILD_LOCK; echo "[$(date +%H:%M)] ready"
tasklist | grep -qi MotorTown-Win64 && telegram-send "The new build is ready. Close the game when you like and wait for my next message (about a minute)." >/dev/null 2>&1
while tasklist | grep -qi MotorTown-Win64; do sleep 3; done; while ! (set -C; echo "main | 1226l install" > dc_work/GAME_LOCK) 2>/dev/null; do sleep 3; done
trap 'rm -f dc_work/GAME_LOCK dc_work/BUILD_LOCK static_meshes_parts/mp_AircraftBays_00000.jsonl' EXIT; sleep 2
tasklist | grep -qi MotorTown-Win64 && { echo "GAME CAME BACK: not installed, rerun the install part"; exit 1; }
mv "$C/Paks/$N" "$C/_disabled_paks/$N.prev_$T" && mv "$C/_next_pak/$N" "$C/Paks/$N" || { echo "SWAP FAILED"; exit 1; }
for f in mt_plugin_BoaterTown.dll mt_plugin_Wildlife.dll mangalia_walk.bin; do [ -f "$P/$f" ] && cp "$P/$f" "$P/$f.bak_2026-12-26_$T"; done
cp dc_work/metropolis/stage/mangalia_walk.bin "$P/"; cp mt_loader/$DLL/mt_plugin_BoaterTown.dll "$P/"; [ -f "$P/mt_plugin_Wildlife.dll" ] && cp mt_loader/$DLL/mt_plugin_Wildlife.dll "$P/"
cp "$P/fishing.ini" "$P/fishing.ini.bak_2026-12-26_$T"; grep -q "^SharkChance" "$P/fishing.ini" || cp mt_loader/$DLL/plugins/fishing.ini "$P/"
python dc_work/fix_fingerprints.py | grep -i boatertown
echo "[$(date +%H:%M)] installed $(stat -c %s "$C/Paks/$N")"
V=$(MTMI_LAYER=vanilla MTMI_PAK_PREFIX=qxZap_ MTMI_PAK_PREFIX_SET=1 python -X utf8 verify_build.py 2>&1 | grep -v "^\[mt_paths\]" | grep -E "FAIL|INTEGRITY" | tail -5); echo "$V"
echo "$V" | grep -q "INTEGRITY: OK" && telegram-send "Installed. Start the game." >/dev/null 2>&1 || telegram-send "The build is installed but a check failed. Please wait before starting the game, I am looking." >/dev/null 2>&1
