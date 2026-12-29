# Night 29 Dec, after the user says he goes to sleep (game + editor closed, no BUILD_LOCK / UE_LOCK / GAME_LOCK)
Clear leaked env vars first. Stop on any STOP / FAILED line; never build half a set.
0. dotnet build -c Release MTBPInjector (new: run-chain lists every referenced asset)
1. bash dc_work/cars_r29/night.sh                      must print CARS READY
2. python dc_work/editor/ue_worker.py -f dc_work/ships_1224/w_trawler_forestay.py ; MSYS_NO_PATHCONV=1 python cook_dirs.py /Game/DC/BoaterTown/Trawler/SM_Trawler_Walk
3. bash dc_work/dealership/dealers_go.sh               (forecourts, 18 street tiles, two levels, .umap backups)
4. [user choice] VC_ONLY="..." bash dc_work/vc_fix/run_vc.sh + copy the cooked materials (see NEXT_ROUND 02:0x)
5. [user OK on BT_storm_A_full] bash dc_work/weather/ue/pack_sounds.sh
6. python from_editor.py                               once, after all level changes
7. boats build (build_boats_0721.sh --skip-cook as in the last round), then python dc_work/tests/object_arcs.py --fix BoaterTown_P BEFORE its content is packed; check the radar item + SM_Trawler_Walk are in
8. full island build, verify_build; object_arcs.py report on every lab folder
9. dc_work/mp_pack/merge.py (labs from Content/_disabled_paks/merged_into_BoaterTown_2026-12-28, newer Explorer paks)
10. install: merged pak, StormWeather 8dcacb36 + StormSounds, AircraftLab 4b18c8bc, Explore 73cfa807 set (install_mp2.py explorer), remove WeatherRadar_2_P; CustomPak.ini; keep the old pak outside Paks
11. loadtest world: hull start series (15 starts, 257136 kg each), cars/dealers/lights/ramp/wok/second unit/white radar checks, FPS near a giant storm
12. pc2/publish.py -> tell PC 2 to sync -> two-player run (RIG.md table A, STEP18, same storms, ramp of a 145 m ship, shared dungeon, swallow, crane/anchor). Needs the two Steam accounts to be friends.
Never touch Worlds\0 / Characters of the user. If something fails late, put the last good set back so he has a working game in the morning.
