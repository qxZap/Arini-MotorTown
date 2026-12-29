# Night 29 Dec, after the user says he goes to sleep (game + editor closed, no BUILD_LOCK / UE_LOCK / GAME_LOCK)
FINAL SET 08:15: pak from repack_1229.sh, BoaterTown out_mp33 28eed62b, StormWeather out_map32 fa83e148, AircraftLab out_air31 0125be3a, Explore out_review31 f4a4f344, Wildlife bc58c895. NEXT boats build must also carry: RearCam material + 3 render targets, ShaleCoupe dash (all in the editor project), heli_row.py (in the build script).
DONE 05:16: steps 0-10 (merged pak 8401527258, install_mp4.py; undo = python dc_work/tests/install_mp4.py undo). Now step 11. Build again only with our loose *_2_P / *_3_P paks out of Paks and AircraftLab_1_P in it (round_1229_island.sh does it).
Clear leaked env vars first. Stop on any STOP / FAILED line; never build half a set.
0. dotnet build -c Release MTBPInjector (new: run-chain lists every referenced asset)
1. bash dc_work/cars_r29/night.sh                      must print CARS READY (now 9 cars + ShaleCoupe dash, ~10 min; look at Crimson's reverse camera first)
2. python dc_work/editor/ue_worker.py -f dc_work/ships_1224/w_trawler_forestay.py ; MSYS_NO_PATHCONV=1 python cook_dirs.py /Game/DC/BoaterTown/Trawler/SM_Trawler_Walk
3. bash dc_work/dealership/dealers_go.sh   (~25 min; car parks -> grass, police helipad, dealer pictures, 21 street tiles, THREE levels N_Mid S_West S_Mid, .umap backups; rerun resumes; never together with doors_go.sh)
3b. bash dc_work/police/doors_go.sh   must end DOORS READY (glazed door leaves; full island build needed)
3c. bash dc_work/cage/cage_go.sh   (cage mesh with solid top; ships with the boats build). Cage sinking = water_physics.cpp, needs the next BoaterTown DLL built from the SHARED sources (out_cage29 c8008a21 lacks later edits)
3d. dc_work/aircraft/air27/w_nav_alt.py via ue_worker + cook its two materials + aircraft lab pak rebuild (red/green lamp glass alternates; a5e0 knows the steps)
3e. bash dc_work/map_screen/build_pak.sh   (Map Screen item; before the boats build, which then ships it) + StormWeather 7e49f8f4 (out_map, replaces 8dcacb36)
4a. bash dc_work/wildlife/run_models.sh (new animal models + colours -> lab/WildlifeLab_P; goes into merge.py, or as WildlifeLab_2_P) + out_wildmodels DLL bc58c895 (animals SHARED between players)
    two-player check: both stand 2 min in an Arini forest, then the guest alone walks at a herd. Same # at the same host second in 'wildlife at N s (host)/(guest)' = same species/coat, x and y within 200. Guest log 'the host's animals, none of our own'; FAIL = 'the host went silent' while he plays.
4. VC_ONLY="M_BT_VC M_BT_Net M_EX_VertexColor" bash dc_work/vc_fix/run_vc.sh (user: ALL colours) + copy the cooked materials (see NEXT_ROUND 02:0x); animals: new models first if ready
5. (storm sounds done and installed 03:15)
5b. bash dc_work/explore/lab/import_round6.sh   (after a55's last float scan; 27 meshes; seals explore/lab/round6: Explore DLL db5cc457 net version 2 = BOTH PCs need it, climb.ini 400, maps without cave.png, Estate/House/Ghost/Wreck paks). These replace the 73cfa807 Explorer set in merge + install. Two-player check: mine power puzzle, lights for both
6. python from_editor.py                               once, after all level changes
7. boats build (build_boats_0721.sh --skip-cook as in the last round), then python dc_work/tests/object_arcs.py --fix BoaterTown_P BEFORE its content is packed; check the radar item + SM_Trawler_Walk are in
8. full island build, verify_build; object_arcs.py report on every lab folder
9. python dc_work/mp_pack/merge2.py (round6 Explorer, new animals, rebuilt aircraft pak, storm sounds; runs the preload fix on the merged stage)
10. install: merged pak, BoaterTown 0245c486 (out_mp30), StormWeather 7e49f8f4 (out_map), AircraftLab 48281844 (out_air27), Wildlife bc58c895 (out_wildmodels), Explore db5cc457 + round6 files; remove WeatherRadar_2_P, TrawlerArcs_3_P, StormSounds_2_P, Explore*_2_P; CustomPak.ini; old pak outside Paks. PC 2: AnyBoatTest back to 0
11. loadtest world: hull start series (15 starts, 257136 kg each), cars/dealers/lights/ramp/wok/second unit/white radar checks, FPS near a giant storm
12. pc2/publish.py -> tell PC 2 to sync -> two-player run (RIG.md table A, STEP18, same storms, ramp of a 145 m ship, shared dungeon, swallow, crane/anchor). Needs the two Steam accounts to be friends.
Never touch Worlds\0 / Characters of the user. If something fails late, put the last good set back so he has a working game in the morning.
