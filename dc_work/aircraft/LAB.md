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
  GarageGameplayTagQuery `Vehicle.Aircraft.Plane` / `.Heli`; a car has no query (= any garage), so Tow to Garage's own test is patched (`hookTow`,
  exe+0x60a363f). If the patch does not fit, no aircraft garage is placed. `[General] Garages=0` = off.
- **Hangar.** `metropolis/airport/hangar.py` (geometry, checks, fit) -> `hangar_blender.py` -> `w_import_airport.py` -> cook. Level edit: `plan_hangar.py`.
  The arrows PlaneGarage_ / HeliGarage_Mangalia in the level only show the places: move one and copy the numbers to aircraft.ini.
- **Flight.** Planes have no attitude limits (PitchMax / BankMax are not read for them any more). DefaultsVersion 10 renews the rates once.
- **Water.** Each engine dies when its prop or intake is under the sea and stays off there. The drawn waves need an export `BT_SeaSurface(x, y)` in the
  BoaterTown DLL; without it the flat sea (-22374) is used.
- **Lights.** `Glow_*` parts are switched by the plugin (`Lights=` kinds 0 red, 1 green, 2 white, 3 beacon, 4 strobe).
- **Starliner** is sold only at Mangalia (the Jeju airport cell is gone from the lab pak).

## air13 (27 Dec 2026): airliner freight, lamps, flap steps, self-levelling switch; staged in `dc_work/stage_air13`, install with `bash dc_work/install_air13.sh`, untested in game
- **Freight** (`heli_cargo.hpp`, all from aircraft.ini, no class names of ours in the code): `MainDoor`, `LoaderDoor` (component name prefixes), `LoaderFoot` (vehicle
  frame, cm), `LoaderRange`. Door up, then the 4-section ramp unfolds; closing runs backwards. F at the ramp loads loose pieces lying round its foot one by one
  (the game's own ServerLoadCargo + ServerStrapCargo); `\` = the same doors from the pilot's seat. The hold is AHEAD of the wing: aft, 2.2 t tip the plane on its tail.
- The hold's box (`BOX` in starliner.py / heron.py) goes through `<craft>_meta.json` into make_config; the ramp's `Interaction` response is Ignore so only the plugin takes its F.
- **Flaps** `;` down a step, `'` up a step; **self-levelling** N; keys `,` `.` are the game's look left / right.
- **Lamps:** `geo.on_skin` puts every lens on the measured skin; cones in `lamps.json`; `air27/lampcheck.py` (Blender) shoots 1,500 rays per spot at our own mesh.
- `air27/cover.py` = drawn surface with no collision hull near it, `air27/panelcheck.py` = pilot's rays past the panel, `air27/holes.py` = open mesh.

## air14 (27 Dec 2026): belly holds, the freighter, open helicopter floor, unloading; staged in `dc_work/stage_air14`, untested in game
Install: `bash dc_work/install_air14.sh`, or `... jeju` (same pak plus the freighter for sale at Jeju airport's old Starliner spot, -105235 -137791). Undo files: `bak_2026-12-27_air13`.
- air13's hold in the Starliner's cabin is gone: 29 seats again. Luggage goes under the floor (`starliner.py` BELLY): front 4.41 x 1.52 x 1.10 m, aft 3.11 x 1.52 x 1.10 m,
  doors 1.5 x 1.1 m on the right. Measured floor underside to belly skin 1.46 m, no fairing. Two cargo spaces: `MTVehicleCargoSpace` + `CargoHold2` (vehicle-clone-component).
- Freighter = `air26/starcargo.py` (starliner.py with CARGO), row `C0733_StarlinerCargo`, class `Plane_AirlineCgo`; [Airliner] of aircraft.ini serves both (Match=plane_airline).
  Hold 14.75 x 2.10 x 1.75 m, door 2.76 x 2.0 m, 6-section ramp at 20.5 deg, 3 seats.
- Heron: 12 seats along the walls, open floor 6.15 x 1.48 x 1.80 m in the middle, by the tail ramp or the side door.
- aircraft.ini holds: `MainDoor/LoaderDoor/LoaderFoot`, then the same with 2, 3; a hold whose door the aircraft lacks is skipped. balance.py --apply writes them from the meta.
- F at a ramp's foot: loads what lies there, else unloads one piece per 0.7 s (host / single player only). `tailStand` holds a tail-heavy plane at 1.5 deg on the ground.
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
- **Rescue cage:** `build_lab.py cage_box()` overrides Boater Town's blueprint with a cargo space over the whole deck.
