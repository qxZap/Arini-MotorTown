# Rescue cage (personnel basket), 25 Dec 2026, round 2: roomier, double doors. Model staged, NOT imported

The user's idea: a wheel-less cage, spawnable anywhere, with a ring on top so a helicopter or crane winch can lift it, and
seats inside. Set down, it should stand stable. It is sold at the exploration place.

Round 1 (2 x 2 m, one 0.9 m gate) looked right but was too tight: you could get stuck. Round 2 is sized from the game
character's capsule (r 39 cm, half height 86 cm) for **4 seated + 4 standing at once**, and has a 1.3 m double door.
Round 1 is kept as `cage_model.py.bak_2026-12-25_cage` / `CAGE_DESIGN.md.bak_2026-12-25_cage`.

Status: model and previews done, waiting for the user's OK. Nothing is imported, cooked or built.

## Model (`cage_model.py`, Blender 4.5)

`blender -b -P dc_work/cage/cage_model.py -- --fbx --render` writes:
- `fbx/SM_RescueCage.fbx`: the body + 8 UCX boxes;
- `fbx/SM_RescueCage_DoorL.fbx` and `_DoorR.fbx`: each leaf with its pivot on its hinge and its own UCX;
- `cage.blend`;
- `C:/Users/Milea/Downloads/BT_cage_*.png`: front34, back34, gate_inside, top, **top8** (the 8 capsules and the aisle),
  rigging, hanging.

