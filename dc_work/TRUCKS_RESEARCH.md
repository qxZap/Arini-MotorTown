# Trucks & trailers from the asset packs: research (5 Nov 2026)

Read-only research. Everything below comes from vanilla cooked assets in
`vanilla_extract/MotorTown/Content` (mappings `MotorTown721T1.usmap`), read with
`MTBPInjector inspect-export --deep` / `inspect-imports` / `dump-schema` / `dump-enum`, and the
vehicle/part tables read through MoreTuning's `channels`. **[unverified]** marks inference that was
not checked in game. Dumps and scripts are in the session scratchpad. They were not kept in the repo.

## 0. Two surprises in the factory output (read first)

1. **`SK_Truck_01` and `SK_Truck_04` are semi tractors, not box trucks.** Their renders
   (`Vehicle_Factory/assetsville/SK_Truck_0{1,4}_look_rear.png`) show a bare chassis with a
   fifth wheel. Truck_01 is a cab-over 6x4 (axles x=118 / -190 / -306). Truck_04 is a long-nose
   sleeper 6x4 (170 / -366 / -496). Each needs a tractor base (section 3c), not a box base.
2. **The three trailers face backwards.** `factory.py` turns a trailer 180° when its support-leg
   bone sits at x<0 (`fx, rx = (centre(leg).x, 0.0)`). These packs put the trailer's origin at the
   kingpin, so the legs are at negative x on a trailer that already faces +X, and the turn
   reverses a correct model. Evidence: in `out/*/info.json` (`rotated: 180`) the axles sit at the
   **+X** end (flatbed and sand: wheels x=877/992 on a body spanning -103..1103; camper: 492/565
   on -11..835). `SK_TruckTrailer_Sand_look_front.png` shows the tail lights nearest the "front"
   camera. Every vanilla trailer has its kingpin at +X and its axles at -X (Trailer_9m_Flat_01:
   `Hook` socket +416, wheels -229/-391). Fix: for trailers, compare the leg against the wheel
   centre, not against 0, or simply drop the turn. Re-export, or negate X, before placing anything.

Smaller factory gaps:

- No `steering` entry for the five Assetsville trucks (only the firetruck has one), so seat and
  steering-wheel positions must be measured by hand.
- Dump beds and tailgates are welded into the single Body mesh. They must be split out to tip
  (section 2).
- The factory writes `TrailerHitch`, `RearWing` and `TaxiRoofSign` sockets, but no `Hook` socket
  (kingpin or fifth wheel). Trailers and tractors need one (section 3).

## 1. Cargo space

There are two mechanisms, and vanilla uses **either one OR the other** on a given vehicle.

**A. A blueprint component (most trucks, every trailer, the pickup).**
`MTVehicleCargoSpaceComponent` (super `BoxComponent`) sits under `Body`. The cargo box is
`BoxExtent * RelativeScale3D * 2`, centred on `RelativeLocation` in body space.

| vehicle | export | CargoSpaceType | size cm (L,W,H) | centre | other |
|---|---|---|---|---|---|
| Ranch (Pickup_02) | MTVehicleCargoSpace_GEN_VARIABLE | (unset) | 250,172,132 | -128,0,144 | bUnlimitedHeight |
| Jemusi_Flatbed | MTVehicleCargoSpace_GEN_VARIABLE | (unset) | 380,220,300 | -169,0,283 | bUnlimitedHeight, RearOverhang 200 |
| Kuda_Flatbed_4x2 | MTVehicleCargoSpace_GEN_VARIABLE | (unset) | 570,240,400 | -266,0,336 | |
| Kuda_Dyrvan_4x2 | MTVehicleCargoSpace_GEN_VARIABLE | Box | 570,240,260 | -257,0,269 | bFixCargo |
| Atlas_6x2_Dryvan | MTVehicleCargoSpace_GEN_VARIABLE | Box | 660,240,256 | -155,0,266 | bFixCargo |
| Jemusi (log body) | MTVehicleCargoSpace_GEN_VARIABLE | Log | 390,212,300 | -173,0,283 | |
| Trailer_9m_Flat_01 | CargoSpace_GEN_VARIABLE | **Container** | 920,300,300 | 0,0,299 | bFixCargo |
| Flanker3 (flatbed semi) | CargoSpace_GEN_VARIABLE | (unset) | 1348,250,400 | -25,0,348 | |
| Trailer_01 (box semi) | CargoSpace_GEN_VARIABLE | Box | 1053,276,235 | -34,0,280 | bFixCargo |

