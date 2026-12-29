#!/bin/bash
# game closed: import, cook and pack the 18 storm sounds (~5 min) -> mt_loader/out_storm3/StormSounds_2_P.pak. Installs NOTHING. Goes together with out_storm3/mt_plugin_StormWeather.dll
set -eo pipefail; cd /d/MTLiveMap/dc_work/weather/ue; R=/d/MTLiveMap; U=$R/dc_work/UE_LOCK
tasklist | grep -qiE "MotorTown-Win64|UnrealEditor" && { echo "game or Unreal running: not now"; exit 3; }; [ -f $R/dc_work/BUILD_LOCK ] && { echo "a build is running"; exit 3; }
md5sum -c --quiet ../snd3/approved_strikes.md5 || { echo "the strikes are not the ones the user approved"; exit 1; }
ME="storm sounds $$"; (set -C; echo "$ME" > $U) || exit 3; trap '[ "$(cat $U 2>/dev/null)" = "$ME" ] && rm -f $U' EXIT
bash run_ue.sh py D:/MTLiveMap/dc_work/weather/ue/import_sounds.py | tee /dev/stderr | grep "sounds imported: 18" >/dev/null || { echo "import failed, see out/py.log"; exit 1; }
L=""; for w in snd2/*.wav; do L+="+/Game/StormSounds/$(basename $w .wav)"; done
bash run_ue.sh cook "${L#+}" || true
S=out/sounds/StormSounds_2_P; rm -rf out/sounds; mkdir -p $S/MotorTown/Content/StormSounds
for w in snd2/*.wav; do n=$(basename $w .wav); c=out/cook/SkyLab/Content/StormSounds/$n; [ -s $c.uasset ] && [ -s $c.uexp ] || { echo "$n was not cooked"; exit 1; }; cp $c.u* $S/MotorTown/Content/StormSounds/; done
$R/tools/repak.exe pack $S; [ "$($R/tools/repak.exe list $S.pak | grep -c 'StormSounds/SW_WX_.*\.uasset')" = 18 ]
cp $S.pak $R/mt_loader/out_storm3/; ls -l $R/mt_loader/out_storm3/StormSounds_2_P.pak; md5sum $R/mt_loader/out_storm3/{StormSounds_2_P.pak,mt_plugin_StormWeather.dll}
