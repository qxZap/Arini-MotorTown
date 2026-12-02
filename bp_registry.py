"""
Central registry mapping placeholder asset_keys to Motor Town BP actor
templates that should be cloned into the mod at the same world coords.

Users drop marker placeholder assets under /Game/DC/Actors/ in their UE
editor scene (asset name matches the registry key), export via ue.py, then
the pipeline replaces each marker with the real BP actor at runtime by
cloning from a vanilla in-game instance.

Adding a new BP actor type:
  1. Find a vanilla instance in Jeju (inspect-by-class / cells).
  2. Add an entry below:
        "MyAssetKey": {
            "bp_path":      "/Game/.../SomeBp",
            "bp_class":     "SomeBp_C",
            "source_umap":  <path to .umap that contains the vanilla instance>,
            "source_actor": <that instance's exact ObjectName>,
            "preload_bp":   optional .uasset to preload so its BP schema is
                             available (needed for some BPs UAssetAPI can't
                             parse without the class schema)
        }
  3. Drop a marker asset under /Game/DC/Actors/MyAssetKey in your scene.
  4. Done — import_meshes + clone_bp_actors pick it up automatically.
"""

from __future__ import annotations
from pathlib import Path

from mt_paths import GAME_CONTENT, CELLS_DIR, JEJU_MAIN, MOD_CONTENT_ROOT