`dump-schema MTVehicleCargoSpaceComponent` lists the props: `CargoSpaceType, bFixCargo,
bCanLoadCargo, bUnlimitedHeight, RearOverhang, DumpVolume, bUseDumpPileActor, AllowedFuelTypes,
DumpCargoSurfaceMesh, bAllowPutdownCargoByInteraction, …`.

**B. A `CargoBed0` part row (Kira only, plus Voltex and the bikes).** `Kira_Box` / `Kira_Flatbed`
have **no** cargo-space component. Their row fits `Parts[CargoBed0] = Kira_Box_01` /
`Kira_Flatbed_01`, and those rows live in `DataAsset/VehicleParts/CargoBed`. Each row carries the
bed mesh (`Aero.Mesh`) plus `CargoBed.CargoSpaceLocation` / `CargoSpaceSize` / `CargoSpaceType` /
`bFixCargo` / `bUnlimitedHeight` / `DumpVolume`, with `VehicleKeys = [Kira_Box]`. Example:
Kira_Box_01 is at (-91.5, 0, 216.8), size (399.9, 196.3, 210.6), type Box, bFixCargo. The blueprint
lists `ActorLocalDirtFixedAeroPartSlots = [CargoBed0]`.
→ **Don't use route B for our trucks.** It needs our own CargoBed rows (a parts table, plus our
bed as a separate mesh). Our bodies already include the bed, so a component (route A) is just a
few `set-component-props`.

**What decides which cargo loads:** the cargo row's `CargoSpaceTypes` list (in `Cargos`) is matched
against the space's `EMTCargoSpaceType`. The enum is Invalid, Flatbed, Box, Dump, ConcreteMixer,
Container, Tanker, DryBulk, LiveFishTanker, Log, Garbage, CarCarrier, Grain.

| cargo rows (vanilla Cargos) | accepted by |
|---|---|
| almost all pallets, boxes, furniture, food | Flatbed **and** Box |
| Transformer_*, Tank_250kL | Flatbed only |
| Container_* | Container only (so `Trailer_9m_Flat_01` is a container chassis, not a flatbed) |
| Sand, FineSand, Coal, Limestone(Rock), Iron/Copper ore, CopperConcentrate | Dump |
| Cement | DryBulk |
| SunflowerSeed | DryBulk, Dump, Grain |
| CrudeOil, Fuel, Milk, Oil | Tanker |
| Log_* | Log |

An unset `CargoSpaceType` = the class default. Jemusi_Flatbed, Kuda_Flatbed, Flanker3 and Ranch
all leave it unset and all play as flatbeds, so the default is **Flatbed** [inferred].

**Collision trap:** vanilla flatbeds give the bed its own collision mesh (Jemusi_Flatbed
`Cargobed_GEN_VARIABLE`: `CollisionResponses CargoSpace=ECR_Overlap`, `MassInKgOverride 1900`), and
cargo rests on the collision. Our single body must have a **hollow** collision in the bed and box
area: UCX pieces, not one convex hull, which would fill the box and push cargo out. The LPR bodies
already ship 8 UCX hulls cut along X. Box and dump interiors need hulls cut that keep the inside
open.

## 2. Dump beds (tipping) and sand

How it tips (Jemusi_Dump, Dumpy, Atlas_8x4_Dump and Tippa are all the same):

