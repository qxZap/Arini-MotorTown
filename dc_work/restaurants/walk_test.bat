@echo off
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" >nul
cd /d D:\MTLiveMap\mt_loader
cl /nologo /O2 /EHsc /std:c++17 plugins\rest_walk_test.cpp /Fo:out_restaurants\obj\wt.obj /Fe:out_restaurants\obj\wt.exe && out_restaurants\obj\wt.exe
