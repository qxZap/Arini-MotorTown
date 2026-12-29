#!/bin/bash
# pak_go.sh: the mine-door plants out of the pak without a build: ~30 rebuilt foliage cells -> Arini_P -> pack -> merge. Nothing is installed.
cd /d/MTLiveMap; D=dc_work/explore/foliage29; C="/d/SteamLibrary/steamapps/common/Motor Town/MotorTown/Content"; N=qxZap_BoaterTown_P.pak; L=$D/work
tasklist | grep -qiE "MTBPInjector|UnrealEditor" && { echo busy; exit 1; }
unset MTMI_PARTS_DIR MTMI_FOLIAGE_EXCLUDE MTMI_DROP_KEYS MSYS_NO_PATHCONV
[ -e $L/cells/old ] || bash $D/low.sh $D/patch_cells.py $L/cells --stage || exit 1
(set -C; echo "minefol pak" > dc_work/BUILD_LOCK) || exit 1; trap 'rm -f dc_work/BUILD_LOCK' EXIT
mkdir -p "$C/_next_pak"; rm -f "$C/_next_pak/$N"; export MTMI_LAYER=vanilla MTMI_PAK_PREFIX=qxZap_ MTMI_PAK_PREFIX_SET=1 MTMI_RELEASE_NAME=BoaterTown
MTMI_GAME_PAKDIR='D:\SteamLibrary\steamapps\common\Motor Town\MotorTown\Content\_next_pak' cmd //c "D:\MTLiveMap\modp.bat Arini_P" > $L/pack.log 2>&1
[ -s "$C/_next_pak/$N" ] && cmp Arini_P.pak "$C/_next_pak/$N" || { echo "PACK FAILED"; tail -4 $L/pack.log; exit 1; }
MTMI_VERIFY_PAK="D:\\SteamLibrary\\steamapps\\common\\Motor Town\\MotorTown\\Content\\_next_pak\\$N" python verify_build.py > $L/verify.log 2>&1; echo "verify exit $?"; tail -4 $L/verify.log
mv dc_work/mp_pack/$N dc_work/mp_pack/$N.before_minefol; python dc_work/mp_pack/merge2.py > $L/merge.log 2>&1; R=$?; tail -4 $L/merge.log; [ $R = 0 ] || { rm -f dc_work/mp_pack/$N; mv dc_work/mp_pack/$N.before_minefol dc_work/mp_pack/$N; echo "MERGE FAILED"; exit 1; }
echo "READY dc_work/mp_pack/$N (install: python dc_work/tests/install_mp4.py)"