- The CDO has `ExControls = [Light_ToggleInternal, Dump_Raise, Dump_Lower]` (Tippa:
  `[Dump_Raise, Dump_Lower]`).
- The bed is a **`MTVehicleDoorComponent` with `DoorType: Dump`** (enum `EMTVehicleDoorType` 9).
  Dumpy's `Dump_GEN_VARIABLE` sets `DoorMaxAngleDegree: -60`, `DoorAngleSpeed: 10`,
  `RotateAxis (0,0,-1)`, `SyncedDoorNames: [Dump_Door]`, `MassInKgOverride 5000`, and the
  StaticMesh is the bed. Tippa uses -42° and speed 6.
- The tailgate is a second door, `Dump_Door` (`DoorType: DumpDoor`, 60°, speed 10, 200 kg), and
  is a **child node of `Dump`**.
- The cargo space is a **child node of `Dump`** too (`MTVehicleCargoSpace`, parent=Dump), so it
  tilts with the bed and the load pours out.
- **The hinge is a socket on the door's own mesh, named `DoorHinge_*`.** Examples:
  `Maity/Cargo_Dump_01: DoorHinge_Dump (-273.9, 0, 122.6)`, `Cargo_Dump_01_Door: DoorHinge_DumpDoor`,
  `Tippa/Tipper: DoorHinge_Tipper (-299.6, 0, 135.6)`, `Jemusi/DumpCargobed: DoorHinge_Dump`.
  Door meshes are modelled in body space, and their components have no RelativeLocation.
  `HingeSocketName` can name the socket explicitly: the fire engine uses `"LeftHoseDoorHinge"` and
  `"WaterCannon_Yaw"`.
- The default hinge lookup (any `DoorHinge*` socket when `HingeSocketName` is unset) is
  [inferred]: every unset door mesh carries exactly one `DoorHinge_*` socket.
- Tippa's 6 piston meshes are separate StaticMeshComponents with no driving props visible.
  Whether anything animates them is [unknown]. We can drop them.

`DumpVolume` ≈ the cargo box's volume in m³, which holds on all four bases:

| vehicle | box (cm) | box volume | DumpVolume |
|---|---|---|---|
| Jemusi_Dump | 377x216x60 | 4.9 | 6 |
| Dumpy | 448x218x104 | 10.2 | 10 |
| Atlas_8x4_Dump | 592x225x128 | 17.0 | 17 |
| Tippa | 768x225x128 | 22.1 | 22 |

Every dump space has `CargoSpaceType: Dump` and `bFixCargo: True`. Sand loads into any `Dump`
space, gated by the type above. The loader-side mechanism and per-cargo surface meshes
(`DumpCargoSurfaceMesh` in the cargo row) are game-side and need nothing from us [not inspected
further].

**For our dump truck and sand trailer:** split the bed (and the tailgate, if it should swing) into
separate meshes in body space, cooked with a `DoorHinge_Dump` / `DoorHinge_DumpDoor` socket at
the hinge. Then point the base's `Dump` / `Dump_Door` StaticMesh at them, and size the cargo space
to the bed interior. Sockets must be cooked in UE, because AGENTS.md records injector-added
sockets being ignored (for winch slots).

## 3. Trailers and hitches

### 3a. Trailer side (semi and small trailers alike)

- **Blueprint:** a `MTVehicleTrailerComponent` named `Trailer` (props `ConnectionType`,
  `HookSound`, `UnhookSound`, `TrailerMarker`; `SphereRadius 5`).
  - It is attached to the `Mesh` at **socket `Hook`** on the body mesh, the kingpin or coupler.
    Examples: `SM_Trailer_9m_Flat_01: Hook (416,0,120)`, `Trailer_01/Body: Hook (452,0,120)`,
    `Tippa/Body: Hook (458,0,120)`, `SM_Trailer_Small_Cage: Hook (245,0,50)`.
  - Children: `HookSphere` (SphereComponent r=50) → `HookInteraction`
    (`MTInteractableComponent`, `Interactions=[TrailerHook]`).
