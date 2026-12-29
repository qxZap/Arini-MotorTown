# Night tests, 27-28 Dec 2026 (character loadtest, world 2)

## Test server (20:10-20:29)
- Own copy: `D:\MTTestServer_BT` (start.py start|stop, sdo.py = lab commands on the server, mkstage.py + labs.py = its paks). The user's server and D:\MTTestServer were only read.
- **A server pak needs no WindowsServer cook.** The client content hosts (session created, 0.7.21) after two changes: (1) ServerStreamingMode/OutMode = Enabled
  written into Jeju_World (`MTBPInjector set-server-streaming`, 90 s), (2) no SoundWave packages: a client-cooked SoundWave stops the server at start with
  "SW_DC_ShipHorn: Serial size mismatch: Got 71, Expected 143". Also left out: map tiles, T_WorldMap_Jeju, GameResource (the server keeps its own).
  Pack: 8 s. SERVER.md section 1 ("a client pak never creates its session") was the missing streaming flag.
- BoaterTown, AircraftLab, Electrician, Explore, StormWeather, Wildlife all load on the server.
- Windows asked about the firewall for this copy's exe; answered Cancel (inbound blocked for that exe only).

## Session 1, solo, installed setup (night1 20:35-20:56, night2 21:05-21:34, loadtest / world 2)

| Point | Result | Evidence |
|---|---|---|
| Props 5-50 m, Mangalia + Arini | PASS | 12 spots, 1,989 of 1,989 expected instances within 50 m loaded; shot 204104 |
| Oval middle trees | PASS | 3,986 of 3,986 within 200 m; 87.3 fps in the middle, 78.4 on the track; shots 204832, 204850 |
| Net crane | PASS | full deploy, 83 % full after ~2 min at ~10 km/h, full retract ~12 s, release = 4 sacks x 497 kg on deck with destination and pay; shots 211018, 211445, 211517 |
| Kart top speed | PASS, slower than calculated | 0-60 in ~4.6 s (calculated 3.5), 109 km/h after 600 m and still slowly rising (calculated top 125) |
| Leaving the seat, helicopter, ground + air | PASS | both times put on the cabin floor (220 0 150); in the air it settled at a steady height; shot 211956 |
| Leaving the seat, airliner, ground + air | PASS | put in the cabin (760 -10 300); held level at 173 m, 241 -> 314 km/h with full throttle left on |
| Airport cargo points | PASS (jobs listed) | in ~20 min Mangalia sent 136 / was sent 22, Jeju sent 147 / was sent 22; no load was picked up or delivered |
| One stop per airport | Mangalia PASS; Jeju NOT one | Jeju: vanilla JejuAirport1F, 1F2 and 3F all exist; map names not looked at |
| Passengers boarding | NOT TESTED | 1 passenger waiting at Mangalia |
| Cage strapping | INCONCLUSIVE | "Cargo must be loaded" with a trash bag, also after lowering the box and in a rented cage; the same bag gives the same message on a vanilla Jemusi (log bed), so this cargo cannot judge the cage |
| Anchor holds | NOT TESTED | trawler without anchor drifts 2-3 km/h; needs an anchor or `[Anchor] AnyBoatTest=1` before launch |

Findings to pass on:
- Helicopter left hovering drifts with the wind: ~22 km/h over the ground in 5.6-6.9 m/s wind (log speed is relative to the air). heli.hpp, no-driver hold: hold ground speed, not air speed.
- Cage: box bottom is 23.5 cm over the cage origin, cargo on the deck sits at 16 cm (build_lab.py CAGE_BOX says "1 cm over it"). Lowering it to 12 cm did not make the trash bag strap, so not a proven cause.
- Delivery name shows a raw placeholder: "Arini Old Trailer {Place}" in the Town tab's delivery list.
- In ~20 min only 3 jobs ran Mangalia airport -> Jeju airport and 0 the other way; most of their freight goes to other points.

FPS, ~5 min after load, OTHER JOBS ON THE CPU (~65 % busy), so not a fair comparison:

| Spot | tonight | 26 Dec M1 | 26 Dec C1 |
|---|---|---|---|
| jeju_start | 78.8 | 88.3 | 92 |
| jeju_city | 81.2 | 87.8 | 88 |
| arini_cheese | 90.2 | 103.4 | 102 |
| mang_port | 66.1 | 93.6 | 80 |
| mang_centre | 66.3 | 84.0 | 65 |
| jeju_city2 | 83.6 | 92.4 | 89 |