**Layout, all asserted by `occupancy_check()` before anything is built:**
- **Size:** walls at x +-1.60 m and y +-1.44 m, so about 3.3 x 2.9 m outside and 3.08 x 2.76 m inside.
- **Free aisle:** 0.96 m wide (the capsule's 0.78 m + 0.18 m), running down the middle from the door to the back wall.
  Nobody seated or standing is ever in it, so the way out is always open.
- **Seats:** 4 fold-down seats in the back half, two per side wall, facing the aisle. Each seated person's zone is the
  pan plus knees and feet, 0.75 m from the wall, and it stops 15 cm short of the aisle.
- **Standing spots:** 4 in the front half, two per side wall, by the mid rail to hold on to. Each capsule circle keeps
  >= 5 cm from the walls, the seated zones and each other, and touches the aisle (<= 10 cm), so every spot is reachable.
- **Headroom:** 2.05 m under the roof bars and 2.03 m under the door header. The capsule is 1.72 m tall.
- **Door:** 1.3 m opening (was 0.9 m), with two leaves that open outward. The asserts require it to be wider than the
  aisle.

**Parts:**
- **Base:** two sled skids 1.25 m off the centre line, with upturned noses; 4 cross members; a deck with tread strips.
- **Walls:** 4 corner posts with rubber bumpers, plus mid posts on the long walls and the back wall. Top, mid (grab) and
  kick rails, 15 cm mesh bars, 4 roof bars, and a yellow sill at the door.
- **Inside:** seats with struts and buckles, a strobe, a placard, a first-aid box and 4 floor D-rings.
- **Bridle:** 4 slings at about 36 deg, thimbles, a ferrule, a master link and a yellow lifting ring at 4.42 m.

**Checks:**
- Every part is a closed solid (asserted).
- No two box faces share a plane where they overlap, doors included in their closed position (asserted, 99 boxes).

**Figures:** 9,920 triangles. Same plain colour slots as round 1.

**Mass and balance (computed from the closed meshes' volumes):**
- **Densities:** steel 7,850 kg/m3 x each part's fill. 80 mm box tube with a 4 mm wall, 24 mm bar tube with a 2.5 mm
  wall, an 8 % steel grating deck, rubber skids.
- **Empty:** 1,220 kg, centre of mass at (-2.4, +0.7, 99) cm. Real 8-person transfer baskets weigh about 0.8-1.1 t.
- **Ring over the centre of mass:** the bridle is built after the mass pass, so the ring stands exactly over the empty
  cage's centre of mass (asserted within 2 cm). The ring has its own UCX box there.
- **Loaded (8 x 80 kg):** 1,860 kg, centre at (-6.0, +0.4, 98) cm. It hangs 0.6 deg off level.
- **Tipping:** sideways 53 deg, lengthwise 60 deg. The centre of mass is about 1 m up, the skids 2.6 m apart and 3.4 m
  long, so a cage lowered onto a rough slope stays upright.

**UCX boxes:**
- Body: floor slab over the whole footprint, 3 solid walls, 2 wall pieces beside the door, the door header, and the ring
  box. The roof is open; nothing is below the skids.
- Each door leaf has its own UCX box.

## Vehicle base: Kuda_Flatbed_4x2, the boats' and Mi-8's recipe

- **Entry:** base `Kuda_Flatbed_4x2`, e.g. `new_id` `C0740_RescueCage`, `class_name` **`RescueCage_Kd4x2`**. That is 16
  characters, the base name's length, which byte-renaming requires.
- **Class name:** it must not contain boat/ship/tugboat/ferry/helicopter/plane. boats.cpp and heli.hpp pick their
  vehicles by class name.
- **No wheels:** Wheel0-3 get `StaticMesh=None` and `bVisible=0, bHiddenInGame=1`. A meshless wheel never touches the
  ground (aircraft LAB.md), so the body rests on its floor UCX. No plugin is needed.
- **Clean-up:** the Mi-8's list (doors, mirrors, blinkers, tail/reverse/dome lights, `WinchMount0-2`), plus hide
  `SteeringWheel` and `CargoSpace`. Anything meant to have no collision gets `set-collision`, not just the profile name.
- **Mass:** `set-body-mass --export Mesh --mass 700` (26 Dec, was 1200): the same frame in 60 x 3 mm tube (5.2 kg/m, not 80 x 4 mm at 9.2) with an aluminium deck.
- **Damping:** `BodyInstance.AngularDamping` about 2 so it does not spin or swing under the rope.
- **Centre of mass:** no nudge planned; if needed, `BodyInstance.COMNudge` (cm, e.g. `0:0:-30`). The body's own centre of mass already sits low, because the
  floor slab is the biggest box. **Untested** whether COMNudge goes through the injector. The fallback is a runtime
  `SetCenterOfMass` (heli.hpp `setCom`).
- **Engine:** harmless (no wheel touches the ground). Zero fuel.

## How the winch attaches (0.7.21 UHT dump)

- **No socket needed:** `UMTWinchComponent` fastens to `Net_AttachedComponent` (any primitive) at `Net_AttachedLocation`.
  The player picks up the hook (`PickupWinchHook`) and uses `AttachWinch` on what their trace hits.
- **The ring is where the trace lands:** the ring's UCX box (#07) stands over the centre of mass, so a hook on the ring
  hangs the cage level (0.6 deg loaded).
- **Hooking a wall** hangs it tilted. Optional later plugin fix (about 20 lines): when `Net_bAttached` turns on for a
  `RescueCage_Kd4x2`, rewrite `Net_AttachedLocation` to the ring's local point (-2.4, 0.7, 442 cm).
- **Weight on the rope:** 1.2 t empty and 1.9 t full is heavier than round 1, and the winch parts' force limits were not
  read. Crane winches (Crany boom tip, GolimaRotator, wreckers) are the safe first test. If a winch shows "not enough
  force" (`Net_bNotEnoughForce`), drop the body mass. A lighter game mass is fine: the 1,200 kg figure is realism, not
  a requirement.
- **The Mi-8 has no winch today** (its ops remove `WinchMount0-2`). Adding one is a separate Boater Town/aircraft-lab
  change with the AGENTS.md "one holder per winch" recipe: `Brutus/Wrecker_CraneArm` (cooked `Crane0` socket) under
  the cabin, `--weld-ghost --hidden`, plus the row fitting `Crane0`.

## Seats and people inside

- **Seats:** `DriverSeat`, `PassengerSeat1` and `PassengerSeat2` move onto the pans, plus one `vehicle-clone-component
  --from PassengerSeat1_GEN_VARIABLE --name CabinSeat1`. Positions in cm (x, y, z): (-120, -117, 55), (-60, -117, 55),
  (-120, 117, 55), (-60, 117, 55), each facing the aisle. The driver seat is just a seat.
- **Seat exits:** `SeatExitType=StandUp`, so you stand up inside.
- **Get-in spheres:** `DriverSeatInteractionSphere` and `PassengerSeatInteractionSphere` at the door (x about 190,
  y +-50, z 100), radius about 120.
- **The 4 standing places** are only floor space: no game component for them is needed. Walkers stay in because of the
  floor and wall UCX. Their movement bases on the cage's body, as on moving boat decks. Standing during a swing is a
  hand test; seats are the safe ride.

## The door: working if the probe allows, otherwise open

- **The leaves are already shaped for a working door:** separate meshes, pivots on their hinges, and their own UCX.
- **Working (the tug deckhouse recipe):** two `MTVehicleDoor`s from the Tavan donor's `BackDoor_Left/Right` (Tavan's
  rear doors are a hinged pair already), each leaf's mesh and UCX on its door part. Shut while flying, nobody falls out.
  Cost: the door ops plus one probe launch. That is cheap, so it is the plan.
- **Fallback if that probe fails:** the leaves become fixed mesh components (NoCollision), shown open 100 deg, and the
  opening has no wall UCX. The user still has to choose between these.

## Selling and spawning

- **Spawn anywhere:** the game's own owned-vehicle summon (the parking/garage vehicle list), any class, near the player.
  It needs about a 3.5 x 3.5 m free spot.
- **Where it is sold:**
  - The exploration site is plugin-spawned, so it cannot hold a dealer bay.
  - The Explorer merchant is in Mangalia_Port (`level_merge_explorer.json`, bp_registry `ExplorerShop`). A
    `Dealership_C0740_RescueCage` placeholder beside it becomes a persistent-level dealer at the next island build.
- **Table:** `Vehicles_BoaterTown`, or a separate mod (the separate-mods rule). Still the user's call. Suggested cost
  45,000, with LevelRequirementsToDrive under 1000.

## After the OK (none of this has been run)

1. Import with a ue_worker script copied from `w_import_aircraft.py` (classic FBX, `one_convex_hull_per_ucx`) into
   `/Game/DC/Vehicles/RescueCage`, then `cook_dirs.py` that folder.
2. Add the vehicle entry with the ops above to whichever config the user picks. Build it through that mod's own build,
   never `build_vehicles.py` bare.
3. Probe, in one launch:
   - spawn; it rests on its skids;
   - 4 seats in/out, stand up inside, walk the aisle out of the door;
   - doors open and shut;
   - Crany boom winch on the ring: it lifts level and sets down upright.

Open risks:
- whether the game lists or summons a vehicle with no grounded wheels without complaint;
- the winches' force against 1.2-1.9 t;
- COMNudge through the injector;
- walkers sliding while it swings;
- Tavan door ops on a Kuda base, untested.

## Status 25 Dec 2026 evening: imported, cooked, entry written (user approved v2, working doors, Boater Town)

- **FBX:** carries vertex colours (LINEAR) and is exported with prep_export's settings.
- **Import:** `w_import_cage.py` (ue_worker) -> `/Game/DC/Vehicles/RescueCage`: SM_RescueCage (8 UCX), SM_RescueCage_DoorL/R
  (1 UCX each), M_Cage_VC (vertex colour). Cooked with `cook_dirs.py /Game/DC/Vehicles/RescueCage`.
- **Vehicle entry:** `C0740_RescueCage` / `RescueCage_Kd4x2` is in `vehicles_boats.json` after the Mi-8, and
  `vehicles_boats_0721.json` was regenerated by `boats_with_mounts.py` (only this vehicle added). 63 ops: mesh, mass
  1200, meshless hidden wheels, CargoSpace NoCollision, cargo box in the cage, 4 seats + CabinSeat1 (StandUp), spheres at
  the door, roof floods, doors DoorCageL (+100, hinge 160:64:0) and DoorCageR (-100, hinge 160:-64:0) from Tavan's rear
  pair, Kuda clean-up, the mounts mod's Utility2-7 removed.
- **Scratch check:** all 63 ops passed in a scratch build_vehicles run (MTMI_MOD_NAME=dc_work/cage/scratch/CageTest_P;
  log `scratch/build.log`).
- **Dealer bay (staged, not installed):** `mp_CageBay_00000.jsonl`, world (-1844006.6, -1564785.2, -21869.5), yaw -45.
  That is local (u 3756, v 850): beside helipads 2-3 on the terminal side, 20 m from the pads' centre line, door facing the
  pads.
- **Fallback if the doors misbehave in game:** drop the two vehicle-donor-component ops and add the leaves as
  vehicle-mesh-component (NoCollision, rot 0,100,0 / 0,-100,0 at the same hinges).
- **Seat height (z 90):** estimated from Kuda's seat-over-cushion offset. Calibrate in game.

## 29 Dec 2026: solid top, sinks
- The roof bars and the four slings had no collision: 13 UCX now (roof slab 2.275-2.34 m, four rods). `cage_go.sh` cooks and packs `RescueCage_2_P.pak`.
- It floated because `water_physics.cpp` gave its 700 kg a car's lift (1.05, later 0.9 of its weight). A class named RescueCage now has 0.13 and little drag: about 4 m/s down (`sink_sim.py`).
