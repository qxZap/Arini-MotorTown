#!/bin/bash
# 26 Dec 2026 night: fast lamps in cells + rig zone/routes + outage switch in the city's window/lamp materials. Island + pack only (boats unchanged since 1226l). NOT installed here.
cd /d/MTLiveMap
unset LEVEL_MERGE_JSON LEVEL_MERGE_DISTRICT LEVEL_MERGE_DRY MTMI_PARTS_DIR UE_LEVEL_WORKER_LEVEL MTMI_SKIP_BUS_ROUTES MTMI_DROP_KEYS MTMI_COURSES MSYS_NO_PATHCONV
C="/d/SteamLibrary/steamapps/common/Motor Town/MotorTown/Content"; N=qxZap_BoaterTown_P.pak
while [ -f dc_work/BUILD_LOCK ] || tasklist | grep -qi MTBPInjector.exe; do sleep 5; done
echo "main | 1226m" > dc_work/BUILD_LOCK; trap 'rm -f dc_work/BUILD_LOCK static_meshes_parts/mp_AircraftBays_00000.jsonl' EXIT
M="/c/Users/Milea/Documents/Unreal Projects/MTMapAddon/Content/DC/Metropolis"; B=dc_work/electrician/mat_backup_1226; mkdir -p $B
for d in Lit CityProxy LightPool; do mkdir -p $B/$d; cp -n "$M/$d"/M_MP_*.uasset $B/$d/; done
echo "[$(date +%H:%M)] materials"; python dc_work/editor/ue_worker.py -f dc_work/electrician/w_outage.py > dc_work/outage.log 2>&1 || { echo "OUTAGE FAILED"; tail -5 dc_work/outage.log; exit 1; }
grep -aE "OUTAGE|Error" dc_work/outage.log | cut -c1-160 | head -14
MSYS_NO_PATHCONV=1 python dc_work/editor/cook_dirs.py /Game/DC/Metropolis/Lit /Game/DC/Metropolis/LightPool /Game/DC/Metropolis/CityProxy > dc_work/outage_cook.log 2>&1 || { echo "COOK FAILED"; tail -5 dc_work/outage_cook.log; exit 1; }
grep -aiE "error|failed to compile" dc_work/outage_cook.log | head -5; tail -1 dc_work/outage_cook.log | cut -c1-200
(cd dc_work/metropolis/pedestrians_lights && python walk_graph.py > ../../walk_1226m.log 2>&1; echo "walk exit $?") & W=$!
cp dc_work/aircraft/mp_AircraftBays_00000.jsonl static_meshes_parts/; wait $W
echo "[$(date +%H:%M)] island"
MTMI_LAMP_CELLS=1 MTMI_SMA_CELLS=1 cmd //c "D:\MTLiveMap\build.bat --skip-pack --skip-build" > build_2026-12-26_m.log 2>&1
grep -aE "spawner:.*(dropped|skip)|not found|Traceback|ERROR" build_2026-12-26_m.log | head -12; grep -aE "LAMP_CELLS|routes? (added|resolved)|North Oil" build_2026-12-26_m.log | cut -c1-200 | head
python dc_work/check_refs.py || { echo "REFS MISSING"; exit 1; }
find Arini_P -name "MPC_MP_Outage.uasset" | grep . || { echo "OUTAGE SWITCH NOT SHIPPED"; exit 1; }
echo "[$(date +%H:%M)] pack"; mkdir -p "$C/_next_pak"
MTMI_LAYER=vanilla MTMI_PAK_PREFIX=qxZap_ MTMI_PAK_PREFIX_SET=1 MTMI_RELEASE_NAME=BoaterTown MTMI_GAME_PAKDIR='D:\SteamLibrary\steamapps\common\Motor Town\MotorTown\Content\_next_pak' cmd //c "D:\MTLiveMap\modp.bat Arini_P" > build_2026-12-26m_pack.log 2>&1
[ -s "$C/_next_pak/$N" ] && cmp Arini_P.pak "$C/_next_pak/$N" && echo "[$(date +%H:%M)] ready $(stat -c %s "$C/_next_pak/$N")" || { echo "PACK FAILED"; tail -4 build_2026-12-26m_pack.log; exit 1; }
