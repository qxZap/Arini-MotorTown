# Decided by the user 28 Dec 2026, to do when they leave the PC (nothing done yet)
- NO boat docks at the race tracks. Pizza/burger delivery markers: NOT moved next to the restaurants; they get their own dedicated space, clear of the restaurant area.
- YES: Quasar Hybrid, Lakeside XL, Night Sprint, Kestrel Sport, Ember Rally + 8 showroom bays (dc_work/dealership_stage28); Phoenix X + Onyx Apex look approved, for the hypercar dealership later.
- DELETE from testeziarna (back up the .umap, level worker, never while they edit): BoatBay_C0710_Helicopter; Harbour_DeliveryPoint_BoaterTown_Harbor_Depot, _BoaterTown_Island_Harbor, _Fishing_Grounds_West; Harbour_Garage_BoaterTown_Service_Yard; Harbour_Depot_Pontoon_0; BoatPoint_G2 (test garage at the fishing grounds, also [G2] in boatertown_points.ini).
- ALSO DELETE (user, later 28 Dec): Harbour_OilRig + Harbour_OilRig_Life + 8 Harbour_OilRig_Flood_*, BoatPoint_G1 + [G1], BoatPoint_S1 + [S1]. This is the DASA rig only; the North Oil Rig stays.
- KEEP (user): the ferry dealer bay, the twin ships and their POIs, where they stand now; other dealer bays too, EXCEPT:
- DELETE BoatBay_C0707_OreCarrier (user, 28 Dec): also take C0707 out of kit_cars HAND_BAYS, or the old spot comes back. It is its only sales bay; the vehicle row stays, so owned ones keep working.
- TRAPS: harbour is all-or-nothing on Harbour_ labels (after this NO Harbour_ row may be left: check harbour_level.py does not bring the old harbour back). ShipContainer40 and FineSand are used ONLY by those points: a cargo row no point names crashes the world load -> remove the ShipContainer40 row too. Remove the entries from delivery_points.json AND their source boat_dps.py. [P1]/[P2] in the ini are unused (Count=0).
- Then: BoaterTown plugin with the police uniform fix, `run_police.py cells`, Electrician r5, pizza/burger, multiplayer.
- DONE in sources 28 Dec: Oval King -12 cm both axles (car_fixes HEIGHTS -7/-6, vehicles_biceps.json regenerated, only that car changed); needs the boats build. ~10 cm under the body.
- READY 28 Dec (a17): air pay 8-9 per km in delivery_points.json (full freighter ~77k, was ~2.1M; needs full build). Airport turn: `dc_work/taxiturn_go.sh` with game + editor closed, then level export + full build. Garage summon rule: in garage_rule.hpp, must be built into BoaterTown AND AircraftLab together. Company vehicles not covered.
- READY 28 Dec (boats a1cf): order = level deletions + export -> `python dc_work/boats_1228/dasa_cleanup.py --apply` -> build_boats_0721.sh -> full island build -> BoaterTown DLL (police uniform, garage summon rule, ferry spawn guard) + new boatertown_points.ini + AircraftLab air18, ALL TOGETHER. Also remove [S2] EV charger at Dasa (it stands on the deleted pontoon). Harbour_DeliveryPoint_Seoguipo_Dock stays. Ferry arrow Z -22437 -> -22374 in the same level edit. Check: dc_work/boats_1228/panel_check.py. Test: fresh ferry stays put, big-ship panels usable.
- READY 28 Dec (aircraft a5e0): `bash dc_work/aircraft/air27/chain18.sh` (import, cook, pak) then `bash dc_work/install_air18.sh`, in the same round as the new BoaterTown DLL (garage_rule). After one real flight read the fuel log -> burn 1,000-1,400 L per Mangalia-Jeju.
- READY 28 Dec (electrician aa72): r5 md5 57e309ee, `python dc_work/install_27e_electrician.py on`.
- LEFTOVER in the user's live electrician.ini: [Test] ForceSite=36,39 (forces job places). Set to -1 (check the default in electrician.cpp) when the game is closed, with the r5 install. wildlife.ini Debug=1 too.

## Rescue cage engine (28 Dec, source fixed)
Old cage copy in AircraftLab_1_P.pak won over Boater Town's correct one. `cage_box()` removed from dc_work/aircraft/build_lab.py.
chain18.sh MUST rebuild AircraftLab_1_P.pak; before install check `repak list` shows no RescueCage in it. No Boater Town change.
User: sell an old cage and buy a new one.

## Explorer round 5 (28 Dec, meshes exported, not packed)
Hook reach 2 m, ledges/steps at every climb, passages >= 1.6 m, doors >= 1.4 m. Needs ALL packs (Sites, Pool, Tunnels, House, Ghost, Estate, Wreck)
+ Explore DLL + dc_work/explore/lab/plugin_files/climb.ini TOGETHER. lab/round4 is outdated: do not install it. Install only the rebuilt set.

