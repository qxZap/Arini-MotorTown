@echo off
setlocal
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" >nul
cd /d "%~dp0"
cl /nologo /O2 /MT /EHsc /std:c++17 /utf-8 /wd4819 map_dump.cpp /Fo:out\ /Fe:out\map_dump.exe /link /NOLOGO || exit /b 1
out\map_dump.exe out || exit /b 1