# asset_key -> template definition
REGISTRY: dict[str, dict] = {

    # Bus stops, placed by editor coordinates along the first bridge
    # so they can be tested without an editor round trip. A placed stop carries
    # a BusStopGuid and a BusStopDisplayName; the guid needs no special handling
    # because the clone path already regenerates any property whose name ends in
    # 'Guid', deterministically, which is what keeps two stops from sharing one.
    "BusStop": {
        "bp_path":          "/Game/Objects/Mission/Bus/BusStop_01",
        "bp_class":         "BusStop_01_C",
        "source_umap":      JEJU_MAIN,
        "source_actor":     "BusStop_01_C_0",
        "preload_bp":       GAME_CONTENT / "Objects/Mission/Bus/BusStop_01.uasset",
        "inject_into_main": True,
    },
    # Treasure (19 Nov 2026, user: a treasure hunt on the seabed, delivered beside Dasa): the vanilla military-box
    # spawner (native MTCargoSpawner; 10 of them around the base, each respawning its box after a random cooldown)
    # cloned with its cargo switched to SunkenTreasure. SpawnerGuid ends in Guid, so the clone path makes it
    # deterministic per clone. Placed by TreasureSpawner rows (dc_work/seabed_v2/treasure_spots.json -> treasure_spawners.py).
    "TreasureSpawner": {
        "bp_path":          "/Game/Objects/Mission/Delivery/CargoSpawner/MilitarySupplyBoxEmptySpawner_01",
        "bp_class":         "MilitarySupplyBoxEmptySpawner_01_C",
        "source_umap":      JEJU_MAIN,
        "source_actor":     "MilitarySupplyBoxEmptySpawner_0",
        "preload_bp":       GAME_CONTENT / "Objects/Mission/Delivery/CargoSpawner/MilitarySupplyBoxEmptySpawner_01.uasset",
        "inject_into_main": True,
        "actor_edits":      {"fname": "Configs.0.CargoKey=SunkenTreasure",
                             "float": "Configs.0.SpawnCooltimeSecondsMin=120,Configs.0.SpawnCooltimeSecondsMax=300"},   # 20 Nov: was 15-30 min (user: nothing to pick up)
    },
    # the heavy variant (19 Nov 2026): the same spawner, cargo SunkenTreasureHeavy (2-3 t) -- deeper spots, winch it up
    "TreasureSpawnerHeavy": {
        "bp_path":          "/Game/Objects/Mission/Delivery/CargoSpawner/MilitarySupplyBoxEmptySpawner_01",
        "bp_class":         "MilitarySupplyBoxEmptySpawner_01_C",
        "source_umap":      JEJU_MAIN,
        "source_actor":     "MilitarySupplyBoxEmptySpawner_0",
        "preload_bp":       GAME_CONTENT / "Objects/Mission/Delivery/CargoSpawner/MilitarySupplyBoxEmptySpawner_01.uasset",
        "inject_into_main": True,
        "actor_edits":      {"fname": "Configs.0.CargoKey=SunkenTreasureHeavy",
                             "float": "Configs.0.SpawnCooltimeSecondsMin=240,Configs.0.SpawnCooltimeSecondsMax=600"},
    },
    # Treasure_<Id> (19 Nov 2026, user: 48 kinds of treasure): the same spawner per item of
    # dc_work/treasure_items/research.json, its cargo the item's own row (treasure_cargo.py). Added below the dict.
    # A zone. MTZoneState hangs off ZoneKey -- residents, NumResidents,
    # BusTransportRate -- and a stop outside every zone has no residents to
    # carry, which is why the bridge stops sat at 0 passengers forever. The
    # true 200-unit box: 50,000 world / scale 250 = 200, and 40,000 / 200 =
    # 200. Gangjung's brush is a POLYGON, which is why a zone cloned from it
    # could never be square however it was scaled. Size from
    # RelativeScale3D (vanilla Gangjung is 1000/1000/500). Its UModel and
    # BrushComponent are both outered to the actor, so the clone takes them.
    "AreaVolume": {
        "bp_path":          "/Script/MotorTown",
        "bp_class":         "MTAreaVolume",
        "source_umap":      JEJU_MAIN,
        "source_actor":     "MTAreaVolume_UAID_2CF05D790A1C2C0902_1632830822",
        # Gangjung's volume. Its brush is a POLYGON, not a box -- which is why a
        # zone cloned from it can never be square, and square is the problem.
        # Nobong Landfill was used for a while precisely BECAUSE its brush is a
        "preload_bp":       None,
        "inject_into_main": True,
    },
    # Where residents live and work. MTResident carries HomePOI, WorkPOI,
    # CurrentBusStop and DestinationBusStop -- people live at one POI, work at
    # another, and ride between them. A zone with no POIs has nobody in it,
    # which is why Arini registered as a zone and still reported 0 residents.
    # The actors are tiny: a scene component, a GUID, and the class is the only
    # thing that distinguishes a home from a workplace.
    "POIHouse": {
        "bp_path":          "/Game/Objects/PointOfInterest/POI_House",
        "bp_class":         "POI_House_C",
        "source_umap":      JEJU_MAIN,
        "source_actor":     "POI_House_C_UAID_345A60416115446802_1960644402",
        "preload_bp":       GAME_CONTENT / "Objects/PointOfInterest/POI_House.uasset",
        "inject_into_main": True,
    },
    "POIOffice": {
        "bp_path":          "/Game/Objects/PointOfInterest/POI_Office",
        "bp_class":         "POI_Office_C",
        "source_umap":      JEJU_MAIN,
        "source_actor":     "POI_Jeju_Office9",
        "preload_bp":       GAME_CONTENT / "Objects/PointOfInterest/POI_Office.uasset",
        "inject_into_main": True,
    },
    # Mangalia's commutes (2 Dec 2026): workplaces besides offices -- shops and industry, as vanilla Jeju has them
    "POICommercial": {
        "bp_path":          "/Game/Objects/PointOfInterest/POI_Commerical",
        "bp_class":         "POI_Commerical_C",
        "source_umap":      JEJU_MAIN,
        "source_actor":     "POI_Aewol_Cafe",
        "preload_bp":       GAME_CONTENT / "Objects/PointOfInterest/POI_Commerical.uasset",
        "inject_into_main": True,
    },
    "POIIndustry": {
        "bp_path":          "/Game/Objects/PointOfInterest/POI_Industry",
        "bp_class":         "POI_Industry_C",
        "source_umap":      JEJU_MAIN,
        "source_actor":     "POI_Airport_Warehouse",
        "preload_bp":       GAME_CONTENT / "Objects/PointOfInterest/POI_Industry.uasset",
        "inject_into_main": True,
    },
    # Mangalia (1 Dec 2026, dc_work/metropolis): the service-vehicle spawners at its police, fire, hospital and bus depot,
    # cloned from vanilla instances in Jeju_World's persistent level (found with inspect-by-class), and the civic POIs.
    "PoliceSpawner": {
        "bp_path": "/Game/Objects/Interaction/PoliceVehicleSpawner", "bp_class": "PoliceVehicleSpawner_C",
        "source_umap": JEJU_MAIN, "source_actor": "PoliceVehicleSpawner_2", "preload_bp": None, "inject_into_main": True,
    },
    "FireSpawner": {
        "bp_path": "/Game/Objects/Interaction/FireFighterVehicleSpawner", "bp_class": "FireFighterVehicleSpawner_C",
        "source_umap": JEJU_MAIN, "source_actor": "FireFighterVehicleSpawner_C_UAID_107C61471EBE10A902_2133864396",
        "preload_bp": None, "inject_into_main": True,
    },
    "AmbulanceSpawner": {
        "bp_path": "/Game/Objects/Interaction/AmbulanceSpawner", "bp_class": "AmbulanceSpawner_C",
        "source_umap": JEJU_MAIN, "source_actor": "AmbulanceSpawner_2", "preload_bp": None, "inject_into_main": True,
    },
    "BusDepotSpawner": {
        "bp_path": "/Game/Objects/Interaction/BusSpawner", "bp_class": "BusSpawner_C",
        "source_umap": JEJU_MAIN, "source_actor": "BusSpawner2_5", "preload_bp": None, "inject_into_main": True,
    },
    "POISchool": {
        "bp_path": "/Game/Objects/PointOfInterest/POI_School", "bp_class": "POI_School_C", "source_umap": JEJU_MAIN,
        "source_actor": "POI_SungSan_School2", "preload_bp": GAME_CONTENT / "Objects/PointOfInterest/POI_School.uasset",
        "inject_into_main": True,
    },
    "POIPolice": {
        "bp_path": "/Game/Objects/PointOfInterest/POI_PoliceStation", "bp_class": "POI_PoliceStation_C", "source_umap": JEJU_MAIN,
        "source_actor": "POI_SeoGuiPo_DownTown_PoliceOffice", "preload_bp": GAME_CONTENT / "Objects/PointOfInterest/POI_PoliceStation.uasset",
        "inject_into_main": True,
    },
    "POIFire": {
        "bp_path": "/Game/Objects/PointOfInterest/POI_FireStation", "bp_class": "POI_FireStation_C", "source_umap": JEJU_MAIN,
        "source_actor": "POI_FireStation_C_UAID_107C61471EBEF9A902_1375701102",
        "preload_bp": GAME_CONTENT / "Objects/PointOfInterest/POI_FireStation.uasset", "inject_into_main": True,
    },
    "Garage": {
        "bp_path":      "/Game/Objects/GarageActorBP",
        "bp_class":     "GarageActorBP_C",
        "source_umap":  JEJU_MAIN,
        "source_actor": "GarageActor2",
        "preload_bp":   None,
        # A map icon exists only while its actor is loaded. Vanilla's garages
        # live in the persistent level; cell-cloned ones showed on the map only
        # up close (verified in game 30 Oct 2026, fixed by this flag).
        "inject_into_main": True,
    },
    # A road for the minimap / GPS / AI graph. Spline points are local to the
    # root, so a clone moved and turned is that road somewhere else. PROBE
    # (roads_probe.json): does the game rebuild its road graph from the
    # MotorTownRoad actors, or keep MotorTownNavigation's baked one?
    "Road": {
        "bp_path":      "/Script/MotorTown/MotorTownRoad",
        "bp_class":     "MotorTownRoad",
        "source_umap":  JEJU_MAIN,
        "source_actor": "MotorTownRoad_1120",   # paved, 50 km/h, ~650 m gentle curve
        "preload_bp":   None,
        "inject_into_main": True,
    },
    # Lightweight refuel actor — pump + nozzle interaction only. Final-boss
    # GasStation_C (delivery-point variant) pulls in mission/ownership state
    # too heavy for a cloned cell; FuelPump_01A_C gives the same fueling
    # UX without the transitive footprint.
    # Container Export/Import endpoint — supports BOTH cargo pickup AND
    # drop, unlike the drop-only ComonDrop. Cloned straight into the main
    # map's persistent level so it gets the same load context as the four
    # vanilla ContainerDropper instances already in Jeju.
    "DeliveryPoint": {
        "bp_path":          "/Game/Objects/Mission/Delivery/DeliveryPoint/Container_ExportImport",
        "bp_class":         "Container_ExportImport_C",
        "source_umap":      JEJU_MAIN,
        "source_actor":     "ContainerDropper",
        "preload_bp":       GAME_CONTENT / "Objects/Mission/Delivery/DeliveryPoint/Container_ExportImport.uasset",
        "inject_into_main": True,
    },
    # Standalone farm endpoint — fully self-contained pickup + drop, no
    # InputInventoryShare chaining to siblings (unlike Factory_*). Each
    # placed instance is its own production loop.
    "FarmCorn": {
        "bp_path":          "/Game/Objects/Mission/Delivery/DeliveryPoint/Farm_Corn",
        "bp_class":         "Farm_Corn_C",
        "source_umap":      JEJU_MAIN,
        "source_actor":     "CornFarm_2",
        "preload_bp":       GAME_CONTENT / "Objects/Mission/Delivery/DeliveryPoint/Farm_Corn.uasset",
        "inject_into_main": True,
    },
    # Diagnostic: clone of Farm_Corn with a per-instance ProductionConfigs
    # override — accepts 50t transformers as input, 5x speed. If MT honors
    # instance overrides for this property we can author custom recipes
    # without touching the BP class.
    "GasStation": {
        "bp_path":      "/Game/Objects/Fuel/FuelPump_01A",
        "bp_class":     "FuelPump_01A_C",
        "source_umap":  JEJU_MAIN,
        "source_actor": "FuelPump2",
        "preload_bp":   GAME_CONTENT / "Objects/Fuel/FuelPump_01A.uasset",
        # Persistent level again since 30 Oct 2026, for the map icon (see
        # Garage) -- spawns, refuels and shows on the map (verified in game).
        # The "never spawned" note below dates from when FuelPump2 still parsed
        # as a RawExport; it parses typed now.
        "inject_into_main": True,
        # FuelPump goes through WP-cell injection (the path parking/garage
        # use successfully). It was previously force-routed into the
        # persistent level because, without the full game tree extracted,
        # FuelPump2 cloned as an unparseable RawExport whose raw-byte
        # name-map indices broke in a different package. Persistent
        # injection avoided that but the actor never actually spawned
        # (confirmed in-game: cell actors appear, persistent ones don't).
        # With full extraction + bundled mappings, FuelPump2 now parses as
        # a proper NormalExport, so DeepCloneProp's FName rebase + prop-ref
        # remap make it safe to clone into a WP cell like any other actor.
    },
    "ParkingLarge": {
        "bp_path":      "/Game/Objects/ParkingSpace/ParkingSpace_Large_01",
        "bp_class":     "ParkingSpace_Large_01_C",
        "source_umap":  CELLS_DIR / "0MYO9WO9JBZ10BIDLXVFRXAOG.umap",
        "source_actor": "ParkingSpace_Large_01_UAID_2CF05D790A1CFFDB01_1915517403",
        "preload_bp":   GAME_CONTENT / "Objects/ParkingSpace/Interaction_ParkingSpace_Large.uasset",
        # Persistent level for the 0.7.20 ParkingSpace map icon (see Garage),
        # verified in game 30 Oct 2026. The source is in a CELL: CloneBatch
        # remaps it as a cross-package clone.
        "inject_into_main": True,
    },
    # People lights (1 Dec 2026, racetracks + Metropolis): vanilla lamp Blueprints, each with its own SpotLight
    # (no shadows, 20-30 m) and the MTComponentLOD that switches it at night, cloned into WP cells like any
    # cell actor (NOT inject_into_main: a shadow cell per persistent-level actor is expensive). Placeholders
    # /Game/DC/Actors/LampStreet|LampWall|LampFlood face +Y, as the lamps do.
    "LampStreet": {          # street lamp on a pole, light 5.1 m up, 0.85 m out along +Y; breakable like vanilla's
        "bp_path":      "/Game/Objects/Light/Streetlamp_09",
        "bp_class":     "Streetlamp_09_C",
        "source_umap":  CELLS_DIR / "8LKLKH5DOGQ1N1YKNO9YKSJGX.umap",
        "source_actor": "Streetlamp_09_C_UAID_345A60416115E76602_1187819836",
        "preload_bp":   GAME_CONTENT / "Objects/Light/Streetlamp_09.uasset",
    },
    "LampWall": {            # wall lamp, shines along +Y from its back plate
        "bp_path":      "/Game/Objects/Light/WallLight_03",
        "bp_class":     "WallLight_03_C",
        "source_umap":  CELLS_DIR / "3561OSDAYPR5K35VIZAZPIPOU.umap",
        "source_actor": "WallLight_03_C_UAID_2CF05D790A1CAAF801_1598833199",
        "preload_bp":   GAME_CONTENT / "Objects/Light/WallLight_03.uasset",
    },
    "LampFlood": {           # site floodlight on a stand, light 3.6 m up, aimed along +Y and 10 deg down
        "bp_path":      "/Game/Objects/Light/FloodLight_02",
        "bp_class":     "FloodLight_02_C",
        "source_umap":  CELLS_DIR / "B25BAWN9Q9EULJX0J9EWCXBVU.umap",
        "source_actor": "FloodLight_02_C_UAID_2CF05D790A1CE81A02_1924820041",
        "preload_bp":   GAME_CONTENT / "Objects/Light/FloodLight_02.uasset",
    },
    # Gull calls (1 Dec 2026, Mangalia's lake and harbour): the vanilla ambient sound Blueprint BP_Gull_01 (Sounds/Env), a
    # cell clone like the lamps -- the game has no bird or duck actors, so the lake's birds are heard, not seen.
    "GullSound": {
        "bp_path":      "/Game/Sounds/Env/BP_Gull_01",
        "bp_class":     "BP_Gull_01_C",
        "source_umap":  CELLS_DIR / "0KLZJB1X2F16YUA0SHSVHJ3ZV.umap",
        "source_actor": "BP_Gull_01_C_UAID_345A60416115BD0E03_1299627741",
        "preload_bp":   GAME_CONTENT / "Sounds/Env/BP_Gull_01.uasset",
    },
    # Traffic light (1 Dec 2026, Mangalia, PROBE: one junction first). Vanilla TrafficLight_01 (8 cells use the family):
    # poles + arm with MTTrafficLightComponent (LightState Green/Yellow/Red/blinking, a material switch) and a spotlight.
    # Its Blueprint has no event graph and nothing in it, MotorTownRoad or the road graph names a light, so whether the
    # light cycles and whether AI traffic stops for it is what the probe answers. Cell clone like the lamps.
    "TrafficLight": {
        "bp_path":      "/Game/Objects/Light/TrafficLight_01",
        "bp_class":     "TrafficLight_01_C",
        "source_umap":  CELLS_DIR / "0CQVO96316ODFBXZTYO1EOVIS.umap",
        "source_actor": "TrafficLight_56",
        "preload_bp":   GAME_CONTENT / "Objects/Light/TrafficLight_01.uasset",
    },
    # A sittable bench (1 Dec 2026, racetrack grandstands, PROBE): the vanilla Seats_01 Blueprint, six MTSeats along
    # its X (-1.35..+1.35 m, 46 cm up), sitters facing +Y, one MTInteractable. Placeholder /Game/DC/Actors/SeatRow
    # faces +Y the same way. Cell clone like the lamps.
    "SeatRow": {
        "bp_path":      "/Game/Objects/Furniture/Seats_01",
        "bp_class":     "Seats_01_C",
        "source_umap":  CELLS_DIR / "4FCL2844CLDCWITJAY1CS24WY.umap",
        "source_actor": "bench_UAID_2CF05D790A1C79CD01_1205532309",
        "preload_bp":   GAME_CONTENT / "Objects/Furniture/Seats_01.uasset",
    },
    # Race courses (2 Dec 2026, Arini GPA / Arini Speedway): cloned like vanilla's own -- checkpoints and the map icon
    # in the persistent level (where Jeju keeps them), the starting grid in cells. Placed from
    # dc_work/racetrack/courses.json by clone_bp_actors (no editor placeholders); the course line itself is a Road
    # clone with RoadType Track_Course + CourseKey (the roads stage). The race links them by name: CourseKey =
    # RaceSection CourseName = the Courses table row.
    "RaceSection": {         # a checkpoint: its Box root, x = along the lap; index 0 = start/finish
        "bp_path":      "/Game/Objects/Race/RaceSectionBP",
        "bp_class":     "RaceSectionBP_C",
        "source_umap":  JEJU_MAIN,
        "source_actor": "RaceSection1",
        "preload_bp":   None,
        "inject_into_main": True,
    },
    "RaceTrackIcon": {       # the course's map icon and name
        "bp_path":      "/Game/Objects/Mission/Race/RaceTrackMapObject",
        "bp_class":     "RaceTrackMapObject_C",
        "source_umap":  JEJU_MAIN,
        "source_actor": "RaceTrackMapObject_C_UAID_107C61471EBE4CFA01_1481407997",
        "preload_bp":   None,
        "inject_into_main": True,
    },
    "RaceGrid": {            # one starting slot (GridIndex), with its own grid-box decal mesh
        "bp_path":      "/Game/Road/RaceGrid",
        "bp_class":     "RaceGrid_C",
        "source_umap":  CELLS_DIR / "2FB8ZT6Q2W8N96FOHZU5YYQK9.umap",
        "source_actor": "RaceGrid1",
        "preload_bp":   None,
    },
    "ParkingSmall": {
        # Use the direct Interaction BP (not the ChildActorComponent-wrapper
        # ParkingSpace_Small_02_C). Same structural shape as ParkingLarge
        # which already works — no inner-ChildActor refs to remap.
        "bp_path":      "/Game/Objects/ParkingSpace/Interaction_ParkingSpace_Small",
        "bp_class":     "Interaction_ParkingSpace_Small_C",
        "source_umap":  CELLS_DIR / "0Y7AAM17BE5AI5AAH9BGUE9CG.umap",
        "source_actor": "Interaction_ParkingSpace_Small_C_UAID_345A60416115A7A802_1236712312",
        "preload_bp":   GAME_CONTENT / "Objects/ParkingSpace/Interaction_ParkingSpace_Small.uasset",
        # Persistent level for the 0.7.20 ParkingSpace map icon (see Garage),
        # verified in game 30 Oct 2026. The source is in a CELL: CloneBatch
        # remaps it as a cross-package clone.
        "inject_into_main": True,
    },
}


