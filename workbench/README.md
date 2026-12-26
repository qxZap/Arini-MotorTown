# Vehicle workbench

Place and tune a converted car's sockets visually, one JSON per vehicle for the automation to read.

    python workbench/serve.py            # http://localhost:8765  (--port N to change)
    python workbench/serve.py --selftest # quick check of the vehicle list and seeds

Stdlib Python only; the page loads three.js 0.160.0 from jsdelivr (needs internet the first time). The server only reads
the pipeline files and only writes `workbench/vehicles/<key>.json` (+ `.bak` of the previous save).

## Screen

- **Left**: every kit vehicle (154: 135 pipeline vehicles -- the refs cars not marked dropped + Biceps/Exotic/Sedan/SedanPolice -- and 19 kit folders no car maps to (dropped cars, other presets), as
  `kit:<folder>`). Green dot = has a saved file. A car with no file opens with what the pipeline already knows.
- **Boats** (tag "boat"): the Boater Town boats of `vehicles_boats.json` (the list IS the pipeline's: a boat that is
  retired leaves the JSON and disappears here, a new one appears; the hull FBX is found by the boat's own mesh under
  `dc_work/factory`), keyed like `car_dash.json` (`Tugboat`, `ContainerShip`, ...). Seats, cockpit camera, lamps and cargo
  spaces are replayed from the entry's injector ops. Coordinates are hull space (see SCHEMA.md "Boats"). The Mi-8 in the same
  file is not a boat and is not listed.
- **Top**: Save (Ctrl+S), Reset to pipeline, gizmo Move/Rotate (G/R, as Blender), snap, cameras (Driver = from `DC_Driver_POV`).
- **View**: click a handle or part to select it, drag the gizmo; F focuses, Del removes, Esc deselects.
  Fly the camera with W/A/S/D, Q/E (or C/Space) down/up, Shift = 4x, while the mouse is over the 3D view and no field has focus.
  Selecting never switches the tab: an item's fields (and its issue notes) are in the Scene tab.
  Axes: red = forward (+X), green = the car's LEFT (the view is Blender's frame), blue = up. Values shown are always Unreal.

## Cars (car mode, 25 Dec 2026): the race cars, the Biceps and the Paddock Hauler

The cars that ride in Boater Town are in the list under their own names: **Lumen LMP**, **Vortex Formula**, **Oval King**,
**Gravel Storm**, **Brooklands 30**, **Sprint Kart**, **Paddock Hauler** (and the **Biceps**). Open one, move the seats
(driver, passengers) and the driver's eye (the cockpit camera, `pov`), Save. On the next boats build
(`dc_work/update_1222/build_boats_0721.sh`: `kit_cars.py vehicles` -> `dc_work/cars_1225/bt_cars.py config`) a SAVED car file
wins for those: what you placed is what the game gets (kit_cars.workbench_seats). Everything else in a car file (lamps,
dashboard, mirrors, parts) is still recorded only, as before. The Biceps keeps its hand-tuned entry: its seats follow its
DC_ sockets, not the workbench.

## Boats: arranging seats, radar, panels, lights, ... (and getting it into the game)