- **Support legs:** `LandingGear` = `MTVehicleDoorComponent`, `DoorType Trailer_LandingGear`,
  `DoorId 1`, `SlidingMaxDistance 40` (30 on small trailers), its own leg StaticMesh. A
  `ControlPanel` StaticMeshComponent carries `MTInteractable` (`InteractableType:
  TrailerControlPanel`).
- **CDO:** `bDrivable False`, `bHasSteeringWheel False`, `bHasDriverSeat False`,
  `bHasPassengerSeat False`, `FuelTankCapacityInLiter 0`, `ExControls []` (Tippa: Dump_Raise and
  Dump_Lower). It still has the inherited Engine and Dashboard objects, which have no row parts.
- **Wheels:** no differential. Semi wheels have `bSteer False`, `SpringK 280000`, `SpringLength 7`
  and `DualRearWheel` (9m flat).
- **Row:**
  - `VehicleType SemiTrailer` (HeavyDuty, `VehicleTypeFlags 4`) or `SmallTrailer` (LightDuty, 0).
  - No Engine, Transmission or Horn parts (`NotSupportedPartTypes [Horn]`), `Comport 0`.
  - Parts are only Tire0..N, Wheel0..N and Body.
  - `bTrailerHauling` is True on Trailer_01, Vamos3 and Drover_Van, presumably eligibility for
    trailer-hauling jobs [unverified].
  - Nothing about the hitch is in the row.
- `ConnectionType` (`EMTTrailerConnectionType`: FifthWheel, Hitch, Ring, Gooseneck) is
  **FifthWheel** on every semi trailer checked (9m_Flat, Flanker3, Trailer_01, Tippa, Bulko,
  Eastwood) and **Hitch** on every small one (Small_Cage, Dinky_*, SPT1).
- Kingpin height matches the tractor: about 120 cm on every semi (`Hook` z=119/120).

### 3b. Truck side: ball hitch / ring

There is no blueprint component. The row fits a **`TrailerHitch` part** from `VehicleParts0`:

- `TrailerHitch_Lower1`: `ConnectionType Hitch`, `TruckClasses [LightDuty, MediumDuty]`, mesh
  -46, `BallOffset (-30,0,-10)`.
- `TrailerHitch_Ring1`: `ConnectionType Ring`, HeavyDuty, plus `OverrideAllowedVehicleKeys` for
  the Jemusi family.
- Both have `AttachSocketName = TrailerHitch`, so the **body mesh needs a `TrailerHitch`
  socket**. Examples: `Pickup_02/Body: TrailerHitch (-255.9,0,50)`,
  `Kira_Truck_Chassis: (-277.4,0,55.2)`, `Jemusi/Dump: (-300,0,91)`.
- Ranch fits `Parts[TrailerHitch]=TrailerHitch_Lower1`. Jemusi rows also set
  `TrailerHitchConnectionTypes[TrailerHitch] = [Ring]`, which limits which hitch kinds fit.

The factory already writes a `TrailerHitch` socket at (xmin, 0, 40). Check that the height suits
a ball.

### 3c. Truck side: fifth wheel (tractors, needed for Truck_01 and Truck_04)

Jemusi_Semi:
- `5ThWheelDoor` = `MTVehicleDoorComponent` with `DoorType FifthWheel`, `DoorMoveType Slide`,
  `SlidingVector (1,0,0)`, `ExtendRange (-40,0)` and a vanilla fifth-wheel mesh. It is attached
  to the `Frame` mesh at **socket `Hook`** (Jemusi/Semi: `Hook (-162.4,0,119)`). Atlas uses
  socket `Hook_6x4` / `Hook_4x2` on its `6x4_Semi` frame mesh.