## Cars round (a1a6, 28 Dec, points 1-9 in sources)
Before the boats build: dc_work/cars_hood/ship_lamp.sh (imports+cooks 6 cars, waits for STOP_PERF gone), AFTER a54b's inside-hole work on the same bodies.
Marshal Police search beam: only on a newly bought police car. Vortex smoke fix (wheel weight 58000) is a likely cause, prove in game.
User approved carfix_lamp.jpg (28 Dec ~13:05): Azure Edge ring, Marshal bulb, Gravel Storm sticker/dial, Apex GT3 stripes, Paddock Hauler.

## Police doors (a0c9, 28 Dec): SOLVED offline
Cloned numbered names (CurveFloat_0) were written unsplit -> doors never turn. Fixed in MTBPInjector Program.cs (full build picks it up; server map too). Test: X on an ordinary station door in plain clothes. Lamps reach 9 m.
FPS: station itself is not the cost; 700-760 cars in the world. Measure traffic density A/B when the PC is free.

## LOADING after #tp (a5e0, 28 Dec)
BoaterTown DLL for the round = mt_loader/out_loading (md5 39188bd2..., has garage_rule + police_cells + boats edits; REBUILD if sources change after 13:10). Quick alternative: boater_town.ini [ConsoleVariables] wp.Runtime.RuntimeSpatialHashSortUsingCellExtent=0. Test #tp -2110290 -1270521 -21650.

## JejuServices zip (user asked, 28 Dec): never install its ZZZZZ_Infinite_OversizeCargo_P (own Jeju_World), version.dll, CustomPlates, MoreAttachments. Only JejuServices.dll + jeju_voices, IF the user says yes.

## Cars round complete (a1a6, 28 Dec): collision on 15 cars, Vortex (floor collision was under the tyres + wheel weight)
ship_lamp.sh now 17 cars, AFTER a54b. Check log: "READBACK MASS ... ok" x15. Bumper/skirt own collision removed (undo: last loop of cars_hood/w_mass.py). Biceps not in the collision check.

## Map faults (a17a, 28 Dec)
- Grass physics: materials.json, full build. Mines: dc_work/mines_go.sh (game+editor closed; replaces the older mine merge plans at those sites -> check order), then export + full build.
- Golden Wok: Restaurants_P.pak + plugin NOT installed -> install in the round. Electrician r6 (stutter) from aa72.
- FPS: one profiling session at the Tomis towers; idea = merge tower floors 17,516 -> 1,889 objects, measure first.
- Airport wheel: aircraft agent checks nose wheel height vs physics wheel.
- Aircraft 18 DLL is now md5 b23d2923... (solid gear legs, needs the new pak too); replaces 68d9c82f. Test: Skylark nose wheel into a crate, Starliner belly landing.
- 28 Dec 13:26: user AWAY 2-3 h. Fixes + tests + exploration maps only; NO new cars/showroom places this round.

