# Boats review, 19 Nov 2026 (user, in game)

Status: [ ] open, [x] done, [?] needs a game test

## Big ships
- [?] Coastal Freighter vanishes far out at sea and then fails to load (fresh, empty, owned). Fresh rental spawns.
  Tug in the same water survives. Tanker also "despawns" on teleport-to-garage.
  Not: world bounds, KillZ, rental timer, cargo layout (#728 fails under both layouts), snorkel (z 2400).
  Crash 12:37 after the speedboat vanished far out: ACCESS_VIOLATION in game exe, no mod frames.
  Next test: does a tanker/dump carrier (same hull, few cargo spaces) come back after a relog?
- [ ] Summon menu: freighter cargo list has blank entries, then "624..." -- all 330 spaces are valid
  Container boxes in the BP; likely the menu's list limit. Cosmetic, after the spawn bug.
- [ ] Oil tanker sits bow-down (stern lifted): trim / centre of mass. Hull collision = the freighter's (same centroid) -> asked the user whether it carried oil.

## Propellers
- [x] Props showed Kuda wheels: wheel components now default to the prop meshes (all boats). User: all show props.

## Fishing boat (C0703)
- [ ] Sank on first drive, then drove fine.
- [?] Winch: "not valid for this vehicle type" in the parts menu.
- [?] Cargo floor: cargo spawns above the floor and drops, scattered; box should sit on the floor.
- [ ] No lean when flooring it (expected a slight roll).
- [ ] Idea: fish net on a small swinging crane at the stern (Shift+F/V style), fishing from left/right.

## Speedboat (C0704)
- [?] Underbelly near the props: missing faces (see-through).
- [?] Driver: slightly forward. Left seat sits too far right (on the armrest). It is right-hand drive.
- [?] Seats: driver + front passenger + 4 on the rear benches (2+2). No cargo box (also not the small rear deck).
- [ ] Top speed ~33 km/h at first report (stern doesn't dig in), later ~70 km/h; dips under the waves.
- [?] Own dashboard + separate steering wheel (animated).
- [ ] Vanished far out, then the game crashed.

## Harbour tender (C0702)
- [?] Shows head/reverse lights but has none: remove all lights.
- [?] Seats: 2 total -- driver on the bench (move back, it sits between bench and wheel), one more in front of
  the wheel/dash spot. Remove the third. Centre them.
- [?] No cargo box.
- [?] Own dashboard + separate steering wheel.
- [ ] Dips under the waves depending on speed.

## Tooling
- [?] Offline check: does each fitted part (winch, props, cabinets) pass the vehicle's slot query / keys / type
  rules -- catch "not valid for this vehicle" before the game.

## Built 19 Nov (installed, untested in game) -- [?] above
- Light winch Slots = Winch0+Crane0..2 (biceps_parts.py); was Winch0 only -> rejected in Crane0 on all 3 small boats.
- Fishing boat cargo box on the clear deck: x -265..+15, |y| 90, base z 17.5 (was on the raised stern block).
- Tender: driver on the rear bench (-130,0,48), passenger on the console-front seat (29,0,49); PassengerSeat2, both
  headlights and the cargo box removed.
- Speedboat: driver/front passenger x -10; PassengerSeat2 + BenchSeat2-4 on the side benches (x -127/-67, |y| 64, facing
  in, SeatIndex 2-5); cargo box removed. The wheel is at y -40 on the cooked hull, so the driver side is right.
- check_boat_parts.py runs in build_boats.sh (prints FAIL lines + "N part(s) would be rejected").
- factory/seat_shot.py: a seat may carry a 4th value = yaw.
- Speedboat stern: inward-facing pack skins twinned (tug_body TWIN_OUT, build_small.sh SPEED_TWIN); renders closed from below/behind.
- Tender + speedboat: modelled wheel cut out (tug_body STEER_RING, rings from wheelfind.py) into SM_<boat>_SteeringWheel on the
  Kuda SteeringWheel component at the hull's SteeringWheel socket; Biceps' 3-pod cluster (car_dash.json TenderBoat/SpeedBoat)
  pinned to that socket, -15 deg, loc 4:0:8 / 4:0:15 (speedboat raised over its dash top); Stinger gauges, 120 km/h, 7k rpm.

## Plugin physics (mt_loader/plugins/boats.cpp -> mt_plugin_Sea.dll)
- [?] 19 Nov: Squat (bow up under throttle, x thrust-in-g x speed share x 1/sqrt(1+m0/20 t)) and PropRoll (lean to
  starboard ahead) added, ini [Boats] Squat=3.5 PropRoll=0.8, per class [Boats.<class>]. Installed 13:56, old dll
  mt_plugin_Sea.dll.bak_2026-11-19_presquat. Untested.
- Tanker bow-down while EMPTY (user 19 Nov): not hull collision (= freighter's). boats.ini gives the 3 tankers
  BuoyancyScale=1.6, the freighter none -- check next.
- Freighter vanish (Sea log 2026-11-19_11-46_1): owned #578210 driven from the dealer to X -1,328,833; 12:05:36 engine
  off, 12:05:37 player out of the seat, then gone. #728 sat 'held by the game' at X -1,311k since 18 Nov; the tug at
  -1,263k lives. Not: world map bounds (-2.25M..), road graph bounds (-1.67M..), 'no water' (also at the dealer).
- Speedboat 12:37:48: a RENTAL (rental yes -> no) held 585 m from its bay, player ejected, game crashed after.
## Earlier list for the plugin
- Squat / bow lift under throttle on every boat, scaled with speed and inversely with mass (user, 19 Nov).
- Slight roll when flooring it (fishing boat), prop torque.
- Small boats (tender, speedboat) dip under the waves depending on speed; speedboat ~33 km/h first test (stern doesn't
  dig in), ~70 later; fishing boat sank on its first drive, then drove fine.

## Round 3 (19 Nov afternoon) -- built + installed unless noted, untested
- Plugin: WaveRide 0.7 (waves bridged at speed + roll/pitch damping x(1+2 ride)), PlaneLift 0.35, LandDamp 1.5 (boats.ini [Boats]).
- Speedboat: seats 10 fwd along facing + 5 up (bench seats inward); pack dial pods dropped; cluster deeper (back 12), 10 lower.
- Tender: driver (-100,0,53), passenger (49,0,51); pack dials dropped; cluster upright on hull socket DC_Dash (-12.7,4.05,79.3).
- Fishing boat: right-hand helm -- driver (170,55,105), passenger (170,-55,105); wheel cut (ring 212.2,59.2,136.5) + cluster.
- Tug: cannon seat +5; crew + cabin seats +10 up, +10 forward along facing; driver unchanged.
- Big ships (all 4): driver +20 fwd +5 up; all other seats +5 up.
- West Fishing Grounds (Arini, delivery_points.json): + CrudeOil/Fuel/Oil/Cement/SunflowerSeed/Coal/IronOre/Sand, 50 per 3 s,
  500,000 held; Harbor Depot takes them (boat_dps.py). Arini build running (build_2026-11-19_bulk.log).
## Open
- [ ] Oil tanker bought: "failed to summon, seat occupied" (spawning it works).
- [ ] Fishing crane + net on the fishing boat (plugin already has a net on F6/F7 -- see boats.cpp "The net").
- [ ] Tug/ship horns via DataTableFramework: a ship's horn sound, loud, heard far away.
- [ ] Sea life: fish near shore, sharks further out, culled, avoiding static meshes.

## Round 4 (19 Nov, user away ~2 h) -- built + installed, untested
- Superyacht C0708_SuperYacht / Boat_SuperYacht1 (user's download): factory/yacht/prep_yacht.py (doors + pack props removed,
  13 UCX slices, walk = render mesh), /Game/DC/BoaterTown/Yacht (teak + fabric materials), entry from
  factory/yacht/add_yacht_entry.py; 9 seats (flybridge helm 2, flybridge sofas 4, aft lounge 3); twin props; ship horn;
  2,000 t, 40 km/h; bay (-852265, 1175000) third row; no wheel/dash (the model has no helm console).
- Fishing davit: SM_BT_DavitPost/Arm (factory/davit/davit.py), arm on a yaw joint (GolimaRotator Constraint_Crane1),
  stern seat = control panel A/D; Ctrl+F6 net drops under the arm's NetDrop socket (boats.cpp netDropOf).
- Sea life (boats.cpp seaLife/makeShark, boats.ini [SeaLife]): 6 schools x 6 of the game's BP_Fish_01 around the player at
  sea (traced: open water only), culled past 250 m; 2 sharks over deep water (no floor within 60 m), the fish actor with
  SK_DC_SharkWhite/Hammer (user's fish pack, own swim loops) at 3.4x. Untested: shark facing, swim speed.
- Horns: big ships = the user's recording pitched down + sub bass; tug = the recording; small boats = vanilla car horn.
- Boater Town plugin: player lookup fixed (K2_GetPawn) -- nothing had been placed since 17 Nov; seller moved south of the
  Dasa rig; ship garage G1 (-900000, 1100000) 180 x 50 m for summoning big ships.
- Seabed concept (Haiku agent): dc_work/seabed/ build_seabed.py + 3 renders sent; waiting for the user's verdict.
