# Big ships: spawn, stern stairs, bow (25 Nov 2026)

## The brief's hypothesis: WRONG (measured, not guessed)

"the stern stairs sit at the hull's origin, which is 127 m ahead of the stern" - no.

Measured with `MTBPInjector dump-mesh-bounds` on the SHIPPED assets (BoaterTown_P/.../DC/Vehicles/ContainerShip):

| asset | local bounds (cm) |
|---|---|
| SM_ContainerShip_Hull | x -7252..+7280, y -1664..+1664, z -887..+2928 |
| SM_ContainerShip_SternStairs | x -6181..-6066, y -495..+377, z +1032..+1953 |
| SM_ContainerShip_GangwayStbd | x -3369..-3230, y +1701..+2418, z +128..+727 |
| SM_ContainerShip_GangwayStbdLower | x -3369..-3230, y +2290..+2975, z -421..+219 |

The hull mesh's own origin is amidships (stern -7252, bow +7280). Every ship's
mesh is authored in that same hull space, so a component at (0,0,0) under the
hull `Mesh` component lands where its geometry says, not at the hull origin.

In the built blueprint (Ship_Container01.uasset) the `Mesh` component sits at
root (5500,0,-900) (the `shift-root-children --by 5500,0,-900` op), so:

| thing | root/vehicle x | from the stern |
|---|---|---|
| stern (hull end) | -1752 | 0 |
| stern stairs | -681..-566 | +10.7 m FORWARD of the stern |
| gangway | +2131..+2270 | +38.9 m |
| bow | +12780 | +145.3 m |
| vehicle origin (x=0) | 0 | +17.5 m |

`--sample CargoSpace_GEN_VARIABLE` does NOT copy a position: in
`vehicle-mesh-component` the position comes from `--loc` only, `--sample` picks
the template to copy BodyInstance/props from. Every stairs/gangway/Walk op
passes `--loc 0,0,0` with the geometry authored in hull space, so they are
correct. The "127 m" in the earlier note is the distance from the vehicle's
ORIGIN to the BOW (12780 cm), not to the stern.

## What IS wrong (found in the game's own log)

`plugins/logs/Sea/2026-11-25_12-33.log`:

    boat Ship_OilTanker01_C: 0% under ...        <- the whole hull is out of the water
    boat Ship_Container01_C: 4% under
    boat Ship_OilTanker01_C at -840265 1165627 -20553:
        not floated -- its body is not simulating physics (the game holds it)
    boat Tugboat_DC_Kuda1_C: 52% under           <- the tug is right
    boat Ferry_Catamaran1_C: 17% under           <- the ferry is right
    boat Ship_CoasterBox1_C: 29% under           <- the coasters are right

The big ships spawn 18.18 m above the sea (-20553) with their keel 9.3 m in the
air, and the game holds a parked vehicle, so they never sink to their float
height. Their float height is sea (-22374) + 1297 = **-21077**
(`boat.waterline` = -1297 for all four big ships: the origin floats 1297 above
the water, the keel 490 below it).

The bays were placed with the small boats' rule ("the keel just above the
sea"), which for a 145 m ship with a 5.85 m draft puts the ship 5.21 m too
high. The small boats survive it because they are light enough to fall the
rest of the way (the tug's bay is 5.15 m high too, and the tug floats 52%
under); the 5 800 t freighter is held by the game and stays where it spawned.

FIX: the three big-ship bays (container ship, oil tanker, ore carrier) move
from z -20556 to **-21077** in `kit_cars.py` HAND_BAYS (the source) and in
`biceps_bays_CQEVWF.json` (the generated file). `build_boats.sh` runs
`kit_cars.py bays`, which regenerates the JSON and injects the dealer spawn
points into the bays cell.

The bow's "exposed triangles, dark brown, pointing down" is the same defect:
the hull's underside is 9.3 m above the sea and lit from below. The hull mesh
itself has no bow-specific normal problem - the triangle-normal audit
(dc_work/boats_r13/hull_tris/SM_ContainerShip_Hull.json) gives the same
outward/inward ratio at the bow (x 6000..7400) as at the stern
(x -7400..-6000), so no geometry change is needed. With the ship back in the
water the underside is hidden again.

## The wobbling stairs

The gangways were joint-driven (`vehicle-crane-joint`) with
AngularMaxForce 1450000 / 320000 - TEN times the tug's working 150000 / 40000
- on a 60 kg / 30 kg stair, so they oscillated and settled at an angle.

FIX (4 big ships: C0701, C0705, C0706, C0707): the four gangway joints
(`Constraint_GangwayStbd`, `Constraint_GangwayStbdLower`,
`Constraint_GangwayPort`, `Constraint_GangwayPortLower`) and their two
`move-scs-node` ops are DROPPED, so the gangways are fixed meshes welded to
the hull - the ferry's recipe (23 Nov, static gangways). The two gangway
control panels stay (the physical box on the ship's side) but their button
lists are emptied, because the buttons named a joint that no longer exists.
The tug keeps its joints (its gangway works).

## Bounds after the fix (root/vehicle space, the freighter)

* length: -1752..+12780 (145.3 m) of hull; the camera spring arm (165 m!)
  carries the actor's bound to ~+16583, so the actor's box is ~183 m long
* width: +-1664 of hull; the gangway's lower half reaches +-2975 -> 59.5 m
* height: -1787..+2028 (38 m); the keel 490 below the water when floating
* the stern stairs and the gangway stay well inside the hull's outline now

## Not fixed / open

* "cannot be spawned even when owned" is not the height: the ships DO exist in
  the world (the log shows all of them as the dealers' stock: `seller yes`,
  `drive-allowed 0`), and the player's own copy never even reaches the game
  (the Sea plugin's summon hook logs nothing at all). The refusal is in the
  game's own spawn check - the strings in the client are
  "Space already occupied", "Summon vehicle: the cargo space is occupied",
  "Other players cannot park a vehicle in the same place". The seller's own
  copy standing on the same bay is the most likely "occupied". That needs a
  game test (a plugin-side spawn bypass), not a data change.
* the G1 ship garage (270 x 60 x 16 m) and the Boat Sales seller
  (160 x 60 x 40 m) are already large enough for a 145 m ship and their zones
  are triggers (the BoaterTown plugin log confirms).
* the 165 m camera spring arm on the four big ships is left as it is (it is
  the tug's rule scaled up: a chase camera over the bow).