RAM: working set 8.87 GB, private 13.9 GB.

## Checklist "things to check in multiplayer" (Desktop DC review.md): offline part, 27 Dec 22:15

- Aircraft engine parts in their own table: PROVEN on file. AircraftLab_1_P's VehicleParts_Biceps holds the 6 AC_* engines; all 4 aircraft rows find every factory part.
- Our cars need no part from More Tuning: cars PROVEN on file (177 Vehicles_Arini rows + 4 aircraft rows, every factory `Parts` key found in vanilla, VehicleParts_BoaterTown, VehicleParts_Biceps or DTF tables; optional shop parts not checked).
  **BOATS FAIL in the installed pak:** 13 factory engine / gearbox keys (C0001_Marine3512C_1800HP, C0001_MaK8M32C_5400HP, C0001_MarineGear_*, C0001_Outboard_*, C0001_Sterndrive_62L_300HP, C0001_Marine3516C_*) exist only in VehicleParts_MoreTuning (qxZap_MoreTuning_P). Rows: C0700-C0708, C0715, C0720, C0721. Without More Tuning those boats have no engine or gearbox part.
- Everything else on the list: needs the game (on hold, user at the PC).
- Optional parts, offline 22:14: no row of Vehicles_Arini, Vehicles_Biceps, VehicleParts_BoaterTown or VehicleParts_Biceps names a part that exists only in More Tuning. BUT two VehicleParts_BoaterTown rows point at ASSETS only More Tuning ships: BT_Marine_Cat3508C -> /Game/Cars/Parts/Engine/Marine3508C_1200HP, BT_MarineGear_3to1 -> /Game/Cars/Parts/Transmission/MarineGear_Coastal. The engine / gearbox assets must be shipped under our own paths too; copying the 13 table rows alone is not enough.

## Test plan for the next full build (written 28 Dec, nothing run yet)

Install: `python dc_work/install_1228.py on` (new pak + `out_t4` BoaterTown DLL + air17 + `mangalia_walk.bin` together, never one alone); done by the main session 28 Dec 10:04. Game cm, loadtest only, sessions < 20 min.

**0. Esc:** the F panel, the job list and an electrician panel close on Esc (a tap, and held 1 s) without opening the game menu; a second Esc 2 s later opens it.

**A. Load and FPS (first; stop here if it fails)**
1. World loads, no new folder in Saved/Crashes, log shows both "garage rule" lines (one runs it, one steps back), boot sentinel 0.
2. FPS tour `dc_work/perf/eve/tour_cmds.txt` (6 spots) straight after load; note whether Blender / a UE worker runs.
3. Jeju airport, corrupt-data risk (cell B3AFLSSIFI8LSUOBWXVTZM3E8 is edited): `TP -88656,-147497,-21600`, stay 60 s, leave 3 km, come back twice. No crash; plane gone; runway, lights and terminal still there.
4. World map over Mangalia, full zoom, Town filter, 20 s.
5. CrashCheck session (own, 5 min): Stinger, V663001, VEAE028, twice each.

**B. Places**
1. Shops: Golden Wok -2110290 -1270521 -21845; Palazu Kebab -2159346 -1284029 -21846; Palazu Bakery -2120554 -1299188 -21851; Dorna Pizza -1081661 -17282 46320. Homes -2158697 -1261260 and -2160208 -1267960.
2. Mines (jobs listed, ore stock grows): nickel -1121103 380448 -934; tin -1171503 454848 9400; copper -1004403 302948 789 (load a dump truck, drive); concentrator -1048103 184448 1127 (10 ore -> 4 concentrate / 90 s).
3. Phone chain in the DpProbe dump at 6 and 12 min: South_Depot, Braila_Port, Agigea_Terminal, Navodari_Steel_Works, Constanta_Logistics_Park, Tomis_Mall. Each has jobs and stock under its cap.
4. Bus stops: count in the probe = Mangalia ~59 + airport; every route in bus_routes.json complete; passengers wait at a Mangalia stop.
5. Street with cracks near mang_centre (-2103216 -1309677): no holes, no flicker; drive 80 km/h over it, no kick.
6. Grass traction: Arini grass hill at -1285900 608100 -20300, no trees, ~20 deg, uphill = yaw -89 (from the 25 m height survey, unseen). Same car, full throttle there and on asphalt: grass must clearly slip more.
7. Night: beams of 5-6 vehicles; lamps still in Mangalia (they are in cells now).

