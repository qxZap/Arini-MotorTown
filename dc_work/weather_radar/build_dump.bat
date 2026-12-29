@echo off
setlocal
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" >nul
cd /d "%~dp0"
if not exist out mkdir out
cl /nologo /O2 /MT /EHsc /std:c++17 /utf-8 /wd4819 radar_dump.cpp /Fo:out\ /Fe:out\radar_dump.exe /link user32.lib || exit /b 1
out\radar_dump.exe "D:/SteamLibrary/steamapps/common/Motor Town/MotorTown/Binaries/Win64/plugins" out || exit /b 1
