#!/bin/bash
# Rebuild + cook the CrispSky material and sky maps in the EcuFx scratch project (headless; never MTMapAddon).
#   bash crisp_sky/cook.sh
UE="/d/Program Files/Epic Games/UE_5.5/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
P='D:\MTLiveMap\ecu_fx_cook\EcuFx\EcuFx.uproject'
"$UE" "$P" -run=pythonscript "-script=D:/MTLiveMap/ecu_fx_cook/EcuFx/Scripts/crisp_sky_assets.py" -unattended -nosplash -nullrhi 2>&1 | grep -E "Traceback|Error:|CRISPSKY" | head -5
rm -rf /d/MTLiveMap/crisp_sky/cook
MSYS_NO_PATHCONV=1 "$UE" "$P" -run=cook -targetplatform=Windows -unversioned -unattended -nosplash "-OutputDir=D:/MTLiveMap/crisp_sky/cook" -cooksinglepackagenorefs "-MAP=/Game/CrispSky/M_CrispSharpen+/Game/CrispSky/MI_CrispSharpen+/Game/CrispSky/T_CrispStars+/Game/CrispSky/T_CrispMilkyWay" 2>&1 | grep -E "Success|rror" | head -5
# a shader that fails to compile still "succeeds": check the pixel shader is really in the cooked material
python -c "b=open('D:/MTLiveMap/crisp_sky/cook/EcuFx/Content/CrispSky/M_CrispSharpen.uexp','rb').read(); assert b.count(b'FPostProcessMaterialPS') and b.count(b'PCD3D_SM6'), 'NO SHADER'; print('shader ok', len(b))"