**C. European showroom** (`TP -2346200 -1192900 -21700`): C0331 Shale Coupe, C0338 Onyx Racer, C0332 Harbor Sport, C0388 Static Bolt, C0502 Steel Wedge, C0394 Bastion, C0329 Sherpa Six (+ C0330 Sable GTX). Each: stands on its place, price, seat, eyes and feet, dash, lamps, 0-100 on the road.
Steel Wedge: X at tailgate and at bed cover (six slats, no gap), lamps on the gate open and shut, cargo stays in under hard driving, X from inside the bed. Wheel centred on its column (also Static Bolt).
Emerald Rush, Frost Coupe: wipers on the glass, no see-through without bonnet. Bastion: headlamp housing solid.

**D. Police station:** `python dc_work/police/run_police.py 45` (own session).
**E. Garage rule** (list from the garage agent, steps 1-6).
**F. Needs a second person:** gate / cover position for others and late joiners, garage step 7.

## CrashCheck, 28 Dec 04:29-04:33 (island 1227c): not valid yet
- Stinger (dealer car, not rented) at 35259 -160488, twice: asked 60, reached 58, moved 1.5 / 2.2 m, 1665 kg, damage NONE both times. Parts: Body collision 2 flag 20, Mesh 3 / 20, LeftDoor and RightDoor 3 / 00.
- The vanilla control car takes no damage, so the test says nothing about our cars. Possible cause, unproven: a car for sale cannot be damaged. Next: rent the Stinger first, hit it, then the other two the same way.
- V663001 and VEAE028: not run (session cut off by the usage limit).

## Not run that night
Electrician round 5 (DLL c98764a4 staged, copied to the test server), pizza + burger, multiplayer (BtNetProbe, air16b/17, checklist). After an island swap the test server needs `mkstage.py` again.

**CrashCheck, next try** (only inside a session that is planned anyway): `mt_loader/out_crash/mt_plugin_CrashCheck.dll` rebuilt 28 Dec, logs "for sale" and which damage calls were seen ("none" is no proof). RENTED Stinger at 60 and 100 km/h; only if it shows damage, V663001 and VEAE028, also rented. No damage on the rented Stinger = stop, the test wall is the suspect. The collision change stays on hold until then. `crash.sh` always sends 60: write "HIT <class> 100" to `crash_check.cmd` by hand for the second speed.

**Electrician r5, extra check (DLL c98764a4):** log says "the shop is open" once, seconds after "Mangalia is here", wherever the player is. `#tp -2336690 -1485900 -21700`: building, seller and lights there on arrival. Leave by more than 1.1 km, come back: still there, no second line.
Also with c98764a4: no regular hitch (~60 ms every 30 s before) near a job; street lamps still go dark and come back; note the log line "listing took N ms at most in one frame".

## 28 Dec, island 1228b, session A (15:15-15:40, `sess.py A`, log `tests/out/A_1515.txt`)
- Loads, no crash. #tp Dorna -> Golden Wok: arrived 4 s, walks after 23-27 s; loading watch: 1 of 8 cells "loaded, waiting to be shown" the whole time (make-visible is the slow part, not the file).
- Dasa clean, tug + ferry + twins there and unmoved after 3 min. Mines right.
- Police: 04 ccw cell fully right (uniform / plain). 02 cw and 04 cw open to 90 but did not close again; the vanilla cw door did. Uniform purchase stopped at the OK dialog.
- FPS: wok (night) 42-56, Dasa 52-58, airport 67-73; about 28-30 on the counter inside the station.
- SyncTest records; self-compare is not empty (lamps share one name).

## Session C, 28 Dec 16:50-17:04 (only the friends' zip set: 13 paks, 9 plugins + SyncTest)
- Passed: world 14 s, no crash, #tp to walking 9 s (was ~25), Electrician shop, dive/boat/explorer stands, boats afloat at Dasa, no missing table/part/file in the logs.
- SyncTest text readable; doors, headlights, turn signals recorded; 0.02-0.06 ms a slice. Two players still unproven.
- Police doors 02 cw and 04 cw open and close from ~1 m: session A's result was a test mistake.
- Crash, rented: Stinger 60 km/h body 0.67, 100 km/h 1.0; V663001 60 km/h body 0.61 (second hit not clean). VEAE028 not tested (not found at the spot).
- Not seen: inside the Golden Wok, the Explorer merchant from near.