- Children: `MTTrailerHitch` (`MTTrailerHitchComponent`, `ConnectionType FifthWheel`) and the
  `HookHandle`/`UnHookLever` mesh → `UnHookInteraction` (`Interactions=[TrailerUnhook]`,
  `TrailerUnhookHitch → MTTrailerHitch`).
- Row: `VehicleType SemiTractor`. Atlas also carries tag `Vehicle.Semi`.

For our tractors there are two options:
- (a) add a cooked `Hook` socket to our body at the fifth-wheel centre, then
  `move-scs-node 5ThWheelDoor --parent Mesh` (socket kept), drop `Frame`;
- (b) `move-scs-node … --parent Mesh --loc <fifth wheel>` with no socket.

(b) avoids a recook. That the socket is not itself required is [unverified].

### 3d. Small (ball) vs semi trailer, summarised

| | small (camper) | semi (flatbed, sand) |
|---|---|---|
| row VehicleType / TruckClass | SmallTrailer / LightDuty | SemiTrailer / HeavyDuty |
| Trailer.ConnectionType | Hitch | FifthWheel |
| `Hook` socket height | about 50 (ball) | about 120 (kingpin) |
| towing vehicle | `TrailerHitch` part on a `TrailerHitch` socket | `5ThWheelDoor` + `MTTrailerHitch` on a tractor |
| tyres | BasicTire_65 | BasicHeavyDuty{Front,Rear}Tire |

**Wheel-count trap on small trailers:** `Trailer_Small_Cage_01` and `Dinky_*` keep all 4 entries
in the CDO's `Wheels` array. But Wheel2/Wheel3 sit at inherited junk positions
((200,0,57), (-391,-115,52)) and the row fits only Tire0/1 and Wheel0/1, so they are one-axle
trailers. Whether placing Wheel2/3 and adding `Tire2/3, Wheel2/3` row parts turns them into a
working tandem is [unverified]. `Trailer_SPT1` is a real tandem (wheels -19 / -94, Tire0..3), but
it carries a car ramp (`Constraint_Ramp`, `Ramp`, `RampPivot`, `ControlPanelSeat_L`, …) and
`CargoSpaceType CarCarrier`.

## 4. Fire truck

**Brutus_FireEngine** (`/Game/Cars/Models/Brutus/Brutus_FireEngine`; row `Brutus_FireEngine`
in `Vehicles_Special`) is the only fire engine. Components:

- `MTVehicleFireFighting` (`MTVehicleFireFightingComponent`, props: only `JobMarker`, which is empty
  here).
- `MTTankerFuelPump` (`Slots=[{FuelType: Water}]`), with `MTInteractable`
  (`InteractionType Tanker_FuelPump`) on the `Pump` mesh.
- `MTVehicleCargoSpace`: `Tanker`, `bFixCargo`, `bCanLoadCargo False`, `DumpVolume 6`,
  `AllowedFuelTypes [Water]`, size 292x191x144 at (-126,0,215).
- `MTWaterHose` (`HostStartSocketName "LeftHoseStart"`, a socket on the vanilla
  `FireEngine_LeftHose` mesh) and `HoseDoor` (`HingeSocketName "LeftHoseDoorHinge"`).
- Water cannon:
  - `WaterCannon_Yaw` (door, `HingeSocketName "WaterCannon_Yaw"`, `ExtendRange ±99999999`, tag
    `InteractDeep`);
  - → `WaterCannon_Pitch` (`HingeSocketName "WaterCannon_Pitch"`, `ExtendRange (-180,0)`);
  - → `WaterSpray1` (`MTWaterSprayComponent`, at (196,0,335)).
  - The hinge sockets live on the vanilla `FireEngine_WaterCannon_Base` / `_Pitch` meshes.
- CDO: `DefaultVehicleFeatures = [VF_Siren, VF_EmergencyVehicle]`,
  `SirenSounds=[Siren_02]`, `GameplayTagContainer [Vehicle.Delivery.FireEngine]`,
  `FuelTankCapacityInLiter 160`.
