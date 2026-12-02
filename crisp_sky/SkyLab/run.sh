#!/bin/bash
# SkyLab (10 Nov 2026): build the lab map if missing (or --map), then render job.json in -game mode, offscreen.
cd /d/MTLiveMap/crisp_sky/SkyLab || exit 1
B="/d/Program Files/Epic Games/UE_5.5/Engine/Binaries/Win64"
P='D:\MTLiveMap\crisp_sky\SkyLab\SkyLab.uproject'
if [ ! -f Content/Lab/LabMap.umap ] || [ "${1:-}" = "--map" ]; then
  timeout 1800 "$B/UnrealEditor-Cmd.exe" "$P" -run=pythonscript -script=D:/MTLiveMap/crisp_sky/SkyLab/Scripts/build_map.py -unattended -nosplash -nullrhi 2>&1 | grep -E "SKYLAB|Traceback|Error:" | head -5
fi
"$B/UnrealEditor-Cmd.exe" "$P" -run=pythonscript -script=D:/MTLiveMap/crisp_sky/SkyLab/Scripts/mk_variant_mis.py -unattended -nosplash -nullrhi >/dev/null 2>&1
rm -rf Saved/shots Saved/Screenshots 2>/dev/null
read W H < <(python -c "import json,os;print(*json.load(open(os.environ.get('SKYLAB_JOB','job.json'))).get('res',[1280,720]))")
MSYS_NO_PATHCONV=1 timeout 3000 "$B/UnrealEditor.exe" "$P" ${SKYLAB_MAP:-/Game/Lab/LabMap} -game -RenderOffscreen -windowed -ResX=$W -ResY=$H -unattended -nosplash -NoSound \
  "-ExecCmds=py D:/MTLiveMap/crisp_sky/SkyLab/Scripts/shoot.py" >/dev/null 2>&1
L=$(ls -t Saved/Logs/*.log | head -1); grep -E "SKYLAB|Traceback|LogPython: Error" "$L" | head -5
ls Saved/shots 2>/dev/null | wc -l