## Final load of the friends' zip set, 28 Dec 17:50-17:57 (14 paks with Wormhole, 9 plugins + SyncTest): PASSED
- DLLs: BoaterTown 8c639448, AircraftLab e90179ef, Electrician 30ebe232, Restaurants c3f88998, Explore 8bd84c63, SyncTest 3d442c20.
- World 10 s, #tp to walking 8 s, Golden Wok with customers, Electrician + Explorer + dive + boat shops, boats at Dasa, no missing table/part/file.
- Open: Golden Wok windows black from inside at 12:11. A save can load loadtest inside a vehicle: sess.py now leaves it first and reports missed teleports.

## SyncTest 2 (e56f8673), 28 Dec 17:58-18:17, zip set: PASSED
- F4 on foot, in a car, after menu + reload: all five ways complete with a vehicle within 100 m; without one "unreliable down" is not sent. "Connection test done" never shows. No crash.
- Sheet places right: trawler deck, Dory Wrecker dealer, tender, open sea. Chat #tp: 20 of 20 on the ground.
- Open fault: PerfLab's teleport to the Stinger dealer (35259 -160488) once dropped him through the ground (z -22529, 18:01:12, right after "fast show: held 1.3 s"); not reproduced.
- mp_mode.py on/off run for real once: 1,570 files identical afterwards.

## 28 Dec, 20:53-21:48: aircraft 20 (AircraftLab c99cf321), loadtest, two sessions, no crash
Pictures and logs: dc_work/aircraft/air20_out (sheet_*.jpg, log.txt), run logs air20_run1..4.txt, harness run_air20.py.
- PASSED seats: airliner pilot + CabinSeat1, freighter pilot + PassengerSeat2 parked, airliner pilot + PassengerSeat2 at 250 m / 235 km/h: always standing on the cabin floor (z 388), same place 8 s later; back into the pilot seat works. Freighter in the air: not tested.
- PASSED up the ramp, SmallBox (sheet_ramp.jpg): on top of the ramp, none through it. Belly ramp the same (sheet_b.jpg).
- FAILED after unloading, 4 of 4 tries (cargo door 3 + 3 + 8 pieces, belly hold 3): all pieces are set down outside, but the hold still counts them ("hold 2: lever says Unload cargo, 0 at the foot, 3 inside") and the lever offers "Unload cargo" again. Suspect: ServerRemoveDroppedCargo clears Net_DroppedCargos only, inSpace() reads Net_Cargos too.
- FAILED (small): the first box set down is thrown about 2 m up and tumbles (ramp_down_4 in sheet_ramp.jpg), at rest later.
- PASSED flight: airliner off after 436 m, down 125 m past the threshold, 6.2 m off the middle, vz -3.5; freighter with 4 t off after 478 m, down 198 m past, 2.3 m off, 8 of 8 pieces still in the hold.
- Cabin light: switch PASSED on airliner, freighter, helicopter; the panels glow but hardly light the cabin (sheet_n.jpg).
- Seen once: LOADING held the rented freighter for 75 s after a 280 m teleport while seated, no line from the loading watch; gone in 0.2 s once on foot (21:09:29-21:10:51). Not in the second session (7 s).
- NOT TESTED: BoxPallete_03 (no loose one; TrashBag was refused: "Cannot autoload. Manually loaded cargo exists"), belly landing.

## 28 Dec, 21:49-22:05: Golden Wok (Restaurants d3132b97), loadtest, no crash
Pictures out/w1.jpg, w2.jpg, w3.jpg; positions out/W_run2.txt.
- PASSED: walking into the front and second customer: slowed at the body, he steps aside, through after about 1 s; across the full queue; out and in through the door; nobody trapped, no one stands inside another.
- PASSED: windows at noon from inside: clear, the street shows. The black windows of the earlier picture did not come back.
- NOT TESTED here: walking along the queue (the teleport there was refused, someone stood on the spot).

## Golden Wok order and aircraft 21 (28 Dec, 22:19-22:27)
- Golden Wok, one whole order (the plugin's own probe with the window's buttons): PASSED. Take order, take ticket, cook 100 %, hand over, "+890", money 899,597,724 -> 899,598,614, XP 89. Pictures: tests/out/wok_order.jpg.
  By hand: the front customer is always the one who waited longest, so with a full queue nobody served, his order runs out ~10 s after it is taken. A player who opens a shop that queued up unserved loses the first 1-2 orders.