# ----------------------------------------------------------------------
# delivery_points.json — JSON-driven custom delivery points.
#
# Scene placeholders named `Delivery_<NAME>` map to the entry under
# `<NAME>` in delivery_points.json. Each entry is converted into a
# normal REGISTRY entry under the key `Delivery_<NAME>` at import time
# so the rest of the pipeline picks it up unchanged. Missing entries
# are logged and skipped (the placeholder is treated as an unknown).
# ----------------------------------------------------------------------
import hashlib as _hashlib
import json as _json
import sys as _sys
from pathlib import Path as _Path

_DP_PATH = _Path(__file__).with_name("delivery_points.json")
_DP_BP_FOLDER = "Objects/Mission/Delivery/DeliveryPoint"

# Default base BP cloned for every JSON-defined delivery point. Farm_Corn_C
# is standalone (no InputInventoryShare chaining), accepts arbitrary recipe
# overrides via CDO mutation, and clones cleanly through the persistent-level
# inject path. Per-entry override is intentionally NOT exposed in
# delivery_points.json — keeps the JSON purely user-intent.
# Known-good vanilla delivery-point templates the framework can clone.
# Each entry pairs a BP class with a specific vanilla instance whose
# byte layout cloning has been verified end-to-end. Adding a new entry
# requires testing — some MTDeliveryPoint subclasses (e.g. Container_-
# ExportImport_C, ComonDrop_C, Factory_*) have transitive dependencies
# that crashed cell-streaming or save-game persistence in our tests.
# `farm` is the proven default.
_TEMPLATES: dict[str, tuple[str, str]] = {
    # template_key      -> (source_class,           source_actor)
    # The template decides the map ICON and the point's built-in behaviour:
    # MissionPointType is at default on every vanilla CDO, so the icon follows
    # the CLASS. Cloning the class that matches what the point actually does
    # gets the right icon and the right semantics in one move.
    "farm":               ("Farm_Corn_C",           "CornFarm_2"),
    # NOT gasstation: GasStation_C carries MTFuelPump, which does not survive
    # the class rewrite ("No valid property MTFuelPump in class") and kills the
    # build. Use "liquid" for fuel points and place a GasStation placeholder
    # next to them for the actual pump.
    "warehouse":          ("Warehouse_C",           "Warehouse_Ranch"),
    "supermarket":        ("Supermarket_C",         "Supermarket_C_UAID_107C61471EBE5C2C02_1166770344"),
    "logsupply":          ("LogSupply_C",           "LogSupply_2"),
    "mine":               ("Mine_CopperOre_C",      "Mine_CopperOre_C_UAID_107C61471EBE2EB502_1601273846"),
    "refinery":           ("CrudeOil_Refinery_Input_C", "CrudeOil_Refinery_Input_C_UAID_005056C0000160DD01_1974718923"),
    # NOT militarybase: MilitaryBaseEntrance has 13 children and one of them
    # ("Box") fails the class rewrite at write time.
    "construction":       ("ConstructionSite_C",    "ConstructionSite2"),
    "fastfood":           ("FastFood_Storage_C",    "FastFood_Storage2_11"),
    "liquid":             ("LiquidSupplier_C",      "LiquidSupplier_2"),
    # PROBE (1 Dec 2026, Mangalia): one point each until the game proves they clone, spawn, offer and persist
    "pizza":              ("PizzaCounter_C",        "PizzaCounter2_2"),
    "burger":             ("BurgerCounter_C",       "BurgerCounter2_2"),
}
_DEFAULT_TEMPLATE = "farm"
_DEFAULT_SOURCE_CLASS, _DEFAULT_SOURCE_ACTOR = _TEMPLATES[_DEFAULT_TEMPLATE]

