P="/d/SteamLibrary/steamapps/common/Motor Town/MotorTown/Binaries/Win64/plugins"
cd /d/MTLiveMap; python dc_work/perf/perf_lab.py do "TP $1;SLEEP 6;CLOCK 12;WEATHER 0" 2>&1 | tail -1
python dc_work/perf/perf_lab.py shot hit_$2 2>&1 | tail -1
L=$(ls -t "$P"/logs/CrashCheck/* | head -1); n=$(wc -l < "$L"); echo "HIT $2 60" > "$P/crash_check.cmd"
for i in $(seq 60); do sleep 2; tail -n +$((n+1)) "$L" | grep -q "BATCH DONE" && break; done; tail -n +$((n+1)) "$L"