- Lights: `FireEngine_Body` has material slots `EmergencyBlue` / `EmergencyWhite` (materials
  `EmergencyLight_Blue/White`). There is no `MTPoliceVehicleComponent`. The flashing presumably
  comes from VF_EmergencyVehicle driving the `Emergency*` slots, the way police cars flash
  `EmergencyRed/Blue` [inferred]. Our light bar needs `Emergency*` material slots (kit.py already
  makes them for the police preset).
- Row: `VehicleType Truck`, MediumDuty, **`VehicleTypeFlags 20` = NeedLargeVehicleGarage +
  NotForSale**, `bHasFuelPump True`, tags `Vehicle.Delivery.FireEngine` +
  `Vehicle.Delivery.Heavy`, `CL_Truck 30`, `NPCSpawnPrabability 0.01`, Cost 240000.

The four functional sub-meshes (pump, hose, hose door, cannon base and pitch) carry their own
sockets. **Keep them as vanilla meshes and only move them** onto our body (`move-scs-node --loc`
or `set-component-props RelativeLocation`). Replacing them means re-creating their sockets.

## 5. Base per vehicle

Positions are pack values (cm, UE space) from `out/<name>/info.json`. Per the
`kit_cars.wheel_ops` convention, y signs are taken as abs.

| ours | base blueprint (`/Game/Cars/Models/…`) | base row | why |
|---|---|---|---|
| SK_Veh_Firetruck_01 (2 axles, 906 cm) | `Brutus/Brutus_FireEngine` | Brutus_FireEngine | only vehicle with pump, hose and cannon |
| SK_Dumper_Truck_01 (3 axles 337/-156/-260, 850 cm) | `Maity/Dumpy` | DumpTruck_01 (HeavyDuty) | 6x4 dump, Wheel2/3 -89, Wheel4/5 -213, all dual |
| SK_FlatbedTruck_01 (2 axles 252/-285, 861 cm) | `Kuda/Kuda_Flatbed_4x2` | Kuda_Flatbed_4x2 (HeavyDuty) | 4x2 with dual rears, Flatbed cargo. Jemusi_Flatbed (MediumDuty) is 6-wheeled and would need Wheel4/5 removed |
| SK_TruckBox_01 (2 axles 337/-323, 1008 cm) | `Kuda/Kuda_Dyrvan_4x2` | Kuda_Dryvan_4x2 | 4x2 Box with rear doors |
| SK_Truck_01 (tractor, 3 axles 118/-190/-306) | `Jemusi/Jemusi_Semi` (MediumDuty) or `Atlas/Atlas_6x4_Semi` | same | 6x4 fifth wheel. Atlas_6x4 is HeavyDuty, axles 316/-12/-137 |
| SK_Truck_04 (tractor, 3 axles 170/-366/-496) | `Atlas/Atlas_6x4_Semi` | Atlas_6x4_Semi | HeavyDuty sleeper (`Sleep` ExControl) |
| SK_CampingTrailer (tandem 492/565, coupler at about x=-11) | `Dinky/Dinky_Dryvan` or `Trailer_Small_Cage/Trailer_Small_Cage_01` | Trailer_Dinky_Dryvan / Trailer_Small_Cage_01 | ball hitch, SmallTrailer. Tandem: see 3d |
| SK_TruckTrailer_Flatbed (2 axles) | `Trailer_9m_Flat_01/Trailer_9m_Flat_01` with CargoSpaceType → Flatbed, or `Trailer_Flanker/Flanker3` minus Wheel4/5 | Trailer_9m_Flat_01 / Trailer_Flanker3 | 9m_Flat already has 2 dual axles but is **Container** type |
| SK_TruckTrailer_Sand (2 axles) | `Tippa/Tippa` minus Wheel4/5 and pistons, or `Bulko/Bulko` (DryBulk, 2 axles) | Trailer_Tippa | only tipping semi |

