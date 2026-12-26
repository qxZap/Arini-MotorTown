# Vehicle workbench file, schema 1

One file per vehicle: `workbench/vehicles/<key>.json` (`kit:<folder>` keys are saved as `kit__<folder>.json`).
`<key>` is the vehicle key the pipeline uses everywhere else: `biceps_parts.CARS` / `kit_cars.CARS` key = refs
`display` without spaces (`ApexHatch`), the key of `car_sockets.json`, `cabin.json` and `car_dash.json`.

## Conventions (no guessing)

| | |
|---|---|
| frame | **Unreal, body space**: cm, **X forward, Y right, Z up**, origin = the body mesh's origin (= vehicle origin). Same as `info.json`, `car_sockets.json`, `cabin.json`, kit_cars ops. |
| left / right | left = UE **-Y** (`_L`, `_1`, `knee_l`), right = +Y. Blender's frame is this with Y negated (kit.py `ue()`). |
| rotations | `[pitch, yaw, roll]` degrees, an Unreal FRotator in the same order kit_cars writes `--rotator P:Y:R`. A socket's forward is its local +X. |
| mirrors | the reflecting side faces local **-X** (Stinger's SideMirror quad, as `kit_cars.mirror_ops`). |
| values | every value is the **final** wanted value (pipeline adjustments such as refs `seat_adj` / `steer_adj` are already folded in, see "seed"). |
| unknown fields | kept. The app edits the loaded document in place and the server never drops a top-level key another tool wrote. |

## Seed (a vehicle with no saved file)

`serve.py seed()` builds the first document from, in priority order: `kit_cars_refs.json` overrides, `dc_work/car_sockets.json`
(DC_ sockets), `dc_work/cabin.json`, `dc_work/car_dash.json`, `kit/<kit>/info.json`, `arch.json`, `hull.json`, and the per-wheel
values `vehicles_biceps.json` writes today. `derived_from` lists the files used. The app's "Reset to pipeline" reloads it.

## Fields

| field | type / units | meaning | pipeline input it maps to |
|---|---|---|---|
| `schema` | 1 | | |
| `vehicle` | str | vehicle key | |
| `vehicle_id` | str | row id, e.g. `C0300_ApexHatch` | vehicles_biceps.json `new_id` |
| `kit` | str | kit folder `dc_work/factory/kit/<kit>` | `frame_of(car)_preset_of(car)` |
| `display` | str | in-game name | refs `label` / `display` |
| `frame`, `rotation_order` | str | constants above | |
| `mesh.fbx` | str | body FBX inside the kit folder | `SM_<kit>_Body.fbx` |
| `mesh.scale` | number | file units -> cm, viewer only (auto: kit body length / file length; 100 for kit FBX = metres) | none |
| `mesh.up`, `mesh.mirror_y` | `"y"`/`"z"`, bool | viewer only: how the FBX is turned into the frame | none |
| **steering_wheel** | | | |
| `.loc`, `.rot` | cm, deg | the blueprint `SteeringWheel` **socket** (rot = `[tilt, 0, 0]`) | `kit_cars.sockets()["SteeringWheel"]` = `info.steering.centre` (+ `WHEEL_FROM_STEER` 3.55/-9.15 when the car has no own wheel mesh) |
| `.centre`, `.tilt_deg` | cm, deg | the wheel centre as the pipeline measured it (+ refs `steer_adj`) | `info.json steering` / refs `steer`, `steer_adj` |
| `.radius` | cm | rim radius (preview, and `flag.ring.r`) | refs `steer_ring.r` |
| `.own_mesh`, `.show` | bool | use the car's own `SM_*_SteeringWheel.fbx`; preview visibility | `info.steering_wheel_mesh` |
| `.flag.ring` | `{centre [cm], r, axis [unit]}` | the wheel modelled in the body, as a disc: axis points to the driver (-X) | **refs `steer_ring`** (`centre`, `r`, `axis`; `move`, `flat_top` untouched) |
| `.flag.material_slots` | [str] | slots of the flagged faces | (new) |
| `.flag.faces` | `{mesh name: [[first, last], ...]}` | flagged triangles, inclusive index ranges | (new) |
| `.flag.triangulation`, `.fbx`, `.fbx_stamp` | str, str, unix time | triangle indices are three.js FBXLoader r160 order **of that exact FBX file**; if the file's mtime differs from `fbx_stamp` the indices are stale, use `ring`/`bbox` | |
| `.flag.bbox` | `{min, max}` cm | box of the flagged faces | (new; usable as a refs `cut`-style box) |
| **dashboard** | | | |
| `.loc` | cm | DashboardMeshLocation, relative to the SteeringWheel socket | car_dash `loc` (default kit_cars `DASHBOARD` 4:0:8) |
| `.tilt` | deg | DashboardMeshRotation pitch = -tilt | car_dash `tilt` (default `DASH_TILT` 15) |
| `.socket` | cm or null | `DC_Dashboard` socket (info only) | car_sockets `DC_Dashboard` |
| `.car_dash` | object or null | **the whole `dc_work/car_dash.json[<key>]` entry**, same schema, see below | `car_dash.json[<key>]` verbatim |
| **room_mirror** | | | |
| `.enabled` | bool | false = no interior mirror | refs `room_mirror: false` |
| `.loc`, `.rot` | cm, deg | `RoomMirror` component | `cabin.json mirror` (cabin_ops) > `info.mirror_room` > `DC_RearViewMirror` |
| `.glass` | see "glass" | outline of the mirror | (new) |
| **side_mirrors.L / .R** | | | |
| `.enabled` | bool | | false = hide `Left/RightSideMirror` |
| `.loc` | cm | glass centre | `info.mirror_glass_l/r.c`, or refs `side_mirrors [[L],[R]]` (wins) |
| `.rot` | deg | `RelativeRotation` of the mirror quad: X = -glass normal | `kit_cars.mirror_ops` pitch/yaw from `mirror_glass_*.n` |
| `.glass.w`, `.glass.h` | cm | glass size | `mirror_glass_*.w/h` -> `RelativeScale3D = (1, w/17.79, h/11.61)` |
| `.source` | str | where the seed came from | |
| **glass** (mirrors) | | | |
| `.shape` | `rect` `rounded` `ellipse` `d_shape` `triangle` `trapezoid` `polygon` `custom` | | (new: today the game's rectangle quad, scaled) |
| `.corner`, `.segments`, `.sides`, `.apex`, `.taper`, `.points` | cm, n, n, `top/bottom/inboard/outboard`, 0..0.9, `[[y, z], ...]` | shape parameters | (new) |
| `.points_out` | `[[y, z], ...]` cm | **the resolved outline** in the glass plane (y = UE +Y, z = up, centred), written by the app on every change; a builder can extrude exactly this | (new) |
| `.frame` | `{thickness, depth, colour}` cm, cm, `#rrggbb` | (every mirror) the bezel round the glass: the outline grown by `thickness`, standing `depth` toward the viewer (local -X); the housing behind takes `colour` | (new) |
| **extra_mirrors[]** | `{name, enabled, loc, rot, glass, frame}` | named extra mirrors (trucks: wide-angle, kerb, front); fields as a side mirror | (new, no consumer yet) |
| **exhausts[]** | `{name, loc, rot, r, add_mesh}` | exhaust sockets (rot `[0,180,0]` = pointing out the back); `add_mesh` true = a pipe the car lacks | `Exhaust_Left/Right` = `kit_cars.sockets()`; `add_mesh` entries = refs **`add_exhaust` `[x, y, z, r]`** |
| **seats[]** | | `[0]` is the driver | |
| `.name`, `.socket` | str | socket the bum maps to | |
| `.bum` | cm | cushion contact point | **`DC_Driver_Bum`**, `DC_Passenger_1_Bum`, `DC_Passenger_2_Bum`, `DC_Passenger_3_Bum` (+ refs `seat_adj` folded in). Seat component = bum + `SEAT_FROM_CUSHION` (-4.2, 0, -1.95) |
| `.neck` | cm | | `DC_Driver_Neck` |
| `.knee_l`, `.knee_r` | cm | | `DC_Driver_Knee`, `DC_Driver_Knee_2` |
| `.foot_l`, `.foot_r` | cm | | `DC_Driver_Foot` = their mean (x, z; y of the seat) |
| `.pov` | cm (driver) | eye / camera | `DC_Driver_POV` (CockpitCamera) |
| `.scale` | 1 = 1.80 m | mannequin size; changing it rescales the joints about the bum | (new) |
| `.show` | bool | viewer | |
| Passengers beyond 3 have no game seat today (`PassengerSeat1..3`); joints for passengers are the driver's offsets. | | | |
| **interior_lights[]** | `{name, loc, enabled, colour, intensity, radius, bulb{shape,size}, material{colour,emissive}}` | dome lights; `name` FrontDomeLightSlot / CabinDomeLightSlot are the base's components | `cabin.json dome[0]`, `dome[1]` (cabin_ops) else `DC_InteriorLight`; `enabled:false` on all = refs **`interior_light: false`**; colour/intensity/radius/bulb/material are preview values (new) |
| **spotlights[]** | `{name, kind, loc, rot, colour, intensity, angle_deg, range, enabled}` | `kind:"lamp"`: the car's light components, aim = local +X | `info.lights` + `light_aim` (+ the `DC_*_Tail_N` sockets for lamps the kit missed): HeadLight_Left/Right, Blinker_Front*, Tail_*, Reverse -> `light_ops` components; `kind:"spot"`: new, no pipeline input yet |
| **custom_sockets[]** | `{name, loc, rot}` | any extra socket | `info.sockets` (TaxiRoofSign, RearWing, TrailerHitch), `DC_Utility_N`, `DC_ControlPanel*` |
| **suspension** | | | |
| `.curb_kg`, `.front_share` | kg, 0..1 | | refs `curb`, `front` |
| `.drive`, `.engine_pos`, `.engine` | | | refs `drive`/`awd`, `engine_pos`, `engine` |
| `.stiffness` | x | spring multiplier | kit_cars `STIFF` by kind (race 1.5, sports 1.25) |
| `.ride_adj_cm` | `[front, rear]` cm | body rides that much higher | refs **`ride_adj`** |
| `.axles.front/.rear` | `{SpringK, SpringBoundDamping, SpringReboundDamping, SpringLength}` | what goes on Wheel0/1 (front), Wheel2/3 (rear); null = pipeline default | the `set-component-props --float` values kit_cars `wheel_ops` writes into vehicles_biceps.json (seeded from it) |
| `.wheels.wheel_fl/fr/rl/rr` | `{x, y, z, d, w}` cm | wheel centre, tyre diameter, width | `info.wheels` (+ `DC_Wheel_1..4` sockets) |
| `.arch` | | read-only copy of `arch.json` (gap_f/r, clearance) | |
| `.com.mode` | `auto` / `override` | auto = the game centres mass in the collision (no override, the pipeline's current rule) | (new) |
| `.com.loc` | cm | seeded from `hull.json centroid` (m, Blender frame -> UE cm) | (new: there is no COM write today, `set-body-mass` was removed) |
| `.engine_loc` | cm | read-only: the Engine component today | `engine_ops` |
| `notes` | str | free text for the agent | |
| `<item>.issues[]` | `{type, severity, text, at}` | review notes on one scene item, stored **on that item's own object**: `steering_wheel`, `dashboard`, `room_mirror`, `side_mirrors.L/R`, `extra_mirrors[i]`, `exhausts[i]`, `seats[i]`, `interior_lights[i]`, `spotlights[i]`, `custom_sockets[i]`, `cargo_spaces[i]`, `suspension.wheels.<wheel>`, `suspension.com`. `type`: `not_centred` `wrong_size` `wrong_position` `wrong_rotation` `clipping` `missing` `other`; `severity`: `low` `medium` `high` `blocker`; `at` = local time `YYYY-MM-DDTHH:MM` | for the agent: fix it, then delete the entry |
| `view` | object | viewer state only (group / slot / part visibility); ignore | |
| `view.dash_bg` | `{src, name, opacity, w, y, z}` | the dashboard designer's reference image: `src` a JPEG data URL (max 1600 px), `w` its width in cm, `y` / `z` its centre in the Dashboard frame; viewer only | none |
| `derived_from` | object | seed sources and time | |
| `saved_at` | str | set by the server | |

## Boats (`kind: "boat"`)

Boater Town boats use the same file and fields, seeded by `serve.py seed_boat()` from their `vehicles_boats.json` entry
(key = `new_id` without the `C07xx_` prefix: `Tugboat`, `ContainerShip`, `OilTanker`, `GrainCarrier`, `OreCarrier`,
`TenderBoat`, `FishingBoat`, `SpeedBoat`, `SuperYacht`, `Submarine`, `CarFerry`, `CoasterCargo`, `CoasterContainer`). The seed
replays the entry's `injector_ops` in order (`set-component-props` last value wins, `vehicle-clone-component` copies its source
then sets `--loc`, `vehicle-mesh-component` / `move-scs-node --parent` place a component, `move-scs-node --parent-node` makes it a
child that rides along, `vehicle-crane-joint` marks its bodies jointed, `remove-scs-node` drops the node), skipping the ops
`apply_boats.py` wrote (the entry's `_workbench.ops`). The server itself writes nothing to `vehicles_boats.json`;
`workbench/apply_boats.py` (run by build_boats.sh) does, see "overrides".

| field | type / units | meaning | pipeline input it maps to |
|---|---|---|---|
| `kind` | `"boat"` | absent on cars | |
| frame | cm | **hull space**: the hull mesh's own frame = the numbers the entry's ops write (all ops before the final `shift-root-children`) | the ops' `RelativeLocation` values |
| `frame_shift_cm` | `[x, y, z]` cm | the entry's `shift-root-children --by` total (ships: `[5500, 0, -900]`, else zeros). It moves every root child, hull included, so nothing moves relative to the hull; **game actor frame = doc value + shift**. Write doc values into ops placed before the shift. | `shift-root-children` |
| `mesh.fbx`, `mesh.scale` | | hull FBX in `dc_work/factory/<boat>/`; scale = its `import_uniform_scale` (raw FBX numbers are cm; 1.1 for the tug and the four ship hulls, round 7) | `dc_work/editor/import_*.py`, `boat_sockets.py BOAT_SCALE` |
| `seats[]` | | every seat component: `DriverSeat`, `PassengerSeatN`, their clones and donated seats (not control-panel seats: those are `components`); `socket` = the component's export name (`FlyS0_GEN_VARIABLE`); `socket: null` = a seat added in the workbench | `DriverSeat_GEN_VARIABLE` etc. `RelativeLocation` = `bum` + `SEAT_FROM_CUSHION` (-4.2, 0, -1.95); a new seat = `vehicle-clone-component --from <first passenger seat> --name <name>` + `SeatIndex` = next free below 30 + `SeatExitType StandUp` |
| `seats[].rot` | deg | the seat component's `RelativeRotation` (joints are seeded turned by its yaw; the mannequin's arms are not) | `--rotator RelativeRotation` |
| `seats[0].pov` | cm | `CockpitCamera` `RelativeLocation` | `--export CockpitCamera --vec RelativeLocation` |
| `steering_wheel.loc`, `.source` | cm | the hull's `SteeringWheel` socket where one exists (small boats, yacht, sub), else the `DC_Dash` socket (tug, ships) | `boat_sockets.py`, `import_yacht.py`, `sub/sub_sockets.json` |
| `spotlights[]` (`kind: "lamp"`) | + `component`, `role` | every light component left in the blueprint; `angle_deg` = 2 x `OuterConeAngle`, `range` = `AttenuationRadius`; `role` from its name (serve.py `light_role`) | its `set-component-props` |
| `spotlights[].members` | `[{name, component, mesh, fbx, loc, rot}]` cm / deg, hull space | **lamp folder** (17 Dec 2026): the lamp's fixture meshes, each with its own place and turn. A hull mesh (parent `Mesh`, not jointed, not at 0,0,0) belongs to the lamp named `<light>Lens` / `<light>Body`, else to its nearest hull light within `LAMP_R` = 30 cm (serve.py `lamp_members`). `mesh_component` / `mesh` / `fbx` = the nearest member (the lamp's body, what the mesh picker swaps). Absent = a bare lamp, or a file saved before folders | each member that differs from the pipeline is its own override (`{component: {loc, rot}}`) -> `set-component-props --vec RelativeLocation --rotator RelativeRotation` on that member; lamp removed = `remove-scs-node` on every member; lamp off = every member `bVisible=0,bHiddenInGame=1`. **Backward compatible**: a lamp saved WITHOUT `members` keeps the old rule -- moving the light writes its `mesh_component` at the light's place and turn (the pipeline's turn when the override carries no `rot`) |
| `spotlights[]` (`kind: "spot"`, no `component`) | `role`, `loc`, `rot`, `range` | a light added in the workbench; `role` is a key of serve.py `LIGHT_ROLES` (`deck_flood`, `cabin`, `nav_red`, `nav_green`, `nav_white`, `beacon_red`, `beacon_green`, `headlight`, `highbeam`, `tail`, `reverse`, `indicator_l/_r`; cars also `brake`, `side_marker`) | boats: `vehicle-clone-component` of a light of that role on the boat, else `vehicle-donor-component` of the role's donor (tug / ship lights donor), named `<role prefix><next free n>` (QX_DeckLight / QX_CabinLight / QX_DeckLightNavRed\|Green\|White / QX_BeaconLight 1..6 red, 7..10 green: what boats.cpp switches by), + `RelativeLocation`, `RelativeRotation`, `AttenuationRadius`; cars: no consumer yet |
| `components[]` | `{name, component, kind, loc, rot, mesh}` | every other component placed on its own in hull space: `kind` `radar` (QX_BoatRadar, QX_SubDash, QX_Radar), `panel` (a boat's control panel: the panel box itself, hung off its operator's stand; `stand` = the stand's export, `label` / `controls` = what it controls, `box` / `box_off` = the Kira control box's size and offset in the panel's own frame), `door` (hinge = origin), `winch`, `interaction` (seat spheres; the driver's is shown in the driver's seat folder and moves with the seat), `mesh` (furniture, rudders, beacons), `component` (utility slots, ...). Not listed: child nodes (a control panel's use point rides along with it), jointed bodies, hull-space meshes at 0,0,0, hull / walk / wheels / cameras | `set-component-props --vec RelativeLocation --rotator RelativeRotation`; a control panel's op is its **offset from its stand** (it is a child of it), the stand's own loc / rot come from the entry |
| `parts[]` | `{name, component, role, loc, rot, mesh, fbx}` | **read-only overview**: the parts the GAME fits on the vehicle (boats: the blueprint's components from the entry's ops -- the lamps, the radar, the props, the winches, the panels; cars: the components the pipeline writes + the kit's lamps). `role` = lights / radar / seats / winches / panels / props / other. Shown in the Scene tab's "Parts" group (a visibility box) with a labelled box of the part's real size; saved in the file so it can be shared. Not an edit list: the pipeline places the parts, so the parts never become overrides | (nothing: it is an overview, read from the pipeline) |
| `overrides` | `{component: {loc, rot} \| {loc, size_m, type} \| {removed: true}}` | **written by serve.py on Save**: every item that differs from the pipeline's current value (seats as their component location, `CockpitCamera` from `seats[0].pov`). Loading merges: an overridden item keeps the file's value, every other item is refreshed from the pipeline | `workbench/apply_boats.py`: per entry, strips its previous ops (`_workbench.ops`), then inserts one op per override right after the last generator op naming that component (before a ship's `shift-root-children` when the component is placed before it), `remove-scs-node` for `removed`, the driver's `DriverSeatInteractionSphere` shifted with the driver seat unless overridden itself, plus the new seats / lights / cargo boxes; records them in the entry's `_workbench` |
| `suspension.curb_kg` | kg | `boat.mass` | |
| **cargo_spaces[]** | | the boat's cargo spaces (cars: absent or `[]`) | |
| `.name` | str | component name without `_GEN_VARIABLE` | |
| `.component` | str or null | export name (`CargoSpaceFore01_GEN_VARIABLE`); **null = new box** added in the workbench: a `vehicle-clone-component --from MTVehicleCargoSpace_GEN_VARIABLE --name <name>` | |
| `.loc` | cm, hull space | box **centre** | `RelativeLocation` |
| `.size_m` | `[x, y, z]` m | `MTVehicleCargoSpace` is a 1 m cube (`BoxExtent` 50), so the scale is the size in metres; never change `BoxExtent` | `RelativeScale3D` |
| `.type` | `Default` `Container` `Tanker` `DryBulk` `Dump` | `Default` = no enum written | `--enum CargoSpaceType=EMTCargoSpaceType::<type>` |

Cargo rules the boxes follow: a `Container` box loads ONE row and never stacks, so a stack is one 2.8 m box per level; a box
change breaks a saved vehicle that holds cargo. Donated cargo spaces (the tug's `WaterTank`) show `[1, 1, 1]` unless an op scales them:
the donor's own scale is not known here.

Consumer: per box, `set-component-props --export <component> --vec RelativeLocation=<loc x:y:z>,RelativeScale3D=<size_m x:y:z>`
(+ `--enum` when the type is not `Default`), inserted before any `shift-root-children`; a removed box (in the seed, not in the
file) = `remove-scs-node --name <name>`.

### `dashboard.car_dash` (= a `car_dash.json` entry)

Same fields `factory/car_dash.py` and `kit_cars.apply_car_dash` read, in the Dashboard's own frame (cm, driver looks +X,
Y right, Z up, dials face -X): `ref`, `kind`, `style`, `digital`, `mfd_widget`, `backlight`, `plane_x` (dial face x), `back`
(panel depth behind the dials), `panel` `[y0, y1, z0, z1]` or null, `pods` (`[y, z, r]` round, `{"rect": [y, z, w, h]}`),
`gauges` (`RPM`/`Speed`/`Fuel`/`Temp`: `[y, z, r(, x, lean)]` or `{c, right, up, r}`), `screens` (`upper`, `mfd`: `[y, z, w, h(, x, lean)]`:
x = its face's x (default: the dial plane, or the panel face outside a rect pod), lean = its own tilt, top away, since 23 Nov),
`cfg` (`RPM.MaxValue` x1000, `Speed.MaxValue` km/h), `needle_scale`, `tablet` `{centre, w, h, lean, widget, size, housing}`, `pin`,
`tilt`, `loc`, plus any `_comment` keys. Added by the workbench (car_dash.py ignores them today):
`panel_shape` (`rect` default, `rounded`, `half_circle`, `circle`, `polygon`), `panel_corner` (cm), `panel_poly` (`[[y, z], ...]`
cm, the polygon outline; `panel` is kept as its bounding box, so a box-only builder still gets the right extent),
`_workbench: true` on presets, and `_designer` (designer state): `pods[i]` = `{uid, name?, half?, locked?, hidden?}` parallel to
`pods`; `meta` = `{"gauge:RPM" | "screen:mfd" | "screen:upper" | "tablet" | "panel": {half?, locked?, hidden?}}`; `order` = z-order of
element ids (`pod:<uid>`, `gauge:<slot>`, `screen:<k>`, `tablet`), bottom first. `half: true` = an upper half dial / pod, preview
only. `hidden` hides an element in the designer only: it is still a real pod / gauge / screen.
`dashboard.tilt` / `dashboard.loc` are the same numbers as `car_dash.tilt` / `car_dash.loc` (kept in sync when edited in the
Dashboard tab; the gizmo writes `dashboard.loc/tilt`, so a consumer should copy them into the entry).

## Consumer checklist (what the automation should do)

1. `car_dash.json[key] = doc.dashboard.car_dash` with `loc = doc.dashboard.loc`, `tilt = doc.dashboard.tilt`.
2. `car_sockets.json[key]`: `DC_Driver_Bum/Neck/Knee/Knee_2/Foot/POV` from `seats[0]` (Foot = mean of feet),
   `DC_Passenger_N_Bum` from `seats[N]`, `DC_Wheel_1..4` from `suspension.wheels`, `DC_Dashboard` unchanged,
   `DC_RearViewMirror` / `DC_InteriorLight` from `room_mirror.loc` / `interior_lights[0].loc`; then **drop refs `seat_adj`**
   (it is folded in) or it will be applied twice.
3. `cabin.json[key]`: `mirror = room_mirror.loc`, `dome = [l.loc for enabled interior_lights][:2]`.
4. refs (`kit_cars_refs.json[kit]`): `room_mirror` (false when disabled), `interior_light` (false when none enabled),
   `side_mirrors` from `side_mirrors.L/R.loc`, `add_exhaust` from `exhausts` with `add_mesh`, `steer_ring` from
   `steering_wheel.flag.ring`, `steer_adj` dropped once `steering_wheel.centre` is written as the measured centre,
   `ride_adj`, `curb`, `front`, `drive`, `engine_pos`.
5. Wheel springs: `set-component-props --float` on Wheel0/1 and Wheel2/3 from `suspension.axles` instead of the formula,
   when non-null.
6. Boats: done by `workbench/apply_boats.py` from `overrides` (+ new seats / lights / cargo boxes), run by build_boats.sh
   before build_vehicles.py; nothing goes into car_sockets / cabin / refs.
7. New, no consumer yet: mirror `glass.points_out`, mirror `frame`, `extra_mirrors`, item `issues` (read them as a to-do list),
   `car_dash.panel_poly`, `car_dash._designer` half dials, interior light colour/bulb, `spotlights` of kind `spot`, `seats[].scale`,
   `suspension.com` override, `dashboard.car_dash.panel_shape`.