- Aircraft 21, unload: FAILED. "the game's take-out NOT found": winhttp.dll has a 14-byte jump on exe+0x6100f50 and the pattern covered it. Fixed in aircraft 22 (a5e...).

## Aircraft 22 (md5 a8d287aa, 28 Dec 22:36-)
- "the game's take-out found". PASSED: load/unload 3 and 8 at the freighter's door, 3 at the airliner's belly: hold counts down to 0, lever says "Load cargo" again, boxes stand still beside the ramp (0 cm from their place). An unloaded box loads again, can be picked up by hand and thrown.
- TrashBag + SmallBox: PASSED with an EMPTY hold (bag refused, box goes in, lever stops counting the bag).
  FAILED when a box went in first: bag refused -> loading stops, lever says "Hold full" for 10 s though the hold is nearly empty, the game shows "Cannot autoload. Manually loaded cargo exists", and every new press stops at the bag again (22:44:13, 22:44:59, 22:45:13). The remaining box never goes up once the bag is first in line.
- The lever does nothing (no message) when pressed from ~9 m away; from beside the ramp it works. Only the probe can press from there.
- Cabin light at night, L in all three: PASSED. Inside clearly lit with it on, dark with it off (air22_out/airline_kd_L_inside_on/off, airlinecgo_...); outside only the windows glow, nothing lit on the ground or through the hull. From the outside seat camera no difference is visible (expected).
- Freighter, leaving the pilot's seat and PassengerSeat2 in the air (250 m, 235 km/h): PASSED, on the cabin floor and still there 8 s later, back at the controls.
- Seated moves of ~280 m with BoaterTown out_sync2 (6 moves): the game holds the plane 2.5-7 s each, once 19.3 s right after leaving the ramp stand; every hold over 6 s now has a "LOADING in a vehicle" line with the missing cells and "LOADING over ... after 8 s". No SELF-CHECK FAILED.
- Freighter with 8 pieces (4 t): off, round, landed, 8 of 8 still aboard, all 8 unloaded after the flight, hold 0: PASSED.
- After a move of the plane onto the runway the game held it 15-16 s twice (22:59:07, 23:08:18), logged.

## 28 Dec, boats session (out_sync2 d769c920), 23:24-23:56, loadtest; stopped early because the PC was in use
- Aircraft 24 trash bag: PASSED (bag never offered twice, all boxes go up past it, unload to 0, load again).
- Log "bt_net BOAT v1 ready": PASSED.
- Net crane: PASSED (Full deploy, Extend arm, Lower/Raise cage, Expand/Close net, depth + and -, towing fills, Full retract, Release catch = 3 sacks on deck). "Retract arm" alone NOT TESTED (missed click).
- Boat shop and Dive shop: vendor, list, buying PASSED.
- Anchor, compressor, swallow, sub glass, #tp time: NOT TESTED.
- FAILED: buying the trawler from its wheelhouse (the prompt "Buy or Rent car" is there): 950,000 taken, the dealer boat vanishes, "Failed to summon. Space already occupied.", player falls in the sea. Log 23:52:51: spawn request c0712_trawler at -327843 -20829 -22344 refused by the game. The boat is owned and can be called up at a boat garage (G6, done, price 0). Seen once. Likely the buyer standing where the boat must spawn; not excluded: the two items put down there at 23:47. Pictures out/buy_trawler_failed_to_summon.jpg.
- FAILED: right after calling the boat up at G6 the picture under the horizon stays green (underwater tint) with the camera 25 m over the sea, for at least 12 s (until the seat was left). The player was swimming when he called it up. Log says "underwater gap: off" at that time. Picture out/green_tint_after_summon.jpg.
- FAILED (loss): windlass and compressor put down on a RENTED dealer boat in its bay looked fitted, F at the unit did not open the panel there (deck_ui skips boats with a Seller), and both were gone after the boat was moved by teleport. 72,000 lost. Only seen with the teleport, not with driving.
- Look: black jagged edges round the trawler's wheelhouse windows from inside, out/trawler_wheelhouse_black_edges.jpg.
- boats.ini put back byte for byte (AnyBoatTest=0).