Components to move or edit, per base. Export names are as in the blueprint (`*_GEN_VARIABLE` for
SCS templates; `Wheel0..3`, `Mesh`, `Body`, `SteeringWheel` are inherited).

- **Every base:**
  - `Mesh.StaticMesh` → our body (`set-component-props --object StaticMesh=…`).
  - `Wheel0..3` (+ `Wheel4/5` where present, or add with `vehicle-add-wheel`) at the pack centres
    (`wheel_ops`).
  - Keep `WheelFlags=[DualRearWheel]` on the rears. The dual look comes from the wheel PART row
    (`Wheel.DRWLeftWheelMesh`, for example the Kuda, Jemusi and HD1 wheels), not from our mesh.
  - Lamps: `HeadLight_Left/Right`, `TaliLight_01/02` with their child `BlinkerLight_*` and
    `ReverseLight_*`.
  - `LeftSideMirror`/`RightSideMirror`, as in `mirror_ops`.
  - `Body` mass (`set-body-mass`).
  - Remove or blank every vanilla visual StaticMeshComponent of the base (list below).
- **Every drivable base:** `DriverSeat`/`PassengerSeat*` (MTSeatComponent under Mesh) and
  `SteeringWheel`, measured by hand because the factory gives no `steering` for Assetsville
  trucks. Also `MTVehicleUtilitySlot*` if kept.
- **Brutus_FireEngine:** `MTVehicleCargoSpace` (tank box), `Pump`, `PumpDoor`, `HoseDoor`,
  `MTWaterHose`, `WaterCannon_Yaw` (subtree moves with it, so the cannon can sit on the ladder
  turntable), `FrontDomeLightSlot`, `PassengerSeat2`. Clear `NotForSale` (16) in
  `VehicleTypeFlags` to sell it.
- **Dumpy:**
  - Remove `RearLight_01` (vanilla mesh) and `RightSideLookDownMirror` (optional).
  - `Dump` → our bed mesh with `DoorHinge_Dump`, and `Dump_Door` → our tailgate with
    `DoorHinge_DumpDoor`. Without a separate tailgate, `remove-scs-node Dump_Door` and empty
    `SyncedDoorNames` [unverified that the dump works without it].
  - `MTVehicleCargoSpace` scale and location to the bed interior, `DumpVolume` = m³.
- **Kuda_Flatbed_4x2:**
  - Remove the `CargoSpace` StaticMeshComponent, which is the vanilla bed mesh: its name is
    confusing, it is a mesh and not the cargo space.
  - Remove the side and tail doors `MTVehicleDoor`, `MTVehicleDoor1` and `MTVehicleDoor2`.
  - Size the `MTVehicleCargoSpace` component.
- **Kuda_Dyrvan_4x2:** remove `4x2_Dryvan` (box mesh) and `Tailgate_Left/Right` (or re-mesh them
  as our doors with `DoorHinge_*` sockets), and size the Box cargo space.
- **Tractors:**
  - Remove `Frame`/`6x4_Semi` (vanilla chassis).
  - Re-home `5ThWheelDoor`/`MTVehicleDoor` (with `MTTrailerHitch`, `HookHandle`/`UnHookLever`
    and `UnHookInteraction`) onto `Mesh`, at our fifth wheel (3c).
  - Delete the cargo space, if any.
- **Trailers:**
  - Put the `Trailer` component at our kingpin or coupler: cooked `Hook` socket, or
    `move-scs-node --loc`.
  - `LandingGear` (keep for the leg up/down state, but blank or hide its vanilla mesh because our
    body has legs [unverified that a mesh-less door still works]).
  - `ControlPanel` (+ `MTInteractable`) moved to the trailer side.
  - `TaliLight_01/02` (+ children), `CargoSpace`.
  - Tippa: remove the 6 piston meshes, `Wheel4/5` (`remove-scs-node`) and the row's
    Tire4/5/Wheel4/5. `Dump`/`DumpDoor` → our split bed and gate.