## Round 1228b status (13:55)
Levels exported + dasa_cleanup applied (ShipContainer40 row KEPT on purpose, deliverable at Agigea: saved ships may hold them). WAIT for aaa4's "done" -> bash dc_work/round_1228b.sh.
Install together: pak, mt_loader/out_crouch BoaterTown DLL + suits.ini + swim.ini, staged boatertown_points.ini, install_air18.sh (pak db9ada77, dll d5e02bc6), Electrician c98764a4 (ForceSite already cleared), Explorer set (a0e9, install_28_explorer.py), Restaurants.
- User 13:58: poses approved. By 19:00 a SHAREABLE ZIP with MULTIPLAYER SYNC test cases only (a8ea writes dc_work/tests/MULTIPLAYER TESTS.md). Wants in-game screenshots of crouch/dive.
- 14:30 Explorer round 5 INSTALLED already -> run install_1228b.py with --no-explorer. Pay per expedition 250k-5M, most ~300k (a0e9, next round). kit_cars.py Zydro fix; build restarted ~14:26.
- 15:15 INSTALLED 1228b + everything (install_1228b.py on --no-explorer; undo: off --no-explorer, Explorer: install_28_explorer.py off). verify 193/194 (ShipContainer40 price deliberate). Test queue running (a8ea leads).
- 16:15 user: "The renders are good. Let them in." = six rich finds, drawn mines, maps, Onyx dash. rich_items.py apply DONE (delivery_points.json +6 rows, bak _rich). Order: zip first (tested set) -> island build + install -> Explorer round5b after its mines2 play test. The five cars + showroom bays: still out this round (user's scope), ask.
- 16:24 LOADING fix PASSED in game (2.6-5.1 s, was 10-25); BoaterTown out_show 8c639448 installed, stays.
- 17:10 circle PASSED: Explore 8bd84c63 (round4), Electrician 30ebe232 (out_electrician6) installed.
- 17:45 user: zip/test at ~20:00 with Tommy; only our own sync (nets, expedition, winches). PC ours until 18:45. Big zip after final load, small zip (SyncTest + TEST WITH TOMMY.txt) ~19:30; mp_mode.py on/off for his PC.
- 18:20 BOTH ZIPS in Downloads (big 7.5 GB paks, small 49 MB plugins+tests); mp_mode on/off proven on real files, 1569 lines identical after. Desktop: ON/OFF .bat + TEST WITH TOMMY.txt. No installs/builds until the evening test is over (ON compares paks with the zip).
- Installed: BoaterTown 8c639448, AircraftLab e90179ef, Electrician 30ebe232, Explore 8bd84c63, Restaurants c3f88998. AFTER the test: collect both logs -> a1cf sync_compare; then island build (six finds), round5c + mines2, Electrician mark (out_elec_mark + mark.png), swim/dive/ledges first in queue (a55), server run, B/Bnj, E.
- Open: tester fell through ground once at the Stinger dealer (loading fix releasing before ground collision? check); Golden Wok windows black from inside at noon.
- Fall-through after teleport: game releases the player before the floor's (neighbour) cell is solid; guard written, NOT compiled: mt_loader/plugins/ground_guard.cpp + build_guard.bat. After the test: build, test as first TP after fresh loads, then fold into BoaterTown.
- LOAD ORDER (user wants ground first, then buildings, props, plants): design dc_work/LOAD_ORDER.md (a5e0). Rings near/middle/far, class number per cell + plugin order + guard in BoaterTown. Do right after the Tommy test: 15 min map read, baseline session, build, compare.
- 19:05 ONE zip (user): 'Motor Town multiplayer test.zip' 8.9 GB = all his mods except ReservedVehicleFramework + 6 cars needing it; our 10 lab paks MERGED into qxZap_BoaterTown_P (8,300,750,296 B, sha256 of all 39,322 files checked, NOT yet loaded in game). Installed that way; separate paks + old island pak in Content/_disabled_paks/merged_into_BoaterTown_2026-12-28. FUTURE BUILDS must run dc_work/mp_pack/merge.py after the island pack (it reads the lab paks from Paks: point it at the disabled folder).
- 19:15 user: ReservedVehicleFramework + 6 dependent vehicle mods only DISABLED in CustomPak.ini; he USES them, never delete, re-enable when he asks (backup dc_work/mp_pack/CustomPak.ini.before_disable7). Snodo19 DLL stays in plugins.

## Two-player test with Tommy, 28 Dec evening (logs: dc_work/tests/tommy_1228)
Works: SyncTest, winch boat-boat and car-car, Electrician (pay shared), noodle shop, ship ramp and stairs, exhaust tuning.
Being fixed: crane + anchor ("Waiting for the other player's permission", guest sees nothing), swallow seen by others, sub glass doubled (a1cf);
different dungeon per player, ropes/hooks/parachute visible, hook range 2 -> 4 m (a0e9, a55); door edges, wine rack (a55);
plane exit lands behind it, cargo through the ramp (a5e0); customers' collision (a1e9). Attachment inventories for party members -> peer session.
Tommy's rar held only the SyncTest logs. Multiplayer mode still ON (run Multiplayer test OFF.bat with the game closed).
READY, not installed: Restaurants d3132b97 (out_restaurants, solid customers); aircraft 20 c99cf321 (out_air20: exit into the cabin for host + guest, cargo rides on the ramp).
Shared fault: "first PlayerController" on a host = the guest's. Fixed in aircraft; being checked in BoaterTown + Explore; also check Electrician, Restaurants, Wildlife, StormWeather.
Left over in aircraft 20: guest's lever = pieces jump in; out_air19n fallback and the friend's framework copy lack the fix.
Checked: Electrician, Restaurants use btnet::localController (right); StormWeather takes the controller from the game env object; explore.cpp:452 HAS the fault (a0e9 told).
READY, not installed: Explore out_set2c 66f75fa8 (shared doors/racks/finds on EXPL channel, ropes/hooks/parachute of others, reach 4 m, local controller). MUST go with a55's new ExploreEstate_P + climb.ini (an installed Reach=200 overrides the code). Both PCs same DLL + paks. Waiting: a55 (estate pak), a1cf (boats).
20:47 multiplayer mode OFF; user gave the game. a8ea testing aircraft 20 + restaurants, then BoaterTown out_sync1 f7d07512 (crane/anchor/net/swallow over channel BOAT, sub glass). SyncTest 3 = 699b7d15 (storage slots per part).
Causes: crane/anchor refusal was OUR text (host ignored accepted presses); plugin-written values never replicate. "Waiting for permission" = winch to another player's vehicle.
OPEN: Catamaran's two stern ramp pieces tens of metres off on the guest only (t 2895, COMPARE.md). Release: boats.ini TestKeys=0.
Catamaran ramp: NOT a fault (SyncTest recorder logged a stale place). Use SyncTest 4 = out_synctest4 4eeaf4c3 for the next zip (replaces 2 and 3). Next two-player list: + ramp of one 145 m ship with both beside it.
Explorer set ready: ExploreEstate_2_P.pak cbeea6a7 + Explore out_set2c REBUILT 9cc4d30d (replaces 66f75fa8) + climb.ini Reach=400. New pak name: enable in CustomPak.ini. 240-cellar walk check still running (estates 1+2 fine).
Explorer install = 5 parts: ExploreEstate_2_P + round5c ExploreSites/ExploreWreck renamed to *_2_P (plain _P loses to qxZap_BoaterTown_P) + DLL 9cc4d30d + round5c map pictures + climb.ini Reach=400. Next merge.py run: use these newer paks, then remove the _2_P ones.
Aircraft 20 game test: seats, ramp ride, landings PASSED; unloading FAILED (hold still counts pieces), box tumbles, cabin nearly dark -> aircraft 21 (a5e0). a55: 240 cellars walk check clean.
Aircraft 21 ready ba60245e (out_air21: unload fix, quiet boxes, cabin light 20 cd, host slides for guest). BoaterTown out_sync2 being built = sync1 + seated LOADING fix.
BoaterTown out_sync2 ready d769c920 (sent to a8ea).
Restaurants d3132b97 PASSED alone in game. Aircraft 21 unload did nothing (game routine hooked at its first 14 bytes) -> aircraft 22 = out_air22 a8d287aa, with the tester.
Aircraft 22 unloading PASSED in game (3/8 cargo door, 3 belly -> 0 inside). Trash bag blocks others -> aircraft 23 e646c75f, being rebuilt as out_air24 without on-screen notes (user rule).
Aircraft 24 = out_air24 93ffef4d (23 without cargo notes), with the tester. ASKED USER: remove the pilot notes too (flaps, self-levelling, cargo door, stop first, door open)? Kept until answered.
23:12 report: aircraft 22 passed (unload, cabin light, freighter air exit, 4 t round trip), noodle order +890 PASSED; installed now BoaterTown d769c920, aircraft 24, Restaurants d3132b97. Running: trash bag, boats (AnyBoatTest=1 temporary), then Explorer.

## Second PC (user, 28 Dec 23:50): second Steam account + Claude agent on the home network
dc_work/pc2: bridge.py (messages + files, port 8770 on 192.168.1.134, token.txt), publish.py (freeze the installed set -> game/ + manifest; rerun after every install), test_bridge.py, share/kit.zip, inbox/. Window: "Second PC bridge.bat" (Desktop). Prompt for it: Desktop\SECOND PC prompt.txt.
I must keep `bridge.py wait` running in the background (bridge.cfg = main). a1cf: how to join + RIG.md. Weather radar: new agent a8a36de8. Explorer session held until the user says the PC is free.
23:56 boats session: crane/net/shops/garage + aircraft 24 PASSED. Faults (a1cf): buying from the wheelhouse, green tint after summon, parts on a rented boat, trawler window edges. Still to test: anchor, compressor, swallow keys, sub glass, #tp, save+reload cargo (~20 min), then Explorer. loadtest owns a trawler (Agigea boat garage).
share/CLAUDE.md = briefing for the PC 2 agent (update it when things change), notes.zip = our notes. EVERY task to PC 2 must be self-contained: number, place, steps, expected, what to send back.
PC 2: share/ now has CLAUDE.md, RSCODE.md + rscode.zip (settings without the bypass-permission lines), KIRI.md, rig.zip, kit.zip, notes.zip. Set republished with SyncTest 5 (e4828236) + PerfLab. First run = RIG.md table A. Needs user: Steam accounts friends; same game build (here 27623177 = 1194).
Weather radar pictures OK by me, sent to the user; OPEN: F from the driver's seat (F = shift up in cars). Agent plan: on foot at the unit, seat only in aircraft, boats via Deck Control Unit.
Weather Radar READY, not installed: StormWeather 0a360dd2 + BoaterTown 2b52676b (out_radar; superseded by a1cf's next build, lines are in the shared sources) + WeatherRadar_2_P.pak 429ac781 (enable, fp 29589501; remove after the next boats build). Storm settings now shared by the host. Checks in the agent report: buy/fit/F/layers/Deck Unit "Weather"/frame cost line. Pictures remade in Downloads BT_weatherradar_*.
29 Dec: Weather Radar INSTALLED at the user request (install_radar.py; backups .bak_2026-12-29_radar). User tests it.
29 Dec 00:45 user: radar "absolutely awesome". Bugs/wishes: F picks nearest unit even when not looked at (a1cf, all units); giant storms up to ~10% of the map, many shapes (a8a3 -> out_storm2).
PC 2 = laptop i7-10750H, 16 GB, GTX 1650 Ti, 192.168.1.147; set complete, build 27623177; BLOCKED: Smart App Control blocks 13 plugins, user decides. Docker there has a 152 GB data disk (Kiri: real migration, last).
READY, not installed: out_faults29 BoaterTown 59060268 + StormWeather 822e5328 (F only on what you look at, buying on board, green tint, deck panel on rented boats). Trawler window edges: cause unknown, needs a game session. Storm rework (a8a3) needs BoaterTown rebuilt with it.
Storm rework READY: out_storm2 577c42bb + BoaterTown out_faults29 59060268 -> python dc_work/weather_radar/install_storm2.py when the game is closed, then publish.py + tell PC 2 to sync.
install_storm2.py also installs Electrician 3d53cc32 + mark.png.
00:42 PC 2: user switched Smart App Control off; 33/33 plugins, 28/28 paks active. LESSON: a fresh install writes NO plugin logs without mt_loader.ini [General] Logging=1 -> put that into every future test zip (why the guest's logs were missing).
Step 18 (party storage): share/party/ = guest test DLL 73f323f3 + STEP18.md; results (both AttachmentTweaks + Loader logs, SyncTest slot counts) go to the MoreTuning session. Host uses loadtest, never the user world.
29 Dec 00:50 user review: OK = radar (buy, fit, F from helicopter seat, close), plane exit, customers, crane steps, no LOADING hang ("buttery smooth"), takeaway, window tint, beams, hoods, Arini/Mangalia grass. FIX: aircraft interior light + spotlights through hull (a5e0), tyres sport/track (a1a6), European showroom railings (a17a). More review coming.
PC 2 numbers: world 39 s, game 5.3-5.6 GB (peak 6.4), 2 GB free, 35 fps -> usable. Game default for new worlds there is Public: keep Friends Only.
29 Dec 00:5x INSTALLED (install_storm2.py, backups .bak_2026-12-29_storm2): BoaterTown 59060268, StormWeather 577c42bb, Electrician 3d53cc32 + mark.png; set republished (708 files). PC 2 got TASK 2 (F by look, radar, Force=3 giant, buy on board).
PC 2: loading a world saved in Mangalia peaks 7.1 GB in memory / 12.4 committed; allowed down to 0.3 GB free for 60 s while loading. Tests there start in Hallim.
Showroom ground fix ready: dc_work/dealership/dealers_go.sh (needs game + editor closed, BUILD_LOCK free), ships with the next build.

## Factory tyres (a1a6, 29 Dec, in sources, not built)
car_fixes.TYRE: 4 race cars = DragTire (track), sports cars = PerformanceTire_15 (sport), both rows + assets in our own table (biceps_parts.py). Needs only the boats build (no import/cook). 7 cars also got a lower centre of mass. Test on newly bought cars.
Tyres ready in the sources (car_fixes.TYRE, needs the boats build only): Track = Lumen LMP, Oval King, Apex GT3 (+Vortex already); Sport = 18 sports cars + 4 not yet in the shop; CoM lowered 3-17 cm on seven. Test on NEW cars: Oval King full throttle + kerb, Onyx Racer hard corner.
NEXT BUILD CONTENTS: six finds, showroom ground (dealers_go.sh first), tyres, weather radar in the boats build (then remove WeatherRadar_2_P), Explorer set2c + round5c, merge.py with labs from _disabled_paks. Needs game closed + PC free.
Black radar in the hands (PC 2): files fine; PC 2 checks at noon without a storm.
PC 2: buying on board PASSED (01:09). To look at: character stuck ~3 min at the trawler bow (BESIDE 15,0,9), free after stepping back.
29 Dec 01:15: radar black in the hands on PC 2 is NOT the light (noon, clear, 4 sides; dome should be white) -> a8a3 looks for the material cause. Crane column black = its normal charcoal. Bow stuck spot sent to a1cf (player -327799 -22334 -21563, boat -327843 -20832 -22313, pc2_stuck_bow.png).
29 Dec 01:2x a1cf, prepared, not built: (1) trawler window edges = probably DF ambient occlusion from the reversed hull copy; excluded in vehicles_boats*.json (.bak_2026-12-29_backfaces), boats build only. Proof asked from PC 2: Global Illumination one step up -> edges appear? (2) bow stuck = solid forestay wire: BEFORE the boats build run `python dc_work/editor/ue_worker.py -f dc_work/ships_1224/w_trawler_forestay.py`, then `MSYS_NO_PATHCONV=1 python cook_dirs.py /Game/DC/BoaterTown/Trawler/SM_Trawler_Walk`; check the cooked walk mesh lands in BoaterTown_P. Other ships' wires not checked.
29 Dec 01:4x aircraft 25 (346600bd) INSTALLED, backup .bak_2026-12-29_air25, set republished. Interior light = the game's own key (Insert on the user's PC), lights no longer through the hull. PC 2 got TASK 3 (check it).
29 Dec 01:20 PC 2: F at the trawler's own unit PASSED, F at the sky PASSED; F at winch/unit fitted after buying FAILED (plugin does not see them, a1cf). Fitted radar black too. Empty trawler drifted 37 m in 7 min (a1cf judges).
29 Dec 01:3x radar paint fixed (VertexColor pin 'RGB' does not exist -> black) and INSTALLED: WeatherRadar_2_P f51e0f41, fp 29600729 (install_radar2.py); set republished. Same fault in M_BT_VC (crane/roller/winch/compressor parts), M_BT_Net, M_EX_VertexColor, M_WL_Animal: a8a3 prepares fix + before/after pictures, user decides. RULE: VertexColor output pin is '' in connect calls; assert the return value.
29 Dec 01:24 PC 2: Weather Radar page through the Deck Control Unit PASSED (zoom, drag, 3 layers, giant storm, Esc). Fault 'F at fitted winch/unit' WITHDRAWN: items were loose (Z = putdown), fitting still to test.
29 Dec 01:3x drift = wind 2% on purpose (~350 m/h unanchored; WaveDrift=0 stops wind+waves; user told). Second Deck Control Unit fix + drift log line: a1cf builds new DLL, not installed.
29 Dec 01:28 PC 2: fitting = hold item, look at the bare DECK, X shows it, X again fits, Esc closes the position window. F at the fitted small winch PASSED (page Anchor (small), Drop/Raise). Anchor hold being measured.
29 Dec 01:4x BoaterTown 817d3d5a (out_unit2: F at every fitted unit, true drift log) READY; user is playing, installs when the game closes, then publish.py + tell PC 2.
29 Dec 02:0x paint fix prepared (dc_work/vc_fix; sheet out/BT_vc_before_after.png sent to the user). Build night, game closed: `[VC_ONLY="M_WL_Animal M_EX_VertexColor"] bash dc_work/vc_fix/run_vc.sh`, then copy cooked M_BT_VC/M_BT_Net -> BoaterTown_P/.../DC/BoaterTown/Fishing, M_EX_VertexColor -> explore/lab/ExploreLab_P/.../DC/Explore, M_WL_Animal -> wildlife/lab/WildlifeLab_P/.../DC/Wildlife, then merge.py. WAITS for the user's choice (nets/floats; Explorer + animals recommended). Until then do NOT run the fishing/wildlife import scripts. M_BT_RigFlame also unread colour, unexplained: run w_scan2.py then.
29 Dec 01:4x: user's Zino #206 ECU+exhaust tuning (28 Dec 19:32) was lost by mp_mode.py OFF; kept in mp_mode/played_1228_204742. WHEN THE GAME IS CLOSED: `python -X utf8 dc_work/mp_mode/put_back_zino.py` (per file, skips what the player changed since), then tell the MoreTuning session, then install BoaterTown 817d3d5a. mp_mode OFF now keeps car setups (self-test ok).
29 Dec 01:39 PC 2 PASSED: F by look at fitted winch/radar/unit/sky; anchor holds (0.3 m in 3 min); crane page by F. CONFIRMED: window edges appear with Global Illumination Medium, none on Low -> a1cf's vehicles_boats fix is the right direction (boats build). OPEN: 9-10 fps on PC 2 looking at Hallim from the trawler (34-38 elsewhere), storm Force=3 maybe; measured A-B-A next.
29 Dec 01:42 SERIOUS PC 2: after save + restart BOTH trawlers have no hull (536 kg instead of 257136 kg); user's running game with the same paks has a good dealer trawler. a1cf looks offline, PC 2 restarts unchanged, then old radar pak, then old AircraftLab. Logs/pictures in dc_work/pc2/inbox pc2_reload_*, pc2_trawler_no_hull.png.
29 Dec 01:49 PC 2: next unchanged start = hull back (257136 kg). INTERMITTENT, only the trawler, all 28 paks hash-identical. Bad start differed: first start after a new pak, Mods page opened before loading. PC 2 does A/B x3 (Mods page or not). 2nd fault: boat fell under the world, saved 586 m deep, 'put back on the water ... the game refused', rises 1 m/s.
29 Dec 01:57 MISSING HULL cause (strong evidence): 61 of our blueprints/tables lack preload dependency entries (hull, doors, parts) -> null by luck. Test pak dc_work/arcs_fix/TrawlerArcs_3_P.pak (140a1f6a, 3769127 B; checked: all 61 .uexp byte-identical, only headers differ) + rescue DLL mt_loader/out_rescue29 (40a52571, contains unit2) on PC 2 via share/. PERMANENT for the next boats build: `dotnet build -c Release MTBPInjector`, then after staging and before packing `python dc_work/tests/object_arcs.py --fix BoaterTown_P`; also run the check over the other lab paks before merge.py. Remove TrawlerArcs_3_P after that build. Install here only after PC 2's series is good (DLL 40a52571 replaces 817d3d5a).
29 Dec 01:57 PC 2: bad hull 1 of 5 loads; 15 scripted starts with TrawlerArcs asked. Sunken boat came up by itself (rescue DLL untested in game).
29 Dec 01:58 USER (told the PC 2 agent): the second PC is ONLY for multiplayer tests, no single-player work there. All solo tasks on PC 2 cancelled. Solo tests -> this PC when free: TrawlerArcs start series (bad ~1 of 5+), aircraft 25 lights, white radar, second Deck Control Unit, giant storm FPS.
TWO-PLAYER RUN needs: this PC free ~30-45 min, Steam accounts friends; first install here (game closed): put_back_zino.py, BoaterTown 40a52571, TrawlerArcs_3_P (after a load test), publish.py, PC 2 sync. RIG.md table A + STEP18 + storms + 145 m ramp.
29 Dec 02:00 PC 2 closed, standing by. Hull series: 1 bad of 6 checked loads.
29 Dec 01:37 user ticked in DC review.md: F by look, storms all shapes, green tint gone, light rain, radar controls, plane boxes on the ramp = OK. NOT WORKING: Weather in the Deck Control Unit (likely: a trawler with only the crane opens straight on the crane page, no Weather button, radar not listed) -> a1cf fixes on top of out_rescue29.

## USER REVIEW 29 Dec ~02:10 (verbatim, shortened only by line breaks)
Golden Wok: light completely blinding, many massive spotlights, visible outside the building, even by day. -> a1e98
Thunderstorm does not sound like striking and other things. -> a8a3
"Still plane ramp no collision with cargo / cargo we added" -> a5e0
Frost Coupe: -8 front and back; spotlight missing for turn signals at the back. -> a1a6 (all cars)
High beam on about all vehicles we added is too high, way too much range on top.
6x6 (Sherpa Six): tailgate see-through and wrong cut; why 4L when it can go to 6L: ideally either RWD on those 4 or AWD on all 6 and that's it; rear turn spotlight missing; front turn spotlight should beam AROUND as it is placed upwards.
Emerald Rush: rear turn spotlight missing; default wheels silver/gray like all Mercedes; -5 front -6 back.
Crouch: no smooth camera, abrupt height. -> a0e9
AMG sound not aggressive enough. G class AWD only, ensure differentials added.
Bastion (G class): rear turn spotlight missing.
Cybertruck and Tesla Roadster at the European dealership: "Let's have that fixed." -> American one (a17a)
Steel Wedge (Cybertruck): AWD at all times, no switch; reverse mirror in the middle of the windshield; side mirrors don't match the shape; rear turn spotlight missing; tailgate opening leaves small see-through at the fender border.
Zenki Tourer: black spots at the back; rear turn spotlight missing.
Car dealerships: a border at the connection with the road from the sidewalk (a17a).
BMW M5 (Bravaro Harbor Sport): see-through spot at the taillights.
"tick what boxes you need. i will do more testing soon. and when imma go to sleep you will start the mp tests while i am gone. i will tell ya when"
29 Dec 02:01 INSTALLED: Zino setups back; BoaterTown 40a52571 (rescue + two units; backup .bak_2026-12-29_unit2 = 59060268). NOT yet published for PC 2 (final set comes before the MP run). User says when he goes to sleep -> then builds + MP run.
29 Dec 02:10 INSTALLED BoaterTown 5b1fc20d (out_weather29: radar in the unit's list, Weather button on every page).
29 Dec 02:15 Explorer DLL now out_set2d 73cfa807 (= set2c + smooth crouch camera); install_mp2.py explorer points to it; goes in tonight with the whole Explorer set.
29 Dec 02:2x INSTALLED Restaurants 031fd449 (normal lights).
29 Dec 02:3x READY: AircraftLab 26 4b18c8bc (out_air26, solid ramps), next time the game is closed.
NIGHT ORDER, map: game + editor closed: `bash /d/MTLiveMap/dc_work/dealership/dealers_go.sh` (~25 min; replaces ramps_go.sh: Static Bolt/Steel Wedge -> American 14/15, Frost Coupe + Zenki into the two EU places, drives level, 21 street tiles; since 03:45 also: old car parks under both dealers + the police station gone (grass, trees, kept drives), police helipad, one texture per dealer picture; levels N_Mid, S_West, S_Mid) -> `python from_editor.py` -> full build (not --only-pack). The five approved cars are NOT in the shipped car list yet.
29 Dec 02:25 USER on the previews: BT_thunder_1_strikes fine (keep), BT_thunder_2_your_storm not fine at all -> a8a3 reworks the storm mix, not the strikes.
NIGHT ORDER, storms (after the user's OK on Downloads/BT_storm_A_full.mp3): `bash dc_work/weather/ue/pack_sounds.sh` (~5 min) -> install TOGETHER out_storm3 StormWeather 8dcacb36 + StormSounds_2_P.pak (enable, fp = size); DLL without pak = no thunder.
NIGHT ORDER, cars review 2 (a1a6): game closed, no BUILD_LOCK: `bash /d/MTLiveMap/dc_work/cars_r29/night.sh` (~5-10 min, must print CARS READY; SherpaSix SteelWedge ZenkiTourer HarborSport ShaleCoupe SableGTX OnyxRacer SunRoadster CrimsonStrike + ShaleCoupe dash into Unreal + cook + tailgate check) -> then the usual round (build_boats_0721.sh --skip-cook ~17 min, island build / pack). Heights, lights, AWD, silver wheels, AMG sound are configs, picked up by the boats build. Untested in game.
29 Dec 02:55 cars ready (cars_r29/night.sh). Whole night in dc_work/NIGHT_ORDER_1229.md
29 Dec INSTALLED AircraftLab 26 4b18c8bc (solid ramps).
29 Dec 03:08 user ticked 40 items OK in DC review.md (all removed there; old copy .bak_2026-12-29_0310), incl. new cars, mines, aircraft water, Electrician, police station, thunder. Thunder tick = the preview is approved (new sounds were not in his game).

## USER REVIEW + GO, 29 Dec (night). User is ASLEEP from now until ~09:00; PC is free ("you have time to figure out things until like 9 AM"); focus on the MULTIPLAYER tests; commit everything; release is close.
BMW M3 E36: dashboard covered by its own old dashboard; lower the steering wheel, dash 5-10 cm closer to the player; no rear turn light; front LEFT of the bonnet a black dot / see-through / missing mesh; small see-through gap at the bonnet's edges.
ALL vehicles: wheels never dark, grey instead.
Crimson Strike: black tape / black straight-cut piece at the back, looks weird. Reverse camera does not work (inside a mesh): generic rule, camera just OUTSIDE the mesh on every vehicle.
Mines: going inside, the light shifts / is shaky (eye adaptation). Why do abandoned mines have lights on? The player should have to repair the lights himself (puzzle, Electrician). No floating furniture/props anywhere in mines etc. unless under water (seen in the collapsed mine). Far too many ladders in mines: he has the Explorer (climbing) for that.
First cave: REMOVE it (it collides with something else there, a tunnel where people pass).
Thunderstorm sounds: all good (approved).
Horses: fully black; run animation decent, MODELS not decent: improve the animal models as far as possible.
Helicopter: red and green are steady, should pulse (alternating, one then the other); the one on top must not exist at all; red/green need a very small thin spotlight too. Headlight/high beam light up front is insanely strong. Interior light far too strong. Barely eats fuel. Gear up/down control does not work. Near Jeju airport it suddenly stopped in the air and lost momentum. (He completed a delivery with it.)
IDEA: attachment that shows the game's own M map, with the icon of the vehicle you are in (plane, helicopter, boat, car).
Explorer hook still not up to 4 m. (new version not installed yet)
Police station: doors have no glass part, the front door is hard to aim at/select; the rest good. Add a helipad. 
Police station + US + EU dealerships: the old car park around/under them must disappear (no stalls, nothing colliding). Dealer screens show the whole texture atlas instead of one picture.
Rescue cage good, but the TOP has no collision (you walk through). Cage must not be buoyant: sink quickly, it is dropped into the sea to dive faster.
Black things: ALL get their colours. Steam accounts ARE friends (his account name like the game; second "Alina..."). Alternative: a hosted server through the DataTable framework agent, both clients join.
29 Dec 03:20 installed+published for the MP run: Explorer set (73cfa807), StormSounds + 8dcacb36, TrawlerArcs_3_P. a1cf runs the two-player session until 04:50, results dc_work/tests/MP_1229.md; then build (NIGHT_ORDER_1229.md + new review points), round 2 until 09:00 (PC 2 closed by 09:15).
29 Dec 03:2x USER again: PRIORITIZE THE MULTIPLAYER SYNCING -> MP test/fix loop goes before the build; build moves or drops to the morning if needed.
bp_registry: rarity 'unique' got a respawn time (it stopped every build).
29 Dec 03:3x aircraft 27 (48281844) READY: loaded aircraft took the cargo for ground -> gear refused, 'landed' in the air, lift off; fixed. Lights, fuel too. a1cf installs it on both PCs at the next restart.
29 Dec cars review 3 (a1a6), in the same night.sh: ShaleCoupe dash 7 cm nearer + wheel 6 cm lower + bonnet spot + seam; seam closed on SableGTX OnyxRacer ZenkiTourer HarborSport SunRoadster too (cars_r29/gaps.py); CrimsonStrike plates + stripe off; rear cameras checked with every bumper/wing (cams.py), screens on the new tablets (scr.py); every worn wheel silver. Pictures: Downloads/BT_cars29c_*.png
29 Dec, ShaleCoupe dials (a1a6): `bash dc_work/cars_r29/dash_go.sh` (game closed, DASH READY) then merge2.py EXTRA "DC/Vehicles/ShaleCoupe/SM_ShaleCoupe_Dash" WITH its .ubulk; no boats build. Picture Downloads/BT_shale_dash_calibrated.png
29 Dec 08:0x OWNED HELICOPTER 0.1-1 fps: our run-time ramp box stood 11.4 km off when the world loaded with the player far away (relative place computed from two world positions, parts not moved yet). Fixed in AircraftLab air30 (22e54cba): re-placed, distance checked, solid only then. RULE: a run-time shape on a vehicle needs its distance to the hull read back before it gets collision. attachment_cargo.hpp (peer's) has the same pattern, told them. Other cars with hidden needles (check photos): Biceps, Sun Roadster, Harbor Sport, Drake GTS; steering wheel offsets in car_fixes do nothing.

## Dials behind the steering wheel (seen in game 29 Dec 08:24, NOT fixed yet)
- Drake GTS: rim covers the rev counter 2-6 and the speedometer 90-200. Raise the dash dials like the Shale Coupe (cars_r29/dash_go.sh). Shot: dc_work/pc2/rig/shots/082356_drake_c1.png
- Biceps: rev counter 1-4 and half the fuel gauge behind the rim, smaller. Shot 082435_biceps_c2.png
- Harbor Sport: not judged yet, engine was off.
- Helicopter ramp cargo with air31: not tested, needs a real cargo (trash bags have no body for vehicles).
- Harbor Sport (29 Dec 08:39, engine on): no instruments visible at all. Shot 083938_hs3.png
- Mine second switch box: explore_review31 picks box spots beside a lamp, so the old test coordinates are stale. Read the new spot from the plugin and test it.
- F map from the helicopter seat once put the player into the cabin (08:29:26), not repeated in 3 tries.
