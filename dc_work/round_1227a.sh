#!/bin/bash
# 27 Dec 2026: cars without plates (boats build done), plane hangar + heli repair pad, aircraft bays. Island + pack into _next_pak, NOT installed here.
cd /d/MTLiveMap
unset LEVEL_MERGE_JSON LEVEL_MERGE_DISTRICT LEVEL_MERGE_DRY MTMI_PARTS_DIR UE_LEVEL_WORKER_LEVEL MTMI_SKIP_BUS_ROUTES MTMI_DROP_KEYS MTMI_COURSES MSYS_NO_PATHCONV
C="/d/SteamLibrary/steamapps/common/Motor Town/MotorTown/Content"; N=qxZap_BoaterTown_P.pak
while [ -f dc_work/BUILD_LOCK ] || tasklist | grep -qi MTBPInjector.exe; do sleep 5; done
echo "main | 1227a" > dc_work/BUILD_LOCK; trap 'rm -f dc_work/BUILD_LOCK static_meshes_parts/mp_AircraftBays_00000.jsonl' EXIT
(cd dc_work/metropolis/pedestrians_lights && python walk_graph.py > ../../walk_1227a.log 2>&1; echo "walk exit $?") & W=$!
cp dc_work/aircraft/mp_AircraftBays_00000.jsonl static_meshes_parts/; wait $W
echo "[$(date +%H:%M)] island"
MTMI_LAMP_CELLS=1 MTMI_SMA_CELLS=1 cmd //c "D:\MTLiveMap\build.bat --skip-pack --skip-build" > build_2026-12-27_a.log 2>&1; echo "build exit $?"
grep -aE "spawner:.*(dropped|skip)|not found|Traceback|ERROR" build_2026-12-27_a.log | head -12; grep -aE "LAMP_CELLS|routes? (added|resolved)" build_2026-12-27_a.log | cut -c1-200 | head
python dc_work/check_refs.py || { echo "REFS MISSING"; exit 1; }
find Arini_P -name "MPC_MP_Outage.uasset" | grep . || { echo "OUTAGE SWITCH NOT SHIPPED"; exit 1; }
find Arini_P -name "SM_MP_PlaneHangar.uasset" | grep . || { echo "HANGAR NOT SHIPPED"; exit 1; }
echo "[$(date +%H:%M)] pack"; mkdir -p "$C/_next_pak"; rm -f "$C/_next_pak/$N"
MTMI_LAYER=vanilla MTMI_PAK_PREFIX=qxZap_ MTMI_PAK_PREFIX_SET=1 MTMI_RELEASE_NAME=BoaterTown MTMI_GAME_PAKDIR='D:\SteamLibrary\steamapps\common\Motor Town\MotorTown\Content\_next_pak' cmd //c "D:\MTLiveMap\modp.bat Arini_P" > build_2026-12-27a_pack.log 2>&1
[ -s "$C/_next_pak/$N" ] && cmp Arini_P.pak "$C/_next_pak/$N" && echo "[$(date +%H:%M)] ready $(stat -c %s "$C/_next_pak/$N")" || { echo "PACK FAILED"; tail -4 build_2026-12-27a_pack.log; exit 1; }