**Row edits** (`clone-vehicle-row`, the kit_cars `row`/`row_parts` route):
- `VehicleClass` → our class (automatic), names, `Cost`.
- `LevelRequirementToDrive`, `VehicleTypeFlags`, `TruckClass`/`VehicleType` (decide per vehicle).
- Tire/Wheel/BrakePad parts for added or removed wheel slots.
- `TrailerHitch` part (+ `TrailerHitchConnectionTypes`) on trucks that should tow.
- `bHasFuelPump` stays True on the fire-truck clone.

## 6. Traps

- **Gating is by player level, not by licence.** Truck rows gate with `LevelRequirementToDrive`
  (`EMTCharacterLevelType`, mostly `CL_Truck`). `License` holds only taxi, limo and bus licences.
  Inherited values to fix: Tippa **CL_Truck 200**, Brutus_FireEngine 30, Kuda_Dryvan_4x2 20,
  Jemusi_Semi 20, DumpTruck_01 (CL_Truck 5, CL_Driver 10).
- **`TruckClass` (Light/Medium/Heavy) gates parts:**
  - `TrailerHitch_Lower1` only fits Light/Medium; `Ring1` fits Heavy.
  - CargoBed and other parts use `TruckClasses`.
  - Cloning a HeavyDuty Kuda makes our flatbed and box truck Heavy. Use Jemusi or Kira bases for
    Medium.
- **`VehicleTypeFlags`** (`EMTVehicleTypeFlags`): 4 = NeedLargeVehicleGarage (all big trucks and
  semis), 16 = NotForSale (fire engine, taxis, buses), 1 = Garbage, 2 = TowTruck, 8 = Police.
- **`VehicleType` drives behaviour:**
  - SemiTractor / SemiTrailer / SmallTrailer / Truck / Pickup.
  - `Caravan` (10) exists in the enum but **no vanilla row uses it**, so don't use it for the
    camper.
  - Campy is `Motorhome` with ExControl `Sleep`. A towed trailer cannot be entered, so sleeping
    in the camper is out of reach this way [inferred].
- **`Trailer_9m_Flat_01` is a container chassis.** As a general flatbed it needs
  `CargoSpaceType → Flatbed` (`set-component-props --enum`).
- **Sockets:**
  - `Hook` (trailer kingpin / tractor fifth wheel), `TrailerHitch` (ball and ring hitch parts) and
    `DoorHinge_*` (every moving door, dump and gate) are read from the mesh.
  - Bake them into the cooked meshes in the UE import job (as kit_cars' `sockets()` does for
    `SteeringWheel`).
  - AGENTS.md: injector-added sockets were ignored for winch slots. Whether that applies to
    `DoorHinge_*`/`Hook` is untested, so bake them.
- **Wheel physics:**
  - Truck wheels in the pack are about 96-112 cm. Vanilla trucks scale the wheel component
    (Jemusi 0.95), and the visual comes from the Wheel part.
  - Reuse `wheel_ops`' size rule: visual mesh 1 m, scale = d/100.
  - Springs need truck values, not Stinger's: Jemusi front `SpringK 80000`, rear 120000; semi
    trailer 280000.
- **Orientation and origin:**
  - Trailers face -X (section 0).
  - Trailer origin is the kingpin (x≈0). Vanilla trailers have origin near mid-body with `Hook`
    forward. Either is fine as long as the wheels and `Hook` are placed in the same frame.
- **Dual-wheel width:** the pack's rear width (61-73 cm) is the pair. Vanilla rear y is the pair
  centre (Kuda ±117, Jemusi ±95). Don't add the width/2-3 cm offset `wheel_ops` uses for single
  wheels without checking.
- **Old saves:** test a newly bought vehicle after slot changes (AGENTS.md, Crany probe 8).
- **Shared meshes:** keep vanilla sub-meshes we reuse (fifth wheel, fire pump, hose, cannon) by
  reference. Don't copy them to a new path.
