# Aircraft lab: Mi-8 helicopter, Skylark light plane, Starliner airliner (24-25 Dec 2026)

Aircraft ship in the update AFTER Boater Town. Nothing here is in a release pak; install only by hand (below).

## What is in the lab

| Part | Where | What |
|---|---|---|
| Lab pak | `dc_work/aircraft/AircraftLab_1_P.pak` (~12 MB, patch index 1) | the two planes (blueprints + meshes), a fixed copy of the Mi-8 blueprint, rows in `Vehicles_Biceps`, four dealer bays in their cells |
| Plugin | `mt_loader/out_heli/mt_plugin_AircraftLab.dll` | `mt_loader/plugins/heli.hpp`: helicopter + plane flight, wind, water, HUD, probe (`mt_loader/build_heli.bat`) |
| Planes | `C0730_Cessna` "Skylark SL-4 Light Plane" (`Plane_Cessna_Kd1`), `C0731_Airliner` "Starliner DC-60 Airliner" (`Plane_Airline_Kd`) | the look-stage models of `dc_work/factory/aircraft` (cessna.py, airliner.py, aclib.py) on the Kuda flatbed base like the Mi-8 |
| Mi-8 | row `C0710_Helicopter` ships in `qxZap_BoaterTown_P` | the lab pak overrides its blueprint `Helicopter_Mi8Kd` with wheels that roll (Boater Town's copy has `StaticMesh=None` wheels, which never touch the ground) |

Rows live in `Vehicles_Biceps` for the lab only: a table the DataTable framework's Vehicles composite already lists and that no
installed pak ships. If the DC car pak (which owns Vehicles_Biceps) is installed, it and the lab pak collide: move the rows to a
registered aircraft table before that.

Mangalia airport (installed 25 Dec 07:45 via the island build's shard `mp_AircraftBays_00000.jsonl`; the island build only sees the
lab pak's rows while AircraftLab_1_P is present AND enabled in CustomPak.ini): Skylark on dealer bay 1, Starliner on bay 2, Mi-8 on
bay 3. Take off from threshold 13 (heading 135). The Mi-8 from that persistent-level dealer ended at world (0,0,0) (helipad 1 and bay 3
alike): its convex-decomposition body touches the ground at its origin; the shard now lifts it 60 cm, the real fix is UCX boxes.

Jeju bays (the first tests; still in the lab pak):
- Jeju "Military Base" airfield, runway R1 (centre -52868, -57407, z -15495, along X, 315 x 31 m): Skylark (-66900, -57490) yaw 0,
  Mi-8 (-39500, -57330) yaw 180. R1 is cluttered: parked military cargo planes and crate stacks.
- Jeju Airport apron by the sea, R2 lights (centre -92275, -145336, z -21895, yaw -30.2): Starliner (-105235, -137791) yaw -30.2.
- Mi-8 also at Boater Town's Harbor Depot pontoon bay (-843765, 1152585), right beside calm water.

Each aircraft also carries:
- a cockpit instrument panel `QX_AirDash` (`dash/make_dash.py` -> `SM_Air_Dash`, face slot DashFace on the game's M_WidgetRender): the
  plugin draws airspeed, attitude, altimeter, climb, heading and rpm/fuel into it while you fly (engine off = dark);
- the game's bus component (`BusComponentClass` = vanilla BusComponent_C) and passenger seats (Skylark 3, Starliner 28), so a bus route
  can be set on it (passenger jobs through the Mangalia gate stops); probe `BUS` / `ROUTE <key>` check it;
- exhaust sockets (`w_air_sockets.py`).

## Build chain

1. `blender -b -P dc_work/aircraft/prep_export.py -- cessna airliner` -> `fbx/*.fbx` + `fbx/parts.json` (one FBX per part at its pivot,
   glass faces in slot "Windows", vertex colours linear, UCX boxes on the bodies: fuselage/wing/tail, never below the belly)
2. `python dc_work/editor/ue_worker.py -f dc_work/aircraft/w_import_aircraft.py` -> `/Game/DC/Vehicles/Aircraft` (M_Air_VC)
2b. `python dc_work/editor/ue_worker.py -f dc_work/aircraft/w_air_sockets.py` (exhaust sockets)
3. `TEMP=<own dir> MSYS_NO_PATHCONV=1 python dc_work/editor/cook_dirs.py /Game/DC/Vehicles/Aircraft`
4. `python dc_work/aircraft/make_config.py` -> `vehicles_air.json`, then
   `MTMI_MOD_NAME=dc_work/aircraft/AircraftLab_1_P MSYS_NO_PATHCONV=1 python build_vehicles.py --config dc_work/aircraft/vehicles_air.json`
   (NEVER run build_vehicles.py without MTMI_MOD_NAME: it writes the island's Arini_P staging, and it has no --help)
5. `python dc_work/aircraft/build_lab.py` -> bays + `AircraftLab_1_P.pak` (rebuild after every Boater Town build: the Mi-8's pontoon cell)
6. `mt_loader/build_heli.bat` -> the DLL (runs the math self-test first)

## Install (game closed)

1. Copy `AircraftLab_1_P.pak` into `<game>/MotorTown/Content/Paks/`, `mt_plugin_AircraftLab.dll` into `<game>/MotorTown/Binaries/Win64/plugins/`.
2. Start the game, enable `AircraftLab_1_P` once in Mods [Review] (a new pak starts disabled).
Remove: delete both files. Settings: `plugins/aircraft.ini` (defaults written on first start). Log: `plugins/logs/AircraftLab/`.

## Controls (air5, 25 Dec 2026: `mt_loader/out_air5/mt_plugin_AircraftLab.dll`, built by `mt_loader/build_air5.bat`)

| | Plane | Helicopter |
|---|---|---|
| E | engine start (the game's, hold ~2 s) | engine start |
| Shift / Ctrl | throttle up / down (stays) | collective up / down (stays; HOVER mark on the bar) |
| W / S | elevator: nose down / up | cyclic: tilt forward / back (no limit: loops, flips) |
| A / D | ailerons (ground: the game's nose-wheel steering) | cyclic: roll left / right |
| [ / ] | rudder | tail rotor (yaw) |
| Space | wheel brakes | - |
| Ctrl at zero, on the ground | reverse, up to 8 km/h | same, on the wheels |
| ; / ' | flaps / landing gear | - |
| F1 | hide / show the controls panel | same |

The gearbox is always neutral. Take-off (plane): Shift to full, S at rotation speed. Plan and open items: `PLAN_1225.md`.
aircraft.ini new keys: `[General]` InfoKey2, FlapKey2, GearKey2, YawLeftKey3, YawRightKey3 (virtual-key codes), SwallowKeys, GameThrottle, ReverseKmh, ReverseAccel; `[Helicopter]` RotorIdle,
CollectiveRate, CyclicRate2, CyclicLag, YawRate2, YawLag, LevelRate, StabAssist, VzAssist, FloatVolume, Camera; per plane EngineIdle, EngineUp, EngineDown,
FloatVolume (m^3, 0 = sinks), AileronDeg, ElevatorDeg, RudderDeg, FlapDeg, NoseSteerDeg, Camera=x,y,z; `[Sound]` Volume,
VolumeInCabin, FarK, FarMinCm, CabinRadiusCm. Every aircraft row carries the gameplay tag `Vehicle.Aircraft`.

## Test harness

`python dc_work/aircraft/air_probe.py start|cmd <line>|key <K>|shot <tag>|log|stop` (GAME_LOCK; saves aside, restored byte for byte and
hash-checked; CustomPak.ini, DLL, pak, aircraft.ini put back) and `python dc_work/aircraft/flight_test.py cessna heli heliwater airliner`
inside a started session. Probe commands (plugins\air_probe.cmd): WHERE, TP x y z, ENTER <word>, EXIT, THR x, HOLD <key> <s>, GEAR,
INFO, WHEELS, STATE, VTP x y z yaw (short hops only: a 12 km vehicle teleport threw the driver out and froze the helicopter).

## air6 (25 Dec 2026): v2 panel in game, lined interiors with paint channels, our helicopter

- **Panel:** the game's MTDashboard hangs `SM_Air_Dash2` on each body's `DC_Dash` socket (w_air_sockets.py) and draws the four
  vanilla dials (GaugeConfigs from Atlas_6x4_Semi) + telltales; our own needles/compass card are mesh components at the panel's
  sockets (`Needle_Alt100/Alt1000/Vsi`, `HdgCard`); heli.hpp finds the panel by its MESH (the dashboard's component lives inside
  the Dashboard component) and draws the horizon into `AttFace`. Faces: `M_Air_Face` + `MI_Air_*`, needles/symbols `M_Air_Glow`.
- **Interiors:** `SM_<C>_Interior` is its own component. Paint channels = slot names on the game's M_Body (prep_export.CHANNELS,
  exact colour matches): `Body_0..3` outside, `Interior_0` trim, `Interior_1` seats, `Interior_2` seat backs (add-color-slot).
  The heli's interior + ramp collide complex-as-simple (the boats' Walk recipe: QueryOnly, blocks pawns); its body has UCX boxes
  that keep the cabin hollow.
- **Our helicopter** (heli_medium, "Heron HM-12") is built under the Mi-8's class path `Helicopter_Mi8Kd`, so the Mangalia dealer
  bay 3 sells it without an island rebuild; row C0732: 2 pilots + 12 troop seats, Ramp = Dabo's tailgate door (axis Y, -55 deg),
  winch holders WinchHold0 (Wrecker_CraneArm, Crane0) / WinchHold1 (mounts mod's Sparrow1 FullSet, Crane1) on our roof mounts,
  Crane0/Crane1 = Winch_Tow_01, cargo box 5.0 x 1.6 x 1.8 m on the cabin floor.
- **View check:** cockpit cameras = look_r4 `EYE`; `AIR_VIEWS=1 blender -b -P look_r4.py -- <crafts>` renders forward/up/left/right
  (Downloads `air_r7_*`). Heli + Starliner got big crew side windows + eyebrow roof glass, Skylark a skylight over the front seats;
  the dash keeps the approved height (`dash_col` = the pre-check glass line).
- DLL: `mt_loader/build_air6.bat` -> `mt_loader/out_air6/mt_plugin_AircraftLab.dll`.

## air7 (25 Dec 2026, after the user's in-game test)

- Plugin (`mt_loader/build_air7.bat` -> `out_air7`): W / S and the game's look-back key ("/" on the active layout) are swallowed
  while flying (W was the game's throttle: the rpm needle followed it); key labels in F1 come from the keyboard layout; F1 says
  "S nose UP" and shows the gear state (or "fixed" on the Skylark); engine off = no thrust / rotor lift at once; the jake brake is
  held at 0; cameras = the view-check eyes; floats on both planes and the airliner's in-air drag cancel at 1.0 (renewed once in
  aircraft.ini via `[General] DefaultsVersion=7`).
- Config: vanilla dial needles at Atlas's sizes, RPM.MaxValue 30 (the dial counts hundreds); passenger seats 5 cm forward; doors
  that open = Dabo's tailgate component on our parts (`door_ops`): Skylark doors (Z, +-60), Starliner airstair (upper flight X
  +170, lower flight a child door X -180), heli ramp (Y -55), all with the Walk collision; the airliner fuselage UCX is hollow
  (walkable cabin, door gap) with the Interior's own collision; heli centre of mass nudged 648:0:-169 cm (it sat on its tail);
  the heli's collision over the ramp starts at the ceiling; paint channels on every exterior part (doors match the body); UVs
  generated per part; cabin window panes transparent.
- Pending the user's look OK (blend rebuilt, NOT exported or cooked): heli tail two-tone + spine, cone at the cabin's width,
  fin fairing, tail skid, lower engine fairing (`air_r8_heli_medium_*`). Do not run prep_export for heli_medium before the OK.

## air8/air9 (25 Dec 2026): the r9 Heron built in (user approved r9 + mains 10 cm further aft)
- heli_medium.py: one lofted rear hull (`REAR` stations from the cabin section into the flat-topped boom), bay hole `RH`; ramp +
  clamshells are pieces of that skin (`door_patch`); sponsons + mains at GX -1.6 (main wheels x -0.68 m).
- make_config: Wheel2/3 at x -68; doors Ramp (Y, -70), Clam_L (+100) / Clam_R (-100) about their hinge lines (sign picked so the
  piece swings outward, assuming the door angle is a right-hand rotation as Dabo's tailgate showed); COM nudge 543:0:-166
  (UCX centre -4.91 m -> 0.52 m, 1.2 m ahead of the mains); prep_export UCX boxes follow the sponsons and the belly upsweep.
- DLL `mt_loader/out_air8/mt_plugin_AircraftLab.dll` (= air7 code, rebuilt); pak `dc_work/aircraft/AircraftLab_1_P.pak`.

## air9 (26 Dec 2026): plugin only, `mt_loader/build_air9.bat` -> `mt_loader/out_air9/mt_plugin_AircraftLab.dll`, untested in game
- Pedals replaced where the vehicle tick copies them (hookPedals): no handbrake, the lever is the engine's throttle, parked empty = braked.
- Planes lose the truck's air drag; new pitch law (planeCore, flown offline by the self-test: `heli_selftest.exe flight.csv <wav folder>`).
- Landing gear key **K** (Starliner and Heron), `[General] GearKey4`. Synthesized sound (`heli_sound.hpp`, `[Sound] SynthVolume`, `CabinVolume`).
- Needles resized, horizon sign fixed, instruments at the top centre, small lights, blade strikes (`[General] BladeStrike`), autorotation.
- What it wants from the models: `PLUGIN_NEEDS_26.md`.

## air10 (26 Dec 2026, `mt_loader/build_air10.bat` -> `out_air10`, untested in game)
- HUD at the bottom centre again (x 663-1242, y 809-1029 at 1080p). The self-test draws it offline: `heli_selftest.exe f.csv <wav folder>` writes f.csv.hud_*.txt.
- Gear: doors open, then legs; legs in, then doors. One timeline, `gearDoors` / `gearLegs`.
- Engine: the rpm never followed the lever because MTEngineComponent::SetThrottle is fed from MTVehicle.Throttle at exe+0x61c4906, not from the physics
  copy hookPedals replaces. `hookThrottle` puts the lever's value there. One value (`powerOf`) drives thrust, rpm, gauge and sound; spool 0.8/1 s
  (Skylark), 2/2.5 s (Starliner). DefaultsVersion 9 renews EngineUp / EngineDown once.
- Sound: new rotor and turboprop voices, reach 1050 / 800 / 950 m (`kReach`), stronger distance low-pass, the truck's own diesel loops paused.
- Jump counter: the game's vehicle jump ("Jump: N m") counted the whole flight. State at vehicle+0x3040 {float; FVector start; bool}; `noJump` zeroes it.
- Sling: `slingObserve` measures what the rope does to the body and cancels its turning part ([Helicopter] SlingHold 0.92), the hover mark carries the
  load out of the same lift reserve, the load's swing is eased (SlingDamp 0.5). Curves: sling_air10.png.

## air11 (26 Dec 2026): the rebuilt models (air26/), staged in `dc_work/stage_air11`, install with `bash dc_work/install_air11.sh`, untested in game
Chain: `cd dc_work/aircraft/air26; bash run.sh <skylark|heron|starliner> [render a,b] [clash] [export]` (`SKIPGEN=1` skips the generator, `AIR_TAG` names the
pictures) -> `balance.py` -> steps 2, 2b, 3, 4, 5 above -> `air26/readback.py` (parses the staged blueprints back) -> copy the pak to `stage_air11`.
Lessons:
- **Mass.** The logged centres of mass only fit if every aircraft carries Kuda's hidden parts: +1,150 kg at the four physics wheels and +385 kg near the
  origin, beside the body's own mass. The blueprint's COMNudge moves only the body's share. `balance.py` solves the nudge for a wanted total centre and
  asserts nose load (planes 8-15 %), tail margin with every loading, mirror symmetry and a level stance. Rerun it after any gear or mass change.
- **`CenterOfMassX` in aircraft.ini stays 1e+09.** The plugin's SetCenterOfMass REPLACES the blueprint's nudge, it does not add to it.
- **The body rides 12 cm - load / SpringK over the wheel mount.** A mount at the tyre's centre lifts the visible tyres 5-10 cm off the ground, unevenly. Mount
  z = tyre radius + 12 - sag; the wheel's SCALE stays tyre diameter / 1 m (make_config used to take it from z).
- **Forces never tip it:** heli.hpp applies thrust, lift and drag at the centre of mass and turns by pure angular impulse, so only gear and mass can.
- **UVs: one paint sheet per aircraft** (`geo.craft_uv`): every painted face at one density, and a door's outer face lies in the hull's own hole in the sheet, so
  stripes and decals run across a shut door. Needs full-precision UVs on import. Render it with the views named `uv*`.
- **A slot without a paint channel shows the material's plain white.** make_config asserts that the Body_ / Interior_ slots equal the `paint` list.
- **Re-importing over an old mesh keeps its old slots** ("Body" beside "Body_0"): the import deletes the asset first.
- **Doors:** a child door needs `move-scs-node --parent-node` (`--parent` only names native components); every door its own DoorId; a group moves together by
  SyncedDoorNames. A gear door on a curved belly hangs on a hidden tilted parent, the plugin only rolls it.
- **Winch holders** turn about their own origin: place at point - rotate(socket, yaw).
- **Lights:** low beam = taxi light (50 m, cone 30), `LandingLight_*` clones on high beam only (150 m, cone 16), both 4 cm ahead of the lens; cabin = the trawler's
  dim spot (2000, 3.5 m, no shadow); nav lights = `Lights=` in aircraft.ini, from the lens points (`balance.py`).
- Blender's Python is 3.11: no same-type quotes nested in an f-string.
Known and left: the Starliner's folded main wheels reach into the wing (hidden by the skin and doors), shallow nacelle / wing crossings.

## air12 (27 Dec 2026): free flight, water, lights, aircraft garages; staged in `dc_work/stage_air12`, install with `bash dc_work/install_air12.sh`, untested in game
- **Garages.** `heli_garage.hpp` spawns two tagged garages (aircraft.ini `[PlaneGarage]`, `[HeliGarage]`: X, Y, Z, Yaw, ExtX/Y/Z half sizes, cm). Rows carry
  GarageGameplayTagQuery `Vehicle.Aircraft.Plane` / `.Heli`; who may use which garage is the shared `garage_rule.hpp` (28 Dec; one rule for tow and driving in, the first DLL in the process
  runs it). If its patch does not fit, no aircraft garage is placed. `[General] Garages=0` = off.
- **Hangar.** `metropolis/airport/hangar.py` (geometry, checks, fit) -> `hangar_blender.py` -> `w_import_airport.py` -> cook. Level edit: `plan_hangar.py`.
  The arrows PlaneGarage_ / HeliGarage_Mangalia in the level only show the places: move one and copy the numbers to aircraft.ini.
- **Flight.** Planes have no attitude limits (PitchMax / BankMax are not read for them any more). DefaultsVersion 10 renews the rates once.
- **Water.** Each engine dies when its prop or intake is under the sea and stays off there. The drawn waves need an export `BT_SeaSurface(x, y)` in the
  BoaterTown DLL; without it the flat sea (-22374) is used.
- **Lights.** `Glow_*` parts are switched by the plugin (`Lights=` kinds 0 red, 1 green, 2 white, 3 beacon, 4 strobe).
- **Starliner** is sold only at Mangalia (the Jeju airport cell is gone from the lab pak).

## air13 (27 Dec 2026): airliner freight, lamps, flap steps, self-levelling switch; staged in `dc_work/stage_air13`, install with `bash dc_work/install_air13.sh`, untested in game
- **Freight** (`heli_cargo.hpp`, all from aircraft.ini, no class names of ours in the code): `MainDoor`, `LoaderDoor` (component name prefixes), `LoaderFoot` (vehicle
  frame, cm), `LoaderRange`. Door up, then the 4-section ramp unfolds; closing runs backwards. The lever at the ramp (the game's own prompt, X) loads loose pieces lying round its foot one by one
  (the game's own ServerLoadCargo + ServerStrapCargo); `\` = the same doors from the pilot's seat. The hold is AHEAD of the wing: aft, 2.2 t tip the plane on its tail.
- The hold's box (`BOX` in starliner.py / heron.py) goes through `<craft>_meta.json` into make_config; the ramp's `Interaction` response is Ignore so nobody presses the ramp itself.
- **Flaps** `;` down a step, `'` up a step; **self-levelling** N; keys `,` `.` are the game's look left / right.
- **Lamps:** `geo.on_skin` puts every lens on the measured skin; cones in `lamps.json`; `air27/lampcheck.py` (Blender) shoots 1,500 rays per spot at our own mesh.
- `air27/cover.py` = drawn surface with no collision hull near it, `air27/panelcheck.py` = pilot's rays past the panel, `air27/holes.py` = open mesh.

## air14 (27 Dec 2026): belly holds, the freighter, open helicopter floor, unloading; staged in `dc_work/stage_air14`, untested in game
Install: `bash dc_work/install_air14.sh`, or `... jeju` (same pak plus the freighter for sale at Jeju airport's old Starliner spot, -105235 -137791). Undo files: `bak_2026-12-27_air13`.
- air13's hold in the Starliner's cabin is gone: 29 seats again. Luggage goes under the floor (`starliner.py` BELLY): front 4.41 x 1.52 x 1.10 m, aft 3.11 x 1.52 x 1.10 m,
  doors 1.5 x 1.1 m on the right. Measured floor underside to belly skin 1.46 m, no fairing. Two cargo spaces: `MTVehicleCargoSpace` + `CargoHold2` (vehicle-clone-component).
- Freighter = `air26/starcargo.py` (starliner.py with CARGO), row `C0733_StarlinerCargo`, class `Plane_AirlineCgo`; [Airliner] of aircraft.ini serves both (Match=plane_airline).
  Hold 14.75 x 2.10 x 1.75 m, door 2.76 x 2.0 m, 6-section ramp at 20.5 deg, 3 seats.
- Heron: 11 seats (air17) along the walls, open floor 6.15 x 1.48 x 1.80 m in the middle, by the tail ramp or the side door.
- aircraft.ini holds: `MainDoor/LoaderDoor/LoaderFoot`, then the same with 2, 3; a hold whose door the aircraft lacks is skipped. balance.py --apply writes them from the meta.
- The hold's lever (X, the game's own prompt): loads what lies there, else unloads one piece per 0.7 s (host / single player only). `tailStand` holds a tail-heavy plane at 1.5 deg on the ground.
- Balance: aft hold 2 t alone leaves 3 % on the nose, 8 t at the back third of the freighter is behind the main wheels. Load front first.
- Bays: `bays_air14_proposal.json` (not applied). One spawn point sells one class.

## air15 (27 Dec 2026, untested in game; `mt_loader/build_air15.bat` -> `out_air15`, `dc_work/install_air15.sh`)

- **Doors, ramps, loading = the game's own interaction** (its prompt, its key, at once). Loading has a lever: a small `MTVehicleDoorComponent`
  (`CargoSwitch`, `BellySwitchF/A`) whose toggle the plugin watches (`switchTick`); its prompt is renamed through `MTInteractionParams.CustomName`.
  A ramp section can be pressed itself: the whole ramp folds and the door shuts; from inside, the door opens first. `\` stays the pilot's key. No tips but HOLD FULL.
- **Walk-in:** `air27/walkcheck.py` leads the player's capsule up the ramps and through the holds. The freighter's ramp head stood 25 cm over the floor under a
  1.71 m door: now flush (its hinge under the floor, door sill lowered). The Starliner's belly holds are 1.1 m high: loaded from the ramp, not walked in.
- **Cabin:** `Aisle=` in the ini; leaving a seat puts the player on the cabin floor beside it (`heli_cabin.hpp`), standing on the aircraft as movement base.
  In the air without a pilot: the helicopter hovers, a plane holds its wings level (`h.left`).
- **Engines:** `engines.py` -> 6 rows in `VehicleParts_Biceps` + data assets. Plugin: thrust x (fitted hp / `FactoryHp`), rotor lift x that^(2/3), 0..3.
  `LegacyEngine` = the truck engine every aircraft bought before carries: counts as the factory engine.
- **Water:** the game's `NS_WaterSpray_Point` round the rotor, behind low propellers and at the hull; wakes and foam rings only when the Boater Town DLL exports
  `BT_SeaWakeTrail` / `BT_SeaRing`.
- **Sound:** no thumps for the rotor, smooth harmonics for the piston engine (samples: `heli_selftest.exe <csv> <folder>`).
- **Rescue cage:** Boater Town's own blueprint (whole-deck cargo space, no engine). This pak must not carry a copy: ours won and brought the engine back.

## air16 (27 Dec 2026, built and staged, not run in game): what the other players see
- Gear and flaps: `shareLevers` writes them into `NetLC_ColdState.SirenIndex` (7700 + gear up 1 + flap step x 2) and sends the struct with the game's own `ServerSyncColdState`, exactly the
  call the driver's game makes for headlights (0.7.21 exe+0x61c4b30). Replicated and saved by the game; every use of the index is range-checked and an aircraft has no siren sounds. No plugin
  on the server needed, only on the machines that draw. `bt_net.hpp` was not needed.
- `drivenHere`: a pilot on another machine is seen by `Pawn.PlayerState` (his controller never replicates), so rotors and propellers follow his engine there.
- The unload lever's calls go through the controller of the player nearest to it (`presser`), so it works on a dedicated server with the DLL. Still per machine: ailerons, elevator, rudder.
- Lights: `air27/lampcheck.py` leaves rotors and propellers out; four aircraft, gear down and up: 0 of 1,500 rays per beam on the aircraft's own mesh. Nothing changed.

## Flight framework (27 Dec 2026, built, not run in game)
- One source, two DLLs: `build_air17.bat` (the lab plugin, `plugins\aircraft.ini`) and `build_flight.bat` with `/DFLIGHT_FRAMEWORK` (`mt_plugin_FlightFramework.dll`: aircraft come from
  `plugins\flight\*.ini`, player settings from `plugins\flight.ini`). Keys: `mt_loader/plugins/FLIGHT_FRAMEWORK.md`. `out_flight\probe\` is the same with the harness's command file.
- Our aircraft on it: `dc_work/stage_flight/plugins/` (DLL, flight.ini, flight\AircraftLab.ini); take `mt_plugin_AircraftLab.dll` out, only one engine runs.
- Jeju Air Logistics on it: `dc_work/friend_jal/` (data file, `run_jal.py go` = one test session, `pack/` = the zip).
- air16b (`install_air16b.sh`, instead of air16): air16 + `heliAir`: with the pilot's seat empty the helicopter stops over the ground, not in the moving air.

## air17 (27 Dec 2026, staged in `dc_work/stage_air17`, install with `bash dc_work/install_air17.sh`, untested in game; holds air16 + air16b)
- 28 Dec review: Skylark pilots, eye and yokes 10 cm further back (rear seats 5 cm), two wipers (the game's own wiper data, `air27/wipers.py`; `install` after every cook, chain.sh does it).
  White tail light and wing-tip strobes gone on all planes (the strobes flashed 17-30 cm behind the steady red/green lamps, the likely reason they looked pulsing). All lamps clearly weaker.
- Controls: `bash air27/leversweep.sh "skylark starliner starcargo heron"` moves every yoke, stick, lever and pedal over its travel on the real meshes: 0 cuts into dash, panel, seats, pilots.
  They are fixed parts of the Interior mesh: nothing moves them in game. Pictures: `air27/leverpics.sh`. The panel (SM_Air_Dash2) is one mesh for all aircraft, so shafts pass between its dials.
- Keys rest while the player types in chat (`include/typing.hpp`).
- **No utility slots:** Kuda has two and the installed vehicle mounts mod adds six more to the copy we start from. `make_config.py UTIL` drops all eight, `readback.py` asserts none is left (it fails when the mounts mod adds more).
- **Rear winch:** Falcon1's `Prop_01` socket is itself tilted (pitch 3.14, roll -8.81). `turn_back` turns the holder back by that; the other two holders' sockets are straight.
- **Left door:** `SM_HeliM_Door_L` / `SideDoorL`, 88 cm wide, x 1.22-2.10 m, slides aft 94 cm. 11 cabin seats (6 left 77.5 cm apart, 5 right 80 cm; 13 people with the pilots), SeatPositionType Chair (the car pose reaches 1.1 m ahead and put the legs in the next seat); check: `air27/seatcheck.py` (the game body in every seat). Same pose and 37 cm seats in the Starliner (27), the freighter (loadmaster) and the Skylark (rear two); pilots keep the car pose. Whole chain: `air27/chain.sh`. All HeliM parts share one paint sheet: re-import all of them.
- **Cargo lever:** its prompt says what the press does (`leverWord`: Open ramp / Load cargo / Unload cargo / Close ramp / Stop / Hold full), and pieces slide along the ramp (`Slide`) with the game's metal and strap
  sounds. On a guest's machine loading still goes straight in, without the slide.
- Later round: a guest's loading should show the slide too (the host has to move the pieces: `presser` on the host, as unloading does).

## air18 (28 Dec 2026, plugin built, models exported, NOT imported or cooked, untested in game)
- **Stopped in mid-air:** every vehicle, character and loose cargo asks exe+0x5c0da00 (0.7.21) each tick whether the map round it is loaded; "no" makes the vehicle kinematic and its speed is gone. `flight_hold.hpp`
  answers "loaded" within 80 m of an aircraft that flies on this machine; standing or taxiing keeps the game's hold. Fallback: held in flight all the same, it gets its velocity back.
- **Lights:** the cabin spots had no switch at all (only boats.cpp switches such lamps, for boats). They follow `ToggleFunctions[3]`, which the game's interior-light key writes; the lit glass is its own part
  (`Glow_Cabin`). Head lamps count in lux and a car has 10: taxi 450 -> 12, landing 900 -> 25 and on high beam only. One pulsing beacon on top, no belly beacon, no strobes.
- **Controls:** `SM_*_Ctl*` parts, moved in `animate()` inside the travels `air27/leversweep.py` checks. No flap or gear lever is modelled. On other players' machines sticks and pedals rest (levers follow).
- **Handling:** `stick()` = `ControlLag` then `Inertia` (longer with a load); aircraft.ini DefaultsVersion 11 renews the rates.
- **Load:** `loadFeel` measures what loose cargo does to the airframe (the sling's observer) and the trim carries it; `EmptyKg` replaces "the lightest it was seen".
- **Ditching:** `FloatSeconds` (Skylark 20, Starliner 30, Heron 12; half after a hit over 15 m/s), then about 4 m/s down. FloatVolume counts only when it is 0.
- The log has the fuel ratio once a minute in flight. Import, cook, pak: `air27/chain18.sh`; install: `dc_work/install_air18.sh` (`dll` = plugin only, works on the air17 pak). Pictures: `air27/ctlpics.py`.
- **Gear legs are solid (28 Dec, untested in game):** `LegGuardNose/L/R` = hidden PhysicsOnly boxes round each leg, 30 cm over the ground up into the belly (`make_config.py leg_boxes`).
  Before, only the hull was solid: whatever passes under the belly went through the wheels. The plugin (`R_GUARD`) switches them off with the gear up.
- **Tyres in the asphalt (28 Dec, untested in game):** every aircraft stood with its origin 1.5 cm under the airport top (logged -21871 on -21869.5; a freighter 3.5 cm), plus the nose going down under power and braking:
  the drawn legs were fixed to the body. Mounts are `SINK` 1.5 cm lower (balance.py) and `legsOnGround` slides each drawn leg until its tyre stands on what is under it (12 cm up, hangs 4 cm in the air). Log line: `wheels <class>: ...`.
- Game test on the installed files: `run_air18.py check | go [wheels lights freight belly stop]` (loadtest character, no save touched).

## air19 (28 Dec 2026, plugin only, `mt_loader/build_air19.bat` -> `out_air19`, md5 e90179ef, played by the harness 28 Dec)
- **Cabin light:** the game's L never writes `ToggleFunctions[3]` for a vehicle without `MTVehicleInteriorLight` actors, and no aircraft of ours has one. The plugin takes L itself; the switch rides in the `SirenIndex` code
  with gear and flaps (codes 7700-7711). All players need air19: an older plugin ignores codes over 7705, gear and flaps included.
- **Take-off:** `wingLoad` = load^0.35 for lift and thrust only (controls keep the true weight). `takeoff_sim.py`: freighter with 8 t 585 m, with 16 t 746 m, of 1,100 m; empty unchanged.
- **Fuel:** `thirst` multiplies `FuelConsumption` of `AC_Turboprops*` by 6.5 in memory: ~1,200 l of the 8,000 l tank from Mangalia to Jeju (was ~190).
- `fCompLoc` was never looked up: broke the drawn-tyre log and sent the cargo slide to the middle of the map.
- Harness: `TAKEOFF`, `FLY x y alt kmh`, `LAND x y yaw`, `FLAPS`, `STOCK <word> n kg` (heli_probe.hpp). Session: `run_air19.py check | go [lights takeoff freight belly]`.
- **Loading never worked before air19:** `gsCDO` (GameplayStatics' default object) was never looked up, so `actorsOf` found nothing. And a piece sliding up the ramp shoved the parked freighter ~7 m each time: `solid()` takes its collision off on the way.
- **In game (28 Dec, single player):** 16 x 500 kg in, plane moved 0 cm, 16 aboard in flight; freighter 23.6 t off after 610 m at 185 km/h (take-off flaps; simulation 489 m, so add 25 %), empty 420 m; small plane's cabin light follows L.
  Fuel: 245 l a minute at full power, ~95-100 at 300 km/h. Not seen: a landing, belly landing, the other three cabin lights, a guest's machine.
- Fallback without loading: `build_air19n.bat` (`NO_CARGO_LOADING`). The test pilot circles a waypoint 2 km to its side for ever at 300 km/h (turn radius 1.5 km): put waypoints 4 km apart (run_air19.py `circuit`).

## air20 (28 Dec 2026): after the first two-player test; plugin only (`mt_loader/out_air20`), untested in game
- A listen host holds every player's controller. `localPC` was the first one found, i.e. the guest's: the host was never stood in the cabin, and his levers looked at the guest.
  Now `pickPlayers` takes the one with IsLocalController; the host's machine stands every player in the aisle, a guest's machine its own.
- Loaded and unloaded pieces lie on the ramp (`lieOn`, `wayUp`, `wayDown` in heli_cargo.hpp): tilted with it, over its head, round its side. The ramp is read from the door component's hinge + LoaderFoot.
  shortcut: a guest's press still puts the pieces straight in; a piece longer than the hold is deep sticks through its wall for a moment.

## air21 (28 Dec 2026): unloading, cabin light, the host loads for a guest (`mt_loader/out_air21`), untested in game
- **A piece leaves a hold only through the game's own take-out** (`takeOut`: exe+0x6100f50, what ServerPickupCargo calls). ServerRemoveDroppedCargo only edits Net_DroppedCargos.
  `solid()` is now the game's physics / collision switch (exe+0x5acfe90): no fall speed is gathered on the ramp.
- The host's machine loads for whoever presses; a guest's machine waits 2.5 s and loads itself only if nothing moved (host without the plugin).
- A kind of cargo an EMPTY hold refuses (trash bags: the game's text about "manually loaded cargo" is its text for every refusal) is no longer offered.
- Cabin light: `cabinFill`, one 20 cd point light under each QX_CabinLight, reach 2.45 m; `[General] CabinLight=` in aircraft.ini changes the 20.
- air22 (`out_air22`): the take-out's pattern starts 14 bytes in, because winhttp.dll (the loader) has a jump on the function's first bytes; air21 never found it. Patterns for find_sig: check the running game, not only the exe.
- air23 (`out_air23`): a refused piece goes back and the other kinds still load; that kind is offered again once fewer pieces are in the hold (never, if an empty hold refused it). "Hold full" is gone: the lever then says Unload cargo.
- air24 (`out_air24`): cargo refusals are log lines only, nothing on screen.

## air25 (29 Dec 2026): interior light on the game's switch, no outside light inside (`mt_loader/out_air25`, plugin only, untested in game)
- **Interior light:** air19's finding was wrong. The game's key (`Driving_InteriorLight`; on this PC bound to **Insert**, not L) does flip `ToggleFunctions[3]` on any vehicle (exe+0x61c0048, no lamp actor asked for) and sends it to all.
  The plugin only read L. Now lamps, glow and light follow `ToggleFunctions[3]`; L is gone. Codes 7706-7711 are still read. Test scripts must press the bound key.
- The helicopter's cabin lamps sit in its Interior mesh on `M_Air_Lens`, which always glows: `lampGlass` swaps that slot to `M_Air_VC` while the light is off. Planes have `Glow_Cabin`.
- Brightness: `CabinLight` (20 cd) + sun lux / 20, so it shows by day (sun 20-55 klux: about 1,000-2,700 cd).
- **Light through the hull:** the game adds a helper spot (`MTVehicleHeadLight.FogLight`: 65 deg half cone, 20 m, 5 lux, no shadows) to every low-beam lamp of the vehicle you drive (exe+0x6216840). The airliner's lamps are in the wings
  behind the nose, so it lit cockpit and cabin from behind. `narrowHelper` gives it the lamp's own cone. High beam = cone x 1.2, reach x 2.5. Nav lights: reach cut to 50 cm (sides) and 60 cm (roof).
- Check: `air27/insidelight.py` (every outside light against every inside face; must say bad 0). Picture: `air27/insidepic.py` -> `air27/out/inside_sheet.png`.

## air26 (29 Dec 2026): the ramps hold cargo (`mt_loader/out_air26`, plugin only, holds air25, untested in game)
- **Cause:** every ramp section, door and the Interior are `QueryOnly` (make_config `walk_collision`): feet, wheels and prompts see them, the physics does not, so EVERY loose piece fell through, vanilla or ours.
  All 133 cargo classes are the same to the physics (object type Cargo, simple bodies); the lever only worked because the plugin carries the piece. The hold's floor was fine (a hull 6 cm under the drawn floor).
- `padTick` (heli_cargo.hpp): one hidden box per hold, PhysicsOnly, 1 kg, object type Vehicle, blocks only Cargo / PhysicsBody / Destructible. Open: along the drawn ramp's top, measured by `rampTop` (LoaderFoot is up to 1.1 m
  past the ramp's end). Folded: upright in the doorway. It never moves while solid. Off while the ramp moves with nothing on it; with cargo on it the ramp stays out / comes back (`keepOut`, log line only).
- What stands where the ramp comes down is put on it first. Loading also takes what lies anywhere on the ramp (it was 6 m round the foot, up to 3 m high).
- shortcut: another vehicle's chassis still passes the ramp (its wheels do not); the side door of the folded hold itself is not solid, the pad behind it is.
- Check: `air27/rampbox.py` (must say bad 0) -> `air27/out/ramp_table.csv`.

## air27 (29 Dec 2026): review of the helicopter (`mt_loader/out_air27`, plugin only, holds air26, untested in game)
- **"Stopped in the air near Jeju airport" and "gear does nothing" were one bug:** `groundBelow` starts 2 m above the origin, inside the hold, and met the freight. Any loaded aircraft read ~0 m above ground: gear locked, planes on
  "ground" rules, and at 02:59:22 the helicopter (83 km/h, 160 m up, tilted, lift x up.z 0.89 g) was "landed", which cuts lift. Now cargo is never ground, nor a vehicle / person above our wheels (`aboard`); landed also needs
  < 43 km/h over ground, and it ends as soon as the ground is > 1.5 m away and it moves up or down.
- Side lights: thin spots (9 deg, 7 m, 5 cd) out and 25 deg down, red and green in turn (1.6 s, `sideBeat`), always on, also parked. No light on top (light and Glow_Beacon) on any of our aircraft.
  **The lit glass itself stays steady until a pak build:** `air27/w_nav_alt.py` (ue_worker) -> cook `M_Air_LitNav`, `M_Air_HaloNav` -> build_lab. Same clock, checked.
- Head lamps set in memory (`dim`): 4 + 1 (helper) a lamp on low, + 8 on high, never past 120 m. Were 12 + 5, + 25, 300 m. Vanilla car: 10 + 5.
- Cabin light: 6 cd at night, up to ~200 by day (was 20 / 2,500); reach 1.75 m helicopter, 1.1 m light plane, 2.5 m big planes. New ini key `CabinCandela`; `CabinLight` is no longer read. Check: `air27/cabinlight.py`.
- Fuel is ours (`burnFuel`): litres a minute at full power, helicopter 40, light plane 6, big planes 320 (`FuelPerMinute` in the aircraft's section), a fifth at idle, whatever engine is fitted. `thirst` is gone.

## air28 (29 Dec 2026, untested in game): one helicopter row, side lamps fully dark in turn
- The dealer sold Boater Town's old row `C0710_Helicopter` (same class as `C0732_HeliLab`, 489 hp truck engine, no winches). `heli_row.py` copies C0732's whole row onto it, the NAME stays (saves). Runs in build_boats_0721.sh after
  boat_rows.py, `--check` only reads. Helicopters bought before keep the parts they were bought with.
- Side lamps: the 12 % rest was still bright at night. Glass (`w_import_aircraft.py` mode 3, import with `air27/w_nav_alt.py`) and light (`sideBeat`, `out_air28`) now go to 0. Needs both: material cook and DLL.

## air29 (29 Dec 2026, built, not run in game): the bought helicopter that cost 0.8-9 s a frame
- Seen by the tester in 2 of 4 loads, only within a few metres (its body simulates only then). The time goes into finding contacts between a simple shape of the aircraft and a ground triangle mesh (exe+0x23ab6f0 <- 23852xx <- 234f9c0 <- 2392c40), not into joints or the winch.
- PROVEN (start 7): the ramp box, placed 11.4 km from the helicopter, because the world had loaded with the player far away and the ramp's parts were not in their place yet when its position was worked out from them. Box off 76 fps, on 0.1. `padSane` now refuses such a place and tries again every 0.25 s.
- Before that proof: Collision of the whole actor off and on again cured it for good. Suspect: the ramp box (heli_cargo.hpp `padTick`), the only shape we make at run time, made solid while the game still held the body.
- `PadWake`: the box is solid only on a body that simulates and stayed in place 0.1 s, made solid afresh each time. `Heal`: four frames over 85 ms in a row beside a standing aircraft = its collision off for two frames, then on; 3 times at most, 10 s apart. Log: "frames of N ms beside it -- its collision off".
- "Heal" lines with this build = something else is slow too.

## air30 (29 Dec 2026, built, not run in game): air29 plus the box's place read back
- The box was always attached and placed relative; the wrong number was the hinge's world place (the ramp's parts still stood where they were before the game had moved the saved aircraft) minus the aircraft's.
- `padSane` checks the number, `padThere` the box's real distance after placing; else it stays off, is set again every 0.25 s, one log line a minute. "holds cargo" now ends with "box N m from its middle"; it comes when somebody is near, not at world load.

## air31 (29 Dec 2026, built, not run in game): air30 without the self-heal
- NEVER install air29 or air30: their self-heal switched the whole aircraft's collision off for two frames; slow loading frames set it off and the tester's bought helicopter fell through the ground and was gone. Never switch a whole vehicle's collision off.