# Cargo / cargo-type allowlists pulled from CargoImport so we can validate
# recipe entries at registry-load time and surface bad data with a clear
# log line instead of a silent in-game no-op.
_CARGO_NAMES_PATH = _Path("CargoImport/cargos/cargo_names.txt")
_CARGO_TYPES_PATH = _Path("CargoImport/cargos/types.txt")

def _load_set(path: _Path) -> set[str]:
    if not path.exists(): return set()
    return {line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()}

def _mod_cargo_rows() -> set[str]:
    """Row names from the cargo table of every mod this layer can see.

    CargoImport is generated from VANILLA Cargos.uasset, so a recipe naming a
    row another mod ships -- Proxy's `stackjunkcars`, which its construction
    sites are the only source of -- looked unknown and was silently dropped.
    The lane vanished at build time and nothing failed. mods.json already
    declares each mod's tables under `provides`; this just reads them.
    """
    try:
        import subprocess as _sp
        from mods import load as _mods_load, visible_mods as _vis
        from mt_paths import MAPPINGS as _MAP, effective_asset as _eff
    except Exception:
        return set()
    inj = _Path("MTBPInjector/bin/Release/net8.0/MTBPInjector.exe")
    if not inj.is_file():
        return set()
    mods, _ = _mods_load()
    rows: set[str] = set()
    for key in _vis():
        for rel in (mods.get(key) or {}).get("provides") or []:
            if "cargo" not in rel.lower():
                continue
            if not rel.endswith(".uasset"):
                rel += ".uasset"
            try:
                src = _eff(rel)
                r = _sp.run([str(inj), "dump-table", "--mappings", str(_MAP),
                             "--uasset", str(src)], capture_output=True, text=True)
            except Exception:
                continue
            if r.returncode == 0:
                rows |= {ln.strip() for ln in r.stdout.splitlines() if ln.strip()}
    return rows