1. Pick the boat in the list (e.g. "Harbor Coaster (Cargo)"). Every value is hull space; the view loads what the pipeline
   builds today (the entry scripts' ops in `vehicles_boats.json`), plus your own saved moves.
2. Finding things on a 70 m hull: the Scene tree lists everything; click a row, then **F** flies the camera to it (close).
   The mouse wheel zooms where the mouse points; W/A/S/D/Q/E fly at a speed that follows the zoom (Shift = 4x).
   **x-ray** (Scene tab, next to "car body") makes the hull see-through so seats and fittings inside the superstructure show;
   handles draw on top of the hull anyway and grow with the boat's size.
3. **Seats**: each seat is a folder (▸). Click its row (or the mannequin): that is the WHOLE seat -- G moves, R rotates it
   (yaw turns the mannequin), carrying the joints, the eye (driver: the cockpit camera) and the driver's interaction point.
   ▸ opens the folder to move one part alone. "+ add" adds a seat beside the last one (the build clones a passenger seat
   for it, next free SeatIndex); **"duplicate seat" (Ctrl+D)** copies the SELECTED seat whole -- bum, joints, eye, name
   (`<name>_copy`) -- 60 cm to its side, so it can be dragged where it belongs; it is saved and built like any other seat
   (the build clones a passenger seat for it); ✕ removes one (not the driver).
4. **Fittings (radar, panels, doors, winches, ...)**: the radar screen pods are drawn with their real mesh (the factory FBX:
   `dc_work/factory/radar/SM_BT_Radar_<Tug|Fisher|Coaster>.fbx`, the sub's `sub/SM_Sub_Instruments.fbx`, the radar masts),
   screen face dark green, at the component's transform; click the pod in the view (or its tree row) and G / R moves it.
   Every other mesh the pipeline placed on a boat (the beacons, the rudder, the davit, the radar mast, the seat zones, ...)
   is drawn with its factory FBX too, when the FBX has the mesh's name under `dc_work/factory` (the DC beacon lens uses
   the tug's beacon FBX).
   **Winches**: every `WinchMountN` is listed as "CraneN winch" and drawn as ONE winch where it sits in game: its drum centre on
   the holder's cooked socket, turned with the holder, an orange arrow along its +X (where it points), the slot label. Which
   winch: the slot's factory part from the entry's row_parts, else the tug tow winch on boats that may buy it, else the light
   boat winch. Tug tow winch = the real factory meshes (`dc_work/factory/winch/SM_DC_TugWinch_Body/Drum.fbx`); light boat
   winch = vanilla Winch_01 (a cooked asset) as a stand-in at its real size from the part's bounds. G moves the winch, R turns
   it about its drum; the save stores the holder's location / rotation (holder = point - rotation(socket),
   vehicle_mod/build.py), so the build moves it like any fitting. "winch holders" (Scene tab) also draws the holder box
   (Wrecker_CraneArm / the drone sets, cooked: their size only) and the arm to the socket.
   Boats use the Crane0..2 slots only (no Winch0). Ship winch stands (`WinchStandBow/Stern`) are ordinary fittings.
   every other separately placed component: the radar screen pods
   (`QX_BoatRadar`, the sub's `QX_SubDash`), the radar mast (`QX_Radar`), doors (the hinge is the door's origin), winch
   mounts, utility slots, interaction spheres, furniture meshes, rudders, beacons. Move / rotate with the gizmo or the fields.
   Not offered: the hull, walk mesh, wheels / props, cameras, and bodies hung on a joint (ramps, gangways: moving one alone
   tears the joint).
   A lamp you add from the **"+ add"** fixture menu keeps the role of the entry you chose ("projector / searchlight",
   "deck flood with housing", "nav lens white", ...), so its row reads "WBProjector42 - projector / searchlight".
   The **"+ light"** menu says what each role BUILDS: most are "a light only (no mesh)", while **"projector / searchlight"**
   builds the barrel `SM_BT_YachtProjector` plus a real spot light (narrow cone: outer 18, inner 6, 200 m reach) and **"deck
   flood with housing"** builds `SM_BT_YachtFlood` plus a wide spot (outer 60, inner 25, 80 m). Both are named
   `QX_DeckLightProjectorN` / `QX_DeckLightFloodN`, so the boats plugin still switches them with the headlights.
   **"+ add"** on the Fittings group adds a fixture the user chooses: the real meshes (the searchlight / projector barrel
   `SM_BT_YachtProjector`, the deck flood housing `SM_BT_YachtFlood`, the small nav lenses `SM_DC_NavLamp_White/Red/Green`,
   the beacon `SM_DC_Beacon_Red`) or **any mesh path he types** (`/Game/DC/...`). Each one is placed with a position, a
   rotation and a size (the scale); the build makes it a `vehicle-mesh-component` on the hull.
   **Control panels** (the ferry's ramp / gangway panels, the coasters' hatch and door panels) are listed as themselves, not
   as a use point: the row reads e.g. `RampPanel — Ramp` (what the panel controls: ramp, stairs, hatches, doors) and the
   view draws the **Kira control box** at its real size (26.8 x 23.2 x 28.4 cm, the vanilla mesh's bounds) in the panel's
   own frame, with the label above it. G moves it, R turns it. The panel hangs off the operator's stand, so the build
   writes its **offset from that stand** (apply_boats.py): the stand stays where the generator put it, the panel goes where
   you put it, and its use point rides along.
5. **Parts (what the game fits on it)**: an overview of the parts the GAME puts on the vehicle -- the lamps, the radar,
   the props, the winches, the panels, the seats -- read from the blueprint (the boats' injector ops, the cars' pipeline
   ops + the kit's lamps). Every part is a row with its role and its place, and a labelled box of its real size in the
   view (its mesh too, when nothing else draws it); the group has a visibility box. The list is **read-only** (the pipeline
   places the parts) and it is **saved in the vehicle file**, so you can hand the file to someone else; a file saved before
   the list existed still loads (the list is refreshed from the pipeline).
6. **Lights**: "Lamps & spotlights" lists every light with its roles in brackets. Every lamp draws its **beam** in the 3D view
   (a wireframe cone with the light's own cone and reach, read from the boat's entry ops -- the drawn length is capped at 30 m
   so a 200 m beam does not swamp the boat) and a small **arrow** along its forward axis, so its aim is obvious. A lamp that is
   switched off (or at intensity 0) draws a grey cone. Every lamp draws **the body it wears**: the pipeline's own fixture
   when it has one (the yacht's `SM_BT_YachtProjector` barrel, `SM_BT_YachtFlood` housing) or the stand-in of its role
   (`SM_DC_NavLamp_White/Red/Green`, `SM_DC_Beacon_Red`). The lamp's fields show the mesh and let you change it (a picker
   of the known bodies or a typed `/Game/...` path): the build puts that mesh on the lamp (the pipeline's fixture component,
   or a new body mesh for a bare lamp).
   **Only the lamp you are working on draws its beam** (the selected one
   or the one under the mouse); "show all beams" (the View tab) turns the rest on as well. **One item per lamp**: a light and the
   fixture mesh standing at the same place (the projector barrel, the flood housing) are ONE row -- "YachtProjector2 -
   deck flood / spotlight" -- carrying the roles, the mesh it draws, the intensity / range / cones / colour and the place.
   Moving it writes **both** components (the light and the barrel), so the beam and the fixture cannot drift apart; the
   fixture is not listed a second time under Fittings.
   **Lamp folders** (17 Dec): a lamp with fixture meshes is a folder (▸), like a seat. Click its row -- or click ANY of its
   meshes in the 3D view (the yacht's projector barrel, a flood housing, a lens) -- and you have the WHOLE lamp: G moves and
   R turns the light and every fixture together, rigidly (offsets and turns kept). ▸ opens the folder: each fixture is a
   row of its own, moved alone (the light stays). What belongs to a lamp: every mesh on the hull named `<light>Lens` /
   `<light>Body`, else every hull mesh within 30 cm of its nearest light (not baked at 0,0,0, not jointed, not riding a
   door or boom). On the yacht that is each `QX_DeckLightN` spot light + its `YachtProjectorK` (`SM_BT_BowSpot`) or
   `YachtFloodK` (`SM_BT_YachtFlood`), at the same place and turn; the coasters' `SM_BT_ProjLens` 2.7 cm in front of its
   projector light and the ferry's nav lenses 25 cm off their beacon lights join their lamps too; the radars (64-75 cm off a
   light) stay fittings. Save writes every member that moved (its own place and turn), so the build places each one
   where you left it. Two lights at one spot (a ship's low + high projector) stay two rows. Every light and every fitting has an
   **on/off** switch ("on (built)") and a **remove** button: off = the component is built hidden (`bVisible=0`,
   `bHiddenInGame=1`, and `Intensity=0` for a real light), removed = the component is dropped (`remove-scs-node`). Both are
   saved in the vehicle file and reach the game at the next Boater Town build. A component that belongs to the vehicle's
   own blueprint cannot be removed either: `remove-scs-node` takes any node of the construction script (the pipeline removes
   the base truck's doors and blinkers the same way). Only the **seats** are refused -- they are the vehicle's seat array.
   "+ add" (Scene tree, or "+ light" in the
   Lights tab) opens a small menu: pick WHAT the light is (headlight low / high beam, tail, reverse, indicator, deck flood,
   **spotlight (work lamp)**, cabin light, nav red / green / white, beacon red / green, ...); it is added as that and
   selected; place / aim it. A **spotlight** on a boat is built as a real SpotLight (the tug lights donor) named
   `QX_DeckLightN`, so the Sea plugin switches it with the headlights, plus a visible lamp lens at the same spot
   (`SM_DC_NavLamp_White`); the workbench shows the cone.
   A headlight (low beam) has one checkbox, **Use for high beam as well**: ticked, a "high beam" section gets its own
   reach / cone / intensity, and the build adds a separate lamp `<headlight>_HB` there (clone of the headlight, same place
   and aim, `bHighBeamOnly=1`, so boats light it on high beam only); unticked, it is not built. The headlight keeps its
   own (low-beam) settings. Cars: recorded only. Other lamps show **used for** flags (tail: "Tail light" / "Used as brake light"). A combination the game
   cannot build stays visible, greyed, with the reason ("low beam only": every headlight also lights on high beam, so it is
   built as low + high; brake on boats: recorded only). Boats build the beam flag as `bHighBeamOnly` (0 = low + high, 1 = high
   only; the boats plugin hides high-only lamps on low beam). Under "light": reach (AttenuationRadius), cone and inner cone
   (spot lights only: headlights, deck floods; cabin / nav / beacon lights are point lights), intensity (game units); blank
   = the component's own default, left alone by the build. Colour is preview only.
   The name decides the switch: `QX_DeckLight*` with the headlights, `QX_CabinLight*` with the interior light (L), `QX_BeaconLight1..6` red and `7..10`
   green flashing while the engine runs. Every light's fields (Scene tab, or click it in the Lights tab: that tab stays
   open) carry the **Lamp type** dropdown, editable any time. Giving a pipeline light another type re-wires it at the next build:
   its component is removed and a new light of the new role is built at the same spot (kept as it is if the new role has
   nothing to copy). `FrontDomeLightSlot` / `CabinDomeLightSlot` are the cab's interior dome fittings: the part fitted there
   (Cars/Parts/InteriorLight/FrontDomeLight*) shines along the slot's +X with two spots fanned +-20 deg, 140 deg cones,
   1-2 m reach; the base truck (like every vanilla car) pitches the slot -90, i.e. straight down. The view draws the lamp
   (SM_FrontDomeLight's real 2.4 x 10.2 x 5.1 cm size from its bounds, lens on the beam side; its triangles cannot be read from
   the cooked UE 5.5 asset with the tools here) and its two beams. Move / Rotate the slot to mount the lamp on the ceiling;
   "beam spin" turns the fan of beams without lifting it. The beams cannot be tilted apart from the lamp: they are the fitted
   part's own spotlights (Cars/Parts/InteriorLight/FrontDomeLight*), which a vehicle's ops cannot reach; that would take a
   per-vehicle copy of the part (+ its parts-table row), not built.
7. **Cargo boxes (strap spaces)**: Scene tab, "Cargo spaces". Every cargo space the boat's ops place (an `MTVehicleCargoSpace`,
   a 1 m cube: loc = its centre in hull space, size = RelativeScale3D in metres) is a translucent box coloured by type
   (CarCarrier pink, Container blue, Tanker orange, ...) with its type and size written above it; the outline shows through
   the hull. Select it (tree or view) for loc / size / type; G moves it. Saved moves reach `vehicles_boats.json` through
   `apply_boats.py` like any other component.
   **Reference vehicles** ("REF ..." at the bottom of the list, tag "ref"): the Lomax (Proxys Oversize Cargo's blueprint,
   `bFixCargo=True`), the Longhorn Rollback and the Kira Rollback (row `Kira_RollbackTow`), read from the blueprint the GAME
   loads (every pak in Paks, mods included) by `workbench/refdump` (CUE4Parse 1.2.2: the meshes' LOD0 triangles, every
   component's hull-space transform, every property of the cargo space). They are **read-only**: no gizmo, fields greyed,
   only the Scene / View / JSON tabs, Ctrl+S refused and the server answers 403 to a save. Use them to compare how a strap
   box is sized and placed against the deck. Build the reader once: `cd workbench/refdump && dotnet build -c Release`.
   Adding one is one line in `serve.py` `REFS` (key, label, blueprint `/Game` path).
8. **Save** (Ctrl+S). The server records in the file's `overrides` exactly what you changed against the pipeline; untouched
   items keep following the generators (a later geometry change still moves them).
9. Tell the main session to build Boater Town (`bash build_boats.sh`). Its `== workbench` step runs
   `workbench/apply_boats.py`, which writes your moves into `vehicles_boats.json` after every entry script (each op right
   after the last generator op naming that component, on the hull side of a ship's `shift-root-children`), idempotently;
   its ops are listed in the entry's `_workbench` key. Check without writing: `python -X utf8 workbench/apply_boats.py --dry-run`.
   Deleting `workbench/vehicles/<boat>.json` and building again removes them.

Caveat: reopen a boat after a generator changed it before editing, so the comparison on Save is against current values.
A file saved by an older server (no `overrides`) is read as "whatever differs from the pipeline now".

## Tabs

- **Scene**: tree of groups (steering wheel, dashboard, room mirror, side mirrors, exhausts, seats, interior lights, lamps &
  spotlights, custom sockets, cargo spaces, wheels, centre of gravity) with a visibility box and "+ add" per group, plus the car body,
  lights on/off and night toggles. The selected item's numeric fields are under the tree (loc in cm, rot P/Y/R in degrees).
  Seats: moving the bum (cushion point) moves the whole mannequin; a seat's joints (neck, knees, feet, eye) appear in the
  tree when it is selected. The mannequin is a 1.80 m figure built from the seat joints; scale it per seat.
  Cargo spaces: translucent boxes (outline drawn through the hull; blue Container, orange Tanker, brown DryBulk/Dump, green
  other); the group's box shows/hides them, the gizmo moves one, its fields set the size in metres and the type.
- **Mirrors**: "create mirrors" adds the room mirror and side mirrors L/R that are missing (a disabled one is left alone);
  "+ extra mirror" adds a named one (a truck's wide-angle or kerb mirror; a name ending `_R`/`Right` goes on the right), a full
  scene item with gizmo, shape and frame. Per mirror: glass shape (rect, rounded, ellipse, D-shape, triangle, trapezoid,
  polygon, custom points), size, corner radius, segments, sides, apex, and the **frame** (thickness, depth toward the viewer,
  colour; the housing behind takes the same colour), previewed in 3D and in the outline. "mirror L -> R" copies the left one across.
- **Dashboard**: the car's `car_dash.json` entry: presets to create/replace one (twin round, three pods, central speedo,
  wide TFT, half circle, round binnacle, race), panel shape and box, depth, tilt, pods, the four gauges with needle scale and
  ranges, telltale strip / MFD screens, nav tablet; an "in-game look" render (lit, from the driver) and the 3D model update
  live; the entry is shown ready to paste. Move/tilt the whole dash with the gizmo.
  **Designer** (opens over the left of the view while this tab is on; untick "designer" to hide it): the panel face as the
  driver sees it (cm, y right, z up).
  - per element **tilt °** (+ = top away from the driver, about its centre) and **toward driver cm** for a dial, the MFD
    screen, the telltale strip and the nav tablet: a dial or screen can sit at its own angle, e.g. the map steeper than
    the gauges. Its pod is bored deeper so it fits (same rule in `dash.js podExtra` and `car_dash.py pod_extra`). Stored as
    car_dash.json gauges `[y, z, r, x, lean]` (already read by car_dash.py and the needle sockets in import_car_dash.py),
    screens `[y, z, w, h, x, lean]` (car_dash.py since 23 Nov), tablet `lean` / `centre[0]`. The pods and the panel stay
    flat (no angled sub-panel yet); a tilted element sits in a deeper straight pod.
  - add dials (round or half), round / rect pods, MFD screen, telltale strip, nav tablet; a dial comes with its pod, and a
    dial and the pod sharing its centre move and resize together. The game has four gauge slots (RPM, Speed, Fuel, Temp) and
    one of each screen, so those buttons grey out when used.
  - drag to move, the white dots to resize (the opposite corner stays), Shift+click / box-drag to multi-select, arrows nudge
    0.1 cm (Shift 1 cm), Del deletes, Ctrl+Z / Ctrl+Y undo/redo (designer operations), Ctrl+A, wheel zoom, right-drag pan.
  - snap to a grid (step in cm) and to other elements' and the panel's edges and centres (cyan guides).
  - align left/centre/right/top/middle/bottom (one element: to the panel), distribute (3+).
  - layers, top first: show (a tracing aid only: hidden elements are still written), lock, bring forward / send backward.
  - panel outline: rect, rounded, half circle, circle or polygon (unlock + select the panel, drag the orange vertices,
    "+ vertex", Alt+click removes one) and depth. The panel starts locked, so a drag inside it box-selects.
  - background: load a photo of the real cluster, set opacity, width in cm (= scale) and centre y/z, and trace it. Kept in
    the vehicle JSON as a JPEG data URL (`view.dash_bg`, downscaled to 1600 px) so it travels with the file; the JSON tab
    shows it as `(image data, kept)`.
- **Steering**: wheel socket and tilt, radius, show the car's own wheel mesh; **face picker** to flag the wheel inside a
  body mesh (island = a connected piece, triangle, or sphere of radius r; Alt+click removes; or add a whole material slot),
  "store selection" saves slots, triangle ranges, bbox and the `steer_ring` disc; show/hide each material slot of the body.
- **Lights**: interior lights (bulb shape/size, light colour/intensity/radius, lamp material colour/emissive) previewed as
  point lights with an emissive bulb; use "night". Lamps (the car's head/tail lights) and added spotlights are cones you aim
  with the rotate gizmo. Every lamp shows its role; "+ add" adds one of the role picked beside it (boats: see above; cars:
  headlight low / high, tail, brake, reverse, indicator L / R, side marker, spotlight -- recorded in the file, the car
  pipeline does not build added lamps yet; a car lamp MESH works by its material slot name, memory dc-lamp-slots).
  Interior lights are always the interior role (the L switch).
- **Suspension**: curb, front share, drive, stiffness, ride adjust, per-axle springs/dampers/length with the pipeline's own
  formula as a suggestion and the static sag, wheels (x y z diameter width), centre of gravity (auto from the collision hull
  or an override you drag).
- **Notes**: free text for the agent, saved in the file, and every item's **issues** (type, severity, text; added under
  the item's fields in the Scene tab), each with a button that selects the item.
- **View**: mesh scale/up axis/mirror (auto-detected; kit FBX are metres, Y-up -> x100), collision hulls, part presets
  (`parts/*.fbx`), and a view-only reference mesh (GLB/FBX, e.g. a posed character).
- **JSON**: the whole document, editable.

File format and the mapping to the pipeline: `SCHEMA.md`.

## Limits

- Face indices are three.js's triangulation of that exact FBX; when the kit re-exports the body they go stale (the file
  records the FBX mtime). The ring/bbox stay valid.
- The kit body already has the steering wheel cut out for rigged packs; the picker matters for bodies with the wheel
  modelled in (refs `steer_ring` cars).
- Pods are blind recesses (bored `DEPTH` + `WALL` = 1.85 cm deep, as car_dash.py does), not holes through the panel:
  until 23 Nov this view bored them right through, so the dials (single-sided discs) looked see-through from most angles
  while the designer and the game show them closed.
- Where the dash is drawn = where the game puts it: the mesh hangs on `dashboard.anchor`, the socket named by the
  Dashboard's `DashboardAttachSocketName`, at `DashboardMeshLocation` in that socket's frame, turned by `DashboardMeshRotation`
  (pitch = -tilt), the socket's own rotation included. Boats: socket position and rotation are read from the COOKED hull the
  build ships (MTBPInjector inspect-export, cached), and loc / tilt from the entry's final Dashboard ops. A boat's Dashboard
  edits ARE built (24 Nov): the attach socket ("attach to"), loc and tilt become its final Dashboard ops; gauge ranges, needle
  scales and the map widget / size become Dashboard ops too; the rest of the car_dash content (panel, pods, dials, screens,
  tablet, per-element tilt) is IN the dash mesh, which `apply_boats.py --dash` (build_boats.sh, before the cook) writes to
  dc_work/car_dash.json and rebuilds (car_dash.py in Blender + import_car_dash.py in the UE worker) -- only for a boat that
  owns its mesh: Tugboat, ContainerShip, TenderBoat, FishingBoat, SpeedBoat. Their meshes are shared: the tug's console is
  also the ferry's and both coasters', the ContainerShip's the three bulk ships', the SpeedBoat's the yacht's; content edits
  on a sharing boat are not built (warned). Until 24 Nov the view hung every dash on the SteeringWheel socket with car_dash
  defaults: the fishing boat's map showed ~53 cm too far back and ~20 cm too low (the game uses DC_Dash on the console top).
  Tablet cars hang on DC_Dash = the steering centre; other cars still on the SteeringWheel socket, unrotated (unverified).
- Undo only in the dashboard designer; elsewhere Reset to pipeline, or the `.bak` of the last save.
- `car_dash.py` builds the panel as designed (24 Nov 2026): the designer's outline (rect, rounded with `panel_corner`, half
  circle, circle, polygon `panel_poly`; the same function as shapes.js `panelOutline`) extruded to the panel depth as one
  closed solid, pods cut as closed recesses as before, half pods as D-shaped recesses with half bezels, half dials as upper
  half discs (from `_designer`). Mirror frames are still preview + data: kit_cars scales the game's rectangle quad.

## Test

    python workbench/test_ui.py      # headless Chromium (Playwright), its own server on port 18765
    python -X utf8 workbench/test_apply_boats.py   # the boat override layer on a temp COPY of vehicles_boats.json
    python -X utf8 workbench/serve.py --selftest   # seeds, the new boats, the overrides diff / merge round trip

Loads a car and a boat, visits every tab, clicks every non-destructive button (confirm dialogs accepted), changes every
number, select and checkbox, and after each action checks the tab did not change and nothing logged an error; then WASD,
G/R, mirror create and the designer (add, undo, redo, drag), and the lamp folders on the yacht and the ferry (clicking a
fixture mesh selects its lamp, moving the lamp carries every member rigidly, ▸ opens it, a member moves alone). Prints a pass/fail table, exit 1 on any failure. Never saves.
