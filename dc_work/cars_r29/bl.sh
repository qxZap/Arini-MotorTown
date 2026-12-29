#!/bin/bash
# one Blender at idle priority: bl.sh script.py args...
B=$(ls -d "/c/Program Files/Blender Foundation/"*/blender.exe | tail -1); S=$1; shift; H='D:\MTLiveMap\dc_work\cars_r29'
A="'-b','--factory-startup','-P','$S','--'"; for a in "$@"; do A="$A,'$a'"; done
while [ $(tasklist | grep -ci "^blender.exe") -ge 2 ]; do sleep 3; done
powershell -NoProfile -Command "\$p=Start-Process -FilePath '$(cygpath -w "$B")' -ArgumentList $A -WorkingDirectory '$H' -PassThru -WindowStyle Hidden -RedirectStandardOutput '$H\\bl.log' -RedirectStandardError '$H\\bl.err'; \$p.PriorityClass='Idle'; \$p.WaitForExit()"
grep -av "^\(FBX\|Blender\|Fra:\|Saved\|Time\|$\| \)" /d/MTLiveMap/dc_work/cars_r29/bl.log | tail -${TAIL:-40}; grep -a "Error\|Traceback" -A8 /d/MTLiveMap/dc_work/cars_r29/bl.err | head -30