_VALID_CARGO_NAMES = _load_set(_CARGO_NAMES_PATH) | _mod_cargo_rows()
_VALID_CARGO_TYPES = _load_set(_CARGO_TYPES_PATH)


def _load_deprecated() -> set[str]:
    """Cargo rows the game itself marks bDepcreated. They still work today,
    but building an economy on one invites it to vanish in a game update, so
    say so at build time rather than after the fact."""
    p = _Path("CargoImport/cargos/catalog.json")
    if not p.exists():
        return set()
    try:
        return {r["Name"] for r in _json.loads(p.read_text(encoding="utf-8"))
                if r.get("bDepcreated")}
    except Exception:
        return set()


_DEPRECATED_CARGO = _load_deprecated()

# delivery_points.json `new_cargos` adds rows to Cargos_01.uasset; their
# new_id values must be accepted by recipe validation. Populated lazily
# at module-load time after the JSON is parsed (see _load_delivery_points).
_NEW_CARGO_IDS: set[str] = set()


def _derive_target_class(key: str, source_class: str) -> tuple[str, str]:
    """Generate a unique mod BP class name for a delivery point key.
    Byte-rename requires the new class string to be the same length as the
    source's, so we hash the key into the trailing characters and prefix
    with 'Mod' for readability."""
    src_short = source_class[:-2] if source_class.endswith("_C") else source_class
    h = _hashlib.sha1(key.encode()).hexdigest().upper()
    safe = "".join(c for c in h if c in "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    prefix = "Mod"
    fill = max(0, len(src_short) - len(prefix))
    short = (prefix + safe)[:len(src_short)]
    cls = short + "_C"
    path = f"/Game/{_DP_BP_FOLDER}/{short}"
    return cls, path


def _derive_actor_label(key: str, max_len: int = 40) -> str:
    """Convert 'My_Cool_Delivery_Point' -> 'My Cool Delivery Point'.

    With a current .usmap the actor parses as NormalExport and the label is
    written as a fresh CultureInvariant TextProperty on PointName, so any
    length works. The 14-byte budget only binds on the RawExport fallback
    (stale/missing mappings), where the injector byte-patches inside the
    source label 'NamwonCornFarm' and warns + skips anything longer."""
    label = key.replace("_", " ")
    return label[:max_len]


def _expand_dp_entry(key: str, cfg: dict) -> dict | None:
    """Materialize a delivery_points.json entry as a REGISTRY-shaped dict.
    The JSON carries user intent (label, recipes, optional visuals) plus
    an OPTIONAL `template` field. Templates pick a vanilla source class
    + source actor; `farm` is the default. Direct overrides via
    `source_class` + `source_actor` are honored for experimental cases."""
    template = cfg.get("template", _DEFAULT_TEMPLATE)
    if template not in _TEMPLATES:
        print(f"  [delivery_points] '{key}': unknown template '{template}', falling back to '{_DEFAULT_TEMPLATE}'", file=_sys.stderr)
        template = _DEFAULT_TEMPLATE
    tpl_src_class, tpl_src_actor = _TEMPLATES[template]
    src_class = cfg.get("source_class", tpl_src_class)
    src_actor = cfg.get("source_actor", tpl_src_actor)
    src_short = src_class[:-2] if src_class.endswith("_C") else src_class
    src_uasset = GAME_CONTENT / _DP_BP_FOLDER / (src_short + ".uasset")
    tgt_class, tgt_path = _derive_target_class(key, src_class)
    tgt_short = tgt_class[:-2]
    mod_uasset = (MOD_CONTENT_ROOT /
                  _DP_BP_FOLDER / (tgt_short + ".uasset"))
    entry = {
        "bp_path":          f"/Game/{_DP_BP_FOLDER}/{src_short}",
        "bp_class":         src_class,
        "source_umap":      JEJU_MAIN,
        "source_actor":     src_actor,
        "preload_bp":       [src_uasset, mod_uasset],
        "inject_into_main": True,
        "target_bp_class":  tgt_class,
        "target_bp_path":   tgt_path,
        "actor_label":      cfg.get("label") or _derive_actor_label(key),
        # A delivery point is cloned for its ICON and its behaviour, never for
        # the vanilla scenery its class happens to carry (LiquidSupplier_C
        # brings SM_Bld_Silo_Small_01, which put tanks at every gas station).
        # This is specific to delivery points: a fuel pump, garage or parking
        # space is cloned precisely so its mesh shows up, so the flag is set
        # here rather than being a default in the injector.
        "hide_template_mesh": not cfg.get("keep_template_mesh"),
    }
    recipes = cfg.get("recipes") or cfg.get("production_recipes")
    if recipes:
        entry["production_recipes"] = _validate_recipes(key, recipes)
    # Per-point vertical nudge, in uu. Each delivery point has its own
    # placeholder mesh and those do not share a pivot height, so identical
    # editor placement lands some actors buried and others floating. Tune
    # here rather than re-authoring meshes.
    if cfg.get("z_offset"):
        entry["z_offset"] = float(cfg["z_offset"])
    # Reserved fields propagated for future mutation — see AGENTS.md
    # 'Marker / Icon Mutation (Pending)' / 'InventoryRatio (Pending)'.
    for k in ("marker_color", "icon", "output_storage_cap"):
        if k in cfg: entry[k] = cfg[k]
    # 17 Nov 2026: "inventory_share": [other delivery_points keys] -> this point's InputInventoryShare (it draws on their
    # input stock, the vanilla steel-mill pattern). Every point is a share_key target by its own key.
    # 17 Nov 2026: storage caps {cargo: N} (set-dp-storage) and demand {cargo: N} (accepted without a recipe: DemandConfigs
    # copied from "demand_from", vanilla Factory_Raven by default, then one entry per cargo via set-dp-demand)
    for k in ("storage", "demand", "demand_from"):
        if cfg.get(k): entry[k] = cfg[k]
    entry["share_key"] = key
    if cfg.get("inventory_share"):
        entry["inventory_share"] = list(cfg["inventory_share"])
    # Optional explicit WORLD placement: "world": [X, Y, Z, Yaw?]. Lets a DP
    # be dropped at coordinates read off the running game, with no editor
    # placeholder. import_meshes places these verbatim — the import offset is
    # NOT applied, because the numbers are already world-space.
    if "world" in cfg:
        entry["world"] = cfg["world"]
    # 18 Nov 2026: "beside": [other_key, dx, dy] -- placed at that point's editor marker, offset dx/dy cm (follows it)
    if "beside" in cfg:
        entry["beside"] = cfg["beside"]
    # 23 Nov 2026: "span": {"to": <editor marker key>, "width": m, "margin": m} -- the point's InteractionCube (the area a
    # vehicle must be in) stretched from its own marker to that marker (a harbour: quay + ship berth in one point)
    if "span" in cfg:
        entry["span"] = cfg["span"]
    return entry


def _validate_recipes(key: str, recipes: list) -> list:
    """Drop unknown cargo names / types from each recipe and log them.
    Loaded set may be empty if the user hasn't run import_cargo_data.py
    yet — in that case we skip validation rather than reject everything."""
    if not _VALID_CARGO_NAMES and not _VALID_CARGO_TYPES:
        return recipes
    cleaned = []
    for i, r in enumerate(recipes):
        if not isinstance(r, dict):
            cleaned.append(r); continue
        out = {k: v for k, v in r.items() if not k.startswith("_")}
        for field in ("inputs", "outputs"):
            m = out.get(field)
            if not isinstance(m, dict): continue
            # Mod-shipped cargos from `new_cargos` join the valid set so
            # recipes can reference them by new_id.
            bad = [
                n for n in m
                if n not in _VALID_CARGO_NAMES
                and n not in _NEW_CARGO_IDS
            ]
            for n in bad:
                print(f"  [delivery_points] {key} recipe[{i}].{field}: unknown cargo '{n}' — dropped", file=_sys.stderr)
                m.pop(n)
            for n in m:
                if n in _DEPRECATED_CARGO:
                    print(f"  [delivery_points] {key} recipe[{i}].{field}: '{n}' is marked "
                          f"deprecated by the game — still works, but pick a live row",
                          file=_sys.stderr)
        for field in ("input_types", "output_types"):
            v = out.get(field)
            if isinstance(v, list):
                out[field] = [t for t in v if t in _VALID_CARGO_TYPES or print(
                    f"  [delivery_points] {key} recipe[{i}].{field}: unknown type '{t}' — dropped", file=_sys.stderr)]
            elif isinstance(v, dict):
                out[field] = {t: c for t, c in v.items() if t in _VALID_CARGO_TYPES or print(
                    f"  [delivery_points] {key} recipe[{i}].{field}: unknown type '{t}' — dropped", file=_sys.stderr)}
        cleaned.append(out)
    return cleaned


def _load_delivery_points():
    if not _DP_PATH.exists(): return
    try:
        cfg = _json.loads(_DP_PATH.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"  [delivery_points.json] parse error: {e}", file=_sys.stderr); return
    # Register new_cargos ids FIRST so recipe validation accepts them when
    # the per-DP entries get expanded below.
    # A `requires` entry belongs only to the layers that can see the mod it
    # names. The builder used to ignore this -- the verifier and the economy
    # report honoured layers, the thing writing the pak did not -- so a
    # vanilla build shipped Proxy's recipes with their inputs validated away,
    # leaving producers with no input at all.
    try:
        from mods import wants as _wants
    except Exception:
        _wants = lambda e: True
    for nc in cfg.get("new_cargos") or []:
        if isinstance(nc, dict) and nc.get("new_id") and _wants(nc):
            _NEW_CARGO_IDS.add(nc["new_id"])
    for name, dp in cfg.items():
        if name.startswith("_"): continue   # skip _doc, _comment etc.
        # Top-level non-DP keys (new_cargos list, etc.) are consumed by
        # clone_bp_actors directly. Only dict values map to DP entries.
        if not isinstance(dp, dict): continue
        if not _wants(dp): continue
        if isinstance(dp.get("recipes"), list):
            dp = dict(dp)
            dp["recipes"] = [r for r in dp["recipes"] if _wants(r)]
        # Scene placeholder convention: DeliveryPoint_<key>
        REGISTRY[f"DeliveryPoint_{name}"] = _expand_dp_entry(name, dp)


_load_delivery_points()


def asset_keys() -> set[str]:
    """All registry keys — import_meshes uses this to route markers."""
    return set(REGISTRY.keys())


def template_for_class(bp_class: str) -> dict | None:
    for entry in REGISTRY.values():
        if entry["bp_class"] == bp_class:
            return entry
    return None


def _load_treasure():
    """Treasure_<Id> per item of dc_work/treasure_items/research.json (19 Nov 2026): TreasureSpawner with the item's own
    cargo row (Treasure<Id>, treasure_cargo.py); heavy items respawn slower."""
    p = Path(__file__).parent / "dc_work" / "treasure_items" / "research.json"
    if not p.is_file():
        return
    for it in _json.loads(p.read_text(encoding="utf-8"))["items"]:
        e = dict(REGISTRY["TreasureSpawner"])
        lo, hi = {"junk": (120, 300), "common": (600, 1200), "uncommon": (900, 1800), "rare": (3600, 7200), "legendary": (1800, 3600)}[it["rarity"]]   # 22 Nov 2026: by price -- a 1M jackpot must not respawn every 10 min (was 2-5 / 4-10 min light / heavy)
        e["actor_edits"] = {"fname": f"Configs.0.CargoKey=Treasure{it['id']}",
                            "float": f"Configs.0.SpawnCooltimeSecondsMin={lo},Configs.0.SpawnCooltimeSecondsMax={hi}"}
        REGISTRY[f"Treasure_{it['id']}"] = e


_load_treasure()


def _load_wreck_loot():
    """Treasure_Wreck_<pool> per pool of dc_work/seabed_v2/wreck_sites/loot_pools.json (22 Nov 2026, chance-based wreck
    loot): the game picks Configs[rand() % Num] at every spawn and reads only Configs[0]'s cooldown, so a pool is its
    cargo list with repeats as weights and one cooldown. The 20-entry template actor has a name of its own, so its
    clones' SpawnerGuids (seeded by name + clone index) can never move those of the Treasure_<Id> spawners."""
    d = Path(__file__).parent / "dc_work" / "seabed_v2" / "wreck_sites"
    if not (d / "loot_pools.json").is_file():
        return
    for key, pool in _json.loads((d / "loot_pools.json").read_text(encoding="utf-8")).items():
        e = dict(REGISTRY["TreasureSpawner"])
        e["source_umap"], e["source_actor"] = d / "WreckLootTemplate.umap", "WreckLootSpawner"
        lo, hi = pool["cooldown_s"]
        n = range(len(pool["items"]))
        e["actor_edits"] = {
            "fname": ",".join(f"Configs.{i}.CargoKey=Treasure{pool['items'][i]}" for i in n),
            "float": ",".join(f"Configs.{i}.SpawnCooltimeSeconds{m}={v}" for i in n for m, v in (("Min", lo), ("Max", hi)))}
        REGISTRY[key] = e


_load_wreck_loot()
