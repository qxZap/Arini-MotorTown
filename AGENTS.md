# Motor Town Modding Knowledge Base

Everything learned about modding Motor Town (UE5.5) via UAssetAPI JSON manipulation.

---

## Working rhythm with the user

The user is **not always at the PC**. Do not start or kill the game on your own
initiative -- killing it externally also wedges Steam (it keeps thinking the app
is running, and its client comes up signed-out).

Instead: prepare everything first, then say **"open the game"** and wait for
the reply **"started"** before reading logs. The same applies to the dedicated
server, though that one is ours to restart freely.

---

## Table of Contents

- [Toolchain](#toolchain)
- [Map Structure Overview](#map-structure-overview)
- [JSON Format: RawExport vs NormalExport](#json-format-rawexport-vs-normalexport)
- [PersistentLevel Binary Layout](#persistentlevel-binary-layout)
- [Unversioned Property Headers](#unversioned-property-headers)
- [Import System](#import-system)
- [Export System](#export-system)
- [MTDealerVehicleSpawnPoint (Dealerships)](#mtdealervehiclespawnpoint-dealerships)
- [StaticMeshActor (Map Objects)](#staticmeshactor-map-objects)
- [Other Spawn Point Types](#other-spawn-point-types)
- [Vehicle Registry](#vehicle-registry)
- [Game Asset Paths](#game-asset-paths)
- [Packing & Deployment](#packing--deployment)
- [Scripts Reference](#scripts-reference)
- [Gotchas & Lessons Learned](#gotchas--lessons-learned)

---

## Toolchain

### UAssetAPI / UAssetGUI

Converts .umap/.uasset to JSON and back.

```bash
# .umap -> .json
UAssetGUI.exe tojson Jeju_World.umap Jeju_Worldaa.json VER_UE5_5 MototTown

# .json -> .umap
UAssetGUI.exe fromjson Jeju_Worldaa.json Jeju_World.umap VER_UE5_5
```

- Dirty/unreadable serialized parts in the JSON are fine. UAssetAPI round-trips them as base64 `RawExport` data.
- `SerialSize` and `SerialOffset` can be left as 0 on new exports; UAssetAPI recalculates on `fromjson`.

### repak

Packs mod directories into `.pak` files.

```bash
repak pack .\MapChangeTest_P
```

### Local Game Asset Exports

Vehicle assets are exported to local disk at:
```
D:\MT\Output\Exports\MotorTown\Content\Cars\Models\
```

Each subfolder contains `.uasset` files with the vehicle blueprint exports. The folder name does NOT always match the asset name:

| Folder | Asset(s) | Game Path |
|--------|----------|-----------|
| `Crany/` | `Crany.uasset` | `/Game/Cars/Models/Crany/Crany` |
| `Trailer_Cotra/` | `Cotra_20_3L.uasset`, `Cotra_40_3.uasset` | `/Game/Cars/Models/Trailer_Cotra/Cotra_20_3L` |

Rule: the game path is always `/Game/Cars/Models/{folder}/{asset_name}` (without `.uasset`).

---

## Map Structure Overview

Motor Town uses **Jeju_World** as the main map. The map file is massive (~400MB JSON).

### Key Exports in Jeju_World

| Export # | ObjectName | Class | Notes |
|----------|------------|-------|-------|
| 26486 | PersistentLevel | Level (RawExport) | Contains the actor list |
| 26644 | Model_0 | Model | Referenced in PersistentLevel binary |
| 59238 | Jeju_World | World | The world object |
| 76464 | WorldSettings | WorldSettings | Referenced in PersistentLevel binary |

### Stats

- **76,469 total exports** (all RawExport)
- **10,795 imports**
- **67,424 names** in NameMap
- **~4,500 actors** registered in PersistentLevel
- **5,741 WorldPartition streaming cells** (sub-levels)
- **336 unique actor/component classes**

### Top Actor/Component Classes by Count

| Count | Class |
|-------|-------|
| 19,427 | BodySetup |
| 19,353 | SplineMeshComponent |
| 5,741 | WorldPartitionRuntimeCellDataSpatialHash |
| 2,813 | SceneComponent |
| 2,657 | StaticMeshComponent |
| 881 | MTInteractableComponent |
| 628 | StaticMeshActor |
| 478 | MotorTownRoad |
| 326 | TrashBagSpawner_01_C |
| 182 | MTDealerVehicleSpawnPoint |
| 132 | MWorldVehicleSpawnPoint |

---

## JSON Format: RawExport vs NormalExport

UAssetAPI serializes exports in two modes depending on the map:

### RawExport (Jeju_World main map)

```
"$type": "UAssetAPI.ExportTypes.RawExport, UAssetAPI"
"Data": "<base64-encoded binary>"  // unversioned property blob
```

- **All 76,469 exports** in Jeju_World are RawExport
- Properties are binary-encoded with unversioned headers (not human-readable)
- You construct raw bytes and base64-encode them
- `IsUnversioned: true` in the asset

### NormalExport (sub-level partition files)

```
"$type": "UAssetAPI.ExportTypes.NormalExport, UAssetAPI"
"Data": [ { "$type": "...PropertyData...", "Name": "...", "Value": ... }, ... ]
```

- Used by smaller sub-level files (e.g., `BPITA48KRY74AFBRZBJY6ENBZ.json`, `1M4YA9A3QFA1GU7GM0BGY8JM8.json`)
- Properties are human-readable JSON
- `conver.py` works with this format

### LevelExport (sub-levels only)

```
"$type": "UAssetAPI.ExportTypes.LevelExport, UAssetAPI"
```

Has structured fields: `Actors` (list), `URL` (object), `Model`, `ModelComponents`, etc. Only appears in sub-level files, NOT in the main Jeju_World map (which uses RawExport for PersistentLevel).

### Important Implication

**`conver.py` (NormalExport) works for sub-level partition files. `convert2.py` (RawExport) works for the main Jeju_World map.** They are NOT interchangeable.

---

## PersistentLevel Binary Layout

The PersistentLevel export in Jeju_World is a RawExport. Its binary Data has this structure:

```
[0:10]          Unversioned property header (5 fragments, 2 bytes each)
[10:923]        Serialized ULevel properties
[923:927]       int32 actor_count (e.g., 4502)
[927:927+N*4]   Actor list: N x int32 export indices (1-based)
[after actors]  URL FString: int32(7) + "unreal\0" (protocol)
                  + int32(0) (host, empty)
                  + int32(20) + "/Game/Maps/MainMenu\0" (map)
                  + int32(0) (portal, empty)
                  + int32(0) (op count)
                  + int32(7777) (port)
                  + int32(1) (valid)
[after URL]     int32 Model_0 export ref (26679)
                int32(1)
                int32 ModelComponent ref (26709)
                int32 WorldSettings ref (22244 -> Jeju_World_C_0)
                96 bytes zero padding
```

### Finding the Actor Count Programmatically

The count offset can vary. To find it:
1. Locate the URL marker: `struct.pack("<i", 7) + b"unreal\x00"`
2. Scan backwards from URL for an int32 `N` where `probe_offset + 4 + N*4 == url_offset`

### Patching the Actor List (CRITICAL)

To add actors you MUST do BOTH:
1. Add actor export numbers to `CreateBeforeSerializationDependencies` (JSON field)
2. **Increment the int32 actor count** AND insert int32 entries before the URL marker in the binary `Data`

If you insert entries without incrementing the count, the engine reads the old count, stops short, then tries to parse actor data as the URL string length -> **instant crash**.

---

## Unversioned Property Headers

When `IsUnversioned: true`, properties are serialized with compact binary headers instead of names. Each header is a sequence of 2-byte "fragments":

```
uint16 fragment:
  bits [0:6]   = skip count (property indices to skip)
  bit  [7]     = has defaults bitmap
  bit  [8]     = is last fragment
  bits [9:15]  = value count - 1
```

Different property sets produce different headers. The same class can have multiple header variants depending on which properties have non-default values.

### MTDealerVehicleSpawnPoint Headers

- Most common (144/182): `0002020203023903` (VehicleClass, EditorVisualVehicleClass, SceneComponent, RootComponent)
- 24 unique header variants across 182 exports
- Some set additional properties (dashboard, etc.)

### RootScene (SceneComponent) Header

- Standard: `0505` (RelativeLocation, RelativeRotation)
- 2 bytes, always the same for basic position+rotation

---

## Import System

Imports are negative 1-based indices (import at array index 0 = reference `-1`).

### Import Structure

```json
{
    "$type": "UAssetAPI.Import, UAssetAPI",
    "ObjectName": "MTDealerVehicleSpawnPoint",
    "OuterIndex": -7353,
    "ClassPackage": "/Script/CoreUObject",
    "ClassName": "Class",
    "PackageName": null,
    "bImportOptional": false
}
```

### Import Hierarchy for Dealerships

```
-7353: /Script/MotorTown                    (Package, outer=0)
-1512:   MTDealerVehicleSpawnPoint          (Class, outer=-7353)
-3196:   Default__MTDealerVehicleSpawnPoint  (outer=-7353, ClassPackage=/Script/MotorTown)

-7348: /Script/Engine                       (Package, outer=0)
-1473:   SceneComponent                     (Class, outer=-7348)
-8493:   RootScene                          (SceneComponent, outer=-3196, ClassPackage=/Script/Engine)

Vehicle (example: Cotra_20_3L):
-6513: /Game/Cars/Models/Trailer_Cotra/Cotra_20_3L  (Package, outer=0)
-640:    Cotra_20_3L_C                               (BlueprintGeneratedClass, outer=-6513)
```

### Script Packages Present

```
/Script/CoreUObject
/Script/Engine
/Script/Foliage
/Script/GameplayAbilities
/Script/GameplayTags
/Script/Landscape
/Script/MotorTown
/Script/NavigationSystem
/Script/Niagara
/Script/PCG
/Script/PrefabricatorRuntime
/Script/UMG
/Script/Water
```

### Adding New Imports

Use `find_or_add_import()` which:
1. Searches for an existing import with matching ObjectName + OuterIndex
2. If found, returns its negative index
3. If not found, creates a new import + adds names to NameMap

---

## Export System

Exports are 1-based positive indices (export at array index 0 = reference `1`).

### Export Fields

```json
{
    "$type": "UAssetAPI.ExportTypes.RawExport, UAssetAPI",
    "Data": "<base64>",
    "ObjectName": "MTDealerVehicleSpawnPoint_MOD_0",
    "OuterIndex": 26486,          // parent (PersistentLevel)
    "ClassIndex": -1512,          // class import (negative = import)
    "SuperIndex": 0,              // no super
    "TemplateIndex": -3196,       // template import (Default__)
    "ObjectFlags": "RF_Transactional",
    "SerialSize": 0,              // UAssetAPI recalculates
    "SerialOffset": 0,            // UAssetAPI recalculates
    "IsInheritedInstance": false,  // true for sub-objects (RootScene)
    "PackageFlags": "PKG_None",
    "bNotAlwaysLoadedForEditorGame": true,
    "Extras": "",                 // empty for RawExport
    // Dependency arrays:
    "SerializationBeforeSerializationDependencies": [],
    "CreateBeforeSerializationDependencies": [-640, 76471],
    "SerializationBeforeCreateDependencies": [-1512, -3196, -8493],
    "CreateBeforeCreateDependencies": [26486]
}
```

### Bookkeeping When Adding Exports

1. Append empty `[]` to `DependsMap` for each new export
2. Update `Generations[0].ExportCount` and `NameCount`
3. Add actor export numbers to PersistentLevel's actor list AND CBSD

---

## MTDealerVehicleSpawnPoint (Dealerships)

### Actor Export Binary Data

Header: `0002020203023903` (8 bytes)

```
[0:8]   Unversioned property header
[8:12]  VehicleClass (int32 import ref -> BlueprintGeneratedClass)
[12:16] EditorVisualVehicleClass (same value as VehicleClass)
[16:20] SceneComponent (int32 export ref -> RootScene)
[20:24] RootComponent (same value as SceneComponent)
[24:28] Zero padding
[28:]   Actor label: int32(1) + int32(strlen) + UTF-8 label + null + 16-byte random GUID + 16 zero bytes
```

Total: 28 + label overhead + 32 bytes.

### RootScene Export Binary Data

Header: `0505` (2 bytes)

```
[0:2]   Unversioned property header
[2:10]  X (float64)
[10:18] Y (float64)
[18:26] Z (float64)
[26:34] Pitch (float64)
[34:42] Yaw (float64)
[42:50] Roll (float64)
[50:58] Zero padding (8 bytes)
```

Total: always 58 bytes.

### Dependencies

**Actor:**
```
CBSD: [vehicle_class_import, rootscene_export]
SBCD: [dealer_class(-1512), default_dealer(-3196), rootscene_template(-8493)]
CBCD: [level_num(26486)]
```

**RootScene:**
```
SBCD: [scene_class(-1473), rootscene_template(-8493)]
CBCD: [actor_export_num]
```

---

## StaticMeshActor (Map Objects)

Used by `conver.py` for sub-level partition files.

### Import Chain

```
/Script/Engine (Package)
  StaticMeshActor (Class)
  Default__StaticMeshActor (template)
  StaticMeshComponent (Class)
  StaticMeshComponent0 (template, under Default__StaticMeshActor)
  StaticMesh (Class, for mesh asset refs)
```

### In Jeju_World (RawExport)

- 628 StaticMeshActor exports
- Header varies: `00020a0206022a02` etc.
- Data size: ~93 bytes
- Component is StaticMeshComponent0 with mesh reference, location, rotation, scale

### In Sub-levels (NormalExport)

Properties are structured JSON with named fields (StaticMesh, RelativeLocation, RelativeRotation, RelativeScale3D).

---

## Other Spawn Point Types

| Count | Class | Notes |
|-------|-------|-------|
| 182 | MTDealerVehicleSpawnPoint | Player-purchasable vehicles at dealers |
| 132 | MWorldVehicleSpawnPoint | World vehicles (parked cars, traffic) |
| 48 | MTSpawnVehicleListComponent | Vehicle list spawn configs |
| 326 | TrashBagSpawner_01_C | Trash bag spawn points |
| 39 | TrashBin_Spawner_01_C | Trash bin spawns |
| 19 | DeliveryVehicleSpawnPoint_C | Delivery vehicles |
| 10 | TrailerSpawner_C | Trailer spawn points |
| 9 | FireFighterVehicleSpawner_C | Fire trucks |
| 8 | PoliceVehicleSpawner_C | Police vehicles |
| 4 | BusSpawner_C | Bus spawns |
| 4 | DeliveryScooterSpawner_C | Scooter spawns |
| 3 | AmbulanceSpawner_C | Ambulance spawns |
| 3 | VehicleSpawner_C | Generic vehicle spawner |
| 1 | VulcanSpawner_C | Vulcan-specific spawner |
| 1 | MTVehicleSpawnPoint | Generic spawn point |
| 1 | MTAIVehicleSpawnSystem | AI vehicle system |
| 1 | MTAICharacterSpawnConfig | AI character config |

---

## Vehicle Registry

161 vehicle model packages in imports. Path format is fully flexible:

```
"vehicle_path": "/Game/Cars/Models/{folder}/{asset_name}"
```

The class name is always the last path segment + `_C`.

### Examples

| vehicle_path | Class | Local export folder |
|-------------|-------|---------------------|
| `/Game/Cars/Models/Crany/Crany` | `Crany_C` | `Crany/` |
| `/Game/Cars/Models/Trailer_Cotra/Cotra_20_3L` | `Cotra_20_3L_C` | `Trailer_Cotra/` |
| `/Game/Cars/Models/Trailer_Cotra/Cotra_40_3` | `Cotra_40_3_C` | `Trailer_Cotra/` |
| `/Game/Cars/Models/EnfoGT/EnfoGT` | `EnfoGT_C` | `EnfoGT/` |
| `/Game/Cars/Models/Bike/Gunthoo/Gunthoo` | `Gunthoo_C` | `Bike/Gunthoo/` |
| `/Game/Cars/Models/Atlas/Atlas_4x2_Semi` | `Atlas_4x2_Semi_C` | `Atlas/` |

Key points:
- Folder name does NOT always match asset name (e.g., `Trailer_Cotra/Cotra_20_3L`)
- Multiple assets can live in one folder (e.g., `Cotra_20_3L` and `Cotra_40_3` both in `Trailer_Cotra/`)
- Some have nested sub-paths (e.g., `Bike/Gunthoo/Gunthoo`)
- Always use the full `vehicle_path` — the `VehicleKey` shorthand only works for simple `{Key}/{Key}` cases

### Row name is not asset name — resolve through the table

A `Spawn_<Key>` / `Dealership_<Key>` placeholder names a **DataTable row**,
which is what the game calls the vehicle and what the roster lists. The row's
`VehicleClass` field names the actor to place, and for a handful of rows it is
NOT the row's own name:

| Row | Actual asset |
|-----|--------------|
| `Police_01` | `/Game/Cars/Models/Police/Police` |
| `PoliceInterceptor_01` | `/Game/Cars/Models/PoliceInterceptor1/PoliceInterceptor1` |
| `Nuke_Police` | `/Game/Cars/Models/Nuke/NukePolice` |
| `Nuke_Taxi` | `/Game/Cars/Models/Nuke/NukeTaxi` |
| `Trailer_30ft_Log_01` | `/Game/Cars/Models/Trailer_9m_Flat_01/Trailer_9m_Log_01` |

So `resolve_vehicle_path_by_key` asks the vehicle tables FIRST (mod-aware,
via `unlock_vehicles.vehicle_class_by_row`) and only falls back to a filename
scan for an asset that ships with no row. Guessing the asset from the key
places a spawner referencing a class that exists in no package: it fails
**silently**, with a clean build log and nothing in the world.

The class name likewise comes from the package's last segment, never from the
placeholder key — see `convert2.resolve_vehicle_path`.

### Hardcoded on purpose: clone templates

`bp_registry._TEMPLATES` hardcodes the vanilla classes a delivery point can be
cloned from (`farm` -> `Farm_Corn_C` / `CornFarm_2`). This is deliberate and
is not the same as a hardcoded assumption: it is a curated catalogue of vanilla
classes verified to survive cloning. Most vanilla DP classes do not —
`Container_ExportImport_C` and the `Factory_*` family have shown crashes and
persistence problems. Adding a template is a data entry once a class is proven,
and any single delivery point can bypass the list with `source_class` /
`source_actor`.

Everything else that could be hardcoded is not: the mod name lives in `.env`
as `MTMI_MOD_NAME`, and no vehicle, mesh or cargo name appears in framework code.

### Placeholder scale is discarded — so it is free for authoring

`import_meshes` reads a spawner placeholder's position, Pitch, Roll and Yaw and
throws its scale away; the placeholder mesh is never shipped either. Same for
`DeliveryPoint_*`.

That is worth telling users rather than hiding, because it turns a dead field
into a free authoring aid: stretching a spawner placeholder along X makes it an
arrow showing the vehicle's heading in the viewport, since X is Unreal's
forward axis. Nothing downstream sees the number.

If scale ever DOES become meaningful for a placeholder type, this doc and the
README section "Which way a spawned vehicle faces" both have to change, because
people will by then have scaled placeholders purely to see them.

### Editor-owned harbour and boat bays (17 Nov 2026)

Spawn_/Dealership_ placeholder assets are arrows now (`dc_work/editor/spawn_arrows.py`, +X = heading, same 1 m
footprint). Boat bays are `BoatBay_<vehicle_key>` arrows (`/Game/DC/Editor/SM_SpawnArrow`, folder BoatBays):
`import_meshes` never ships `/Game/DC/Editor/`, and `kit_cars.editor_bays()` reads them back over `HAND_BAYS`.
The harbour (`Harbour_*` actors, `dc_work/editor/harbour_place.py`) is all-or-nothing: once an `sm_*.jsonl` export
carries any `Harbour_` label, `harbour_level.py` writes an empty shard and the BoaterTown bays cell drops its own
pontoon/oil-rig meshes, so the saved level is the only source of those positions.

**Vehicle previews (18 Dec 2026):** `dc_work/editor/spawn_previews.py` (plain python, runs its editor half in ue_worker) merges
each vehicles_boats.json vehicle (hull + visible mesh components from the injector_ops, workbench `boat_components` replay,
shifted by `shift-root-children`) into `/Game/DC/Editor/Previews/SM_Preview_<key>`, origin = the vehicle actor's origin, +X
forward, red arrow on top, no collision, and re-makes each `/Game/DC/Actors/Dealership_<key>` as a copy (same name = same
key). `boatbay_previews_assign.py` (ue_exec, open editor, no save) points the BoatBay_ actors at them, scale 1. Vanilla
Spawn_ keys stay arrows (no editor mesh). `boat.hull` in vehicles_boats.json is ACTOR frame. import_meshes never copies
DC/Editor into the pak (SM_SpawnArrow used to ship, unreferenced); map.py hides BoatBay_. In a commandlet,
`spawn_actor_from_object` crashes (spawn by class), and the merge names its asset `SM_` + the base package name.

### One command from the editor to the pak (18 Nov 2026)

`build.bat --from-editor` runs `from_editor.py` first: ue.py and map.py in the open editor (Remote Execution), then
`worldmap.py build --water`, re-imports `T_WorldMap_Jeju.png` over `/Game/UI/InGame/Map/WorldMap/T_WorldMap_Jeju`
(settings kept, Clamp + linear forced, only that asset saved), and cooks just that package into the editor's cooked
output. sync_cooked [5e0] then ships it and worldmap_align [5e1] cuts the same PNG into the 0.7.20 tiles. The level is
never saved. map.py's FIRST capture in a fresh editor is black (the painted-sea material compiles on first use), so
from_editor captures again once when worldmap reports no painted sea.

### The ocean's waves stop at its WaterZone (18 Nov 2026)

Jeju_World's ocean draws waves only inside the WaterZone labelled `WaterZone` (export 60711, `ZoneExtent` 1.6M x 2.2M cm,
centred on its WaterMesh at (-170000, 760000)); beyond it the WaterMesh's flat far-distance mesh (`FarDistanceMeshExtent`
4,000,000) takes over, which in game reads as "flat water outside the map". The ocean body carries the same box three more
times: `OceanExtents`, `CollisionExtents` and `OceanCollisionBoxComponent_1.BoxExtent`. `MTBPInjector water-zone` lists
every zone and, with `--label WaterZone --extent X,Y --ocean 1`, sets all four; build.bat applies `MTMI_OCEAN_EXTENT`
(default 6,000,000 since 18 Nov: 4.4M still showed the flat plane past the map edge; 0 = vanilla) to the source map before inject-static. A load crash the same morning was first
blamed on it and was NOT it: the vanilla zone crashed identically. The cause was a share loop, see "InputInventoryShare
must never loop" below.

**Performance (18 Nov 2026):** the water quadtree spans the whole zone, so a 60 km zone tanked the frame rate. UE 5.5's
`bEnableLocalOnlyTessellation` + `LocalTessellationExtent` (both on MT's WaterZone) build it in a window that follows the
view; `water-zone --local-tess X,Y,Z` sets them and build.bat applies `MTMI_OCEAN_LOCAL_TESS` (default 8 km since 18 Nov, see below;
0 = off). Beyond the window the flat far mesh shows, so the window trades wave range against cost. In game (18 Nov) a 2 km window was too small: UE puts the far mesh at `SurfaceBaseHeight - MaxWaveHeight`
(WaterQuadTreeBuilder.cpp, "just below the ocean level"), so it reads as a lower flat sheet right past the window, and the
window only re-centres once the view leaves it, so its edges show as holes. Local mode expects each water body to have a
static-mesh fallback (`bEnableWaterBodyStaticMesh`) for the area between window and far mesh; Jeju's ocean has none.
Default is now 8 km (800000).

**The cooked water info mesh (18 Nov 2026):** widening ZoneExtent/OceanExtents is not enough. The ocean writes its height
into the water info texture through `WaterInfoMeshComponent` + `DilatedWaterInfoMeshComponent` (class
`WaterBodyInfoMeshComponent`), whose static mesh is COOKED to vanilla's 1.6M x 2.2M box (X -970k..630k). Outside it the
waves have no water: holes, then the far mesh (the "lower water"; West Fishing Grounds at X -1.32M looked airborne, the
Harbor Depot at -944k was fine). Scaling the info meshes does NOTHING: `AWaterBody` re-attaches them with
`SnapToTargetIncludingScale` on load (WaterBodyActor.cpp), which wipes their relative scale. `water-zone --ocean` therefore
scales the `WaterBodyOceanComponent` itself (the engine divides OceanExtents/collision by component scale) and divides the
child `OceanCollisionBoxComponent_1.BoxExtent` back to world size. Untested in game.

### InputInventoryShare must never loop (18 Nov 2026)

Each harbour quay and its `_Loading` point named EACH OTHER in `inventory_share`, so cargo could flow both ways. Every world
load then died ~45 s in with `EXCEPTION_STACK_OVERFLOW`, ~95 frames of one recursive game function and no plugin frame: the
game follows the share to the named point's stock, and a loop never ends. Harbours are now three points in a chain:
quay <- `_Loading` <- `_Unload` (the `_Unload` sits `beside` its quay, 8 m off). `maritime_ports.py` refuses to write any
loop. Two-way flow needs a third point, never a back-link.

**23 Nov 2026: one point per harbour, no share.** A share is one-way (a point draws on the INPUT stock of the points it
lists, the vanilla steel mill lists its drops), so two points cannot carry two-way flow without the loop above. Each
harbour is now ONE point, the quay's key, accepting and offering (X -> X) every lane cargo, used by trucks and ships alike.
Its reach is the **InteractionCube** child -- the area a vehicle has to be in (a 1 m cube mesh; Warehouse/Farm_Base scale
1.5, vanilla GarbageDumpSite scales it per instance, the VehicleBuyer sell spot too). `"span": {"to": "<Port>_Loading",
"width", "margin"}` in delivery_points.json -> import_meshes.span_box() stretches it from the quay marker to the berth
marker at build time -> clone_bp_actors -> CloneBatch `interaction_box` (RelativeLocation/Rotation/Scale3D on the clone's
InteractionCube). The `_Loading` markers stay in the level as berth markers and place nothing. Untested in game.

### Injecting a class the game never places: cook one and diff it

`LocalFogVolume` cost two days and two world-load crashes because we built the
actor from first principles instead of comparing it with a real one. The
moment one was placed in the editor project and cooked, the diff found both
bugs in twenty minutes.

Two things an injected actor needs that are easy to miss, because they are not
properties and nothing warns when they are absent:

**An archetype.** `TemplateIndex` must point at the class CDO, and a component's
at the CDO's subobject — `ExponentialHeightFog_1` is `TemplateIndex=-1729`
(`Default__ExponentialHeightFog`) with `HeightFogComponent0` at `-1730`. At 0,
UE has nothing to construct from and the actor silently does nothing.

**Export metadata.** Every actor export in a cooked level carries a trailing
blob: count, label, FGuid, padding. With `ExtrasLen=0` the loader reads the
FOLLOWING export's bytes as this actor's metadata, which is a world-load crash
rather than a missing actor. `MakeActorExtras` emits the right layout.
Components carry 4 zero bytes. Set `bNotAlwaysLoadedForEditorGame` too, and
mark an inherited component `IsInheritedInstance`.

So: place the class in the editor level, cook, `inspect-export` and
`inspect-imports` the result, and match every field — class and template
indices, object flags, `CBCD/CBSD/SBCD/SBSD` counts, `ExtrasLen`. Guessing at
any of them is how you get an actor that loads and does nothing, or a crash.

Two things a cloned template drags along, both handled by the framework rather
than per point:

**Its scenery.** `LiquidSupplier_C` carries `SM_Bld_Silo_Small_01`, so every
gas station cloned from it grew a set of tanks. Skipping the cloned child
export does NOT help — these are BP construction-script components
(`CreationMethod`, `UCSSerializationIndex` on the export), so UE rebuilds them
from the class at spawn whether or not the level carries an override. The only
lever is a per-instance override, and the one that works is nulling
`StaticMesh`: `UStaticMeshComponent::GetBodySetup()` reads through the mesh, so
no mesh means no geometry AND no collision, with no dependence on
`FBodyInstance` profile fixup running in a cooked build. Opt out per point with
`"keep_template_mesh": true`.

**"Is a StaticMeshComponent" is not "is scenery".** `InteractionCube` — the
volume the entire delivery point is interacted through — is a
`StaticMeshComponent` too, sharing the silo's class index exactly
(`ClassIndex=-1497` on both in Jeju_World). A first cut that matched on class
alone hid the interaction volume on all 33 points and turned each one into a
solid invisible block that could not be walked up to or driven through:
`bVisible=false` took, `BodyInstance.CollisionProfileName=NoCollision` did not.
Match on the `SM_` asset-naming convention instead. A component that fails the
match stays visible, which is the safe direction to fail in — a stray visible
mesh is a complaint, a broken interaction volume is a dead delivery point.

The same cut also fired on fuel pumps, garages and parking spaces, which are
cloned precisely so their meshes show up. Scenery-hiding is therefore opt-in
per clone job (`hide_template_mesh`), set by `bp_registry` for delivery points
only — never a default in the injector.

**Its name.** There is no single name property. Unversioned serialization only
writes values that differ from the class default, so which one a vanilla
instance carries depends on the class: `CornFarm_2` has `MissionPointName` and
`PointName`, `Warehouse_Ranch` has only `PointName`, `LogSupply_2` has only
`MissionPointName`. Patching `PointName` and logging a warning for the rest is
what left LogSupply clones displaying their vanilla Jeju names. `CloneBatch`
now patches whichever are present and synthesizes `PointName` when it is
absent. Do not add a name property to a template's shopping list — the general
rule is that a label is the framework's job, not the template's.

---

## Game Asset Paths

### Categories by Import Count

| Category | Count | Example |
|----------|-------|---------|
| Objects | 253 | `/Game/Objects/Fuel/FuelPump_01A` |
| Models | 245 | `/Game/Models/PolygonAncientEmpire/Meshes/...` |
| Cars | 171 | `/Game/Cars/Models/EnfoGT/EnfoGT` |
| Env | 98 | `/Game/Env/Blueprints/Bridge_Support_01` |
| Road | 86 | `/Game/Road/Crossroad_3Way_01_TypeA` |
| Maps | 32 | `/Game/Maps/Jeju/...` |
| Characters | 29 | `/Game/Characters/MTAICharacter` |
| PolygonNature | 25 | `/Game/PolygonNature/Materials/...` |
| AssetsvilleTown | 11 | `/Game/AssetsvilleTown/Materials/MI_Leaf_01` |
| DataLayers | 10 | `/Game/DataLayers/Jeju_World_WP/...` |
| DataAsset | 9 | `/Game/DataAsset/StringTables/BusRoute` |

### Mesh Path Format

For `conver.py` (StaticMesh):
```
/Game/PolygonTown/Meshes/Buildings/SM_Bld_Church_01.SM_Bld_Church_01
^--- package path ---^                               ^--- export name --^
```

For `convert2.py` (vehicle BlueprintGeneratedClass):
```
/Game/Cars/Models/Trailer_Cotra/Cotra_20_3L  ->  Cotra_20_3L_C
^--- full package path (vehicle_path) ---^        ^--- class name --^
```

---

## Packing & Deployment

### Directory Structure

```
MapChangeTest_P/
  MotorTown/
    Content/
      Maps/
        Jeju/
          Jeju_World/
            _Generated_/
              BPITA48KRY74AFBRZBJY6ENBZ.umap   (sub-level)
              BPITA48KRY74AFBRZBJY6ENBZ.uexp
```

### Pipeline

1. Convert JSON to .umap: `UAssetGUI.exe fromjson <input.json> <output.umap> VER_UE5_5`
2. Place .umap + .uexp in the correct directory structure
3. Pack: `repak pack .\MapChangeTest_P`
4. Copy .pak to game: `D:\SteamLibrary\steamapps\common\Motor Town\MotorTown\Content\Paks`

### Batch Scripts

- **modp.bat** `<MODNAME>`: Cleans .bak files, runs repak, copies .pak to game directory
- **plm.bat**: Runs conver.py pipeline for the sub-level partition file

---

## Scripts Reference

### conver.py

Injects **StaticMeshActor** instances into sub-level partition files (NormalExport/LevelExport format). Creates actor + StaticMeshComponent0 export pairs with structured JSON properties.

Input: `map_modifications.json` with `assets` groups containing mesh paths + transforms.

### convert2.py

Injects actors into the main Jeju_World map (RawExport format). Supports:
- **MTDealerVehicleSpawnPoint** — vehicle dealership spawners
- **StaticMeshActor** — static mesh props with optional scale
- **Blueprint actors** — generic BP actor spawning (e.g. parking spots)

Also auto-copies missing mesh assets from cooked content to the mod pak.

Input: `map_work_changes.json`:

```json
{
    "dealerships": { ... },
    "static_meshes": { ... },
    "blueprint_actors": { ... }
}
```

### import_meshes.py

Imports meshes from `static_meshes.json` (exported by `ue.py`) into `map_work_changes.json`. Applies coordinate offsets. Converts `Parking1` meshes to `blueprint_actors` entries. Copies missing assets from cooked content to mod pak. Rounds coordinates to avoid float precision artifacts.

### ue.py

Runs inside Unreal Editor. Exports all StaticMeshActors and foliage instances (from HISM components) to `static_meshes.json` with full transforms including scale.

### build.bat

The single entry point. Reads `.env`, validates config, then runs the
6-step pipeline: MTBPInjector build → clean → import_meshes → convert2 →
UAssetGUI fromjson → clone_bp_actors → modp.bat (pack + deploy). Has
`--skip-<stage>` / `--only-<stage>` flags for partial re-runs (these
replaced the old standalone `cell_test.bat` / `build_and_deploy.bat`).

---

## Gotchas & Lessons Learned

### 1. RawExport vs NormalExport Mismatch = Crash

`conver.py` creates `NormalExport` with JSON property arrays. This only works for sub-level files that already use NormalExport. The main Jeju_World uses RawExport exclusively. Injecting NormalExport into a RawExport-only map will fail.

### 2. Actor Count in PersistentLevel Binary MUST Be Updated

The PersistentLevel binary has an int32 actor count before the actor list. If you insert actor entries without incrementing this count, the engine reads past the list boundary and crashes trying to parse actor indices as URL data.

### 3. Both CBSD and Binary Actor List Must Be Patched

Actors must appear in BOTH:
- `CreateBeforeSerializationDependencies` (JSON field, used for dependency resolution)
- The binary actor list in `Data` (used by ULevel deserialization)

### 4. Binary Headers Are Position-Dependent

Unversioned property headers encode WHICH properties are set by index. The same class with different properties set will have different binary headers. Clone headers from existing exports of the same class with the same property set.

### 5. Dirty JSON Round-Trips Fine

UAssetAPI preserves unresolved/dirty serialized data as base64 blobs. You don't need clean, fully-mapped JSON to produce a working .umap. The engine reads the binary regardless.

### 6. SerialSize/SerialOffset Are Auto-Calculated

Leave them as 0 on new exports. UAssetAPI recalculates correct values during `fromjson`.

### 7. NameMap Must Include FName Bases

UAssetAPI splits names like `Foo_123` into base `Foo` + number `123`. Both the full name AND the base must be in NameMap, or lookups fail.

### 8. Import OuterIndex Matters

Two imports with the same ObjectName but different OuterIndex are different imports. When searching for existing imports, always match both ObjectName and OuterIndex.

### 9. Sub-level Files Use LevelExport with Actors Array

Sub-level partition files (like `BPITA48KRY74AFBRZBJY6ENBZ.json`) have `LevelExport` with a structured `Actors` list. Adding actors to these files just means appending to that list. No binary patching needed.

### 10. Vehicle Paths Are Fully Variable

Folder name != asset name. Multiple assets per folder. Sub-paths exist. Always use the explicit `vehicle_path` field with the full `/Game/Cars/Models/...` path rather than assuming any naming convention.

### 11. NormalExport in RawExport .umap = Crash or Memory Leak

UAssetAPI cannot serialize NormalExport properties into unversioned binary for the main .umap. It works in standalone .uasset files (like actorTemplate.json, Goliath4_Actor.json) but NOT when injected into the all-RawExport Jeju_World.umap. Always use RawExport with manually constructed binary.

### 12. Scale Uses Tail Fragment num=4 Instead of num=3

The SMC no-scale header ends with `0x056E` (tail frag num=3). With scale: `0x076E` (num=4). Scale data (3 doubles) goes as the first element of the tail frag, before the tail zeros. Total: 120 bytes vs 96 bytes. The tail skip stays at 110 because the cursor position before the tail hasn't changed.

### 13. Blueprint Actors Have Embedded Cross-References

Blueprint actor components (like ChildActor, InteractionCube) contain hardcoded export indices inside their binary Data blobs pointing to sibling components. Cloning these binaries without patching EVERY internal ref causes access violations. The parking system (ParkingSpace_Middle_01_C, Interaction_PublicParkingSpac_C) is particularly complex with 5+ interconnected components.

### 14. ChildActor CBSD Must Reference Parent Actor, Not Siblings

ChildActorComponent's CBSD should point to the parent actor export, not to sibling components like Root. Pointing to a sibling creates a circular dependency → EXCEPTION_STACK_OVERFLOW.

### 15. Game Updates Invalidate Extracted JSON

When the game updates, the .umap binary changes. The extracted `Jeju_Worldaa.json` must be re-extracted from the updated game files. Using stale JSON with updated .ubulk/.uexp files causes crashes.

### 16. Float Precision in Python JSON

Python float addition creates artifacts like `-91700.17000000001`. Use `round(value, 4)` when writing coordinates to JSON to keep them clean.

### 17. Asset Path Dot Suffix Must Be Stripped

UE asset references use `Package/Path.ExportName` format. The `.ExportName` suffix must be stripped in `resolve_mesh_path()` to get the package path. Otherwise UAssetAPI creates phantom imports with the wrong path.

---

## BP Actor Injection (Settled Approach)

After many failed paths (hand-crafted NormalExport parking in the main map,
hand-crafted BP children with wrong `Extras` sizes, sub-level registration),
the reliable strategy is **cloning a vanilla in-game instance** into a
WorldPartition cell.

### Why hand-crafted BP actors don't spawn

- BP-class-instance NormalExports require an exact 5-field SCS-component
  pattern per subobject class (`BodyInstance`, `AttachParent`,
  `UCSSerializationIndex`, `bNetAddressable`, `CreationMethod` encoded as
  `ByteProperty` with value `SimpleConstructionScript=1`), plus class-
  specific extras:
  - Root-style `RF_Transactional | RF_DefaultSubObject, Inherited=True`,
    2 props, 4-byte Extras
  - SCS component `RF_NoFlags, Inherited=False`, 4 props, 4-byte Extras
  - SCS primitive (StaticMeshComponent-like) 4 props, **16-byte Extras**
    `00×8 01 00 00 00 00×4`
- Main-map BP injection into `PersistentLevel.Actors` doesn't spawn at
  runtime for cooked WP maps. Vanilla BP instances that *are* in
  `PersistentLevel.Actors` are editor placeholders; the engine runs the
  game from the partitioned cells.
- The only thing in the main map's `PersistentLevel.Actors` path that
  reliably spawns at runtime is native `StaticMeshActor` content.

### Working path: cross-cell clone

`MTBPInjector clone-cross-cell`:
1. Load a source `.umap` that has a working vanilla instance.
2. Find the actor + its direct children (`OuterIndex == srcActorNum`).
3. Deep-clone actor + children, remapping every `FPackageIndex`:
   src-actor → new-actor, src-children → new-children, src-imports →
   dst-imports (adding new imports as needed), and `PersistentLevel` →
   dst-`PersistentLevel`.
4. Overwrite `RelativeLocation` / `RelativeRotation` on the root child.
5. Regenerate the `FGuid` inside the actor's `Extras` (otherwise WP
   dedupes against the original).
6. Append the new actor to the destination's `PersistentLevel.Actors` via
   `PatchActorsInBytes` (binary patch of the count + list, preserving WP
   `Extras`).

Source actor's import chain (`/Game/.../SomeClass.SomeClass_C` → package
→ package root) has to be transplanted. `CloneCrossCell`'s `RemapImport`
walks the outer chain recursively, dedupes against existing dst-imports,
and adds missing ones.

### WP cell runtime hash (new-cell creation)

`Jeju_World.umap` holds the runtime partition data:

```
WorldPartition_0 (class UWorldPartition)
  └─ RuntimeHash → WorldPartitionRuntimeSpatialHash_0
      └─ StreamingGrids [SpatialHashStreamingGrid × 2]
          MainGrid:   CellSize=12800, 11 GridLevels
          Landscape:  CellSize=51200,  9 GridLevels
          Each GridLevel:
            LayerCells [SpatialHashStreamingGridLayerCell × N]
              Each LayerCell: GridCells → [ObjectProperty → cell export]
            LayerCellsMapping Map<Int64, Int32>  (grid key → LayerCells idx)
```

Each vanilla cell is expressed in Jeju_World via 3 linked exports:
- **WorldPartitionRuntimeLevelStreamingCell** (the cell) — child of
  `WorldPartitionRuntimeSpatialHash_0`. Props: `LevelStreaming` (→ cell
  streaming actor), `CellGuid`, `RuntimeCellData` (→ spatial info).
- **WorldPartitionRuntimeCellDataSpatialHash** — Props: `Position`
  (FVector = cell center), `Extent` (half-width), `ContentBounds`,
  `GridName` (FName), `HierarchicalLevel` (int). Extras contains a
  `Jeju_World_MainGrid_Lx_Xx_Yy` C-string.
- **WorldPartitionLevelStreaming_\<cellname\>** — Props: `StreamingCell`
  (weak back-ref), `OuterWorldPartition`, `WorldAsset` (soft ref to the
  cell's `.umap`), `PackageNameToLoad` = `/Game/Maps/Jeju/Jeju_World/_Generated_/<cellname>`.

Plus the companion `_Generated_/<cellname>.umap` file holds the actor
content that streams in.

### `LayerCellsMapping` key packing (MainGrid level 0 / L-1)

Empirically decoded:
```
key = (gridX + 524_800) + gridY * 1024
where gridX = floor(pos.X / 12800), gridY = floor(pos.Y / 12800)
```

(Derived by cross-referencing a sample of Map entries against the pointed
cell's `RuntimeCellData.Position`. Verified across positive/negative X
and Y. See `MTBPInjector decode-layer-keys`.)

### `MTBPInjector register-new-cell`

One-shot command that creates a cell at arbitrary coords:
1. Clones the 3 registration exports from a template vanilla cell (we use
   `0W5HFJERQNYIKT4TIFEZBU4PD` — small L-1 MainGrid cell with minimal
   content, ext=6400).
2. Updates the clone's `Position`, `Extent`, `GridName`, `HierarchicalLevel`
   to the new target; re-links cross-refs; regenerates `CellGuid`.
3. Updates `PackageNameToLoad` / Extras on the LevelStreaming clone so WP
   loads our new `.umap` instead of the template's.
4. Appends a new `LayerCell` to
   `StreamingGrids[grid].GridLevels[idx].LayerCells` and inserts a
   `LayerCellsMapping` entry with the decoded packed key.
5. Copies the template cell content file to `<new-name>.umap` under the
   mod `_Generated_/` dir so WP has something to stream.

`clone_bp_actors.py` calls this automatically when an entry's coords land
outside any useful (hierarchical level ≤ 2) vanilla cell. L10 / Landscape
catch-all cells (center 0,0 ext 6.5M) are deliberately rejected as
candidates — they don't spawn runtime BP actors we inject into them.

Multiple BP actors on the same 12800-unit grid tile share one created
cell. `clone_bp_actors.py` keys by `(floor(X/12800), floor(Y/12800))` and
reuses an already-registered MOD cell instead of registering again.

---

## BP Registry Convention (`bp_registry.py`)

Single source of truth — `REGISTRY` dict in `bp_registry.py`:

```python
"ParkingLarge": {
    "bp_path":      "/Game/Objects/ParkingSpace/ParkingSpace_Large_01",
    "bp_class":     "ParkingSpace_Large_01_C",
    "source_umap":  CELLS_DIR / "0MYO9WO9JBZ10BIDLXVFRXAOG.umap",
    "source_actor": "ParkingSpace_Large_01_UAID_2CF05D790A1CFFDB01_1915517403",
    "preload_bp":   ".../Interaction_ParkingSpace_Large.uasset",
}
```

- `import_meshes.py` uses registry keys to split rows into
  `blueprint_actors` vs `static_meshes`.
- `clone_bp_actors.py` looks up `bp_class` in the registry to find the
  source umap + actor to clone.
- Users add a new type by adding one entry and dropping a placeholder
  under `/Game/DC/Actors/<asset_key>` in their editor scene.

### Picking a source actor

For the source to clone reliably, pick an instance whose direct children
(`OuterIndex == actor`) actually include the actor's root / components.
Some BP classes only exist wrapped inside a `ChildActorComponent`
(e.g. `Interaction_PublicParkingSpac_C`). Those can't be cloned standalone
— register the wrapper class (`ParkingSpace_Small_02_C` etc.) instead.

## Persistent-Level vs WP-Cell BP Injection

Heavy BPs (delivery points, factories, gas stations) **crash** when cloned
into a WP cell — the cell-streaming path validates package imports and
runtime state more strictly than persistent-level load. Symptom: "corrupt
data" or memory leak on player approach.

The same actors clone cleanly when injected into `Jeju_World.umap`'s
**persistent level** (which is where the vanilla instances live). Same
load context as the originals → full subsystem init, mission-system
discovery, no streaming gap.

`bp_registry` flag `inject_into_main: True` routes the entry through
that path. CloneBatch uses `dst-cell = Jeju_World.umap` directly.

### Required differences from cell injection

1. **Synthesize actor-metadata Extras** (the `count + strlen + label +
   FGuid + pad` blob). Vanilla persistent-level actors carry it; WP cell
   actors leave Extras empty and use the level body's metadata table.
   Without it, MT's mission/save subsystems can't key the actor.

2. **Disable recursive ObjectProperty closure** for these clones. Heavy
   BPs reference sibling actors (Factory_Concrete's
   `InputInventoryShare`) — recursing duplicates them as new actors
   that conflict with the originals. Instead let `RemapIdx` pass refs
   through unchanged (src and dst are the same package, indices stay
   valid).

3. **Auto-slot reservation across the batch.** When multiple
   main-injected entries need an empty `Actors[]` slot, the picker must
   exclude slots already reserved by earlier entries in this batch
   (replace ops fire at end). Otherwise all entries grab the first null
   slot and only the last write survives.

### Discovered delivery-point archetypes

- **Standalone (no chaining):** `Farm_*_C` classes have no
  `InputInventoryShare`. Each placed instance is its own
  pickup-and-drop loop.
- **Two-way:** `Container_ExportImport_C` (`ContainerDropper` instances).
  Both pickup and drop without external dependencies.
- **Chained:** `Factory_*_C` reference sibling delivery points as
  inputs — cloning one with pass-through enabled makes the new spot a
  satellite of the original factory rather than a new endpoint.

### MT-doesn't-honor-instance-overrides

`ProductionConfigs` (the recipe table on every `MTDeliveryPoint`) is
read **only from the BP CDO**. Adding a `ProductionConfigs`
ArrayPropertyData to the cloned actor instance has no effect. To
customize a recipe (input cargo, output cargo, speed multiplier,
production time) the only path is a NEW BP CLASS:

1. Byte-copy the source `.uasset` + `.uexp` to a new same-length name
   in the mod folder.
2. Byte-replace the class name string everywhere in both files. UAsset
   layout is preserved as long as the new name has the same length
   (`Farm_Corn` → `ModFarmTr` works; `ComonDrop` → `ModDrop_1` works).
3. Mutate the new BP's `Default__<class>_C` `ProductionConfigs` array
   via UAssetAPI (load, edit struct values, save).
4. Register a `target_bp_path` / `target_bp_class` override in
   `bp_registry`. CloneBatch then rewrites the cloned actor's
   `ClassIndex` and `TemplateIndex` to point at the new mod-shipped
   class instead of the source's class.

`MTProductionConfig` struct fields (from `Farm_Corn` / `Factory_*` CDO):

| Field                           | Type                            |
|---------------------------------|---------------------------------|
| `InputCargos`                   | Map<Name, Int> (cargo → count)  |
| `InputCargoTypes`               | Map<Enum (EDeliveryCargoType), Int> |
| `InputCargoGameplayTagQuery`    | Struct GameplayTagQuery         |
| `OutputCargos`                  | Map<Name, Int>                  |
| `OutputCargoTypes`              | Map<Enum, Int>                  |
| `OutputCargoRowGameplayTagQuery`| Struct GameplayTagQuery         |
| `bStoreInputCargo`              | Bool                            |
| `ProductionTimeSeconds`         | Float (seconds)                 |
| `ProductionSpeedMultiplierZoneCoeffs` | (zone-based)             |
| `ProductionSpeedMultiplier`     | Float (1.0 = baseline)          |
| `LocalFoodSupply`               | (population-related)            |
| `bHidden`                       | Bool                            |

### Display-name strings

Vanilla delivery points read `PointName` from a StringTable (e.g.
`/Game/DataAsset/StringTables/Delivery`). The MoreTuning mod's
convention works here too: use `MTTextByTexts` with variant `None` and
the literal string as the name — bypasses the table lookup entirely.
Useful when adding a custom-named cloned delivery point without
patching the central string table asset.

## Pak Load Order Gotcha

> **Superseded (2026-09-10):** the patch index decides first, then the filename. Subfolders of `Paks/` mount too. See "DEFINITIVE: Vehicle Slots, Winches and Utility Mounts" below.

UE loads `_P.pak` files in alphabetical order; later names shadow
earlier ones for any file path they both contain. `MapChangeTest_P`
sorts before `Racetrack_P`, so if both modify
`MotorTown/Content/Maps/Jeju/Jeju_World.umap`, Racetrack's version
wins and our changes look like they didn't apply.

Diagnose with `repak list <pak> | grep Jeju_World` on each installed
pak. Resolve by renaming our pak to sort last (e.g. `ZMapChange_P`)
or removing the conflicting pak.

## Vanilla-Cell Injection: Per-Actor Metadata Blob Mismatch

`ReplaceActorSlotInLevel` only swaps the `FPackageIndex` in the
`Actors` array. The level body also has a separate **per-actor
metadata blob** (one entry per slot, containing GUID + package name).
Vanilla cells fill this blob with metadata describing each real actor;
our template L-1 cells have placeholder/empty metadata that UE
tolerates being wrong.

When you replace a slot in a **vanilla** cell, the blob still
describes the OLD actor → UE's integrity check trips → "corrupt data"
crash. Workaround: `force_new_cell: True` in registry skips the
vanilla-cell route and always registers a fresh mod cell at the
target coords. Real fix would parse and patch the metadata blob
(deferred — adds complexity for marginal gain).

## Registry Lookup by `asset_key`, Not `blueprint_class`

When two `bp_registry` entries share the same `blueprint_class`
(e.g. `FarmCorn` and `FarmTransformer` both clone `Farm_Corn_C`),
class-based lookup is ambiguous and silently picks the first match.
`import_meshes.py` carries the placeholder's `asset_key` through to
`map_work_changes.json`'s `blueprint_actors` entries; `clone_bp_actors`
prefers `REGISTRY[asset_key]` over `template_for_class`.

## Cargo Catalog (`/Game/DataAsset/Cargos.uasset`)

Single `DataTableExport` named **Cargos** with 91 rows. Each row's `Name`
is the cargo identifier referenced by name from delivery-point recipes
(`MTProductionConfig.InputCargos` / `OutputCargos` keys), cargo orders,
mission scripts, etc. Adding a custom delivery point uses these names
verbatim (e.g. `"Transformer_50MVA"`, `"CrudeOil"`, `"CornPallet"`).

### Row schema (per cargo)

| Field                                  | Type      | Notes                                                        |
|----------------------------------------|-----------|--------------------------------------------------------------|
| `bDepcreated`                          | Bool      | `true` excludes from spawning. (sic, MT typo)                |
| `Name`                                 | Text      | In-game display label (string-table or inline `MTTextByTexts` variant=None). |
| `Name2`                                | Struct    | Secondary label, often empty.                                |
| `CargoType`                            | Enum      | `EDeliveryCargoType`. See distribution below.                |
| `CargoSpaceTypes`                      | Array     | Which cargo bays accept this cargo.                          |
| `VolumeSize`                           | Float     | Used for capacity packing.                                   |
| `WeightRange`                          | Struct    | Min/max weight for spawn variance.                           |
| `bAllowStacking`                       | Bool      |                                                              |
| `bUseDamage`                           | Bool      | Damage tracked & affects payout.                             |
| `Fragile`                              | Float     | Damage multiplier when handled rough.                        |
| `SpawnProbability`                     | Int       | Weight in random pickup generation.                          |
| `NumCargoMin` / `NumCargoMax`          | Int       | Pickup batch size range.                                     |
| `PaymentPer1Km`                        | Float     | Base $/km.                                                   |
| `PaymentPer1KmMultiplierByMaxWeight`   | Float     | Heavy cargo bonus.                                           |
| `PaymentSqrtRatio`                     | Float     | Diminishing-returns curve on volume/distance.                |
| `PaymentSqrtRatioMinCapcity`           | Int       |                                                              |
| `BasePayment`                          | Int64     | Floor payout regardless of distance.                         |
| `ExportPrice` / `ImportPrice`          | Int       | Container Export/Import economy.                             |
| `MaxDamagePaymentMultiplier`           | Float     | Cap on damage penalty.                                       |
| `DamageBonusMultiplier`                | Float     |                                                              |
| `ManualLoadingPayment`                 | Int64     | Bonus for hand-loaded cargo.                                 |
| `ActorClass`                           | Object    | Spawned BP class for the physical cargo (RawExport instance).|
| `DumpCargoSurfaceMesh` / `Material`    | Object    | Visual when poured/dumped (sand, gravel etc.).               |
| `DumpPileActorClass`                   | Object    | Pile-on-ground actor class.                                  |
| `CargoFlags`                           | Int       | Bitfield (export/import allowed, hidden, etc.).              |
| `GameplayTags`                         | Struct    | Tag query targets (used by some delivery points).            |
| `MinDeliveryDistance` / `Max...`       | Float     | Mission filtering.                                           |
| `bTimer` + `BaseTimeSeconds` + ...     | Bool/Float| Timed delivery missions (perishable).                        |
| `bHoldingOffsetUsingItemBounds`        | Bool      |                                                              |
| `Colors`                               | Array     | Optional palette variants.                                   |

### `CargoType` distribution

Roughly half the rows have `CargoType = None` (generic). The remainder
are tagged for filtering by delivery points / vehicles:

| Type             | Count |
|------------------|-------|
| `None`           | 22    |
| `SmallPackage`   | 15    |
| `LargePackage`   | 15    |
| `Food`           | 8     |
| `Furniture`      | 7     |
| `Container`      | 5     |
| `Stone`          | 5     |
| `Log`            | 4     |
| `FinalProduct`   | 2     |
| `Sand`           | 2     |
| `Garbage`        | 2     |
| `Wood`, `Coal`, `Concrete`, `MilitarySupply` | 1 each |

`MTProductionConfig.InputCargoTypes` / `OutputCargoTypes` use this enum
for cargo-class routing instead of a specific name (e.g. accept ANY
cargo of type `LargePackage`).

### All cargo names (alphabetical)

`AirlineMealPallet`, `AppleBox`, `BeanPallet`, `Bed_01`, `Bed_02`,
`Bed_03`, `BottlePallete`, `BoxPallete_01`, `BoxPallete_02`,
`BoxPallete_03`, `BreadBox`, `BreadPallet`, `Burger_01`,
`Burger_01_Signature`, `CabbagePallet`, `CarrotBox`, `Cement`,
`CheeseBox`, `CheesePallet`, `ChilliPallet`, `Coal`, `Concrete`,
`Container_20ft_01`, `Container_30ft_10t`, `Container_30ft_20t`,
`Container_30ft_5t`, `Container_40ft_01`, `CopperConcentrate`,
`CopperOre`, `CopperRodCoil_2t`, `CornBox`, `CornPallet`, `CrudeOil`,
`FineSand`, `FormulaSCM`, `Fuel`, `GiftBox_01`, `GlassBottleBox`,
`GroceryBag`, `GroceryBox`, `HempPallet`, `IronOre`, `Limestone`,
`LimestoneRock`, `LiveFish_01`, `Log_20ft`, `Log_30ft_30t`,
`Log_Oak_12ft`, `Log_Oak_24ft`, `MeatBox`, `MilitarySupplyBox_01`,
`MilitarySupplyBox_01_Empty`, `Milk`, `Oil`, `OrangeBox`,
`OrangeBoxes`, `Pizza_01`, `Pizza_01_Premium`, `Pizza_02`,
`Pizza_03`, `Pizza_04`, `Pizza_05`, `PlasticPallete`,
`PlasticPipes_6m`, `PotatoPallet`, `PowerBox`, `PumpkinBox`,
`PumpkinPallet`, `QuicklimePallet`, `Raven`, `Rice`, `RicePallet`,
`Sand`, `SmallBox`, `SnackBox`, `Sofa_01`, `Sofa_02`, `Sofa_03`,
`Sofa_04`, `SteelCoil_10t`, `SunflowerSeed`, `Tank_250kL`, `Terra`,
`ToyBoxes`, `Transformer_20MVA`, `Transformer_50MVA`,
`Transformer_5MVA`, `TrashBag`, `Trash_Big`, `WoodPlank_14ft_5t`,
`lHBeam_6m`.

### Adding cargo to a recipe

For `inputs`/`outputs` in a `production_recipes` JSON entry, the key
is the row's `Name` field above and the value is the integer count.
Two-input recipe example (the FarmTransformer registry entry):

```python
"production_recipes": [
    {
        "inputs":       {"Transformer_50MVA": 1, "CrudeOil": 1},
        "outputs":      {"CornPallet": 1},
        "speed":        5.0,
        "time_seconds": 30.0,
    },
],
```

Names that don't exist in `Cargos.uasset` will silently produce a recipe
that cannot fire — MT looks up by name with no error handling. Always
copy from the catalog above (or dump `Cargos.uasset` fresh if the
game has been updated).

## DEFINITIVE: Per-Actor Identity GUIDs Must Be Deterministic

Vanilla `MTDeliveryPoint`s carry a `DeliveryPointGuid` struct property
that MT's save system + map-marker registry both key by. Naive cloning
copies the GUID verbatim, so multiple clones collide — only one
"exists" to the save system → no production persistence + flaky
markers.

Regenerating with `Guid.NewGuid()` per deploy fixes the collision but
breaks save compatibility: the player's save references the GUID
written on first deploy; second deploy mints a different one; the
loader can't find the actor → crash on subsequent boot.

Fix: deterministic GUIDs derived from a stable seed —
`SHA1("MTLiveMap-DPGuid|" + target_class | field_name)`. Same seed
across deploys, unique per (entry, field). Markers stick, production
persists, saves remain valid. Implemented in `MutateBpCdo` /
CloneBatch's actor-clone block in `MTBPInjector/Program.cs`.

Note: changing a delivery point's `key` in `delivery_points.json`
changes its derived `target_class`, which changes its GUID — same
effect as renaming an entity in any save-keyed system. Existing saves
will lose state for that actor. Don't rename keys casually.

## Template-Based Delivery Point Sources

`bp_registry._TEMPLATES` maps a short `template` name → vanilla
`(source_class, source_actor)` pair the framework knows how to clone
end-to-end. Currently only `farm` (Farm_Corn_C/CornFarm_2) is
validated — heavier classes (`Container_ExportImport_C`, `ComonDrop_C`,
`Factory_*`) crashed cell-streaming or save-game in earlier tests
because of transitive component dependencies our cloner doesn't
fully reconstruct.

Adding a new template requires verifying:
1. Cloned actor spawns without crash
2. Both interact + mission offers register
3. Save state persists across reload
4. Multiple instances coexist

Per-entry `source_class` + `source_actor` fields in
`delivery_points.json` allow experimental clones without modifying
the registry — useful for one-off testing.

## Map Markers DO Render For Injected Delivery Points (corrected)

**Superseded.** This section previously claimed injected DPs never show a
marker, and that the registry was baked into the studio's cook and
unreachable. That is WRONG — confirmed in game with 33 injected DPs, all
showing markers.

The original conclusion came from a single-DP test whose marker was
attributed to a nearby vanilla DP. Don't repeat that: verify with several
DPs far from vanilla ones before concluding anything about markers.

What IS true, and easy to mistake for a bug:

- **The DP actor itself is invisible.** Vanilla `Farm_Corn.uasset` has 2
  references and ZERO visual ones — a Motor Town delivery point is an
  invisible actor. The barn or warehouse you see at a vanilla DP is
  separate scenery the level designer placed beside it. Injected DPs match
  that exactly, so "I see the marker but nothing on the ground" is correct
  behaviour; place a building mesh next to the marker.
- **Cargo props appear only once the DP has stock.** Most recipes need
  inputs delivered first, so a fresh world shows empty DPs. Timer-only
  producers (no `inputs`) are the ones to check if you suspect a fault.
  Props also refresh lazily — reload or re-enter the cell.

## Marker / Icon Mutation (Pending)

`MTDeliveryPoint`-derived BPs have NO marker/color/icon properties on
their CDO — `import_cargo_data.py` confirmed `visuals_seen` is empty
across all 86 vanilla delivery-point classes. The marker that appears
on the in-game map is therefore set somewhere else, likely:

- Native `MTDeliveryPoint` C++ defaults (not exposed via .uasset).
- Per-instance properties on the actor in the persistent level (the
  blob is RawExport, opaque without the schema).
- Inferred at runtime from cargo type or mission system state.

Empirical observation: a delivery point with NO marker/icon set still
spawns and is interactable, but is invisible on the world map — a
de-facto "secret delivery point" mode. Useful future capability:
intentionally omit marker/icon to hide a destination from the map.

`delivery_points.json` accepts `marker_color` + `icon` fields today and
the framework propagates them through the registry, but no MTBPInjector
mutation is wired yet — pending identification of the actual property
names.

## Generic Delivery-Point Framework (`delivery_points.json`)

Scene placeholder convention: `DeliveryPoint_<KEY>` (asset under
`/Game/DC/Actors/`). The pipeline:

1. `import_meshes.py` carries `asset_key` through to
   `map_work_changes.json` `blueprint_actors` entries.
2. `bp_registry._load_delivery_points` registers each `delivery_points.json`
   key as `REGISTRY["DeliveryPoint_<KEY>"]`. `clone_bp_actors` looks up
   by `asset_key`, so the placeholder routes automatically.
3. Cloning machinery (`source_class`, `target_class`, mod BP path) is
   **auto-derived** from the key — JSON only carries user intent
   (`label`, `recipes`, future visuals).

`target_class` is hash-derived to keep byte-rename length-equal with
the source class (`Farm_Corn` = 9 chars → `Mod` + 6 hash chars).

### Recipe schema (per entry in `recipes`)

| Field           | Type                         | Notes                                       |
|-----------------|------------------------------|---------------------------------------------|
| `inputs`        | `{Cargo: Count}` map         | Specific named cargos (vanilla OR `new_id` from `new_cargos`). |
| `outputs`       | `{Cargo: Count}` map         | Same name space as `inputs`.                |
| `input_types`   | `[Type, ...]` or `{Type:N}`  | EDeliveryCargoType filter (Wood, Log etc.). |
| `output_types`  | `[Type, ...]` or `{Type:N}`  |                                             |
| `speed`         | float                        | `ProductionSpeedMultiplier` (1.0 default).  |
| `time_seconds`  | float                        | `ProductionTimeSeconds`.                    |

Recipe with NO `inputs` / `input_types` = timed background production.
`import_cargo_data.py` dumps every vanilla delivery-point class as a
ready-to-paste example under `CargoImport/delivery_points/`.

## Custom Cargos (`new_cargos`)

Single mechanism for adding cargo rows to `Cargos_01.uasset`. Each
entry clones a vanilla row by name, applies arbitrary field
overrides, and registers a per-cargo `safety_dps` list for the
runtime-registry workaround.

```json
"new_cargos": [
  {
    "copy_from":         "Fuel",
    "new_id":            "Fuelx2",
    "display_source":    "Fuel",
    "PaymentPer1Km":     600,
    "BasePayment":       100000,
    "SpawnProbability":  10,
    "PaymentSqrtRatio":  1.0,
    "safety_dps":        ["Farm_Cabbage_C", "Farm_Hemp_C"]
  }
]
```

Reserved keys: `copy_from`, `new_id`, `display_source`, `safety_dps`,
`_*`. Anything else is treated as a UE cargo-row field name and set
verbatim by `MTBPInjector mutate-cargos`. The setter dispatches on
the actual property type (Float / Int / Int64 / Bool / Name);
unknown field names print a warning, fractional JSON on an Int field
warns rather than truncating silently.

### `Cargos_01.uasset`, NOT `Cargos.uasset`

MT loads both `/Game/DataAsset/Cargos.uasset` and
`/Game/DataAsset/Cargos_01.uasset`. Adding boosted rows to BOTH crashes
on world load (likely a duplicate-row registration collision when MT
merges the tables). Modifying just `Cargos.uasset` also crashes —
re-serialized bytes appear to fail an asset-registry hash. Modifying
`Cargos_01.uasset` only is the only stable path; that's where the
framework writes new rows. The mod tree never ships `Cargos.uasset`.

### Display labels via StringTable

Each cloned row's `Name` TextProperty uses HistoryType=StringTableEntry
pointing at `/Game/DataAsset/StringTables/Cargo.Cargo` with
`Value = display_source`. The new row's display label is whatever
that StringTable maps the source key to (e.g. Fuelx2's
`display_source: "Fuel"` → "Fuel" in the mission UI).

Inline FText (HistoryType=None or Base with a CultureInvariantString)
rendered blank for cloned rows in this MT build, even when the bytes
matched mod patterns we audited (ProxyOversizeCargo). Shipping a
modified `StringTables/Cargo.uasset` crashes on world load. Distinct
labels per variant need a SEPARATE-path StringTable asset
(`/Game/DataAsset/StringTables/CargoBoosted.uasset` or similar) —
not yet wired.

### TopViewLines is SEGMENTS, stored as point pairs

A zone's map outline is a list of line segments, each one two consecutive
points -- not a polygon ring whose corners get joined up. Every vanilla zone
has an EVEN count (Jeju 8, Gangjung 16, Gapa 24) and each pair's end is
exactly the next pair's start, with the last closing back to the first:

    pair 0: (-127072,  95960) -> (-187063,-176711)
    pair 1: (-187063,-176711) -> (  84839,-246367)   <- starts where 0 ended

Four corners written as four points therefore draws the bottom and top edges
and nothing else, which reads in game as a zone cut open down the middle. N
corners need 2N points.

The volume and the outline are also independent: the brush is placed and
scaled by the transform, TopViewLines is its own world-space geometry, and
the map label is drawn from the outline. Moving or resizing the box does not
move what the map shows.

### Editor markers: name a mesh, get an actor

Place a mesh, name it, done. Position, height and rotation come from where the
mesh sits, so nothing is typed into a config and nothing drifts out of sync
with the scene.

    BusStop_<Name>      a bus stop, displayed as "<Name>"
    Home_<Name>         a POI people live at     (POI_House_C)
    Work_<Name>         a POI people work at     (POI_Office_C)
    Zone_<Key>_<NN>     corner NN of zone <Key>'s polygon

Underscores become spaces: Home_Old_Harbour reads "Old Harbour".

The mesh is still placed for BusStop/Home/Work -- the shelter, the house, the
office is the thing you see. Zone corners are survey markers: their mesh is
consumed and never ships, so a cone named Zone_Arini_01 leaves nothing in
game.

A FOLDER can name the zone instead, which keeps one zone's pieces together in
the content browser rather than spread through a flat list:

    .../Zones/Arini/Border_01          corner 1 of Arini
    .../Zones/Arini/Border_02
    .../Zones/Arini/Home_Fisher_Row
    .../Zones/Arini/BusStop_Old_Harbour

The folder under Zones/ IS the zone key, so a border carries only its number
and nothing repeats the zone's name. Everything else keeps its own prefix --
the folder only says which zone it belongs to. A Border_ outside a Zones/
folder names nothing, rather than inventing a zone from whatever folder it
happens to sit in.

A zone needs 3+ corners. The trailing number is winding order, so walk the
boundary in one direction. The volume is derived from the corners' bounding
box -- the polygon is the only thing to author, and a key authored this way
replaces any zones.json entry of the same name.

Matching is on the object name, which is the part after the last DOT of the
asset path, not the last slash. The prefix needs its underscore: BusStopSign
is an ordinary mesh.

Checks: test_markers.py.

### A StringTable is only loaded if a package IMPORTS it

`TableId` on a Text is an FName, not an object reference, so pointing text at
a table imports nothing. The table is then never loaded and every lookup
returns `<MISSING STRING TABLE ENTRY>` -- with the entry sitting right there
in the shipped asset, which makes it look like the table is wrong when it is
merely absent.

Vanilla shows the shape to copy. `Jeju_World` carries the table twice in its
import list and references neither:

    -6679:  /Game/DataAsset/StringTables/BusStop  (class=Package, outer=0)
    -10455: BusStop  (class=StringTable, outer=-6679)

Their presence IS the load. Any map pointing text at a mod-owned table needs
both halves; the label patch adds them.

Cargos_01 already did this for ModCargo (package + object), which is why
custom cargo names survived the package rename above.

### A generated StringTable must rename its PACKAGE, not just its export

`make-stringtable` clones a vanilla table, clears it and adds our entries. It
used to rename only the export object and the namespace, so the asset shipped
still calling itself `/Game/DataAsset/StringTables/BusStop` -- a mod-priority
copy of the vanilla package whose table had been emptied down to our handful
of keys. Every vanilla bus stop then read `<MISSING STRING TABLE ENTRY>`,
including ones nothing of ours touches.

The path appears TWICE: once in the name map, once in the summary's
FolderName. FolderName is the one UE takes the asset's identity from, so
renaming the name-map entry alone still left the header pointing at the
vanilla package. Both are rewritten now.

ModCargo carried the same defect against `/Game/DataAsset/StringTables/Cargo`
for as long as it has shipped.

### The same wall, on bus stops

`BusStopDisplayName` written as inline culture-invariant FText renders as
`<MISSING STRING TABLE ENTRY>` in game -- the bus-stop version of the blank
cargo labels above. Same fix: a mod-owned table at a separate package path
(`/Game/DataAsset/StringTables/ModBusStop.uasset`, cloned from whatever the
game actually loads for `BusStop`), with the stop's text pointing at it as a
StringTableEntry. `build_bus_stringtable()` in clone_bp_actors.py.

Delivery points are NOT affected and keep the inline form: `PointName` is
MoreTuning's trick and it does display. The rule is per-property, not global.

### The safety-net constraint (world-load crash)

Shipping a new cargo row that no in-world DP references (input or
output) crashes MT on world load — empirically reproduced. The
`safety_dps` list per `new_cargos` entry names vanilla DP classes
that get the new cargo added to their `inputs` map (input-only
wholesale injection driven by `inject_new_cargos_into_safety_dps`).

Side effect: those vanilla DPs WILL accept the new cargo at their
in-game instances and pay out at the boosted rate. Pick low-traffic
destinations and tune `BasePayment` so the leakage is acceptable.
`Farm_Cabbage_C` + `Farm_Hemp_C` are the documented defaults.

The wholesale injection happens by deep-copying recipes from
`CargoImport/delivery_points/<class>.example.json` (extracted by
`import_cargo_data.py` at setup time), splicing the new cargo into
the FIRST recipe with a non-empty `inputs` map, and shipping the
modified DP CDO via `mutate-bp-cdo` (same path used for our own
mod BPs).

## Path Centralization (`mt_paths.py` + `.env`)

Every script imports `mt_paths` at the top. The module reads, in
priority order:
  1. Process environment variables (highest)
  2. `.env` at the repo root (`KEY=VALUE` lines, `#` comments)
  3. Auto-detection — `MT_GAME_DIR` is probed against the usual Steam
     install paths on every drive C:..Z: when neither env nor `.env`
     supplies it

Required keys (after auto-detect): `MT_GAME_DIR`, `MTMI_MAPPINGS`.
`MTMI_GAME_PAKDIR` derives from `MT_GAME_DIR` automatically.
`MTMI_GAME_CONTENT` defaults to `<repo>/vanilla_extract/MotorTown/
Content`, populated by `bootstrap_extract.py`. `MTMI_MAPPINGS_TAG`
defaults to the basename of `MTMI_MAPPINGS` without `.usmap`.

If a required path is missing or unresolvable, `mt_paths` writes a
multi-line diagnostic to stderr (variable name, what's wrong, where
to obtain the underlying content) and exits with code 2.

`build.bat` and `modp.bat` each have a small inline `.env` parser
so they pick up the same config when run standalone, plus the same
Steam-install auto-detect logic mirrored from `mt_paths`.

`.env.example` ships in the repo with every key documented.
`.env` is gitignored.

Never re-introduce a hardcoded `D:\MT\...` path in any script.

## Vendored Tools (`tools/`)

`tools/` holds `repak.exe`, `UAssetGUI.exe`, and `oo2core_9_win64.dll`,
committed to the repo so a fresh clone has the full toolchain. The
Oodle dll MUST sit next to `repak.exe` (repak looks beside its own exe
for it) — that's why both live in `tools/`. Without the dll, repak
fails to decompress Oodle-compressed pak entries with "failed to fill
whole buffer".

`mt_paths` exposes `TOOLS_DIR`, `REPAK`, `UASSETGUI`. build.bat and
modp.bat prefer `%~dp0tools\...` and fall back to PATH. Python scripts
use the `mt_paths` constants. The vendored repak is 0.2.2 — pinning
matters because pak format quirks are version-sensitive.

## Pak AES Key (`mt_paths.MT_AES_KEY`)

Motor Town's `MotorTown-Windows.pak` is AES-encrypted. The key is
public — it ships in `qxZap/ZMTLoader/run.py` as `MT_AES`. We embed it
as the default in `mt_paths.MT_AES_KEY` so extraction works out of the
box; a `.env` `MT_AES_KEY` overrides it when a game update rotates the
key. The current key:
`0xD9633F9140D5494AE4A469BDA384896BD1B9644D50D281E64ECFF4900B8E8E80`.

## Bootstrap Extract (`bootstrap_extract.py`)

Populates `vanilla_extract/MotorTown/Content` straight from the game
pak. Two modes:

  - **repak mode (default — self-contained)**: vendored `tools/repak.exe`
    + the built-in AES key extract from the encrypted
    `MotorTown-Windows.pak`. Needs only the game install. Per bundle,
    each `includes` entry is passed as `repak unpack --include`; repak
    accepts both specific files and directory prefixes (extracting
    directories recursively, so `.uexp`/`.ubulk` siblings come free).
  - **FModel mode (opt-in)**: `--fmodel` flag or no AES key + a set
    `MT_FMODEL_EXPORT`. Copies per-feature globs from an existing
    FModel export into `vanilla_extract/`. Idempotent.

Per-feature bundles (defined in `bootstrap_extract.BUNDLES`):

  | Bundle | What |
  |--------|------|
  | `cargos` | `DataAsset/Cargos*.uasset` + `StringTables/Cargo.uasset` |
  | `delivery_cdos` | every `Objects/Mission/Delivery/DeliveryPoint/*.uasset` |
  | `map_persistent` | `Maps/Jeju/Jeju_World.umap` (top-level persistent only) |
  | `map_cells` | one hand-picked WP template cell for clone_bp_actors |
  | `map_cells_all` | the entire `_Generated_/` tree (~12k files, ~2.7GB) |

Default invocation (`python bootstrap_extract.py`) pulls all bundles
except `map_cells_all`. The full cell tree is fetched **lazily** by
`clone_bp_actors.py` on the first pipeline run that touches a cell
beyond the template — it auto-invokes `bootstrap_extract.py
map_cells_all` whenever the local `_Generated_/` is sparse (< 100
cells). Since bootstrap defaults to the self-contained repak path,
this works with only the game installed. One-time cost, idempotent
after.

## UE Editor Install (`install_editor.py`)

`ue.py` runs inside the UE editor's Python runtime, which is a
separate process from the shell `build.bat` lives in. The editor
process can't see `.env`. `install_editor.py` uses Windows `setx` to
persist `MTMI_REPO_ROOT` as a user-level env var so the editor
inherits it on next launch, and prints the exact Python-console
one-liner to invoke `ue.py`. One-time setup unless the repo is moved.

## Pak Load Order Workaround

> **Superseded (2026-09-10):** the patch index decides first, then the filename. Subfolders of `Paks/` mount too. See "DEFINITIVE: Vehicle Slots, Winches and Utility Mounts" below.

The mod deploys as `zzzz_MapChangeTest_P.pak` (lowercase prefix) so
it sorts after every other Cargos-overriding pak in the user's load
order — `ZZZ_qxZap_*_A.pak`, `zzProxysOversize*_A.pak`, etc.
Empirically confirmed: with an uppercase `ZZZ_` prefix our
`Cargos_01.uasset` was being shadowed by `zzProxys*` paks; switching
to `zzzz_` fixed it.

Note: only `_P.pak` paks load by default in this build of MT.
`_A.pak` files in the user's Paks folder (the proxy mods) are
inactive — disable suspicion of them as the override source if the
user's setup is unusual. The deploy step is still in `modp.bat` and
respects `MTMI_GAME_PAKDIR`.

## Output Storage Cap (Pending)

> **Found (14 Nov 2026):** the cap is `MTDeliveryPoint.StorageConfigs` (per cargo: `CargoType`/`CargoKey`, `MaxStorage`,
> `MaxStorageRandomRange`) plus `MaxStorage`, and per accepted cargo `DemandConfigs[].MaxStorage`. Chains, routing
> (`DestinationTypes`, `MissionPointType`) and drop-to-factory links (`InputInventoryShare`) are in dc_work/CARGO_CHAINS.md.

Empirically a cloned delivery point caps each output cargo at ~100 units.
That cap is NOT in `MTProductionConfig` and NOT on any vanilla BP CDO —
it lives in a separate per-(DeliveryPoint, Cargo) actor of class
`MTDeliveryPointInventoryRatio` (one in vanilla Jeju at export 27825+,
~26 bytes each, props: `DeliveryPoint`, `CargoKey`, `bInputInventory`,
`CreationMethod`).

To raise/lower the cap per delivery point we'd need to spawn
matching `MTDeliveryPointInventoryRatio` instances tied to the cloned
actor — same persistent-level inject mechanism, but the numeric cap
field name isn't yet identified (parsed Data showed only the four
listed above; Serial/Extras likely carry a float ratio we haven't
located yet).

`delivery_points.json` `output_storage_cap` field is plumbed through
`bp_registry` for future use; mutation pending.

## DEFINITIVE: Foliage Instance Transform Model (corrects 902ba02)

`902ba02` concluded FISMC instance transforms are stored in **absolute
world** coords. **That is wrong.** Verified against every
`InstancedFoliageActor` in the shipped Jeju map (426 IFAs, 397 tiles):

```
world = IFA.RootComponent0.RelativeLocation
      + FISMC.TranslatedInstanceSpaceOrigin
      + instance matrix translation (m[12..14])
```

The earlier probe only summed the last two, so it read centroids of
±25600 (cell-local) and mistook them for world coords. Anything built on
that model places foliage at the map origin instead of its tile.

### The actor-partition grid

Every vanilla IFA is named `InstancedFoliageActor_<G>_<TX>_<TY>_<TZ>`
with **G = 25600 uu (256 m), without exception**. The actor's root sits
at the tile **centre**, exact on all three axes:

```
RelativeLocation = ((TX + 0.5) * G, (TY + 0.5) * G, (TZ + 0.5) * G)
```

e.g. tile `(16, 51, -2)` -> `(422400, 1318400, -38400)`. Confirmed on
every cell checked; no exceptions, no rounding.

`TranslatedInstanceSpaceOrigin` is a small per-component precision
anchor (order ±10k), NOT a world offset. Instances may sit well outside
their tile vertically — Z bucketing is loose — so don't validate a
generated cell by asserting its instances fall inside the tile's Z span.

This grid is the EDITOR-side actor partition, independent of the
**runtime streaming grid** (`MainGrid`, cell extent 6400 -> 12800 wide)
that `register-and-clone` writes. An IFA spanning 25600 lives in
whatever runtime cell contains it; its reach is declared through the
cell's `ContentBounds`, which is why that field has to be right.

### Why this path exists: the UObject ceiling

Shipping foliage as one StaticMeshActor per instance crashes on load:

```
LowLevelFatalError [UObjectArray.cpp:612]
Maximum number of UObjects (2162688) exceeded when trying to add 1 object(s)
```

Each mesh actor costs >=2 UObjects (actor + component), so 3.39M meshes
= ~6.8M UObjects against a hard 2,162,688 cap. It is not a memory
problem and no amount of RAM fixes it. Measured ceiling for the actor
path is roughly 400-700k meshes; 427k loads fine.

As IFA cells the same 3.39M instances need 2,647 cells at ~12 UObjects
each (~32k total), because instances are transforms in a buffer, not
objects. 6M instances -> ~4,700 cells / ~56k UObjects / ~0.77 GB of
instance data. Streaming then bounds residency further.

### Pipeline ordering constraint

Both the cell-registration pass and the static-mesh injection
re-serialize the whole main map, so each one's cost is set by the map
size *at the time it runs*. Registering cells AFTER a full-density
injection means re-serializing 6.8M exports for an 11-cell mutation:
32 GB of RAM. `build.bat` therefore runs cells FIRST, on the 76k-export
vanilla map, and injects meshes into that result (peak 11.7 GB, 5 min).
Never reorder these two.

## DEFINITIVE: One WP Runtime Cell Per Grid Key

`RegisterCell` inserts each new cell into the streaming grid's
`LayerCellsMapping` under a key derived purely from position:

```
key = (gridX + 524800) + gridY * 1024      // gridX = floor(x / (extent*2))
```

It is a UE `TMap`: **one entry per key, last writer wins.** Register two
cells whose centres land in the same grid square and only the last is
ever reachable — the others ship in the pak, sit in the layer-cell
array, and never stream.

This bites foliage hard. Cells are grouped by the 25600 actor-partition
tile, whose centre `(tx+0.5)*25600` over the 12800 cell width gives
`gridX = 2*tx+1` — identical for every mesh in that tile. Shipping one
cell per `(tile, mesh)` produced 27,613 cells of which **2,164 were
reachable (7.8%)**, up to 18 colliding on one key, so ~265k of 3.38M
instances rendered. In game that looks like "parts of the foliage" —
plausible enough to be mistaken for a culling or LOD problem.

So: **one cell per tile**, carrying every mesh in it. Each mesh gets its
own IFA (+ root + FISMC) cloned inside that one cell, rather than one
IFA with N components, because the IFA's `Extras` carry a
FoliageType->info map we have not decoded — a cloned IFA keeps its own
self-consistent copy. Vanilla ships cells with up to 4 IFAs, so the
engine already loads this shape. Result: 2,647 cells, no collisions,
all 3,380,999 instances.

When retargeting a FISMC's mesh, rewrite THAT component's `StaticMesh`
import only. Rewriting every `StaticMesh` import in the file (fine when
a cell held one component) makes every mesh in a multi-FISMC cell
identical.

Corollary for any future cell work: if content goes missing in game but
the files are in the pak, count distinct grid keys before suspecting
the content itself.

## DEFINITIVE: Don't Script Foliage Deletion on a World Partition Map

UE 5.5 exposes exactly two foliage edits to script, and BOTH are unsafe on
a World Partition level. This cost a wiped level once; don't rediscover it.

**`comp.remove_instance()` does not persist.** A foliage component is only
a render proxy. `AInstancedFoliageActor` keeps the authoritative list in
its private `FoliageInfos` map (`TMap<TObjectPtr<UFoliageType>,
TUniqueObj<FFoliageInfo>>` — private, not a UPROPERTY, unreachable from
Python) and rebuilds the component from it on reload. Symptom: deleted
foliage reappears after undo or an editor restart, even though saving
looked fine.

**`AddInstances` / `RemoveAllInstances` destroy WP foliage.** They are the
only script-exposed edits (there is no remove-by-index), and the engine
source says why they can't be used:

```cpp
void AInstancedFoliageActor::RemoveAllInstances(UObject* Ctx, UFoliageType* T) {
    for (TActorIterator<AInstancedFoliageActor> It(World); It; ++It)
        IFA->RemoveFoliageType(&T, 1);          // EVERY IFA in the world
}
void AInstancedFoliageActor::AddInstances(...) {
    IFA = AInstancedFoliageActor::Get(World, true, World->PersistentLevel, Loc);
}                                                // re-adds to the PERSISTENT level
```

`RemoveAllInstances` strips the type from every IFA in the world, not just
the one you gathered survivors from; `AddInstances` re-adds into the
persistent level's IFA rather than the per-cell IFAs the instances came
from. On a WP map, where foliage lives in one IFA per cell, the pair is
data loss. They're built for simple non-partitioned levels.

Painted foliage also has no FoliageType ASSET — the type is
`NewObject<UFoliageType_InstancedStaticMesh>(this, NAME_None,
RF_Transactional)`, a subobject of the IFA. It IS reachable as
`FoliageType_InstancedStaticMesh_<n>` via `unreal.find_object(ifa, name)`,
which is how the report script enumerates types. Reachable, but useless:
the only things you can do with the handle are the two unsafe calls.

**What to do instead**

- Removing foliage from the SHIPPED PAK: the build-time cull in
  `inject_foliage_cells.py` (`MTMI_FOLIAGE_CULL_MESHES` / `_ZMAX` /
  `_FEATHER`). Non-destructive, re-runnable, editor-space Z.
- Removing foliage from the LEVEL: the Foliage editor's Select tool, by
  hand. It goes through `FFoliageInfo` and persists correctly.
- `ue_clean_foliage.py` reports counts only, and has no delete path.

---

## Fog: what does not work in Motor Town (investigated 2026-08-12)

A full day was spent trying to get localised fog onto the island. Recording
the dead ends so they are not retried.

**LocalFogVolume — impossible.** `ALocalFogVolume` and
`ULocalFogVolumeComponent` ARE in MT's `.usmap`, and the actor injects
correctly with all eight properties. It renders nothing.
`r.SupportLocalFogVolumes` is a read-only cvar gating shader permutations at
COOK time, and none of the 82 ini files the game ships mentions it — so the
permutations were never built and no runtime config can create them. Two
500-scale white volumes at 10x extinction were invisible at point blank.
Support was written, verified, and then removed (commit b5d5976).

**Volume-domain material on a static mesh — theoretically fine, never got it
rendering.** Contrary to a claim made mid-investigation, static meshes DO feed
volumetric fog: `SceneVisibility.cpp:1755` adds any StaticMesh whose
`ViewRelevance.bHasVolumeMaterialDomain` is set to `VolumetricMeshBatches`,
which the voxelization pass consumes. The heterogeneous-volumes branch needs
`Proxy->IsHeterogeneousVolume()`, false for a static mesh, so no diversion.
Everything checkable was verified correct — material domain Volume, blend
Additive, no illegal nodes, volumetric fog enabled in the level and confirmed
alive, Substrate off so `DoesPlatformSupportVolumetricFogVoxelization` passes,
voxelization permutations present. It still never appeared, in the editor or
in game. Unresolved.

**Traps that cost real time here:**
- A material that fails to compile is silently replaced by the Default
  Material. It looks exactly like a working material doing nothing. ALWAYS
  read `<project>/Saved/Logs/*.log` and the material editor Stats panel:
  the errors were sitting there for hours.
- `DepthFade` and anything reading scene depth is ILLEGAL in a Volume
  material ("Only transparent or postprocess materials can read from scene
  depth"), as is any blend mode other than Additive. Either one kills
  compilation.
- Check what material the MESH actually references before debugging a graph.
  Hours were spent tuning `M_Fog_03`, which nothing in the project referenced.
- Unversioned cooked assets do NOT store property names, so byte-searching a
  cooked `.umap` for a property name proves nothing either way. Uncooked
  editor assets DO store them, where absence means "at default".

**What did work and is worth keeping:** Jeju's own `ExponentialHeightFog` has
`bEnableVolumetricFog` set and `VolumetricFogDistance` raised to 15000, so
volumetric fog IS running in the shipped game. `merge_config.py` can ship any
console variable mod-aware, and `dump-schema` reads any engine class layout
from the mappings. Both came out of this and are useful independently.

## DEFINITIVE: Vehicle Slots, Winches and Utility Mounts (2026-09-10)

Established in game one change per launch, with a single lab pak mounted on
top of everything else. Verified on Golima Semi, Titan, FL1, Longhorn, Ranch
and Dory Wrecker. Most of these rules contradict the obvious approach, and each
wrong guess cost a game launch.

### Where a slot comes from

- **Utility slots**: an `MTVehicleUtilitySlotComponent` on the vehicle
  BLUEPRINT with `PartSlot=UtilityN`. A `UtilityN` socket on a mesh the blueprint uses creates one too: FL1 and
  Titan get their `Utility0`/`Utility1` from sockets on their body mesh, with no
  component and no factory fitting (27 vehicles have such sockets, per `catalog.json`
  `utility_sockets`). `SlotSupportedPartsQueries`, `NotOptionalPartSlots` and a part
  that names the slot do not create one.
  - The component's OuterIndex must be the CLASS export. With the CDO as its
    outer, the game crashes at t=0 with "Missing Dependency Default__X_C".
  - Build it with `MTBPInjector vehicle-utility-slot`.
- **Winch slots**: `EMTVehiclePartSlot` has one `Winch0` plus `Crane0..Crane2`.
  A `CraneN` winch appears when both of these hold:
  - a StaticMeshComponent under `Mesh` carries a mesh with a socket named
    `CraneN`;
  - the vehicle row fits a winch part in `CraneN`. Any winch fits, because
    MoreTuning empties every winch's `Slots`.

  No `MTCraneComponent` is needed: GolimaRotator has none and shows 1 + 3.

### Rules

| Rule | Evidence |
|---|---|
| Sockets ADDED by the injector are ignored | Ordered first, listed in CBSD, byte-identical to cooked sockets: still ignored |
| Mesh copies at a NEW package path are ignored | Renamed carrier copies gave no winch |
| EDITS to EXISTING cooked sockets are honoured | Renaming Dory's `Crane0` to `Crane9` removed its winches |
| A carrier needs a physics body | Without one, the spawned `MTWinchComponent` doesn't weld and pushes the truck. Fix: `--weld-ghost` (PhysicsOnly, profile Custom, all channels Ignore, 10 kg) + `--hidden` |
| A carrier must be small and at the rear | A whole truck body as the carrier removed the front winch |
| Moving the socket out instead of welding is wrong | The push stops, but the winch floats |
| Never clone parts or ship `VehicleParts0`/`UtilityParts` | It overwrote 278 MoreTuning rows. Add PLACES; reuse existing parts |
| Generic utility boxes (empty `Slots`) fill only `Utility0`/`Utility1` | Open problem |

### The recipe: one holder per winch

**Every `CraneN` socket on a vehicle shows a winch, fitted or not.** Test 9 used one Dory
mesh with three sockets, and it gave three rear winches even with only `Crane0` fitted. So
each winch needs its OWN small holder mesh carrying exactly one `CraneN` socket.

Each holder gets:

    vehicle-mesh-component --name WinchMountN --mesh /Game/<holder> --parent Mesh
        --loc <point - socket location> --rot 0,0,0
        --sample UnHookLever_GEN_VARIABLE --weld-ghost --hidden

Blueprints without that template (Hana, Ranch) add `--sample-from <vanilla Golima_Semi>`.
The vehicle row then fits a winch part in `CraneN`.

The game has exactly four winch slots, `Winch0` plus `Crane0..Crane2`, and the
interaction types exist only for those (`Crane0_In` ... `Crane2_Out`). No pak can add a slot.
`Winch0` is the front winch on these trucks, so a vehicle takes at most three rear winches.

| Slot | Holder | Cooked socket | Side effect |
|---|---|---|---|
| `Crane0` | `Cars/Models/Brutus/Wrecker_CraneArm` (147x19x19) | `Crane0` at (-341.6, 0, 209.6) | none: used unchanged |
| `Crane1` | `Vehicles/Drones/Sparrow1/FullSet` (20x22x7) | `Prop_01` at (8.14, -9.45, 2.14), renamed | none (see below) |
| `Crane2` | `Vehicles/Drones/Falcon1/FullSet` (29x32x11) | `Prop_01` at (9.83, -15.09, 8.37), renamed | none (see below) |

Why the drone meshes are safe: no vehicle blueprint references them; only the item
tables do (`Items`, `Items_Drones`). The only assets that mention `Prop_01` are the
drone vehicle blueprints, which spin their propellers on the drones' `Body` meshes.

How the holders were found: 431 vanilla meshes carry sockets. Candidates had to be
small, have collision, and carry a socket that nothing references.

Ruled out:

- **`Brutus/Wrecker_HookArm`:** its `Crane0000` socket is referenced by nothing, but
  renaming it gives Brutus Wrecker an extra, empty winch slot.
- **`Dory/Wrecker_Crane`:** Dory Wrecker's control panels drive `Crane0_In/Out`.
- **`GolimaRotator/Crane3`:** it carries GolimaRotator's own `Crane0`/`Crane1`.
- **Small props** (coffee cup, donut, gas can, thermometer, extinguisher, tire kit):
  their only sockets are `HoldingCargo` or `Hand_R_Hold`, which carrying and holding
  the item depend on.
- **`Goliath/Body_4`, `Body_6`, `Trailer_Cotra/20_3`, `40_3`:** referenced by nothing
  at all, but whole bodies; a whole body as the holder killed the front winch.

**Rotated holders.** A holder turns about its own origin, so its socket
offset turns with it. Place it at `point - rotate(socket, rot)`, using Unreal's
`FRotationMatrix` axes for (pitch, yaw, roll), and the winch lands on the point.
Placing it at `point - socket` is correct only at rotation 0: with yaw 180,
Brutus's crane-arm socket at -341.6 cm put the winch 683 cm forward.
`build.py` fixed this on 10 Sep 2026, and the two rotated points in
`mounts.json` were converted to where their winches had actually been.

**Utility slots end at `Utility9`.** `EMTVehiclePartSlot` runs Utility0..Utility9,
then `UtilityMax`, so a vehicle has 10 utility slots, its own included, and
"Utility10" names nothing.

Majas Trailerworks adds a `Winch0` socket to the Longhorn, Longhorn 4x2, Golima Semi, FL1,
Titan and Atlas bodies. That socket is where their front winch comes from.

### Tooling: `vehicle_mod/`

Users edit coordinates only: `mounts.json`, then `build.py`. See
`vehicle_mod/README.md`.

- `catalog.py` lists every vehicle row with its blueprint, body mesh and
  collision bounds.
- `lab.py` is the engine. It edits each asset from one of four sources:
  - `loaded`: whatever currently wins in the game;
  - `third-party`: the same, ignoring Arini paks, which still carry an old
    non-working mount attempt;
  - `ship`: Majas Trailerworks, else vanilla;
  - `vanilla`.
- UAssetAPI parses a blueprint properly only BESIDE its vanilla neighbours.
  From a bare folder the same bytes come out as RawExports, and edits to them
  silently do nothing. `lab.py` refuses in that case.
- Git Bash rewrites `/Game/...` arguments into Windows paths. Use
  `MSYS_NO_PATHCONV=1`.

### What the mounts mod ships, and its whole conflict surface (5 Oct 2026)

Measured from the staged pak, not from intent. 39 files: one blueprint per vehicle in
`mounts.json` plus two meshes. No tables of any kind.

Inside a blueprint the edit is additive -- 0 to 24 new exports, a `WinchMountN` mesh
component per winch and an `MTVehicleUtilitySlot_UtilityN` per utility point, each with
its SCS node. Diffing all 39 against the copies they were built from, the ONLY
pre-existing properties overwritten anywhere are `RootNodes` and `AllNodes` (the SCS
lists, which must grow) and `SocketName` on the two meshes. The mod never writes a value
another mod tunes, so a collision is only ever "whose copy of this file wins".

Against a 30-pak install, 27 of the 39 files are touched by nothing else. The overlaps:

| Mod | Files | What it changes there |
|---|---|---|
| CapEcon Vehicle Cargo Boost | 7 | one `DumpVolume` float (its ENTIRE effect, on 15 vehicles) |
| ProxyTech Duallys | 3 pickups | `WheelFlags = DualRearWheel` on the rear wheels |
| TankersFuelPump_Arini | 2 tankers | adds `MTTankerFuelPump` + `MTInteractable` + `AllowedFuelTypes` |

Majas Trailerworks does NOT overlap: its `Winch0` work is on body meshes, which the
mounts mod does not ship. Neither does the island, Atlas 8x8, MoreTuning, MTNet or any
wheel mod. The tanker addon's own table edits are unrelated to its pump (they add
`Vehicles_Deprecated` as a parent and carry a stray `Vista_GTR` row), so the pump folds
in as a blueprint-only change.

Hence `compats.json`: a variant lists the paks it is built to sit WITH, and every shared
blueprint is sourced from their copy (`lab.source` mode `only:A|B`), so their change
travels in our bytes. Folding Duallys and the pump into the default leaves exactly one
compat, for the cargo boost. Every variant packs the same pak FILENAME so two of ours
cannot be installed at once.

### The tanker fuel pump is half blueprint, half ROW (5 Oct 2026)

`MTTankerFuelPumpComponent` on the blueprint is only half the feature. The vehicle's table
row needs `bHasFuelPump` too, and vanilla pairs them exactly: the four vehicles carrying the
component (Jemusi_Tanker, Brutus_Tanker, Dinky_Tanker, Brutus_FireEngine) are the four rows
with the flag. A component without the flag is inert, which is how Vehicle Labs shipped
Kira_Tanker and Atlas_6x2_Tanker looking right and pumping nothing: the mod shipped no
tables.

Merging `vehicles_tankers.json` into `vehicle_mod` (user's call, 5 Oct 2026) therefore ends
the mod's table-free property, and that is the whole cost: `Vehicles_1`, `Vehicles_Truck`
and `Vehicles_Trailers` are contested by the island, Capitalist Economy, Atlas 8x8 and the
island's own compats. Shipping them means a variant per table-owning mod, which is exactly
why the pumps were a separate pak before.

Two rules came out of it:

- **Build-time and install-time are different questions.** Building the vanilla-based
  variant on this machine is fine -- it is for other people. INSTALLING it here would revert
  the island's tables. The check belongs in `--install`, which now refuses any shipped
  variant not built on every installed pak it shares a file with.
- **The local build is the answer for the author's own game.** `python build.py` sources
  blueprints from third-party and tables from whatever currently wins, so it layers the
  island, Atlas and CapEcon automatically and deploys above them. Verified: our
  `Vehicles_Truck` keeps all 29 rows of the Atlas compat it was built on, `Vehicles_1` keeps
  the island's `Vista_GTR`, and all nine tanker rows come out flagged.

### Don't ship world-partition cells from a compat (14 Oct 2026)

Atlas 8x8 and Overlord HX8 ship rival copies of one vanilla cell,
`_Generated_/2FDNMCAFPUS3ZKEERFVDNPYA7`, the Heavy Duty dealer: vanilla has no dealer
spawner there, Atlas adds three, the HX8 adds one, and both wrote theirs at the SAME
coordinates. Four attempts to make them coexist, all rejected by the game:

| attempt | outcome |
|---|---|
| merge: Atlas's copy + the HX8's spawner cloned in | both at one coordinate, HX8 inside the Atlas truck |
| HX8 moved to a fourth bay along the row | still invisible -- duplicate actor LABEL (below) |
| same, with the label fixed | still invisible |
| ship the HX8's own copy verbatim | **corrupt data** on load |

So: a pak may ship blueprints and tables, but shipping a cell someone else also ships
is not a road. Cell streaming validates per-actor metadata the pak cannot fully satisfy,
and the failure modes are an invisible actor or a corrupt-data crash, never a clear error.
Dealer bays belong to whichever vehicle mod owns that cell; the way to have both is to
not install two mods that fight over one bay.

**The Extras label is the actor's identity, not the export name.** Found on the way: Extras
is `count + label + FGuid + padding`, and the level registry keys by that label.
`clone-cross-cell` cloned it verbatim and only renamed the export, so a merged cell carried
two actors called `MTDealerVehicleSpawnPoint92` and one silently never appeared. It now
writes the clone's own unique name into the label. Worth keeping even though the cell route
was abandoned -- any future actor clone would have hit it.

**Prune the stage by the config, not the manifest.** lab removed only files the manifest
remembered, so a cell dropped from compats.json stayed staged and kept shipping two builds
later. It now sweeps the stage down to the current asset list, extensions included -- a
`.umap` shipped without its `.uexp` is a guaranteed load failure.

**And a diagnosis correction.** A crash during this sequence was blamed on removing dealer
actors a save knows. The crash report said otherwise: the island's `ModBC69864565A_C`
archetype assert, which also fired on 3 and 4 Oct before any of this. Read
`%LOCALAPPDATA%\MotorTown\Saved\Crashes\<newest>\CrashContext.runtime-xml` BEFORE
theorising; there is no MotorTown.log in this install.

### Pak facts learned along the way

- **Patch index wins, then filename.** The digits before `_P` decide
  (`Foo_2_P` = 2, plain `Foo_P` = 0), so no z-prefix beats a `_1_P`. This
  supersedes "Pak Load Order Gotcha" and "Pak Load Order Workaround" above.
- **Paks in subfolders of `Paks/` mount too.** That's how `LogicMods/` and
  `~mods/` work. `Paks/_disabled_redundant_compats/` kept four redundant
  island compats loaded, which is consistent with the intermittent RF_NeedLoad
  startup crash. To disable a pak, move it OUT of `Paks/`; it now lives in
  `Content/_disabled_paks/`.
- **The un-prefixed island name is safe, verified 5 Oct 2026.** Dropping `zzzz_`
  removed the comment warning that Majas Trailerworks would then win Golima's
  `Semi_Body` back. It no longer applies: the island ships only two `Cars/` assets
  (`Crany` and `Vista/V8C52`), and a path-by-path comparison of `Arini_P.pak` against
  every installed pak shows it shares NOTHING with Majas. What does out-sort it is
  what should: its own compat (106 files, by design), CapEcon and the tanker addon on
  the vehicle tables.
- **Parallel MTBPInjector runs used to fail silently.** UAssetAPI opened the
  `.usmap`, `.uasset` and `.uexp` files exclusively, so concurrent runs died
  with an IOException and produced empty output. Fixed in the UAssetAPI
  submodule (`FileShare.Read`) on 2026-09-10.

### Crany: reopened with a new idea

> **Shipped (11 Sep 2026).** Probe 9's joint crane is in `vehicles.json` as the
> Crany `modify` entry. It's a blueprint only: the winch stays in its vanilla
> `Crane0` slot, with no mesh and no table change. Controls: Swing A/D, Boom W/S,
> Telescope (both stages) and Winch by click. It runs through the new
> `injector_ops` modification type in `build_vehicles.py`: raw injector steps
> through the blueprint chain, with `{vanilla}` standing for the extracted content
> folder (donor blueprints). It ships in the base and server paks. Compat layers
> prune `Cars/`, so they carry no Crany and need none. The old winch-mount entries
> for 10 vehicles were removed from `vehicles.json` the same day, because mounts
> are the separate `vehicle_mod/` mod. The probe history below is the reasoning.
>
> **One-sided joint limits (11 Sep 2026).** A twist limit is symmetric around the
> joint frame, so Crany's first raise joint (±40°) let the boom drop 40° into the
> truck and spin. Every vanilla one-sided joint shifts the centre with
> `ConstraintInstance.AngularRotationOffset` roll set to the limit angle:
> GolimaRotator Crane2 is R35 with limit 35 (0–70°), Brutus LowerArm R55/55, Kira
> Tilt R18/18. Crany's raise joint now uses R20 with limit 20, i.e. 0–40° from
> level. Set it with `--rotator ConstraintInstance.AngularRotationOffset=0:0:20`.
> Don't `--drop` the offset when copying a donor joint; re-aim it instead.

`vehicles.json` records two dead ends:

- `_crany_finding`: physics constraints crash on vehicle exit.
- `_crany_dropped`: `crane_winch` was dropped because `MTCraneComponent` has
  no `Net_` fields.

Neither knew the rules above. What is new:

- **The slot already exists.** Crany's row is in `Vehicles_Deprecated`, which
  is reachable because the island's `Vehicles` composite adds that table, and
  it already fits `Crane0 = Winch_Tow_01`.
- **The socket already exists.** `Crany/Boom4` has a cooked `Crane0` socket at
  the boom tip (573.8, 0, 316.6), the kind of socket the game honours.
- **The replication argument is unverified.** `Boom1..4` are
  `bReplicates=True`, and a scene component replicates its relative transform,
  so the boom pose may replicate even though `MTCraneComponent` replicates
  nothing. Needs a two-client test.
- **The booms are kinematic** (driven by `MTCrane`, with no simulated body).
  That is the same failure family as a carrier without a weld body.
- **GolimaRotator's winch control is a control-panel seat.**
  `CraneControlPanelSeat_L` (SeatType ControlPanel, 16 controls) is entered
  through `CraneInteraction_L` (`EnterVehicleChildSeat`). It is not a bare
  `Crane0_In/Out` interactable.

**Baseline (reported on 1 Sep 2026, untouched Crany).** The winch spawns
and hangs from `Boom4`'s tip, but it is inert:

- remote in/out does nothing;
- there is no motor sound;
- the rope gains no tension when the boom lifts;
- swapping the winch part changes nothing.

Later reports that day came from builds that also carried an authored
`MTWinch` (the dropped `crane_winch`), so they don't count as baseline. The
slot and the spawn work; the winch itself does not.

Probe ladder: one launch per step, stop at the first answer. Build probes
with `lab.py --name Arini_CranyLab`, so the pak sits beside the mounts lab pak
instead of replacing it.

1. **Does the crane component make the winch inert?**
   `vehicle_mod/crany/probe1_no_crane.json` drops `MTCrane`'s SCS node
   (`remove-scs-node`) and changes nothing else. The booms won't move. Check
   remote in/out, then pulling, then the crane seat.
   - **RESULT (10 Sep 2026): the winch came alive** (reels in, rope tightens, motor
     sound), and the crane seat moved nothing, as expected. That makes it this branch:
     `MTCraneComponent` blocks or resets the winch.
   - **Winch comes alive:** `MTCraneComponent` blocks or resets it; its
     `Winch` pointer stays null. Next, build a crane WITHOUT that component:
     simulated booms, `vehicle-constraint`, and winch controls on the existing
     `CraneSeat`. That seat is an `MTSeatComponent`, the same class as
     GolimaRotator's control-panel seat, so its `Controls` can hold
     `Crane0_In/Out`. The old exit crash came from constraints and
     `MTCraneComponent` together, a combination this route avoids.
   - **Still inert:** the placement is the problem (a winch on a boom moved
     directly by the crane component, five levels deep). Next, put the same
     winch on a static carrier under `Mesh` (the mounts recipe) to prove
     Crany can run a winch at all.
2. **Can a joint swing the crane with the winch still alive?**
   `vehicle_mod/crany/probe2_swing.json` keeps probe 1 and adds two things.
   - **Swing joint `Constraint_Top`:** a copy of GolimaRotator's turn joint,
     `Constraint_Crane1`, with `CraneTop` against `Mesh`. Pivot at
     `CraneTopPivot` (-221.58, 0, 187.24), rot P90 so the twist axis is
     vertical, limit ±180°. `bPTOHydraulic` is off and `AngularMaxForce` is
     120000, because the top weighs 6000 kg.
   - **`CraneSeat` becomes a `ControlPanel`** with Swing Left/Right, set as
     `ControlType Constraint` on `Constraint_Top` with ±1, plus Winch In/Out
     (`InteractionByActor Crane0_In/Out`), copied from GolimaRotator's panel.
     Watch for GolimaRotator's labels: one is "Top Left Winch  In", with two
     spaces.

   Tools: `vehicle-crane-joint` copies a tuned `MTConstraintComponent` from a
   donor blueprint and re-aims it: components, frame, dropped props,
   `--bool`, and dotted `--float` paths. `vehicle-seat-controls` sets
   `SeatType` and copies chosen `Controls`, with a component override and a
   new label.

   **Result (10 Sep 2026):** the crane seat shows the four controls, and getting
   into the vehicle doesn't crash.

   Probe 3 (`probe3_raise_extend.json`) builds the whole crane on top of probe 2.
   - **Boom masses:** Boom1 1200 kg, Boom2 800, Boom4 600, set with
     `set-component-props`. Crany's booms have no mass override, and a mass
     computed from their collision volume would be too heavy for GolimaRotator's
     hydraulics.
   - **`Constraint_Boom1` (raise):** from `Constraint_Crane2`, `Boom1` against
     `CraneTop`, pivot at `CraneBoomRaise` (-432.23, 0, 302.99), rot Y90 (the
     boom points +X while GolimaRotator's points −X), ±40°, AngularMaxForce
     150000. The donor's `SecAxis2` and `AngularRotationOffset` are dropped
     (GolimaRotator's rest angle).
   - **`Constraint_Boom2` / `Constraint_Boom4` (extend):** from
     `Constraint_Crane3`, frame at the `CraneBoomSlide_*` sockets
     (-239.31, 0, 323.23), rot P4.32 (the slide tilt), travel 500 and 400.
     `DisableCollisionComponentNames` lists every boom piece and the top.
   - **`Boom3` rides along inside `Boom2`:** its mesh has no collision
     (`BodySetup` without `AggGeom`), so it cannot be a joint piece.
   - **Seat:** 10 controls.

   **Keys (10 Sep 2026, from the panel's own key hints in probe 4).**
   - **Where panel keys come from.** An `MTControlPanelControl`'s key is its
     `KeyMapping` number. The game's code turns that number into a physical key;
     no config file, input asset or widget lists the pairing.
   - **The pairing:** 1 = A, 2 = D, 3 = W, 4 = S. Numbers 5 and 6 show NO key
     hint; vanilla uses them only for Brutus FireEngine's throttle. So a panel has
     at most four keyed controls.
   - **Not what Crany used before:** its native crane (`MTCraneComponent` with
     the CraneOperator seat) had its own input actions in DefaultInput.ini:
     `Crane_Top_Rotate` A/D, `Crane_Boom_Raise` W/S,
     `Crane_Boom_Telescoping_Extend/Retract` F/V. A control panel does not use
     those actions.
   - **Probe 5** (`probe5_keys_asdw.json`): Swing 1/2 (A/D), Boom 3/4 (W/S),
     Extend 5/6, to see whether 5/6 respond to any unhinted key.
   - `vehicle-seat-controls` picks take a fourth field, the key number:
     `donor>component>label>key`.
   - **Probe 5 result (11 Sep 2026):** A/D swing and W/S boom both work, the
     right way round. F and V do nothing. Probe 6 (`probe6_extend_keys.json`)
     adds Extend controls on key numbers 5–14, labelled with their number, to
     find whether any number means F, V or the mouse wheel. Vanilla uses 5/6
     only for Brutus FireEngine's throttle, and in driving the throttle is on
     the wheel.

   **Probe 6 result (11 Sep 2026): a control panel has exactly four keys.**
   Key numbers 1–4 are A/D/W/S; 5–14 show no key hint, and F/V do nothing. Any
   other control is click-only. One control can drive several joints: GolimaRotator's
   outrigger controls put the first joint in `ComponentName` and the rest in
   `ComponentNames`. `vehicle-seat-controls` accepts `Joint1+Joint2` for this.

   The user wants W/A/S/D for swing and boom plus F/V for the telescope. Only
   Crany's NATIVE crane has that layout (`Crane_Top_Rotate` A/D,
   `Crane_Boom_Raise` W/S, `Crane_Boom_Telescoping_Extend/Retract` F/V).

   **Probe 7** (`probe7_native_crane_winch1.json`) goes back to the vanilla
   blueprint. The boom-tip socket on `Boom4` is renamed `Crane0` → `Crane1`
   (`Boom4` is used by Crany only), and Crany's factory winch moves to `Crane1`
   in `Vehicles_Deprecated`. The question: does `MTCraneComponent` kill only its
   own `Crane0` winch? The joint-based crane (probes 2–6) stays the fallback.

   **Probe 7 result (11 Sep 2026):** the native W/A/S/D + F/V crane works
   perfectly, but the control list vanished: the vanilla `CraneSeat` is
   SeatType `CraneOperator`, and the list only came from our `ControlPanel` seat
   type. Winch status not reported yet. **Probe 8**
   (`probe8_native_seat_controls.json`) keeps SeatType `CraneOperator` and gives
   the seat `Controls` anyway, Winch In/Out on `Crane1`, to see whether a native
   crane seat shows a list.

   **Probe 8 result (11 Sep 2026):** a `CraneOperator` seat DOES show a control
   list: the panel appeared with Winch In/Out beside the native crane. The winch
   itself was gone. Most likely cause: the saved vehicle, not the build. An owned
   vehicle keeps the parts it was bought with, and the row's factory `Parts` only
   apply to new vehicles. That Crany had its winch in `Crane0`, which no longer
   exists after the rename, so its new `Crane1` slot is empty. Check before
   concluding anything: fit a winch into `Crane1`, or spawn a fresh Crany.

   General rule: **after renaming or moving a slot, test on a newly bought or
   spawned vehicle, or refit the part.** An old save hides the result.

   **Probe 8, winch refitted in `Crane1`:** the winch hangs from the boom tip but
   won't reel in or out, and the crane doesn't pull. So `MTCraneComponent` kills ANY
   winch on the vehicle, not only its own `Crane0`. Native F/V is ruled out.

   **Probe 9** (`probe9_joint_crane_final.json`) is the joint crane from probe 3
   with probe 7's `Crane1` winch, so the refitted part stays. Seat controls:
   - Swing A/D (1/2) and Boom W/S (3/4).
   - Telescope Out/In on key numbers 5/6, each driving `Constraint_Boom2` +
     `Constraint_Boom4`. The numbers have no icon, but they might be the mouse
     wheel: vanilla uses 5/6 only for Brutus FireEngine's throttle.
   - Winch In/Out on `Crane1`, click-only.

   **Probe 9 result (11 Sep 2026): the working Crany.** Swing A/D, boom W/S and
   the winch (reels, and pulls while the boom raises) all work. The only gap is
   that the telescope has no key: numbers 5/6 have no icon, and neither F/V nor
   the mouse wheel moves it. Clicking works. Key numbers 1–4 = A/D/W/S are the
   two walking axes, so 5/6 presumably map to some other input; the user is
   trying single keys (Space, Shift, Ctrl, Q/E/R, mouse buttons).

   `vehicle-crane-joint` and `set-component-props` share `ApplyPathEdits`:
   `--drop`, `--bool`, `--float`, `--vec2` and `--names`, each taking dotted
   paths into structs.
3. **Works locally:** test with two clients on the dedicated server before
   shipping. `MTConstraintComponent` replicates (`Net_HydraulicControl`,
   `Net_TargetPosition`).


## DEFINITIVE: Utility Slot Cap Is 10 — Three Probes, Same Answer (10 Sep 2026)

`EMTVehiclePartSlot` declares exactly **Utility0..Utility9** (UInt16 205..214,
plus a `UtilityMax=215` sentinel) in the cooked game binary. Longhorn_Semi
in particular has `Utility0` and `Utility1` declared as physical
`MTVehicleUtilitySlotComponent` exports inside its SimpleConstructionScript,
which also acts as a per-vehicle cap. Reclaiming those BP slots lifts the
local cap to 10 — past 10, no path exists from a pak.

### What broke each probe

| Probe | Setup | Game-side observation |
|---|---|---|
| 1. 100-mount disk write | Wrote Utility0..Utility99 (UInt16 205..328) into Longhorn_Semi's SCS | 10 slots visible; integers 239..328 invisible. No crash. |
| 2. Reclaim + 11 mounts | `remove-scs-by-slot --slot Utility0/Utility1`, then write Utility0..Utility10 | 10 slots visible; Utility10 invisible. No crash. |
| 3. Reclaim + 11 mounts + `add-slot-queries Utility10=NONE(VehiclePart.VehicleKeySpecific)` | Same as 2 plus a row map entry for Utility10 | 10 slots visible; query map entry ignored. |

### Why the cap holds

The engine's `StaticEnum<EMTVehiclePartSlot>()->GetNameByValue(slot_int)`
is what renders the slot label in the parts UI. The reflection is built at
cook time from the declared enum entries; integer 239 falls outside the
declared range, so `GetNameByValue` returns `NAME_None` and the UI walks
on. The `StaticEnum` reflection table lives in the cooked binary — not in
any mod-shippable asset — so a pak cannot reach it.

`EnsureEnumMember` (see tools below) registers Utility10+ in *UAssetAPI's*
local EnumMap so writes succeed. That fixes the serializer's
"usmap offers [...]" hard-throw but cannot reach the engine.

### Probe-specific tooling

**`EnsureEnumMember(UAsset, "enum::Member")`** — added to `MTBPInjector`,
called from every `EMTVehiclePartSlot` write site
(`vehicle-utility-slot`, `add-slot-queries`, `edit-row-map`,
`set-row-array`). Writes through as UInt16/N, picks the next free integer
in `UsmapEnum.Values`, no usmap file edit. Currently dormant past Utility9
in-game; live for any future write that lands on an undeclared enum value.

**`remove-scs-by-slot --slot UtilityN`** — sibling of `remove-scs-node`.
Drops the SCS node whose template carries `PartSlot=<slot>` from
`RootNodes`/`AllNodes`/`ChildNodes`; template exports stay in the package
unreferenced (no index shifts). Slot-form lookup is needed because vanilla
BP names don't follow a predictable convention: `Longhorn_Semi` stores
Utility0 under `MTVehicleUtilitySlot` (no suffix) and Utility1 under
`MTVehicleUtilitySlot1`.

**`vehicle_mod/build.py:parse_point` / `parse_points`** — per-point
rotation support, three accepted shapes per mount:

```jsonc
[x, y, z]                              // position only
[x, y, z, pitch, yaw, roll]            // position + rotation (degrees, body space)
{"pos": [x, y, z], "rot": [pitch, yaw, roll]?}
                                       // named form, rot optional
```

`rear_winches` and `utility` both accept any of the three. Default
rotation is `(0, 0, 0)`. Boolean sneaking-in (Python `bool` is an `int`
subclass) is currently accepted as `0`/`1`; tightening that would
surface, not silently swallow, future typos.

**`vehicle_mod/build.py` reclaim** — when a vehicle's catalog reports
`utility_slots: [Utility0, Utility1]` (BP-owned components), the build
emits `remove-scs-by-slot --slot UtilityX` ops BEFORE the new
`vehicle-utility-slot` op, and subtracts reclaimed slots from the `taken`
filter so the user's mounts claim those slot IDs sequentially.
`Longhorn_Semi` reclaim is currently hardcoded-on when utility mounts are
specified; alternative: `Add "off": true` to leave the BP untouched.

### Reflection vs queries-map (sidebar)

AGENTS.md notes four vanilla vehicles (Trailer_Carry, Vulcan, Tavan,
EVan) declare utility slots via the row's `SlotSupportedPartsQueries`
map alone, with no `MTVehicleUtilitySlotComponent`. Probe 3 should have
surfaced Utility10 via that path on Longhorn_Semi — it didn't. The
mechanism that explains the discrepancy: the queries map drives slot
rendering *only* when the BP has no SCS utility components. On an
SCS-equipped vehicle, the SCS path is the source of truth and the
queries map never gets a vote. The two paths co-exist; they don't stack.

### What would actually lift the cap past 10

- **ASI loader / DLL injection** that hooks `StaticEnum<EMTVehiclePartSlot>()`
  at runtime, calling its `AddEnumValue("Utility10", next_int)` etc. at
  `DLL_PROCESS_ATTACH` before reflection registers. Same effect that
  `EnsureEnumMember` does in-memory within UAssetAPI, but extended
  engine-side. Requires shipping a DLL alongside the pak; not a
  pak-only mod.
- **Native UE plugin** packaged as a `.uplugin`, mounted via the
  game's plugin loader. Same effect, more legitimate surface area;
  requires the same toolchain change.
- **Vendor patches `EMTVehiclePartSlot`** in a future MT release.
  Authoritative; out of our hands.

Pak-only modifications have no further reach.

## DEFINITIVE: Game Updates vs Hand-Built Raw Exports (30 Oct 2026, 0.7.20 build 1146)

The 0.7.20 island crashed every load with `ContainerAllocationPolicies.cpp:14 ...
invalid size of -1895825408 with element size 8`. The cause: 0.7.20 inserted
`bRequiresDiscovery` + `MotorpediaDiscoveryGuid` at the HEAD of
`MTDealerVehicleSpawnPoint`'s own property list, and the injector wrote dealer
actors as raw unversioned blobs behind a FIXED header (`00 02 02 02 03 02 39 03`
= slots 0, 3, 7, 65). Every slot moved by two, so the loader read garbage as an
array count.

Unversioned slots run over the class's OWN properties first, then each super's
(`Usmap.GetAllProperties` order). The header is a list of uint16 fragments:
skip in bits 0-6, is-last in bit 8, value count in bits 9-15.
`UnversionedHeader()` now builds it from the mappings;
`MTBPInjector unversioned-header --mappings M --class C --props a,b` prints it.
The 0.7.19 mappings reproduce the old bytes exactly.

**No layout check sees a hand-built blob.** reserialize.py and raw-export scans
only read assets that were serialized through UAssetAPI. After every game update,
diff the usmaps (`shifted()` in MoreTuning's Rebase/reserialize.py) and grep the
injector for fixed header bytes. Still hardcoded, and correct on 1146: the
StaticMeshActor header `00 02 3c 03` and the RootScene header `05 05`.

**How it was found:** cutting the pak down did not work (a crash that survives a
cut tells you nothing new). Building up did. Each step pak adds one layer:
- S0 cooked assets;
- S1 static meshes in `Jeju_World`;
- S2 fog + world map;
- S4 BP actor cells;
- S5 delivery points + cargo table;
- S6 dealers + vehicles + vehicle table;
- S7 labels + FX;
- S8 foliage (the full build).

S6 crashed and pinned it. Each step's map comes from running `inject-static` /
`clone_bp_actors.py` with a filtered copy of `map_work_changes.json`. The clone
stage writes ModLabels to `MOD_CONTENT_ROOT`, so a step pak has to copy that in
itself.

**Mappings after an update:** mt_loader dumps `Binaries/Win64/Mappings.usmap` from
the running game, but only for classes that were loaded at the time. Merge it
over the last full dump with `merge_usmap.py <new> <old> <out>` (new layouts
win, missing classes are filled in).

**World map:** GameResource references BOTH the tile manifest
(`MapTilePrototype/FullIslandR4Sharp/Manifest`) and `T_WorldMap_Jeju`, and the
in-game map visibly draws the single texture. So ship both from one image and
one set of bounds. Ship only the tiles and the map shows vanilla's picture
stretched over our bounds: "everything offset, island missing".

### A map icon exists only while its actor is loaded (30 Oct 2026)

Garages, fuel pumps and parking cloned into WP cells showed on the world map
only when the player was near: cell streamed out, actor gone, icon gone.
Vanilla keeps these (and its `*MapIconActor` icon-only actors) in the
persistent level. So every icon-bearing placeable is `inject_into_main` in
`bp_registry`, verified in game for garages, pumps and both parking types.

`main_inject` used to also mean "source and destination are the same package",
so references were passed through instead of remapped. That held for every
source until parking, whose vanilla sources live in cells. CloneBatch now
compares `FolderName`. Same package: pass-through. Otherwise: the normal
cross-package remap.

The replicated-actor version of the same symptom (Wuschel): a garage spawned
at runtime on a server only exists for a client within net relevancy range.
The fixes there are bAlwaysRelevant, a larger NetCullDistanceSquared, or
shipping it in the level. The baked `MapIconLocations_<map>.json` only covers
CarWash and HoseReel and is not the mechanism for these.

## DEFINITIVE: Roads (minimap, GPS, AI) Are Editor Splines (30 Oct 2026)

Injected `MotorTownRoad` actors join the game's road graph. Probe: a clone of
vanilla `MotorTownRoad_1120` in the persistent level showed on the map and
routed GPS. MotorTownNavigation's 36 MB baked blob does not block new roads.

A road is three exports: the actor, its root `Spline`
(`MotorTownRoadSplineComponent`) and an empty `RoadSplineMetadata` under the
spline. Spline points AND the actor's `SplineBounds` are LOCAL to the root
component, so a clone moved and turned is a valid road elsewhere. Converting
`SplineBounds` to world space is wrong (vanilla's equals the local point extents).

`SplineCurves.ReparamTable` (distance -> key) is baked in the asset, 10 steps per
segment. `RewriteSpline` rebuilds it with UE's GetSegmentLength (5-point
Gauss-Legendre on the Hermite derivative); `check-spline-reparam` reproduces
vanilla's table to 4e-7.

Workflow: an actor labelled `Road_<Name>` with a Spline component -> `ue.py`
writes `static_meshes_parts/roads.json` (points local to the spline + its world
transform, editor coords) -> `clone_bp_actors` adds the import offset and clones
registry `Road` per spline with `spline_points` / `road_float` / `road_int`.
Optional Blueprint variables, named as MotorTownRoad's own properties:
`SpeedLimitKPH`, `LaneWidth`, `NumForwardLanes`, `NumBackwardLanes`, and bools
`Offroad`/`Dirt`/`Gravel`/`NoAI` folded into `RoadFlags`. Closed loops are
exported open.

### GPS needs the baked graph too (2 Nov 2026)

A cloned road draws on the minimap but GPS ignores it: routing runs on
`MotorTownNavigation_1.GraphData.Nodes` (`MTRoadGraphNode`, raw export, 17,687
vanilla nodes), not on road actors. `road_nav.py` appends two lanes (+-300 cm) per
road with chain and junction edges, joins any dead end within 250 m of a vanilla
main-island node to both of that road's lanes (both ways), and gives the joined
network `IslandId` 0. It runs in build.bat right after `inject-static`, on the
final map, because nodes name road exports by number. Re-running strips its own
earlier nodes first. Confirmed in game: routes along our roads work.

### Road colour on the map is the RoadFlags surface bits (2 Nov 2026)

White = 0 (normal road). Cream = Dirt/Offroad (2 or 3, also 155). Brown = heavy
off-road, which needs the **Mud** bit (256): vanilla's 393 =
Mud|NoCompanyAI|NoAI|Offroad. Nothing else differs between vanilla road actors.
`road_tiles.py` gives snow roads 393, the other tiles 3, and bridge meshes 0.

## DEFINITIVE: Foliage RAM Is Physics Bodies; Collision Lives in Its Own Short-Range Cells (3 Nov 2026)

Measured in the editor with a temporary 250k-instance HISM: **~415 B per foliage
instance, ~2,185 B more per physics body.** Foliage cells sit on the Landscape grid
(range 153600 + 25600 pad, ~1.8 km), but the build only drew to 350 m, so ~170k
tree bodies (~505 MB of foliage at the median of 300 forest positions) stayed
resident far from anything that could touch them.

`MTMI_FOLIAGE_SPLIT_COLLISION=1` splits each tile in two:
- **render cell** (Landscape grid, long range): every mesh, `NoCollision`;
- **collision cell** (`folc|<tile>`, MainGrid **level 1** = 25600 cells = exactly our
  tile, `grid-levels-index 1`, hier level 0): only the solid meshes, components
  `bVisible=false`, `bHiddenInGame=true`, `CastShadow=false` (`hidden` in the
  make-foliage-cell spec).
Bodies then exist within ~400 m of a player. Modeled result: 505 -> 173 MB median,
694 -> 239 MB worst. Both client and server register both sets (cell parity);
`COLLIDABLE_ONLY` under the split empties the render cells and keeps the collision cells.

### The meshes were built for an engine feature MT does not run

MT ships `r.Nanite.ProjectEnabled=False`. Nanite-flagged meshes therefore drew an
uncontrolled fallback, with no LOD chain, and shipped dead Nanite data. Corn held
its 12.8k-tri mesh out to 160 m. The foliage meshes in MTMapAddon now have Nanite
off, real LOD chains, and LOD2+ sections on `*_Static` material copies (the master
with `MF_Wind_Bend` deleted), so distant foliage does no WPO work and no shadow
re-rendering. Small plants cast shadows only at LOD0/1 (`enable_section_cast_shadow`).

Turning Nanite off exposes the SOURCE mesh, which can be several times the fallback
the game was drawing (grass 1650 vs 820, corn 37k vs 12.8k). Set LOD0's reduction to
roughly what the game drew before. Quadric reduction also drops small sections
(corn's yellow tops below 80%), so check sections per LOD.

### Render harness: SceneCapture2D, not HighResShot

With the editor in the background, `HighResShot` writes nothing and `ProfileGPU` reads throttled frames. A temporary SceneCapture2D can
`capture_scene()` and then `read_render_target_pixel` (which forces a GPU sync), giving honest
relative full-scene timings. At 3.4x the tree draw distance the GPU time was
unchanged (17-22 ms per view) on the new LODs.

### Cooking single packages wipes the cook dir

`-run=cook` without `-iterate` is a full cook and deletes `Saved/Cooked/<platform>`
first, even when you list packages. Cook to `-OutputDir=<scratch>`, pass packages
via `-MAP=/Game/A+/Game/B` with `-cooksinglepackagenorefs` (`-PACKAGE=` is ignored),
run under `MSYS_NO_PATHCONV=1`, and copy the files in.

## External guide: Dmgvol/UE_Modding (read 7 Nov 2026)

The guides are generic UE advice, shown on other games, so treat them as leads to test, not facts.

- **Legacy .pak is right for Motor Town.** The game ships only `MotorTown-Windows.pak` and no `.utoc`/`.ucas`, so
  IoStore tooling (retoc, ZenTools) doesn't apply. `MTMapAddon` already has `bShareMaterialShaderCode=False`, which
  the guide calls required for custom materials.
- **New skeletal meshes on a game skeleton** (`IntermediateModding/ChangingSK.md`):
  - Stand-ins (skeleton, physics asset) go at the game's exact path and are never packed. We do this:
    `/Game/Characters/Models/Skeletons/SK_MTCharacter` in the editor, `import_prchars.py`.
  - The guide builds the stand-in skeleton from the game's OWN mesh, so the bone set and order match the game's.
  - Ours comes from the Synty rig. It lacks MT's `Hand_L/R_Hold`, `_ik_*` and `*_end` bones. If the Pro Racer
    characters animate or hold items wrongly in game, rebuild the stand-in from an FModel export of an
    `SK_Character_*` mesh.
  - The armature must be named `Armature`, or the FBX import adds an extra root bone.
- **Materials on skeletal meshes** must be compiled for them at cook time. A cooked game can't add that later. So
  character MIs parent the game's own character MI, `/Game/Env/Materials/MI_PolygonCity_Characters_01_A` (texture
  parameter `BaseColor`), which goes in the editor as a stand-in. The car-body `M_TexturedBody` stand-in is
  probably not compiled for skeletal meshes.
- **Runtime blueprint mods** (`BPModding/DefaultObjects.md`):
  - A mod actor can edit class defaults and DataTables at runtime instead of shipping replaced assets, so mods
    don't conflict.
  - It needs a loader. UE4SS is installed here, but its proxy DLLs look disabled (`.dll2`), and `version.dll` is
    the CapEcon DLL.
  - `ue4ss/UHTHeaderDump` holds the game's class headers, usable for stub classes.
- `BasicModding/DisablingObjects.md`: 0-byte `.uasset`/`.uexp` files at a path remove that vanilla asset. Untested
  in MT.

## Seabed v3 and boat fixes (20 Nov 2026, overnight)

- **A material on foliage needs `bUsedWithInstancedStaticMeshes` saved.** The seabed floor ships as foliage (ISM). The
  editor turns the flag on by itself when it first draws one, but a cooked game cannot: `M_SB_Floor` had it off and
  the game drew the default material. `dc_work/editor/import_seabed.py` sets it on every seabed material.
- **Don't reduce a mesh that props were grounded on.** The 19 Nov in-editor 50% LOD0 reduction of the floor tiles
  (and collision from LOD1) moved the surface: rocks floated or sank in game while Blender's ground check said
  0 cm. v3 exports the floor coarser (8 m, 4 m at dive spots) and imports it unreduced, collision from LOD0.
- **The bathymetry's land mask is the world-map image**, so drawn icons count as land. The north oil rig's icon became an
  islet with a 2 m shelf under the rig. Land blobs under 0.3 km² are now dropped. The rig stands on a 120 m bank
  (`seabed_lib.RIG_BANKS`).
- **Arini's own ground**: `dc_work/editor/survey_arini.py` traces it from above at 25 m, ignoring what floats or
  stands in the water: bridges, quays, pontoons, ships, the rig. Where it is above our floor, ours sinks 1 m under it
  and nothing of ours is placed on it (the same blend as the vanilla landscape, over 300 m). The editor holds no
  landscape, so the vanilla rectangle is covered by a filler floor 3 m under the landscape's own sea floor.
- **The shelf is 77 m deeper** (`seabed_lib.DEEPEN`); `deepen(x, y)` gives the habitat depth, which is what the flora,
  wreck-site and treasure rules use. Treasure spots keep `design_depth_m`.
- **Boats plugin: the row can arrive after the boat.** A class first seen before its vehicle row is loaded fell back
  to a box measured from its bounds (the tanker: 225 x 260 x 228 m, stern up, bow under) and kept it all session.
  `boats.cpp` now asks again every 30 s and swaps a measured box for the row's.
- **Swim: the waves are not a beach.** `leave()` at "40 cm over the float line" fired in every swell trough, mid-ocean.
  The exit is now measured against the higher of the wave line and the still-water line, plus 60 cm.

## Seabed v4 and the 20 Nov review (20 Nov 2026)

- **The FBX importer ignores vertex colours by default** (`FbxStaticMeshImportData.vertex_color_import_option` = IGNORE, and a
  re-import keeps the asset's stored option). Every seabed mesh (plants, rocks, wrecks, floor) shipped white x noise. The
  shared `imp()` from import_kitcars.py never set it; import_seabed.py now sets REPLACE on the task and the stored data.
  Any other vertex-colour asset imported through `imp()` has the same problem.
- **Python cannot wire World Position Offset.** `unreal.MaterialProperty` in 5.5 has no MP_WORLD_POSITION_OFFSET (nor
  material attributes), so a swaying material cannot be built from script. It needs a hand-made master material.
- **The ocean's underwater volume is a box**: `OceanCollisionBoxComponent_1` (vanilla extent Z 10000 at RelativeLocation
  Z -10000, so 0..200 m deep), mirrored by `WaterBodyOceanComponent.CollisionExtents.Z`. Below it the water stops being
  water ("the 3D water cancels out"). `water-zone --ocean-depth D` / build.bat `MTMI_OCEAN_DEPTH` (default 60000, 1.2 km).
- **Grounding on slopes:** checking only the lowest 12% of a prop let the downhill underside hang over a falling floor.
  export_full now samples the lower half and widens the band by the floor's relief under the prop.
- **Tile seams:** every floor tile's border runs straight between 64 m knots of one shared function (edge_z), so tiles of
  4/8/32/64 m steps meet on the same line. Normal and filler tiles share one height formula (3 m under landscape/Arini).
- **"Gaps" in the editor are not gaps:** every spot of the Arini survey with no seabed tile is under the vanilla landscape,
  which exists only in game.
- A hull re-import from its FBX loses the sockets added in the editor (the small boats' SteeringWheel); boat_sockets.py now
  records them.
- **Swim crash** (stack hash E2C52A6B82B2, 17 Nov and 20 Nov): ~1 s after the swim takes over with the plugin's montage
  playing. swim.ini Animation=0; the swim look is to come from the pak.

## Map channels: a composite for the map (20 Nov 2026, probe in game)

Only one pak can own `Jeju_World.umap`, so two persistent-level map mods always overwrite each other (the NFS pack's
`PS_Dealers_P` ships a whole Jeju_World, vanilla + ~3,100 exports). Channels are the DataTable-framework idea for levels:
our persistent level carries one `LevelInstance` actor per slot, aimed at `/Game/MapChannels/Ch_NNNN`, and a map mod ships
only its own channel level. No blueprint logic, no DLL: UE streams a level instance by itself.

- Loader donor: `/Game/DC/Editor/MapChannelDonor` (editor level, cooked): `LevelInstance_0` -> Ch_0001,
  `LevelInstance_1` -> Ch_0002 (shipped by nothing: the empty-slot case). `DesiredRuntimeBehavior` LevelStreaming. The
  WorldAsset soft path is a name-map entry, not an import.
- `dc_work/channels/build_channel.py` builds Ch_0001 from the cooked editor level (rig copy) + inject-static (dealer)
  + clone-batch (road, garage, `main_inject`: a standalone level's actors carry persistent-level extras).
  `dc_work/channels/inject_loader.py <mod>` clones the loaders into a built Jeju_World and stages the channel.
- Three pipeline traps, all fixed: `prune_unused_assets.py` dropped the channel (soft ref only; `MapChannels` is a ROOT
  dir now); `sync_cooked.py` put the editor's rig-only copy back over the injected one (MapChannels is skipped now);
  `cook_dirs.py` ignored `.umap`.
- Still open: whether level instances stream in MT's world-partition map at all, whether dealers/garages/roads keep
  working when streamed, the cost of empty slots, the dedicated server, and 0.7.20's CustomPak.ini (a NEW pak name starts
  disabled until the player enables it), which every channel pak hits once.
- Clone fix from the same day (XeX-ObliViion's mappatch): CloneBatch now remaps (Multicast)Delegate targets and rebases
  their function names. Before, a cloned light's MTComponentLOD.OnUpdate named a random export and never switched on.

### Never run build_boats.sh during an Arini build (21 Nov 2026)

`build_boats.sh` runs `harbour_level.py`, which rewrites `static_meshes_parts/hb_00000.jsonl` (empty while the editor owns
the harbour). build.bat's foliage stage refuses a shard written after its mesh stage ("the editor export changed
mid-build") and stops before packing, even though the content did not change. Cost: the v8 build, 70 minutes. Build
Boater Town before or after Arini, never alongside.

### A shadow cell per persistent-level actor is expensive (21 Nov 2026)

clone_bp_actors gives every persistent-level (`inject_into_main`) actor that no vanilla cell covers its own "shadow" WP
cell, so the area streams. v8's 600 scattered treasure/junk spawners at sea each got one: 723 cell registrations, and
build step 3 went from 9 minutes to over an hour. Treasure spawners (`Treasure_*`) no longer get one -- they render
nothing and the seabed's foliage cells stream every sea tile. Anything else placed in bulk at sea should skip it too.

## The 21 Nov 2026 review: things that were not what they looked like

- **"Vehicles despawn when I go too far" was the dealer TEST DRIVE.** The Sea log's owner line said `seller yes`: the
  sub was never bought. 590 m from its dealer the game stopped simulating its body and threw the driver out. Read the
  `owner ... seller` line before suspecting physics or net relevancy.
- **Floating outcrop slabs were in the PROTOTYPE.** prune_islands judged lump contact by bounding boxes; the rough slabs
  themselves hovered 14-93 cm apart. export_full `settle_lumps()` now drops each lump straight down onto what is under it
  (BVH ray casts), bottom-up, before pruning. Placement grounding was already exact (2.48 M props, worst gap 0).
- **Floating treasure: the build cannot know the visible ground near shore** (the vanilla landscape and Arini have no
  height data in Python, only a blend weight). The Sea plugin settles each `BP_TR_*` cargo by tracing down in game
  (`settleTreasure`, [SeaLife] TreasureRange).
- **The far-east "thin island" is the Hoard islet** (`seabed_lib.HOARD_ISLET`), raised on purpose.
- **Near Arini the floor is the survey of Arini's own ground** (`ls_depth`), so changing `depth()` before that blend does
  nothing there. Harbour basins (`seabed_lib.BASINS`) are applied after it. Braila's shallow approach was Arini's six
  `SM_Env_Dirt_Edge_Ramp` pieces in front of a 250 m deep straight wall; `dc_work/editor/braila_quay.py` removed them
  (transforms kept in braila_ramps_removed.json, RESTORE flag puts them back).
- **ue_exec treats the code as a FILE PATH if any `.py` appears before the first statement** (comments included), not
  only on line 1. Keep `.py` names out of the header comment of editor scripts.
- **The container ship's "moved propellers" were the hull imported at 1.0** (`import_ship_hull.py`) while every
  placement assumes 1.1. Now 1.1.

## The 22 Nov 2026 night: traps worth remembering

- **Sea life and the depth darkness never ran** until 22 Nov: both waited for `sea::base`, read from the drawn water mesh,
  which no session ever found. It now falls back to the ocean's flat surface (-22374). If a sea feature "does nothing",
  check that the log ever found the sea level.
- **Auto-exposure undoes dimmed sunlight.** The depth dimmer also raises the post processes' minimum exposure under water
  ([Depth] ExposureMin), restored at the surface.
- **The underwater view is one material**, `/Game/Env/Materials/Water_UnderWater_PostProcess_Volume` (ocean, lakes and
  rivers). Crisp Sky's `--water-daynight` ships a murkier copy. The water surface gets no diffuse light from local lights
  (only a mirror glint), so a flashlight cannot light the surface from a pak.
- **The editor's Python keeps globals between ue_exec calls.** A leftover `PERF_FAMILIES = ['boats']` turned a later run
  into a boats-only APPLY. Set every control global explicitly in the same call and reset it afterwards.
- **Persistent-level clones scaled worse than linearly** in MTBPInjector register-and-clone: 300 treasure spawners took 3.4
  min, 1,200 took 68 min. FIXED 22 Nov: CloneBatch's unique-label loop scanned every export per suffix try (all clones of
  one source share the label `<src>_MOD`, so clone k tried k suffixes x ~78k exports). A synced name HashSet replaced it;
  2,324 spawners now take 100 s for the whole call, output identical except the random actor FGuids. The dense layout ships.
- **build_dc.sh does not regenerate vehicles_biceps.json.** After changing kit_cars.py (e.g. CARS_DROPPED), run
  `python kit_cars.py vehicles` first, or the rows ship anyway.
- **Rented vehicles end on the game's own timer** (not a table value); the sub "despawning" at the end of a rental is that.

## Heavy editor work runs in the headless worker (22 Nov 2026)

The user's editor (MTMapAddon, level testeziarna) is THEIRS, for level work. Every asset our scripts load in it stays
resident until it restarts: 1,100-file seabed imports and LOD passes took it to 24 GB and froze the PC.

- **Asset work** (imports, LODs, sockets, materials, size checks, texture re-imports) goes through
  `python dc_work/editor/ue_worker.py -f script.py` (or a code string, globals first: `"SB_START=0; SB_COUNT=100; exec(...)"`).
  One `UnrealEditor-Cmd <uproject> -run=pythonscript -script=<wrapper> -unattended -nosplash -nosound -nop4 -nullrhi
  -stdout -FullStdOutLogOutput` process per run, below-normal priority, Remote Execution off (else ue_exec.py could pick it).
  ~10 s startup, ~1.6 GB baseline; the process exits, so its memory is freed. No level is loaded (an Untitled world).
  It saves dirty CONTENT at the end of a successful run, never maps, and fails if a `.umap` changed.
- **Level-READING build steps** (ue.py, map.py) run in `dc_work/editor/ue_level_worker.py`: an off-screen full editor on
  the SAVED level (map.py crashes in a commandlet, it needs a renderer), own -userdir, autosave off, ~5 min. They froze
  the user's editor over a minute per build. `from_editor.py` only asks the open editor whether the level is dirty and
  stops for Ctrl+S if it is. A full editor must end with TerminateProcess: os._exit hung three in DLL detach.
  OPEN (22 Nov): at MTMI_MAP_SCALE=2 the 11,447 px capture reached 39 GB of commit + 13 GB of VRAM. The worker now stops
  its editor under 12 GB of free commit, so such a build fails cleanly; the capture's memory itself is not fixed.
- **Hand-run level scripts** still use `ue_exec.py`: harbour_place.py, place_beside_dps.py, boat_points_place.py (they
  edit the open level), shots.py, survey_depth.py. The surveys freeze it (survey_arini: 77 s), so never put one in a
  chain or run one while the user works.
- **The level editor runs `Content/Python/init_unreal.py`** (copy: `dc_work/editor/init_unreal_comfort.py`, 22 Nov): foliage
  draws to 300 m and the single 3.49M-instance InstancedFoliageActor can't stay selected. Without it Game View pins the GPU
  at 99% / 8 fps and one ortho click selects all foliage (nudge 3 s, undo 4 s). It skips -RenderOffscreen and commandlets.
  Select All on this level opens a modal "are you sure" dialog: never call it from a script.
  `OBJ SAVEPACKAGE ... KEEPDIRTY=true` clears the dirty flag anyway: call `world.modify(True)` after such a backup.
- **Any big capture poisons the editor it ran in** (22 Nov, the real "editor is tanked"): scene textures only GROW in an
  editor, so after map.py every viewport rendered at 11447 x 11447 (SSR.TemporalAA alone 1 GB). `r.ResetRenderTargetsExtent`
  fixes it live, but only once the window draws a frame (not while minimized). Diagnose with `rhi.DumpResourceMemory 45`.
- **No chain saves, quits or restarts the user's editor any more** (v6/v8 did `save_dirty_packages(True, True)` +
  `quit_editor()`; removed).
- **The open editor locks what it has loaded.** It keeps a read handle (no write/delete share) on every loaded package
  -- 634 of 12,616 here, i.e. the level's assets -- so a worker save of one of those fails cleanly ("MoveFile ... Error
  Code 32", file untouched) and the worker exits 1 naming it. So the open editor can never hold a stale copy of a file
  the worker wrote. UE does NOT auto-reload packages changed on disk (the asset registry only emits UpdatedOnDisk); the
  one gap is a package the open editor saved itself this session (no handle left), so after every run the worker asks
  the open editor to reload any changed package whose asset it has loaded and not dirtied. The user sees no prompt.
- **In a commandlet `get_editor_subsystem(StaticMeshEditorSubsystem)` is None**, and the old fallback to
  `EditorStaticMeshLibrary` silently returns -1 from `set_lods` and 0 verts. The subsystem's DEFAULT OBJECT works; the
  worker's wrapper patches `get_editor_subsystem` to return it. (`delete_directory` crashed the worker; `delete_asset` is fine.)

## The seabed meets the vanilla landscape's TRUE edge (23 Nov 2026)

The step on the sea floor where the vanilla landscape ends (ours ~3 m lower) was along EVERY edge: 34,571 of 35,189 edge
vertices (98%) had a step > 20 cm, median 3.3 m. Cause: `ls_w` is 0 over the CSV's whole bounding rectangle, so at the edge
`mesh_z` still sank the floor 3 m under `ls_depth` (100 m CSV, ~30-50 cm off). Two more faults on top: the footprint is not
a rectangle (x < -4080 and x > 4080 have NO landscape south of y 2048, yet got coarse 32/64 m fillers, which cannot meet an
edge between their vertices), and 64 m `edge_z` knots cut the corner wherever a tile border crosses the edge.

Fix: `make_ls_edge.py` -> `ls_edge.npz` (4 m: signed distance to the union of the five landscapes, from ground.npz's own
2 m vertices; the landscape depth at the nearest edge). `export_full.mesh_z` meets it exactly at the edge, sinks to 3 m under
within 40 m inside, and is back to the old surface 80 m inside / 250 m outside (props start ~360 m out, so none move).
Tiles within that band are never fillers (`near_edge`), and borders there use 8 m knots. After: 9 vertices > 20 cm, all at
the (-4080, -4080) corner, where the landscape drops 25 m in 12 m.

`export_full --floor-only N` rebuilds only those tiles in place and writes `game_full/edgefix_rows.json`; `edgefix_apply.py`
puts the rows into the shards (layout.json/collision_sets.json follow the layout). It never touches props, cover or wrecks:
`floor_cover.py --edgefix` re-dresses just those tiles, `wreck_sites/reseat_edge.py` re-seats round-2 wrecks on them.

Meadow cull was the "grass only up close" report: 25-55 m (wide 35-70 m) under ~125 m of murk. Now 100-140 / 110-150 m.

### A spawner's cargo is kinematic, so a winch cannot lift it (23 Nov 2026)

`MTCargoSpawner` spawns its cargo with simulation off (`bSimulateCargo` unset on every vanilla spawner and our clones).
The Sea log's body diag proved it on `BP_TR_LeadPig`: Mesh "collision 3, own/kinematic", the winch `Hook` attached as
a child and nothing moved; after a hand pickup + drop the same mesh reads "3/2S" (simulating). The meshes were never the
problem (all 55 `SM_TR_*` have 1-5 simple convex hulls, BlockAll, like vanilla `Crate_Plastic_01`). Setting
`bSimulateCargo` on the spawners is NOT the fix: the seabed floor's collision cells stream only ~400 m round a player,
so far items would fall through. The Sea plugin (`boats.cpp` `treasurePhysics`) switches a settled `BP_TR_*` to physics
with `Net_bEnableSimulation` + `OnRep_EnableSimulation` (what a drop does), and back to kinematic at 2x TreasureRange
while nothing carries it. Authority only: on a dedicated server nothing switches it.

## Metropolis: Mangalia, the city island (1 Dec 2026)

The city is ONE SCRIPT: `dc_work/metropolis/layout.py` -> `layout.json` (engine-agnostic: roads with lane data,
sidewalks, crossings, buildings with their real mesh sizes, car parks, park, lake, props, lights, delivery points, POIs,
zone, the link road). `blender_proto.py` builds a proxy scene + Workbench flythrough from it for the user to judge;
nothing goes into the UE level until the look is approved. Iterate by changing the script, never by hand.
It was called Constanta until 1 Dec: delivery-point KEYS keep `Constanta_*` (keys never change), labels say Mangalia.

- **Frame:** `design.py` CX, CY, YAW = (-21697, -13593) m, -45 (1 Dec late, user): 8 km of open water off Arini's
  north-west coast, measured to the nearest "land" in the world-map image -- which there is the thin line running out to
  `Road_Auto_003`'s end at (-14.36, -6.74) km, not a real islet (Arini's coast proper is 8.75 km). `place_island.py`
  (GAP) slides the island along the NW diagonal. 22.6 km from the north oil rig; the link road is 8.2 km. The island's
  west ~3 km lies outside the world-map frame (min_x -21.9 km). Everything derived from the frame reads design.py (the
  wave bake's calm patches and domain, clone_bp_actors' Mangalia box, footprint.py): move the island there and rerun.
- **Roads:** curved grid `W(a, b)`, ring road on the coast's 170 m contour, split at every crossing (road_nav joins lanes
  only where road ENDS share a point), pruned; asserts one network, 0 bends over 25 deg, only the 6 cul-de-sacs as ends.
  Classes (`CLASSES`): boulevard/ring/arterial 2+2 lanes, local 1+1, spur 1+1; approaches to major x major crossings
  gain a lane over their last 45 m (merging back after). Mesh width = lanes x LaneWidth + median.
- **road_nav** now reads `LaneWidth`, `NumForwardLanes`, `NumBackwardLanes`, `MedianWidth`, `SpeedLimitKPH` from a road's
  settings: one node chain per lane (forward on the right) plus lane-change edges; roads without LaneWidth are unchanged.
- **The link to the world** is a MotorTownRoad spline with NO mesh, RoadFlags 393 (Mud|NoCompanyAI|NoAI|Offroad), one
  Bezier from a ring crossing to Arini's `Road_Auto_003` end (12.6 km), both ends exactly on the other roads' ends.
- **The lake** (`lake.py`) is a basin dug below sea level in the park: its water is the sea's own surface showing through
  (the ocean lies under the whole island), so swimming, boats and the underwater view are the sea's; it needs a calm patch
  in the wave bake (`mangalia_calm.diff`, with the terminal's). Unproven in game: whether the ocean surface draws inside a
  mesh basin far inland -- probe it with one hole before the build. Fallback: a flat water mesh with no collision.
- **Build plumbing already in place:** stand-in shards `mp_<Label>_*.jsonl` (skipped once the saved level carries
  `<Label>_*` actors), `mpfol_*.jsonl` (furniture as instanced foliage cells, editor coords), `roads_metropolis.json` (read
  by clone_bp_actors and road_nav after roads.json / roads_auto.json; no shadow cell per road). ue.py skips the editor
  folders that are views of mpfol / editor-only lights. The old North Passage shards were moved to `stale_v2/`.

- **v4 (1 Dec, review round):** `geom.py` is the one geometry for both the checker and the Blender preview (the stray
  yellow pieces were zero-length segments: `dedupe` now keeps junction end points exactly, crossings within 1.5 m of a
  vertex replace it). `corridor_checks` asserts every road quad / sidewalk / crossing / road mark inside its corridor and
  aligned, and every tree >= 3 m from anything paved: all 0. No median, no junction widening; bus stops get bays
  (+3 m over 40 m, 15 m tapers). Civic blocks by topology with their vanilla spawners (sources in vanilla Jeju_World:
  PoliceVehicleSpawner_2, FireFighterVehicleSpawner_C_UAID_107C61471EBE10A902_2133864396, AmbulanceSpawner_2,
  BusSpawner2_5). Vanilla counts (Jeju_World, 1 Dec): POI_House 245, POI_Domitory 74, POI_Office 45, POI_Commerical 136,
  POI_Industry 169, POI_School 1, PizzaCounter 2 (PizzaCounter2_2), BurgerCounter 2 (BurgerCounter2_2), Supermarket 7.
  Mangalia plans 900 Home_ (3.7x vanilla) + 300 Work_; pizza/burger templates need the one-point probe first
  (supermarket/fastfood/warehouse/construction/liquid already ship in Arini). Lamps: 600 LampStreet on the boulevard and
  ring + LampFlood per civic yard + LampWall per shop (710 BPs) for the first test; the rest stay mesh poles.

- **To the game (1 Dec, after the user's OK): shards, never the level.** Everything is generated into
  `dc_work/metropolis/stage/` and copied into `static_meshes_parts/` by `stage_install.py` only once the ground meshes
  are imported (`w_import_city.py`, ue_worker) and cooked (`cook_dirs.py /Game/DC/Metropolis`) -- shipped before, the
  city would stand on open sea. `city_shard.py` -> `mp_Mangalia_00000.jsonl` (buildings, towers stacked from PolygonCity
  floors, Home_/Work_ labels ON their buildings, BusStop_ on the shelters, Zone_Mangalia_NN, DP/spawner/POI/lamp/fuel
  placeholders, terrain + surface tiles, the Agigea terminal) and `mpfol_mangalia_furn.jsonl`; `greenery_shard.py` ->
  `mpfol_mangalia_green.jsonl` (ARINI's foliage set -- NatureGreen/Nature trees 01-07, bush_01, grass clump -- so the
  foliage_settings LODs, culls and collision split apply; never other tree assets); `roads_export.py` ->
  `roads_metropolis.json`. The city surface (asphalt, markings, sidewalks + kerbs, crossings, patches, potholes, bumps,
  yards, bays, car parks, park paths) is `blender_proto.py --export-surface`: one vertex-coloured triangle mesh per 512 m
  terrain tile, collision = the mesh. ue.py skips the whole `Metropolis` outliner folder (old previews at old coords).
- **Greenery is organic by rule:** a low-frequency density field (`green_density`) gates every planting, groves of 2-4,
  jitter off any seeding grid, rounded beds with bushes; the park plants clumps with meadows between. Users called the
  even scatter "square".
- **Cells:** persistent-level placeholders inside Mangalia's box get no per-tile shadow cell (clone_bp_actors
  `_in_mangalia`: its own foliage cells stream every city tile; ~1,300 POIs would otherwise queue ~700). Lamp BPs are
  cell clones, one created cell EACH: the first test lights only the 40 LampStreet + 6 LampFlood + 4 LampWall nearest
  the city hall (`city_shard.LAMP_TEST_CAP`).
- **Wave bake:** `mt_loader/tools/sea_levels_bake.py` now bakes a domain grown west/south past the world-map image
  (MIN -3,050,000 / -2,000,000 cm; the plugin reads the domain from the .bin header), Mangalia's land from its coast
  polygon, calm patches at the terminal and the lake. The .bin and Crisp Sky's T_SeaWaveLevels must ship TOGETHER.
- **On Arini's seabed:** the seabed scatter, wrecks and treasure predate the island; ~5,800 sit under its land.
  `footprint.buried()` (the island's own terrain field) drops them in inject_foliage_cells and import_meshes -- only while
  `mp_Mangalia_00000.jsonl` is installed. The seabed floor tiles stay (always under the island's terrain).
- **Decoration** (`deco.py` -> `mpfol_mangalia_deco.jsonl`, ~230k foliage instances, all VANILLA meshes): roof AC,
  vents, dishes, small/big water tanks, roof access, antennas, rooftop railings (FenceTypeA_2), wall AC, fire escapes
  (FireEscape_02 per 300 cm storey). Placement reads each building mesh's own triangles (`w_deco_geom.py` ->
  `deco_geom/`, rastered at 20 cm): roof props only where the roof is flat under their whole footprint; wall props on the
  facade's OUTER plane (window recesses don't count, a ledge stops a fire-escape stack), 1 cm in front of it.
  Vanilla paths differ from the editor's: PolygonCity/Buildings -> PolygonCity/Meshes/Buildings, PolygonConstruction/
  Building -> PolygonConstruction/Meshes/Building (`deco.vanilla`). Draw distances: .env MTMI_FOLIAGE_CULL_OVERRIDES.
- **Its own seabed (1 Dec night):** `seabed_v2/make_mangalia_dist.py` -> `mangalia_dist.npz` (signed distance to its
  coast, the island's land mask); `seabed_lib._mangalia` builds a shelf (to ~31 m at 520 m out) and slope (to ~110 m by
  1.35 km) from it, blended into the shipped floor between MANG_R1 2 km and MANG_R2 3 km of its coast -- beyond that the
  floor is untouched; under the island the floor sinks to 60 m (below the lake basin); `deepen()` is 0 there.
  `export_full.py --mangalia` rebuilds only the tiles round it (119: SM_SB_FloorM_*, game_full/mangalia/, imported by
  `metropolis/w_import_seabed_mangalia.py` into /Game/DC/Seabed/Mangalia -- new names because the open editor locks the
  shipped tiles) and scatters fresh cover into `metropolis/stage/sbfol_mangalia_*.jsonl` (seagrass thinned to 30% and
  starfish to 50%: its shelf is all shallow habitat). `stage/mangalia_seabed.json` lists the tiles it replaces;
  `footprint.replaced()` drops the shipped seabed rows there at build time (floor + cover always, wrecks/treasure only
  where the floor moved: ~10k rows). Rerun make_mangalia_dist.py + export_full --mangalia whenever the island moves.
  Canyon heads and wreck sites ignore Mangalia's area so the rest of the layout stays as shipped. Floor tiles are a
  continuous heightfield and cannot be shared or mirrored without seams; the savings are no tiles under the island,
  the 2048 m @ 32 m deep plain, LODs, and every prop an instance of the existing seabed meshes.
- **The city surface ships as foliage** (`mpfol_mangalia_furn`, cull sm_mp_surf 1.5-2 km): 1.5M triangles without LODs
  would draw from Arini as actors. Its collision cell streams in near a player; until then the terrain 6 cm under it
  carries the car. Terrain tiles stay actors (LODs; the island must show from afar).
- **Traffic lights (probe):** vanilla `TrafficLight_01_C` (Objects/Light, 8 cells; source TrafficLight_56 in
  0CQVO96316ODFBXZTYO1EOVIS) is `_Base_Light_C` + `MTTrafficLightComponent` (LightState Green/Yellow/Red/blinking, a
  material switch) with NO event graph and no reference to a road; MotorTownRoad and MTRoadGraphNode carry no signal.
  AI junction behaviour lives in the baked graph: node `CrossroadId`, edge flags `EF_CrossRoad`, `_LowPriority`,
  `_Turn_*`, and `CrossroadConnectionRoads` on the road. road_nav writes CrossroadId -1 and edge Flags 0, so injected
  junctions are not crossroads to the AI at all -- decoding those flag bits from vanilla is the real "AI stops" work.
  One light is placed as a probe (bp_registry "TrafficLight", city_shard "Mangalia_TrafficLight_Probe").
- **World map + the Town-layer crash (1 Dec evening):** `worldmap_extra.json` `"mangalia": true` makes worldmap.py expand
  take `map_paint.frame()` into the map rectangle and `map_paint.paint()` the island from layout.json (the capture never
  sees it). The first such map crashed the game (EXCEPTION_ACCESS_VIOLATION 0x20) when zooming in on Mangalia with the
  world map's TOWN filter on: a marker-authored zone is tiled into nameless band volumes, and Mangalia's hold residents,
  so the Town layer draws volumes with no name. zones.json gives Mangalia `"fill": false` (import_meshes honours it):
  ONE named volume, like Arini. **2 Dec: that was not it** -- the 01:50 build had ONE named volume (TopViewLines 21
  corners / 42 points, AreaName via ModLabels, built exactly like Arini's) and crashed with the IDENTICAL stack hash
  806FB3C3287F. What only Mangalia carries: cloned POI_PoliceStation / POI_FireStation / POI_School actors, which the
  Town layer is the natural place to draw. They are off now (`city_shard.CIVIC_POIS = False`); unconfirmed until a
  Town-layer zoom over Mangalia survives. Keeping the single volume anyway (no nameless bands is right regardless).
- **The footprint filter only touches the SHIPPED seabed** (sb*/zsm shards, SM_SB_/Treasure keys): applied to everything
  it dropped 95 of 106 city-surface tiles (their rows sit at sea level, under the island's ground) and 16 of Mangalia's
  own floor tiles -- the "no asphalt" and "seabed plates don't fit" reports of the 19:01 build.
- **Dredged water:** `design.CHANNELS` (island-local m) -- the berth basin along the Agigea quay and a 260 m wide channel
  to ~100 m water, 42 m deep (ship clearance rule 30.6 m). terrain_field.py cuts it into the island's flank, seabed_lib
  (via mangalia_dist.npz `channels`) into its shelf. After the shelf existed the berth was 2-5 m deep: check agigea.py's
  berth line whenever either changes.
- **Terminal containers:** single vanilla SM_CargoContainer_Simple (2.5 x 12 x 2.51 m, pivot bottom centre) in blocks of
  6 x 2, 2-5 tiers, each tier exactly 251 cm on the one below, the bottom on the deck top -- no pre-stacked Synty props.
- **The lake:** 12 m deep (was 6) so the Sea plugin's shoals have room (the lake IS the sea's surface); `lake_life.py`
  -> `mpfol_mangalia_lake.jsonl`: vanilla reeds round the waterline, the seabed's seagrass/kelp as pond weed. The game
  has no bird or duck actor: BP_Gull_01 (vanilla ambient sound, bp_registry "GullSound") twice at the lake and the
  terminal. City foliage is NatureGreen only (greenery_shard asserts no /Meshes/Nature/ winter mesh).

- **Tomis showcase blocks (2 Dec, user OK):** layout.py `showcase_block` (4 blocks): 5.2 m service alleys, wall-to-wall
  rows, one tower per block with a paved forecourt and a `Mangalia_Lobby_NN` DP at its door (Supermarket_C template,
  snacks/pallets in, parcels out). Alleys/forecourts ship in the surface mesh (8 mm under road asphalt / 1 cm over paint).
  `layout_noshowcase.json` is the layout without them.

### DEFINITIVE: an injected import must SPLIT a numbered name the way UE does (2 Dec 2026)

`MTBPInjector.FindOrAddImport` built new imports with `new Import(string ...)`, i.e. `new FName(asset, "X_10")`: the whole
string with number 0. UE's name for that object is ("X", 11), a DIFFERENT FName, so the import never resolved and the
actor rendered nothing. 2,068 of Mangalia's houses (vanilla `SM_Bld_House_Preset_10` / `_11`) were invisible while their
roof deco still placed: the "gaps with floating AC units". It now builds every import name with `FName.FromString`
(split like UE) and adds the base to the name map. The foliage crash above is the same mismatch in another place.
deco.py also refuses to decorate a host whose mesh ships nowhere (neither in the vanilla pak nor in the cooked output).

### Mangalia's street surface is one closed solid per tile (2 Dec 2026)

`dc_work/metropolis/surface.py` replaced the strip-by-strip surface (user: see-through roads, cars launched where pieces
overlapped, junctions without crossings). The city is flat, so the surface is a planar partition: the union of every
road ribbon closed with a 5 m kerb fillet (one polygon, no seams between road pieces), paving from the kerb to the
facades (7.4 m), block footpaths, pocket-park paths, kept car parks / civic yards / bays with driveways across the
paving, raised tree pits, and paint (zebras on every junction arm and mid-block, lane and centre lines, stalls, patches,
potholes) as faces of the same top. Per 512 m tile the linework is noded on a 1 mm grid and polygonized, triangulated,
given a bottom 0.5 m into the terrain, outer walls and kerb faces; tile borders get no wall but are split at every node
of the whole city, so neighbours match edge for edge. Checks (gate: `surface_check.json` must be green or
blender_proto --export-surface and stage_install refuse): open/non-manifold edges over all tiles, top faces, tilted
tops, holes, and the network -- zero-length pieces (1,950 of 4,890 were!), crossings away from junctions, overlaps,
dead ends off a spur, lane counts changing at a plain joint (layout now gives the narrower piece the wider class).
layout.py also: buildings snapped square to their nearest street (`road_yaw`, asserted), 1 in 3 car parks kept (the rest
pocket parks), footpaths through long blocks, street trees in pits, traffic lights on every arm of each boulevard/ring
junction (cell clones, `city_shard` places them). `stage_install.py` refuses while any build.bat or MTBPInjector runs.

### Mangalia's POIs stand at their doors, and residents are a global count (2 Dec 2026)

Home_/Work_ markers on building meshes put each POI actor at the building's CENTRE, inside it. layout.poi_doors()
now gives every POI a door point 2.5 m behind the kerb of its nearest road, facing it (paved, never a building cell),
and city_shard writes a `marker_only` row there (import_meshes places the POI, ships no mesh). Workplaces come in three
kinds: `Work_` (POI_Office), `WorkShop_` (POI_Commerical_C, sic) and `WorkPlant_` (POI_Industry_C), registry keys
POIOffice / POICommercial / POIIndustry. Residents are NOT tied to houses in the map data: MTAICharacterSpawnSystem1
holds only global counts (NumResidents 250, NumTaxiPassengers 30, ...) and no MTAreaVolume lists POIs.
`MTBPInjector inspect-by-class --class POI_ --loc` lists every POI with its position (count them in the SHIPPED map).

### DEFINITIVE: a NUMBERED package name in a foliage cell crashes the game (2 Dec 2026)

`/Game/AssetsvilleTown2/Meshes/Props/SM_FenceTypeA_2` as rooftop railing instances killed every load near Mangalia's
roofs: `LowLevelFatalError AsyncLoading.cpp:6197 "Package ... was reloaded before it even closed the linker from a
previous load"`. A name ending in `_<n>` without a leading zero is an FName NUMBER (`SM_FenceTypeA` + 3), and the cells'
import of it does not resolve to the package the game already has open. Never put such a mesh in a foliage shard:
`deco.py` asserts it; `_01`-style names are plain strings and fine. Railings are now PolygonTown `SM_Bld_House_Deck_Rail_01`.

### road_nav: every second forward lane ran into nothing; junctions are crossroads now (2 Dec 2026)

- `build_nodes` registered a lane's start/end by `lane == 1`, so on every 2+2 road the second forward lane was treated as
  backward: no junction edges, AI cars driving into a dead lane end (the "traffic stuck" reports). Now `lane > 0`.
- A meeting of 3+ roads is a crossroad as vanilla bakes it (603 vanilla crossroads, 6,268 nodes): the lane ends/starts
  share a `CrossroadId` (after vanilla's highest) and node flag 4; each edge across carries `EF_CrossRoad` 1 + `Turn` 4 +
  `Left` 8 / `Right` 16, `LowPriority` 2 from the lesser road, `UTurn` 64 alone (vanilla edge flags 1/15/21/23/64).

### The city surface for the AI and for feet (2 Dec 2026)

`blender_proto.py --export-surface`: markings and zebras are flat paint 1 cm over the asphalt (potholes/patches 5 mm),
no speed bumps (the AI cannot take them), zebras only where a major road crosses (1,682 of 5,860), and sidewalks are
CLOSED solids (top at +15 cm, both kerb faces, bottom, end caps) that stop 14 m short of every junction centre, so a
turning car never meets a kerb. `ground_fit.py`: no tree within 2.8 m (x scale) of a building footprint, bushes/grass/
lake plants pitched and rolled to the terrain normal. Synty container stacks became single containers stacked tight
(`city_shard.container_block`, instances). Quay walls run three 20 m courses deep. Building meshes on mod-only paths
take complex-as-simple collision (`w_building_collision.py`; five are locked while the user's editor holds them).

## Town population: the map's MTAICharacterSpawnConfig (2 Dec 2026)

Jeju_World carries ONE `MTAICharacterSpawnConfig` actor, export `MTAICharacterSpawnSystem1` (#28421 in the 76k map).
Vanilla 0.7.20 values: `NumResidents` 250, `NumHitchhikers` 8, `NumTaxiPassengers` 30, `NumAmbulancePassengers` 5, one
`Entries` row (`Ghost`, 1, scaled by player count). `NumPedestrian` (50), `NumSearchAndRescuePassengers`,
`MinHitchhikingDistance` and `BusStopExtraMultiplier` are absent, i.e. at the class default.

The number IS the population. Reflection has no per-POI capacity: `MTPointOfInterest` carries only flags/priority/zone,
and an `MTResident` is just a (HomePOI, WorkPOI, Character) record drawn from the `MTAIResidentRow` table by
`HomePOIFlags`/`WorkPOIFlags`. Homes only decide WHERE residents live; `MTZoneState.NumResidents` is the per-zone count the
Town State panel shows (and population feeds `ProductionBonusByPopulation`). Residents are saved in the world save
(`MTSaveGameWorldResident`), so a raised number has to top up an existing save -- check that in game.

build.bat step 5 sets them with one `set-export-prop --class MTAICharacterSpawnConfig --prop P --int N` per value (~1 min each, a load+write of the 76k map) before inject-static:
`MTMI_POP_RESIDENTS` (default 750 = 3x) and `MTMI_POP_PEDESTRIANS` (default 150 = 3x); 0 for both = vanilla. Homes in the
2 Dec build: vanilla 245 houses + 74 dorms, plus 1,049 injected `POI_House_C` (924 of them Mangalia). The header is
generated by UAssetAPI from the mappings (the export parses as a NormalExport), never hardcoded. The dedicated server is
built by the same build.bat, so the next server build carries the same values; residents are server-side state
(`Server_Residents`), so the server's number is the one that counts in multiplayer.

### Crash 806FB3C3287F (world map over Mangalia) is the RENDER thread, not the Town layer (2 Dec 2026)

Minidumps (cdb `.ecxr; kn`, thread "RenderThread 0"; the CrashContext frame list is not the faulting thread): RDG
`SubmitBufferUploads` (lambda from `FRDGBuilder::AddCommandListSetupTask`) -> `FD3D12DynamicRHI::LockBuffer` -> new
upload-pool allocation -> resource-location ownership transfer reads null+0x20. The upload is 7.18-8.34 MB, every size an
exact multiple of 44 bytes = FSlateVertex: 163k-190k Slate vertices in one frame, just under the 8 MiB upload pool. Vanilla
never gets near it. Only map files differ between the last pre-crash pak and the 19:33 one (`repak hash-list` diff:
T_WorldMap_Jeju, tiles, Manifest, GameResource bounds), so the trigger is Mangalia being drawn on the map, and its 2,940
road splines carried 45k points (one per ~8 m; the map draws road splines live, road_nav makes a node per point per lane).
`roads_export.py` SIMPLIFY_CM (20) / SIMPLIFY_MAX_SEG (6000) now keep only the points the curve needs: 45,299 -> 13,209,
same ends, self-checked within 90 cm of the layout. SIMPLIFY_CM = 0 restores every point. If it still crashes, the next
suspect is per-icon geometry (241 bus stops); probe by building without static_meshes_parts/roads_metropolis.json.

### Mangalia, 6 Dec 2026: standing points, junctions, boardwalk, seabed clearance (staged, not built)

- **Standing points are checked against the street surface itself.** `poi_check.py` builds surface.py's asphalt outline
  (ribbons + kerb fillets + car parks, yards and their driveways). `layout.poi_doors` puts each POI door 3.5-6.6 m from
  it, preferring 5 m behind the kerb and sliding along the street past fillets and driveways. Bus shelters stand 3.6 m
  behind their bay's kerb; 8 shelters boxed in by a car park were dropped, and their bays stay as lay-bys. layout asserts
  that nothing is closer than 3.4 m. Hitchhikers: unverified whether they spawn at POIs or off the road graph.
- **`junction_check.py`** (part of surface.py's gate) checks four things: every junction arm is paved its full width
  25 m in; no kerb island under 400 m² sits in the asphalt (surface.py paves those over, which was the fake roundabout at
  local (-1012, 1752)); no prop or tree stands on the asphalt (layout removes them, except fuel pumps); no greenery or
  lake foliage stands on the asphalt. It also reports, for information only, roads running side by side whose fillets
  merge into one double-wide carriageway (3 cases, all ring + local).
- **The boardwalk** (`PARK["boardwalks"]`): a Bezier curve, bowed toward the water, with its deck 0.9 m above the lake.
  It starts 1 m into the bank where the ground comes down to deck level, and the cut park paths follow the same curve
  down the bank to the deck ends.
- **Seabed clearance:** `coral_depth.py --shipped [--apply]` applies the same 1 m rule to the shipped sbfol shards (20
  props; buoys are excluded). `--apply` refuses to run while a build is running.
- **Terrain-following paths** (`drape.py`; the user approved the render on 6 Dec, now production):
  - `drape.py --conform` writes the conformed terrain into `terrain_field.npz` as `z`, keeping `terrain_field.py`'s own
    as `z_raw`. layout.py reads `z_raw`, everything else reads `z`. Rerun it after every terrain_field.py or layout.py run.
    The terrain is flattened under every street, sidewalk and lot and blended out over 30 m, on land cells only.
  - surface.py no longer paves block footpaths or pocket-park paths. Its `drape_job` adds per tile the draped green solids:
    park paths, plaza, block and pocket paths. Each connected path network goes WHOLE into the tile holding a point of it,
    so no wall stands at a tile border. The fountain is a level closed basin. They ride in the tile's surface mesh and
    blender_proto no longer exports ParkPaths/Plaza/Fountain. The tops follow `drape.upper` (bilinear + a quarter of the
    quad's twist): UE may split each 4 m terrain quad on either diagonal. The ramp ends 5 mm under the sidewalk top.
  - Gate: "draped paths: open or non-manifold edges". A pinch (the outline touching itself at a point) counts as closed.
  - Found on the way: the park hill's tail buried a street and its sidewalk east of the park. The west-beach sidewalks
    stood up to ~1 m over the sand.
- **Junction triangles** (user, 6 Dec: "a junction a few metres from another, three forming a small triangle, one
  oversized paved blob"):
  - `junction_check.triangles` chains road pieces through plain joints into links and flags two things: junction pairs
    under SHORT = 30 m apart along one link, and 2-/3-cycles of junctions with a perimeter under TRI = 250 m.
  - Before: 57 (44 pairs, 13 triangles, the smallest 1 m and 6 m).
  - `layout.untangle` is a patch on the split network, not a grid change. Worst first, it does one of three things:
    - a link under MERGE = 15 m is folded into one crossing: the ends at one junction move onto the other, and the shift
      fades over 40 m so there is no kink;
    - a longer link is removed;
    - a ring link is always folded, never cut.
  - `drop_doubled` then runs again, because a fold can bring a street running beside the ring into the ring's corridor.
  - Result: 27 folded, 23 removed, 8 doubled pieces dropped, then 0. The gate is in surface.py.
  - Side effect: the building RNG runs per road piece, so the whole city's buildings re-roll. The counts are about the same.
- **Unjoined roads, roundabouts, round corners** (user, 6 Dec, on the triangle fix: "a small square junction very close
  to a curve and the two NOT joined -- NPCs will go crazy"; wants roundabouts and no square corners):
  - `junction_check.unjoined` (gate, GAP = 10 m): two road ribbons closer than GAP with no shared end near, after
    cutting out junction discs and roundabouts. Before: 28.
  - `layout.roundabouts` at every unjoined spot and every cluster of 3+ junctions within 45 m: arms cut at R_CUT = 30 m and
    led in by a Bezier to a ring of R_RING = 14 m; kind `roundabout` = ONE lane, `NumBackwardLanes` 0, clockwise in u/v
    (island on the driver's left), 30 km/h. road_nav handles nb = 0. The island is a grass disc in a 1 m paved band
    (surface.py, poi_check). `L["roundabouts"]` lists them. 27 in the 6 Dec layout.
  - Whatever stays unjoined: the lesser road (RANK, then length) is dropped, in ONE loop with the dead-end prune -- a pruned
    stub can uncover two corners its junction disc hid.
  - `layout.round_corners` runs last: every plain joint turning over 20 deg gets a Bezier arc (R 40 m major, 22 m local),
    the spline itself, so the AI follows it. Roundabouts and corners are EXEMPT circles in corridor_checks.
  - A ring is NOT one closed spline (closed loops export open): it is 3-4 arcs, one per pair of neighbouring arms, each
    ending exactly where the next starts and an arm ends, so road_nav joins them. Clockwise in u/v numbers is ANTICLOCKWISE
    seen from above in game (UE: +Y south), i.e. right-hand traffic. Gate `junction_check.rings` reads the EXPORTED
    splines: closed chain of nb = 0 arcs, no road ending near a ring off its nodes, and road_nav.build_nodes giving a
    directed lane cycle with every arm lane in and out. Plot: `roundabout_splines_plot.py`.
  - Two arms grouped onto one ring node can run in one corridor: `drop_doubled` runs again after `roundabouts`.
    `round_corners` tries a full, half, then quarter arc and leaves a corner square only if every one doubles a road.
  - Untested in game: a one-way (nb = 0) MotorTownRoad and the AI on a ring.
- **Window light** (`w_windows.py`, ue_worker; user OK 6 Dec). Every building with window glass now uses a `_Lit` copy
  (`stage/lit_meshes.json`, 40 meshes; city_shard LIT_EVERY = 1):
  - Materials: `M_MP_CityWindows` (PolygonCity's emissive atlas) and `M_MP_GlassWindows` (PolygonTown/Assetsville glass).
  - A Custom node derives night from the sun's height (SkyAtmosphereLightDirection) and the hour from its hour angle, in
    CrispSky's frame: east +X, north -Y, latitude 33.
  - Occupancy follows the hour (0h 45%, 4h 8%, 20h 80%), scaled per building by a hash of its position.
  - Each 3 m cell of the mesh's local space is one window: on or off, warm, neutral or cool, and dimmer or brighter, each
    by its own hash.
  - The `WindowGain` scalar param defaults to 1.
  - It cooks with 0 shader errors (17:34, 6 Dec). Not seen in game yet.
  - Not lit: StreetRacer (its own neon), PolygonConstruction sites.
  - **15 Dec rework (user: patches cut across windows, towers flicker, all switch at once):**
    - The flicker was NOT two coplanar surfaces: no shard places a mesh twice, stacked floors touch without overlapping, and
      the facade quads tile the wall exactly once. The towers' facades lie at local x, y = 0 and 1500 cm, exact multiples
      of the 3 m cell, so `floor(P / 300)` picked a cell at random per pixel there (TAA jitter made it shimmer). Other
      meshes only had a few faces on a multiple, hence "thinner" there.
    - The window pitch is 184.8 cm across and 250-290 cm up on the square floors; a 3 m grid cannot follow that.
    - A window is its own geometry: PolygonCity maps each window to one emissive atlas tile (one UV island per window; the
      atlas's lit tiles are the three at u 0.5-0.83, v 0.89-1.0), PolygonTown / Assetsville glass is one pane per window.
      `win_ids.py` finds them (UV islands, small coplanar islands < 6 cm apart merged, planar glass over 4 m split evenly
      into ~2.5 x 3 m rooms) and w_windows.py bakes them into UV2 (two ids, (k + 0.5) / 1024) and UV3 (in-plane cell,
      0.001 inside each boundary) of every `_Lit` copy, full-precision UVs. The material reads those, never position.
    - Each window re-decides every 2 h at its own phase, on with the occupancy of the hour its slot began, and fades over
      3 game minutes (`FADE`); dusk switches them on window by window too. `ForceHour` (default -1) is for offline renders.
    - Check: `python win_ids.py` (self-check on `stage/win_geom/` dumps from `w_win_dump.py`); render: `win_render.py`.
    - Not lit by design (w_windows SKIP / no window material): StreetRacer SM_Bld_Warehouse_01 (2,770) and
      SM_Bld_RepairShop_Large_01 (1,018), vanilla-pak meshes; PolygonConstruction SM_Bld_WaterTank_02 (738); tower roofs.
  - **Headlight shadows (15 Dec, unproven in game):** `MTMI_FOLIAGE_NO_SHADOW` (path substrings, .env: sm_mp_surf) ->
    inject_foliage_cells `cast_shadow` "0" -> FISMC CastShadow=false. The surface's 1 cm paint/kerb steps are real geometry,
    so a low headlight (MTVehicleHeadLight, CastShadows = class default true) throws slivers off them. Our client SMC blob
    parses (UAssetAPI + 0.7.20 mappings) as StaticMesh, OverrideMaterials [null, null], CachedMaxDrawDistance, location,
    rotation: it does NOT set Mobility (the "Mobility=Movable" comments in BuildSmcData are wrong), so our SMAs are Static
    like vanilla's. Why headlights pass through buildings is still open.

### DEFINITIVE: an unreachable road network starves ALL job generation (7 Dec 2026)

From the 1 Dec Mangalia deploy, the whole island generated almost no delivery jobs (2-33 in 15 min, vanilla ~6,000).
Saves, storage caps, timers and Mangalia's DPs were all ruled out by an unattended probe (`dc_work/econ/accept_probe_run.py`
+ the DpProbe plugin). Dropping Mangalia's ~1,250 POIs gave 185. Cause: Mangalia's 34.6k road nodes and the causeway
pieces to it were separate graph islands. road_nav forms junctions only where road ENDS share a point, and the
causeway's pieces end 20-50 m apart, so no path reached the city, and the game's job/route search starved on its
points and POIs. Fix: `road_nav.join_close()` joins every dangling lane end/start of ours to the nearest node of
another network within 60 m, then relabels everything connected to vanilla main as IslandId 0 (`MTMI_ROAD_JOIN=0` = old
behaviour). With Mangalia fully on: 27 joins, 8,507 new jobs in 15 min, 2,885 open, 1,492 touching Mangalia.
Rule: after any road change, road_nav's "our networks N -> main island + K apart" line must show K small.

### Mangalia's lamps: cloned lamps DO light; the dark ones were mesh poles (7 Dec 2026)

A night probe (`mt_loader/plugins/lamp_probe.cpp` + `dc_work/metropolis/lamp_probe_run.py`, 22:00, teleport + screenshot
per spot) showed every cloned WallLight_03 (141) and FloodLight_02 (88) on and visible, and a cloned Streetlamp_09 lit like
vanilla -- the shared Extras label "Streetlamp_27" does not matter (`lamp_label.patch` stays unapplied). The "dark lamps"
were the plain `SM_Prop_Streetlamp_01` furniture poles. `city_shard.LAMP_BP_CAP` (3000) now picks which poles become
LampStreet BPs: boulevard/ring/roundabout first, then arterials, nearest the city hall first. Measured with
`lamp_probe_run.py fps <label>` (90 s per spot, Performance plugin windows): 600 -> 3000 cost centre 90.0 -> 84.4 fps,
boulevard 90.4 -> 89.7; cargo probe 7,878 jobs. Note: swapping paks changes the CustomPak.ini fingerprint (file size) --
re-enable the entry after putting a pak back.

## DEFINITIVE: traffic only ever starts on the first 32,768 road-graph nodes (7 Dec 2026)

Mangalia (and Arini) had no AI traffic at all: 0 roamers at every probe spot there, 21-57 at vanilla spots in the
same session. Ruled out one launch each: the nav HeightmapData / WaterProximityData grids (rebaked over the whole
world, `MTMI_NAV_GRIDS`), `RightSideShoulderDrop` (vanilla bakes a value on every non-crossroad node, ours were -1; now 5 cm,
`MTMI_NAV_SHOULDER`), RoadFlags, IslandId, lane data. Police (`bIsTrafficVehicle` false in
`MTAIVehicleSpawnSystem1.SpawnSettings`) DID spawn in Mangalia, so only the traffic-agent path was broken.

Read from the 0.7.20 binary (capstone over MotorTown-Win64-Shipping.exe):
- Traffic settings (Small 250, Special 5, Truck 50, Bus 50; `bIsTrafficVehicle`) go through `0x1454e7e50`, which creates
  an AGENT -- a virtual car on the graph -- at a random node anywhere in the world, then a target >= 100 m away; an
  agent materializes as a real AC_Roamer car only when a player is within ~400-600 m. Retargeting picks the same way.
- The random node is `rand() % N` (`0x1457be5e0`, CRT `rand`, 0..32767), then the first node from there that passes:
  node Flags & 0x64 == 0 (crossroad and two unknown bits) and the road's RoadFlags & 9 == 0 (Offroad, NoAI).
  So with 70,912 nodes only indices 0..32767 ever start or receive traffic. Vanilla is 0..17686; Mangalia came after.
- Agent pool: `AMTAIVehicleSpawnSystem+0x2d8`, TSparseArray of 0x130-byte agents (+0x10 setting, +0x28 start location,
  +0x60/+0x68 path length/index, +0x108 squared distance to the nearest player). The LampProbe plugin's `AGENTS`
  line dumps it (read-only).

Fix: `road_nav.spread_order()` (`MTMI_NAV_SPREAD`, default on) renumbers OUR nodes so an even sample of the
traffic-eligible ones fills the 15,081 slots left after vanilla; crossroad/offroad/NoAI nodes go last. Agents then
spawn ~46% on our roads (measured: 667 of 1,091 agents in Mangalia). It also means Jeju has fewer agents than before,
and targets are world-wide, so agents cross the causeway (NoAI, avoided by cost, not forbidden). Arini's roads are
RoadFlags 3 (Offroad|Dirt), so they never get traffic. Any future road set must stay inside this window or get none.

Measured on the 7 Dec build (`build_2026-12-07_rbtraffic.log`: "our networks 10 -> main island + 2 apart (42 nodes)",
"traffic window 15081 of 19917 eligible nodes (every 2th first)"):
- **Warm-up.** In the first ~6 min after load, no agent has a path. Paths are long (4,400-4,900 nodes when they cross the
  world), and they all fill in over ~10-18 min. Probe traffic only after a 15 min wait (`WAIT 900` in a spots file).
  WAIT counts PER SPOT, so 4 spots at 900 s outlast the harness (2 spots done).
- **Counts after 15 min** (LampProbe 2026-12-07_14-08): rb18 8 AC_Roamer (29-610 m), rb16 6 (245-623 m). Vanilla
  Jeju spots had 21-25 before the fix, and about 5 after. 1,420 agents, 1,402-1,414 materialized. Agents drift toward the
  causeway band over time (x<-17 km: 274 -> 82, -17..-8 km: 404 -> 1,076 between the two spots).
- No roamer was on a ring when either shot was taken, so the AI on one-way (nb = 0) rings is still unobserved.
- Cargo 7,822 jobs in 15 min (lampcap3000: 7,878). HUD fps 85 / 81 at 13:00 over the two roundabouts.
- **Second session (LampProbe 2026-12-07_14-59, ring mode, 18 min warm-up at rb18): Mangalia DRAINS.** Agents in the
  city (x < -17 km): 656 at load, 864 at 5 min, then 547 / 284 / 157 / 94 / 21 over the next 40 min. The -17..-8 km band
  (Arini) went 7 -> 1,285. Paths are ~4,800 nodes long, so a city agent with a world-wide target spends the session
  crossing Arini. In the end, 5 rings polled for 4 min each had ONE AI car within 40 m of a centre (rb18, a Stinger at
  r 13-15 m, 5 km/h, under the island's trees; its direction flipped between polls). The busy-ring picture needs local
  targets for Mangalia's traffic, which this fix does not give.
- Probe tools: `WARMUP` / `POLL` / `SHOTS` / `chase<tag>` lines in lamp_probe.cpp. A shot sets global time dilation to 0.02,
  so the harness's 1-3 s screenshot delay does not lose the cars. `LP_MINUTES` raises lamp_probe_run's cap. Removing
  "Report" widgets hits `MTInGameReportBadgeWidget`, not the Company Daily Report, so the popup still shows.
- **Third session (LampProbe 2026-12-07_15-47; polled minutes ~4-12, rings picked by live agent density):** ~870 agents in
  the city, 31-65 materialized AC_Roamer cars, but EVERY one 400-670 m from the hidden player car at the ring and none within
  150 m at any of 5 rings (rb26/14/07/17/20). So the empty rings are not (only) the drain: real cars appear in a band
  round the player and never come close. Next: log their speed over time (stuck where they spawn vs. driving), and
  compare a vanilla junction the same way. The Company Daily Report is `W_GameModalessDialogPopup_C` most likely (the only
  modeless dialog alive; there is no CompanyMoneyWidget instance).
- Target rule, read from the binary: the traffic spawn (0x1454e82de / 0x1454e82e9) calls the node picker with min distance
  10000 cm and max -1.0 (no limit). Both are .rdata constants, not cvars or assets, and the picker checks only node Flags
  and RoadFlags, not IslandId. So a pak cannot keep traffic local. Options: a plugin detour on 0x1457be5e0 giving a max
  distance (e.g. 3 km) when the start lies in Mangalia, or more of the rand window given to Mangalia (at Jeju's cost).
- **Fourth session (LampProbe 2026-12-07_16-05; hunt mode, player hidden in a pocket park 211-562 m from rb01/rb00/rb18/rb02).**
  The live positions are actor locations (`K2_GetActorLocation` + `GetVelocity` on each AI vehicle); `vehCensus` read them
  that way too. Minutes 2-4.5 after load: the agents had no paths yet (`no path` = all), and only 2 AI cars existed within 2 km,
  Muhan_Police and NukeTaxi. Both moved in stop-and-go (6 km/h, then 30-48 km/h, in turns): the police car went 783 -> 561 m,
  the taxi covered ~600 m in 2 min. During the 7-min hunt, a car 40-150 m out and heading in was seen 3 times (rb02 twice,
  rb01), but none came within 40 m within 20 s. At the end, 1 AI car was within 2 km. No ring shots, 0 screenshots.
  `W_GameModalessDialogPopup_C` collapses through SetVisibility (logged), so the popup can now be hidden.
- **Hunt session 2 (LampProbe 18:42, restore pak, player parked at rb18):** 31-41 moving AI cars within 2 km at minute ~7.
  The two cars caught on a ring (Mitage at rb01, Zino at rb00) both drove the one-way ring CLOCKWISE in u/v, i.e. against
  the graph's direction, at 6-8 km/h. Vanilla's only one-way roads (NumBackwardLanes 0) all carry NoAI, so the AI most
  likely does not support one-way roads. Vehicle length is not the cause: the longest roamer is the Roadmaster bus, 10.7 m,
  against R_RING 14 m. **The roundabouts were therefore cancelled** (layout.py `RB_JUNCTION = True`, user's standing rule):
  each spot is one ordinary crossroad, every arm led to the spot's centre, road_nav gives it the normal crossroad flags,
  surface.py the normal junction (zebras where a major road crosses). `RB_JUNCTION = False` restores the rings.

- **Junction build (`build_2026-12-07_rbjunction.log`, installed).** Offline: all 27 former ring spots are crossroads with
  every arm reaching every other arm (6/6 or 12/12 turns), crossroad id + edge flags 1/3/13/15/21/23 like vanilla. Cargo
  6,618 new jobs / 15 min from a 0-job save (~2,850 open). Tour probe (LampProbe 20-22, `TOUR 75` + `WARMUP 360`, 13:00,
  two passes, AI within 1 km / 300 m / 40 m of the player): Arini towns 0/0/0 (Dorna, MicroVille, Police Station; Hospital
  0, then 36/15/4 -- cars passing through), vanilla Jeju town 18/9/0 and 7/6/0, Mangalia centre 38/4/0 and 10/0/0,
  boulevard 9/0/0 and 7/2/0, the former ring spots 2-13 within 1 km, 1 within 40 m once (rb16). Arini's own towns get no
  traffic BY DESIGN: road_tiles.py gives every tile road RoadFlags 3 (Offroad|Dirt) and the picker skips RoadFlags & 9
  (Offroad, NoAI). Arini stays off-road with no traffic (user, 7 Dec): never change those flags.
  `TOUR n` / `WARMUP n` lines in a spots file drive this mode (lamp_probe.cpp).

### Job counts after minute 7 depend on the SAVE, not only the pak (7 Dec 2026)

DpProbe counts open jobs per minute. When the save carries jobs, they show from minute 1, run down, and the list hits ~0
around minute 7-8; regeneration then resumes after a gap that varies from 1 to 6+ minutes (13-12: back at minute 13;
13-50: minute 8; 16-05 and 19-45: still 0 at the end). The SAME pak started from a 0-job save regenerates from minute 3-4
(18-24, 20-03). So "0 jobs after minute 7" from a save with jobs proves nothing: rerun the probe on the 0-job save that
run leaves behind before blaming the build.
Two road changes were gated OFF on that kind of evidence, and need a re-test from a 0-job save:
- **LaneWidth in cm** (`MTMI_ROAD_LANEWIDTH_CM=1`, clone_bp_actors): vanilla road actors carry LaneWidth in cm (300-800),
  ours carry metres (3.5; road_nav multiplies by 100 for the graph). 16-51: 0 jobs for 17 min from a 0-job save -- the
  strongest failure of the two. The tiny metre value is the likely reason Mangalia's roads look thin on the minimap.
  **8 Dec: WRONG, it was the save** -- re-tested from one fixed 0-job save it lists jobs like the metre pak (2,680 at
  min 11), and the minimap roads are full width. Shipped, default on; see "8 Dec 2026" below.
- **Rings ranked top priority** (`MTMI_NAV_RING_PRIO=1`, road_nav, moot now the rings are gone): 17-47 started with the
  save's jobs and went to 0 at minute 8 -- the inconclusive pattern above.

## 8 Dec 2026: lane width, traffic targets and the shared path queue

### LaneWidth in cm is right; "0 jobs" on 7 Dec was the save
A/B from ONE saved 0-job world (`%LOCALAPPDATA%\MotorTown\Saved\SaveGames_Worlds_0job_2026-12-08\Island.world`, copied
over `Worlds\0\Island.world` before each run): metre pak 451 / 1,616 / 2,110 jobs at min 3 / 6 / 8, cm pak 0 until
min 4, then 356 / 1,956 / 2,680 at min 5 / 8 / 11. The minimap now draws Mangalia's roads at full width (they were
hairlines). `MTMI_ROAD_LANEWIDTH_CM` defaults to 1 (clone_bp_actors and .env). How to make a 0-job save: run the cargo
probe on any save until it reads 0 jobs (~min 8 after a load whose save carried jobs), then copy Island.world.
Compare paks only from that same file; never across saves.

### Traffic agents live ONE trip; the path queue is shared with cargo jobs
Read with a counting detour on the node picker (exe 0x57be5e0; 14 callers, the traffic ones are 0x54e7fea start,
0x54e8383 + 0x54c5526 target, min 10000 cm / max -1):
- An agent is removed when it reaches its target, and a new one starts at a random node. A region's share of the fixed
  pool (1,420) is therefore its share of starts x how long its trips last, not where agents are sent.
- Capping Mangalia's targets at 3 km (the obvious detour) made city trips short and the city drained FASTER, and
  calling the game's own scan with a cap piled agents onto a few nodes: ~900 of 1,420 sat with no path and cargo jobs
  stayed at 0 for 20 min. The traffic path queue starves job generation, the same wall as the unreachable network.
- Every Mangalia target local + every other target on vanilla nodes (uniform scans, own code): Mangalia settled at
  ~400 agents and no traffic crossed Arini, but cargo jobs fell to ~400 in 18 min (control ~2,700).
- Control with the detour counting only: city 838 -> 237 in 14 min, 41% of city targets outside the city.
So no picker detour ships (source `mt_loader/plugins/mangalia_traffic.cpp`, builds to `out/parked`, not in build.bat
so release.py never packs it; `plugins\mangalia_traffic.diag` = per-site counts every 5 min, `.off` = count only).
Anything that changes traffic must be checked against the cargo probe, from the 0-job save.

### Probe harness notes
- `LP_HOLD=<file>` keeps lamp_probe_run's game open (max 30 min) while the file exists, e.g. for a DpProbe tail or
  manual key presses (scratchpad gk.py: key / click / wheel / shot).
- The hunt loop logs LIVE every 5 s, so junction passes can be classified afterwards (turn left / right / straight /
  stuck). 8 Dec, rbjunction pak: 105 cars tracked, 9 passes through the former roundabout crossroads, 0 stuck.
- The world map with the TOWN filter on, zoomed to the maximum over Mangalia, held 20 s: no crash (806FB3C3287F gone).
- If autobench times out waiting for the leaderboard request (MTNet), the game is sitting at the menu: just rerun.
- `lamp_probe_run.py` takes a spots file only as `spots <file>`; a bare path is ignored and it runs the default lamp
  tour (15 min cap; set `LP_MINUTES` for a long WARMUP). build.bat deploys the pak itself at step 6: back up the
  installed pak BEFORE starting a build, then update `LastSeenFingerprint` (= file size) in CustomPak.ini.

### Racetrack generators (8 Dec 2026)
- Garage roofs: `meshgen.garages` gives every garage of a block the same roof top (lower ground = thicker slab); the
  roof used to step with the ground by up to 0.32 m. New sizes are new kit meshes (`SM_RT_Garage_<w>x<d>x<h>`).
- Pit outer fence: `pit_outer` ends each run exactly on the garage building it meets (bisected), skips runs with a
  building on both sides (final.py's 15 m drive-throughs stay open). Re-running meshgen drops the Fence manifest
  entries: run `paddock.py` after it.

### Arini Speedway (the oval), 16 Dec 2026 review
- **One surface on the inside.** `meshgen.oval_inside` builds road + apron + pit lane + infield dirt as ONE slab per
  track chunk (shared vertices, track-aligned UVs). The separate PitLane, PitSkirt and PitWedge meshes are gone, and so
  are the 1 cm lip at the track edge and the lane/apron seam. Anything that stands on the inside (pit wall, pit lines,
  lane fence) reads z from the same polylines (`oval_z`, via `lane_edge_z`).
- **Apron = one straight 5 deg slope** (`apron_rel`: the banking rounded into it over 2 m). Along the pits it runs
  straight down to the lane's inner edge, and the lane eases from the apron to its own level over 120 m, as before.
- **The inner wall was buried 3-4 m in the turns.** It was set on the banking's plane carried on, so only its catch
  fence showed. It now stands on the apron's edge (1.2 m wall + 6 m fence, like the outside).
- **Infield dirt:** a C1 Hermite bank from the paved edge down to 0.6 m under the ground, about 1:5 on average
  (~1:3 at its steepest). The old skirt was clipped to the ground: a near-vertical face.
- **Paddock ends** (`paddock.paddock_fences`, oval only): the end fences start at the pit lane's own fence. The first
  building ends ~5 m and the last ~45 m short of the paddock's ends, which left the paddock open to the infield.
- The Speedway ships from `/Game/Racetrack/Arini_Speedway/R31` (`meshgen.REV_OVAL`, `dest_for`), imported with
  `import_r31.py`, because R30 is loaded in the user's editor. GPA and the Kit stay on R30, and their OBJs come out
  byte-identical.
- Chain: meshgen -> paddock -> make_level_placements -> shard_sync -> foliage_exclusion (the dirt grew the footprint by
  4.5 ha) -> ue_worker import_r31 -> cook_dirs. Renders: `dc_work/racetrack/oval_16dec/` (render_oval.py, plan_pits.py).

### Arini Speedway, 16 Dec 2026 play test (staged, untested in game)
- **The race runs CLOCKWISE, against the sample order.** final.json's samples run anticlockwise in game (UE +Y is
  south; mean kappa < 0 = heading decreasing = left turns). The checkpoints, the course line and the timing line all
  followed the samples, so a player driving right-handed hit section 0 and then section 15: "invalid sector". And the
  timing line (pit exit + 30 m in sample order) sat right before the pit ENTRY for him. `final.RACE_DIR = -1`, stored as
  `race_dir` on the Speedway in final.json; `meshgen.race_dir(T)` reads it in timing_index (pit_lane idx[0] - 6 = 847),
  the gantry board, courses.py (sections in decreasing order, yaw + 180, roll/pitch negated, course line starting at the
  timing line, pit-lane spline entry first) and make_level_placements.rubber. The grid is mirrored (final.speedway_grid,
  pole on the inside). The geometry is direction-free and did not change. GPA keeps +1, byte-identical.
- **Fences:** `pit_outer`'s bridge to the inner wall at the pit exit was skipped as "under 1 m" in the track frame
  while the real ends were 1.24 m apart; oval bridges now end exactly 30 cm inside the barrier's real end. The traced
  perimeter ring was cut at its seam (1.6 m slot): the ring now starts at a cut. Free-end check (all lines + garage
  blocks): what stays open is road openings in the perimeter/paddock fence and the two pit-wall noses (the lane's merge).
- **Road ends overlap what they meet** (`access.overlap_ends`, Speedway only): one more 5 m section INTO the paddock
  (1.5 cm under its level), the other road (`surface_lerp`, 3 cm under, sunk further until no point of the overlap stands over that road's cubic
  mesh: the lot's columns are 10 m apart) or the measured island-road tile (its plane from
  the tile's rotation, 3 cm under). The PaddockRoad stopped 3.5-4 m short of the paddock slab: the user's four
  SM_Env_Dirt_Edge_Ramp_02 patches at (-3151, -4085) were covering that. Lamps skip the added sections (`overlap`).
- **Garage back doors:** every garage plinth (the floor kit piece) stood 4-20 cm over the paddock behind it (GPA
  9-12 cm): the plinth is flat at the garage centre's height, the paddock falls 0.5% from the lane and climbs along it.
  `meshgen.PLINTH_FLUSH` (Speedway) sinks each plinth until its top is >= 1 cm under the paddock slab everywhere in the
  garage (`plinth_drops`, 11-27 cm), so the slab -- which runs under the whole building -- is the floor from the lane
  through the garage to the back lot. Same kit piece, placement only (20 rows); walls still reach >= 6 cm into the
  slab. GPA: add it to the set and shard_sync, no import.
- **The user's dirt patches are SM_Env_Dirt_Edge_Ramp_02 on `/Game/DC/Materials/MI_DC_DirtBase`**; the access roads'
  "dirt" slot now maps to it (was the game's MI_GroundDirt_01). Lot and footpaths keep runoff_gravel.
- **GPS:** courses.py writes `gps_roads` (the kind "road" access roads: GPA_Access, Speedway_PaddockRoad, RoadFlags 3);
  clone_bp_actors and road_nav append them after roads_metropolis.json, same order. Offline: both join the island
  network at their island end (join_close, 3 edges each).

## Bus routes: bus_routes.json -> MTBusSystem1.Routes (9 Dec 2026)

Players drive bus jobs on ROUTES held in Jeju_World's one `MTBusSystem` actor (`MTBusSystem1`, #28481 in the 76k map),
property `Routes`: TArray<FMTBusRoute> = `Key` (FName), `DisplayName` (FText), `BusRouteFlags` (set, only SchoolBus),
`PaymentMultiplier`, `BusStops` (AMTBusStop* export refs). Vanilla has 8; every one starts at a `BusTerminal_01_C`.
`AllRoutes` (runtime) = `Routes` + the players' company routes. A player sets a route with
`MotorTownPlayerController.ServerSetBusRoute(Vehicle, RouteKey)`; the bus's `Net_BusComponent` then holds
`Net_RouteKey`, `Route` and `NetLC_NextBusStopIndex`.

- **Workflow:** `bus_routes.json` (repo root, a build input) lists `terminals` (world X, Y, Z, Yaw of a cloned
  `BusTerminal_01`; import_meshes turns each into a `BusTerminal` placeholder, clone_bp_actors clones vanilla
  `JejuBusTerminal` into the persistent level) and `routes` (key, name, payment, stops by LABEL: a `BusStop_<Name>`
  mesh's name, camel case split -- `MicroVille` is `Micro_Ville` -- a terminal's name, or a vanilla StringTable key).
  build.bat step 5 runs `MTBPInjector add-bus-routes` after the pop edits, before inject-static. A label that matches
  no stop or several (it prefers the one `_MOD` export) fails the build, nothing written. `--list` prints every label.
  DisplayName is a Base FText (namespace BusRoute, key `Mod_<key>`, the name as source string).
- **Keys never change once shipped** (a bus's Net_RouteKey and the save refer to them), like DP keys.
- **A stop's `Terminal` is assigned by the game at load, NOT simply the nearest.** All 240 Mangalia stops took the
  Mangalia terminal (farthest 5.2 km). Arini's 25 stops, 10-20 km from it, got none until Arini had its own; with two
  Arini terminals ALL 25 took the central one (Cheese Factory road), even Beach Lumber 45 m from the north one. So a
  range limit (between 5.2 and ~10 km) plus some other rule (zone? last loaded?). Every vanilla stop has one. A route
  may still START at a terminal that owns no stops (Arini_North does). Check the probe's STOP lines after adding one.
- **Terminal geometry:** the bay (`BusStopInteractionMesh`, the ParkingMeshComponent) is a 50 x 2 m box at (-408, -300)
  cm in the actor's frame, along local X; passengers spawn at (-116, 657). So: bay on the right lane of a straight road,
  actor yaw = travel direction, actor = bay + 408 X + 300 Y. A cloned BusStop_01 has NO usable ParkingMeshComponent
  (its location reads 0,0,0 at runtime).
- **Cloned terminals keep vanilla's ChildActor refs** through the same-package pass-through, so CloneBatch spec
  `fresh_child_actors` (bp_registry `BusTerminal`) nulls ChildActor refs to pre-existing exports: UE rebuilds the child
  from the class. Cloned BusStops still share vanilla's BusStopPole_02 #20677 / CeilLight_02 #21161 child actors
  (cosmetic, untested whether the pole/light jump; flag `fresh_child_actors` on `BusStop` if they do).
- **Probe:** `mt_loader/plugins/bus_probe.cpp` + `dc_work/metropolis/bus_probe_run.py <route keys>` (0-job save, DpProbe
  for cargo, AGENTS line for traffic). It reliably verifies Routes/AllRoutes, every stop's terminal, ServerSetBusRoute.
  Driving a stop from a plugin did NOT work: the player starts seated (Controller.Pawn reads the character, teleporting
  it does nothing visible), `ServerTeleportVehicle` won't move a bus the player doesn't drive, and the nearest free bus
  is the 18 km AirCity; when a window steals focus the game throttles and every game-thread call takes minutes.
  `ServerExitVehicle` + `ServerTeleportCharacter` do work. Arrival at a stop needs a hand test.

### Bus terminals: drive-ins at street level (9 Dec 2026)

Measured with the bus's own swept path (`dc_work/metropolis/bus_sweep.py`: 12 m bus, 2.55 m wide, 6 m wheelbase, 10.5 m
turning radius, Bezier drives checked for curvature):
- **Mangalia, Market Busdepot yard:** the yard and the street are both asphalt at CZ+0.06, so nothing has to slope. The
  only way in was one 8 m drive from the yard's centroid; a bus's real line in crossed the 9 cm paving kerb, and its line
  out a 24 cm tree-pit rim (CZ+0.30). `surface.bus_drives` (mirrored in `poi_check.streets`) now paves an in-drive and an
  out-drive along the bus's swept path + 0.75 m (8 m wide at least) at street level, and paves the paving pockets left
  between the drives, the yard and the kerb (they were kerb islands). layout.py's "nothing on the asphalt" rule then drops
  the 3 lamps, floodlight, street tree and bench standing on them. After: 0 cm worst step, 0 m2 off the surface.
  Only `role == "busdepot"` yards get them; the bus heads -u there (a second depot facing another way needs the
  `d[0] < 0` shortcut revisited).
- **Arini North and Central:** the bays lie wholly on vanilla road tiles (SM_Env_DirtRoad / SnowRoad, 100% coverage,
  `metropolis/arini_bay_check.py`). No kerb, no lip: what varies is the tiles' own relief (up to 15 cm between 0.5 m
  samples along, ~27-30 cm across at the strip's edge), the same any vehicle already drives there. Nothing added.

Rebuilding after a surface.py change that only touches paving: layout.py -> drape.py --conform (terrain unchanged here)
-> surface.py (gate) -> greenery_shard.py -> blender_proto.py --export-surface -> city_shard.py -> ue_worker
`ONLY='surface'` w_import_city.py -> cook_dirs.py /Game/DC/Metropolis/Surface -> stage_install.py -> build.bat.

## The Palaeozoic reef in the seabed (9 Dec 2026)

18 props `SM_SB_PZ_*` (crinoids, Favosites domes, stromatoporoid, horn corals, vase sponges, bryozoan fans, red tuft,
cystoids, brachiopod shells, crab, trilobite, eurypterid, nautilus, orthocone) in `/Game/DC/Seabed/Reef`, scattered as ONE
new shard `static_meshes_parts/sbfol_reef_000.jsonl` (667 rows): 22 rare themed patches at real depth 6-40 m plus a
showcase of ~180 props at the hero dive spot (game cm -1709717, 529896, floor -24200 = 18 m). Seen in game 9 Dec: on the
floor, nothing floating, no crash; 75 fps over the showcase (the deep patch next door 70-73), so the cost is noise.

- Chain: `dc_work/seabed_reef/reef_kit.py` (meshes) -> `export_game.py` (Blender: FBX + `game/roots.npz` base points) ->
  `w_import_reef.py` (ue_worker) -> `cook_dirs.py /Game/DC/Seabed/Reef` (MSYS_NO_PATHCONV=1, or Git Bash turns the path into
  `C:/Program Files/Git/Game/...` and it cooks "0 packages") -> `reef_patches.py` -> `--apply` -> build.bat. The scatter has its
  own seed and only ADDS its shard; it keeps 1.5 m + radius from every shipped prop and grounds like floor_cover (check <= +5 cm).
- Materials need no UVs: the detail normal is `WorldAlignedNormal` (triplanar by world position, `tangent_space_normal`
  off) blended over `VertexNormalWS`, one MI per kind with a StarterContent normal map. Clear coat (shells) needs no wiring:
  ClearCoat / ClearCoatRoughness default to 1 / 0.1 (they are CustomData pins Python cannot reach).
- Crinoid sway = `M_SB_PZ_Wind`, a copy of `M_SB_PlantWind` (adding expressions keeps the borrowed WPO wiring). Crinoids
  drew white in game. Diagnosed with `reef_render.py` in `ue_level_worker` (RT_Preview, props at Z 100 km, SceneCapture of
  `SCS_BASE_COLOR` beside a lit capture): the crinoids were near-white in BASE COLOUR while Favosites in M_SB_PZ was green,
  so it was the material, not the water. M_Plants' Blend_Overlay x VertexColor washes the colour out; the base colour is now
  the vertex colour alone (desc `PZ_VC4`), Subsurface = VC x 0.35 (its pale vector parameter was the other half).
  Run the render script 3-4 times in one worker: the first capture of a changed subsurface material is black (async compile).
- In game the water's blue grading still flattened pale hues (dome blue-white, crinoid lavender) while saturated seagrass
  kept its green, so every PZ material ends in `boost()` = lerp(luma, colour, 1.7), clamped: 1.7x saturation.
  A `MaterialExpressionDesaturation` with a negative Fraction would do it, but its input did not wire from Python
  (`connect_material_expressions` returned True and the base went black): check a render, never the return value.
- Depth without UVs (no parallax or bump offset: the meshes have no UVs): `export_game.bake_ao` puts per-vertex AO in the
  vertex colour's ALPHA (16 hemisphere rays, reach by prop size); the material darkens crevices (lerp 0.38..1), feeds the
  AO pin, adds roughness (+0.25 x (1-AO)), and varies colour by a slow sine over LocalPosition. Detail normals are stronger
  per kind (DetailStrength 0.5-0.9).
- `connect_material_expressions(WorldPosition, "", Noise, "Position")` returns False (the shipped M_SB_PropFade has the same
  wiring); the noise then uses its default absolute world position, which is what was wanted anyway.
- Vertex colours really are on an imported mesh: `StaticMeshEditorSubsystem.has_vertex_colors(m)`. StaticMeshDescription
  exposes no colour getter to Python in 5.5.
- Collision: FavositesL/S, Stromatoporoid and VaseSponges are solid (`w_import_reef.COLLIDE`: complex-as-simple,
  BlockAll); everything else is NoCollision so the diver swims through plants and small fauna. inject_foliage_cells reads
  the profile from the cooked mesh (`MTBPInjector mesh-collision --list`) and puts the solid ones in the hidden
  short-range collision cells. Proven in game 9 Dec with `mt_loader/plugins/reef_probe.cpp` + `dc_work/seabed_reef/
  reef_probe_run.py` (teleports the diver INTO each prop and logs where the capsule ends up): dome pushed out 98 cm
  sideways, vase 66-205 cm, mound lifted onto its top (+107 cm); the crinoid control stayed inside (0 cm), bare floor 0 cm.
  The diver cannot STAND on anything: the Swim plugin's buoyancy lifts it 5-10 m in 12 s, over the floor too.
- Cull: `.env` `sm_sb_pz_*` rules before `/dc/seabed/`. Three extra orthocones at the showcase (rows 668-670, own seed +1).
- `lamp_probe_run.py` does NOT back up or restore the world/character save (reef_probe_run and bus_probe_run do): copy
  `SaveGames\Worlds ` and `SaveGames\Characters` aside before a camera session and put them back after.
- `dc_work/seabed_reef/contact_sheet.py`: every reef shot of the day tiled at full resolution with labels, one JPEG < 10 MB;
  telegram-send uploads any file through sendDocument, so it arrives uncompressed.
- fps over the showcase: 75 on round 1, 61-71 on 9 Dec evening with the solid props' collision cells and another agent's
  lab pak mounted; not isolated.
- Not done: nautilus/orthocone as swimming Sea-plugin species (meshes exist, the plugin is the swallow agent's).

## DEFINITIVE: the swallow (whale / shark eats you) in the Sea plugin (9 Dec 2026)

Design: `dc_work/sealife/SWALLOW_DESIGN.md`. Code: `mt_loader/plugins/swallow.hpp` (included by boats.cpp after sea_tow.hpp,
ticked after seaMove), the gut hooks in `swim.cpp` (`SwimGutMode`, `SwimGutPush`, `SwimKeys`, `SwimIsSwimming`). Assets:
`dc_work/sealife/swallow/` (export_beasts.py -> w_import_swallow.py -> pak_lab.py), shipped ONLY in the lab pak
`SwallowLab_P.pak` until proven. Build the DLL alone with `mt_loader/build_boatertown.bat` (-> `out_bt/`).
Probe harness: `dc_work/sealife/swallow/swallow_probe_run.py <script> [minutes]` (needs the GAME_LOCK, backs up and restores
the DLL and saves, WM_CLOSE only); scripts in `probes/`; `contact_sheet.py` tiles the shots for Telegram.

Proven in game (4 launches, no crash reports):
- **Swim capsule** shrinks 39x86 -> 32x55 cm while swimming and is restored on leaving.
- **500 m down is still sea**: the ocean's underwater box reaches there, so the swim works with or without gut mode.
- **Gut mode** gives neutral buoyancy; spots lit in order open the valves; out of order the gut spasms; the chest is taken
  within 2 m; the exit, the timeout (`[Swallow] Timeout`) and the creature swimming off all finish the flow ("done").
- **Shark (scaled 1.5) and Leviathan both swallow a diver**: lunge, jaws shut, black fade, gut, back in the sea.
- **The gut with real walls** (session 5, after the root fix): ribbed gullet, glowing spots, valves and the junk on the
  stomach floor all render and hold the swimmer in. **Hold-to-escape** (Ctrl+Space, 3 s) works.

Traps found on the way:
- **A plugin-spawned actor has NO root.** The first `AddComponentByClass` mesh becomes the root at its RELATIVE transform,
  i.e. at the WORLD ORIGIN; everything added after hangs off it there. The creatures were fine only because `moveActor`
  places them every frame. The gut, valves and probe boxes now `moveActor` right after their first mesh. Symptom: logic
  that measures from where you meant to build works perfectly, while nothing is visible and nothing collides.
- **Crisp Sky's water darkness blacks out anything deep, whatever lights you add** -- it reads the sea level the plugin feeds
  the underwater material (`waterFeed`). While in the gut the plugin feeds a sea 8 m over the camera. `depthDark` (sun/sky
  dimmer) is a separate thing and is skipped in the gut too. A made PointLight defaults to UNITLESS: set Candelas.
- **Gut currents are target velocities** eased in swim.cpp, never accelerations (those carried the diver 37 m and
  survived teleports).
- **A dealer vehicle has no free driver seat** ("No driver seat available") until rented: `ServerRent(Vehicle, 0)`.
- **A probe teleport across the map can hang the game for good**: session 4 froze 19:52 inside the game's own
  `ServerTeleportCharacter` (game thread in a Sleep loop, cdb non-invasive `-pv` stack; plugin frames resolved by rebuilding
  the DLL with `/Zi /DEBUG /OPT:REF /OPT:ICF`, which keeps the layout identical). WM_CLOSE does nothing then, and it must not
  be killed. It happened TWICE (S4 19:52, S5 20:52, identical stacks), each time within a minute of the dedicated server
  being started on this PC (RunDedicatedServer.bat at 20:51:52) -- suspected, not proven. Since then the plugin moves a
  character pawn itself (`setActorLoc`) wherever it has authority and only uses the RPC for vehicles / clients. The harness
  detects a hang (plugin log silent 2 min), renames the loaded DLL, puts the old one back and restores the saves.

Sessions 6-8 (9-10 Dec, no dedicated server running, direct-move teleports): no hang in any of the three, so the two
hangs are not reproduced -- but both changes came at once, so server clash vs. the RPC is NOT separated.
- **The Leviathan swallows a submarine** (session 6): rented dealer sub, "Leviathan goes for the submarine", the player is
  pulled out, gut, Ctrl+Space escape, back in the sea beside the sub.
- **The swallow does NOT end a rental** (RentalGrace log, sessions 6-8: clock still counting, renter still set; it ended
  only at game shutdown). What failed was getting SEATED: `ServerEnterVehicle` from 20 m away (a swimmer sinks 20 m in
  3 s after a teleport) does nothing. ENTERIT and the re-entry after the gut now put the player at the hatch (sub + 1.5 m)
  in the same tick as the call. The game itself ends an unoccupied rental whose clock runs out with the renter > 100 m off,
  so while a sub is swallowed the plugin holds its clock at >= 120 s. Test-drive subs (dealer's, not rented) are skipped
  by the natural trigger: the game ends a test drive ~590 m from the dealer, and the gut is 500 m down.
- The game's modal dialogs ("No driver seat available", Company Daily Report) cover the screen centre; the probe step
  `HIDEUI` collapses every Popup/Dialog/Message widget.

Sessions 9-10 (10 Dec):
- **`ServerEnterVehicle` never seats a player in a dealer's sub**, even at the hatch, rented or not. In S6 the seat came
  from `ServerRent` right after a failed enter. The probe now enters, then rents, and the re-entry after the gut does the
  same for a rented sub (`rentSeat`); untested in game. An owned sub (where `ServerEnterVehicle` is the game's own path)
  could not be had from the harness: the dealer widget's `Accept()` (W_VehicleSeller_C, made through
  WidgetBlueprintLibrary::Create) did nothing. Owned-sub re-entry is a hand test.
- **A new shoal is never made in plain view** (lifeScan holds it until the camera leaves it), so the probe's `SPOT` must sit
  BEHIND the camera (`SPOT shark -40`). S9's spots ahead never appeared.
- **Frozen probe shots:** `SNAP pull|away <tag>` freezes the swallow and sets global time dilation 0.02 at the moment,
  logs `SHOT <tag>`; `FREEZE 0` lets go. S9's sub_pull shot (diver half inside the Leviathan's mouth) came out sharp.
- **A player entering the gut WALKING fell through the hangar floor** (S9: 42 m under it). INSIDE now puts anyone outside
  the shell back into the hangar.
- The leaving creature was always picked by sub/diver, so a Leviathan that ate a diver left as a shark: it is now the one
  that swallowed (`ate`).
- S10 crashed 14 s into the world (01:03:38, EXCEPTION_ACCESS_VIOLATION at null+0xf58, game module +57c83fe) right after
  `HIDEUI` + `EXIT` on foot -- the same steps ran clean in S8 and S9. Not explained. The harness then failed to put the DLL
  back (CrashReportClient held it) and left the saves; it now retries the DLL for 5 min.

Session 10b (10 Dec, 21:44, no crash; sheet `dc_work/sealife/swallow/out/sheet_session10b.jpg`):
- **Natural shark trigger proven**: probe `SPOT shark -40` + `CHANCE 1 1`, the diver near it -> "a SharkGreat near (10 m):
  roll 0.462 against 1.000" -> lunge, gut, Ctrl+Space escape, the shark leaving, done.
- **Enter, then rent, seats the player in a dealer sub** ("seat probe: driving Sub_Explorer_Kd1_C" right after ServerRent).
- **Daylight frozen shot of the Leviathan's jaws closing on the sub** (`SNAP pull`): clear.
- **Re-entry after a sub swallow fails on a rented dealer sub**: the player lands in the cabin and the game says "No driver
  seat available"; enter + ServerRent every 1.5 s for 6 s did not seat them (a second ServerRent on a vehicle already rented
  seats nothing). The rental then ENDED ~20 s after the flow finished, with the renter unseated (8 min still on the clock), so
  the S6-8 "rental survives" holds only while the player gets back in. Owned-sub re-entry: HAND TEST for the user. FIXED in session 11 (below).
- The natural Leviathan run was not valid: the Leviathan takes only a slow SUB (`watch()`), and the probe had the player
  swimming there. A natural whale test needs the player seated in a sub at the deep spot.
- The "creature leaving" shots stay unjudgeable: after a sub swallow the camera is inside the cabin, after a diver swallow
  the murk at 50 m hides the shark.
- Server agent (10 Dec): on a dedicated-server client with Clients=1 the whole flow works but no treasure chest is given.

Session 11 (10 Dec, 21:56, no crash): **the renter is seated again by `ServerEnterVehicleBySeatName(sub, "DriverSeat")`.**
From a plain exit, beside a rented dealer sub, one call each: ServerEnterVehicle (steal) no, BySeatName YES, ByIdAndSeatName
(bCheckDistance false) no, at the seat + ServerEnterVehicle no, ServerRent again no. After a swallow the seats read empty
(seat Net_Character and Net_Seats both "nobody"), and the AWAY re-entry (`kWays` = BySeatName first, then the others) seated
the player at 3.0 s; the rental was still running 12 min later (ended only at shutdown). The seat name is the seat
component's object name (`driverSeat()`: the Seats entry with SeatType Driver). Probe steps `SEATS <tag>` / `SEATTRY 1..5`.
The first seating of a dealer sub still needs ENTERIT then RENTIT (the rent is what seats a new renter).

**Folded in (10 Dec, 22:14-22:55).** `fold_in.py` added the 13 assets to the `sealife` ship_assets of vehicles_boats.json;
`BOATS_NO_DEPLOY=1 bash build_boats.sh` packed them into BoaterTown_P (723 files, 342 -> 370 MB: it also carries every other
boat change since the 2 Dec install); `pak_lab.py remove` took SwallowLab_P out of Paks (copy in
dc_work/sealife/swallow/out/); mt_loader build.bat's mt_plugin_BoaterTown.dll installed; CustomPak.ini Pak3 fingerprint
369946449. Backups: BoaterTown_P.pak.installed.bak_2026-12-10_swallowfold (repo root),
mt_loader/out/mt_plugin_BoaterTown.dll.installed.bak_2026-12-10_swallowfold, CustomPak.ini.bak_2026-12-10_swallowfold.
Verified on that setup (session 12b): the meshes load from BoaterTown_P, a scripted shark swallow ran the whole flow, and a
rented sub swallowed by the Leviathan had its renter back in the driver's seat at 1.5 s (BySeatName, first try), the rental
still running at shutdown. Probe trap: a `SNAP` freezes the world (dilation 0.02) until `FREEZE 0` -- a script without it
sits frozen and `UNTIL` waits out the session (12a was lost that way).

Not proven yet: re-entering an OWNED sub (BySeatName presumably works there too; hand test), a natural Leviathan trigger, the creature leaving in view, crash
repair from `plugins\swallow_state.txt`, the treasure chest on a dedicated server.

**r5 (20 Dec 2026, after the user's test-key session; DLL in `mt_loader/out_swallow` via `build_swallow.bat`, untested in game).**
- **Approach, not pursuit.** The creature starts out of sight (behind the camera, ~125 deg off the view, 90 m / 45 m away,
  15 m / 5 m under the prey) heading 63 deg off the line to it, and turns at most `turn` rad/s (0.26 / 0.85): an arc in. Its
  state is the HEAD (jaw hinge) point; mouth shut (gape 0.03) until it is within `openAt` (11 m / 6.5 m) and the prey is
  within ~50 deg of its nose, then the head tilts back about the hinge (9 / 13 deg) and the jaw drops (34 / 36 deg, were
  62 / 58) in ~0.5 s; the prey slides in over 0.35 s; shut. A miss swims on and comes round; 60 s without a catch, it leaves.
- **Collision:** body + jaw spawn solid (BlockAllDynamic); off while the mouth is open. Needs the UCX hulls of
  `add_hulls.py` (10/3 Leviathan, 8/2 shark slices, fins left out) cooked -- the shipped meshes have NO collision, so until
  then nothing blocks. Natural sea-life Leviathans/sharks (boats.cpp makeBig) stay collision-free (the ferry rule).
- **Inside, it keeps swimming** (`[Swallow] Carry`, m, default 400; deep water only, an unknown bed counts as shallow):
  you come out 3.5 m (diver) / 9 m (sub, moved beside you) behind its tail and it leaves at 1.7x cruise, nose down. The gut
  sways with its tail beat and leans into its turns (SwimGutPush y/z), the fill lights pulse.
- **Gut fixes:** no plugin component is an occluder (`bUseAsOccluder`, mask 8 at its offset: the closed shell hid its own
  insides from the lagging occlusion queries = "pop in"); valves iris open over 1.2 s; the touch spots sit half sunk in the
  wall at 0.6 size (they floated 20-50 cm off it: the "odd balls"); junk sits on the stomach floor by each mesh's own
  bounds (StaticMesh::GetBounds); the treasure is 3 REAL cargo actors (`[Swallow] Treasures`, all <= 25 kg, Net_CargoKey =
  name_index("Treasure<id>") + OnRep, bCanPickup 1, kinematic) on the floor from the start (the old one was a 240 kg
  SilverChest mesh "taken" by swimming near it); what you carry comes out with you, the rest is destroyed with the gut.
  Inside, the capsule is 46 x 55 and the camera boom <= 2.3 m with its collision test on (walls showed through).
  The shark's gut is one puzzle (valve 1 opens both); once the last valve opens the intestine pushes you TO the exit and
  the exit room (x > 77 m) is the trigger.
- Previews: `preview_anim.py` (same kinematics, Workbench) -> `out/r5/swallow_r5_{shark,whale}.mp4`, hulls still.
- **Multiplayer today:** authority-only. On a listen host, other players see the swallowed player (and the sub, whose
  hidden flag replicates) vanish and reappear behind nothing: the creature, gut and lights are local actors that do not
  replicate. The cargo does replicate. On a dedicated server nothing runs unless `Clients=1` (then the client's own gut
  works, movement being client-authoritative, but no treasure: a client cannot spawn cargo).

**r6 (20 Dec 2026, after the user's review of r5 in game; `out_swallow`, untested).**
- **The "teleports" were the bed clamp:** the head was snapped onto a bed sampled every 0.5 s (and onto nothing when a trace
  missed), so a diving creature jumped every half second -- worst when leaving, nose down into the floor. The bed is now
  smoothed and steers the pitch; the head is eased back at most 3 m/s. Turns go through a turn RATE with angular
  acceleration (momentum), the body banks with the turn, and a tail beat swings the body about the hinge (side to side
  for the shark, up and down for the whale). The meshes are static (no bones), so a real bend needs a WPO material or a
  split mesh -- not done. The sea life's own copy of a natural swallower is kept hidden after (it came back where it was).
- **Approach:** it circles a point beside the prey (shark 15 m, whale 40 m) weaving in depth until it commits (shark
  6-14 s, whale 3-7 s), then goes in weaving until ~25 m out; an overshoot un-commits it (a pursuit at speed orbits for
  ever: the offline sim caught 0 of 8 surface divers before this); slower when the prey is off its nose; the shark's
  last rush may reach the surface. Offline sim (`preview_anim.py ... sim`): 24/24 catches each, 11-21 s.
- **Depth:** the whale never takes prey shallower than `WhaleMinDepth` (25 m); the natural trigger needs it, and a test key
  at the surface makes it wait circling below until you dive (120 s, then it leaves, logged). `SharkMinDepth` 0.
- **Leaving:** toward the deepest bed of eight headings 300 m out (leaning away from you), low in the column, 1.7x cruise;
  removed only when beyond the murk (shark 120 m, whale 250 m) and out of view, or 2.5x that. `Carry` default 200 m.

**r7 (20 Dec 2026 night; `out_swallow`, untested).** Hulls cooked and staged into `BoaterTown_P` (UCX needs the CLASSIC FBX
importer: `Interchange.FeatureFlags.Import.FBX false`, as import_kitcars.py -- Interchange imported 0 hulls; old files in
`dc_work/sealife/swallow/out/r6/boatertown_before_hulls/`). Code: every creature is its own hunter (up to 6; one player
swallow / one gut at a time, the others lose their prey and leave); test keys skip the depth rule (natural keeps it); the
whole body (head and tail, + its back's height) stays under `sea::surface` and swims level near it (the r6 roof only pushed
the nose down, so the tail rose out: "head down, neck up"); prey above that reach is pulled down into the mouth; the jaw
idles (a slow chew) and every open/shut and a 3 s status line is logged; the creature moves as a kinematic body WITHOUT
teleport after its first placement, so it pushes ships it hits.

**r8 (20 Dec 2026 night; `out_swallow`, untested).** A raw-spawned `BP_TR_` actor is NOT a delivery: it carried its cargo key
and nothing else (no destination, sender or delivery id), and once put down it was gone. The seabed treasures get theirs from
the native `MTCargoSpawner` (`bSetTargetDeliveryPoint`, on in MilitarySupplyBoxEmptySpawner_01's CDO; Dasa Treasure Office
demands every Treasure<Id> row). The gut now spawns that same spawner class per treasure (deferred: Configs[0].CargoKey =
Treasure<Id>, `FMTDeliveryCargoSpawnConfig` CargoKey +4 / cooldowns +20/+24), seats its cargo on the floor when it appears, sets
the cooldown to forever, and logs the cargo's destination and delivery id. On leaving the gut, a carried treasure is released
by its spawner (Net_Cargo nulled) before the spawner is destroyed; an untouched one goes with the gut.

**r9 (21 Dec 2026):** no valves (user: open channels between the chambers). The spot groups are the progression: group 1
eases the gullet's push back (-60 cm/s until lit), group 2 (the shark: group 1 alone) opens the exit room; pulses in the
intestine until then, then a push toward the exit. SM_SW_Valve still ships, unused.

**r10 (21 Dec 2026; `out_swallow`, untested).** The tail moves: `segments.py` cuts each body into Front | Tail1 | Tail2
(cuts at X -3.0/-9.5 m whale, -0.9/-2.5 m shark; capped, each rear piece 35 cm into the one before, origin at its hinge,
UCX slices); the plugin turns the tail pieces with a wave running back (whale pitch 7/16 deg, shark yaw 10/20 deg, x speed,
the shark bends into turns) and falls back to the one-piece body if the pieces do not ship. `SM_SW_GutOuter`: the gut's outer
surface grown 1.4 m and solidified 0.3 m, near-black, complex collision -- darkness behind a glitched wall (no even offset:
it spiked at the grown folds; a union of grown pieces lost the hangar). Treasures off (`TreasureCount` 0). Exit: no push
against you in the intestine, 20 s there opens the way anyway, the exit room alone counts, sway 0.2x there, the creature at
half cruise while you are inside, escape = Ctrl+Space 1.5 s or Ctrl+Shift+G again, always out in open water; a player found
>35 m off the gut (teleported away) ends the swallow where they are instead of being put back in.

**r11 (21 Dec 2026, deploy AB: "something blocks the way into the second portion", odd dark patches in the channels).** Two
causes. (1) The log had the swimmer stuck at gut-local x 834-841 for a minute: the gullet's push-back current (from x 850,
until the first spots) out-pulled the swim stroke -- removed; a wrong spot's shove is -300 cm/s (was -900). (2) SM_SW_GutOuter
grown along the gut's normals folded INTO the channels where the tubes meet the chambers (the dark patches); it is now the
convex hull of the whole gut grown 1.4 m (>= 1.05 m from every gut point, asserted), which cannot cross a channel. Recooked
into the editor's cooked folder. The gut treasure spawners made nothing in 8 s (13:20:29) -- treasures are off anyway, under a
new key `GutTreasures` because boats.ini still says TreasureCount=3 (also Carry=400, EscapeHold=3 there override the new
defaults 200 / 1.5).


## Frame rate: game-thread bound, and travel slows the GAME, not the pak (10 Dec 2026)

Measured with `dc_work/perf/perf_run.py` (LampProbe camera spots, Performance plugin fps, `stat unit`, thread_load,
nvidia-smi; it backs up/restores the saves and closes gently). `PERF_ARINI=off` disables the island in CustomPak.ini for
one run and restores the ini after; `PERF_GTPROF=tagA,tagB:60` runs `gt_profile.py` when the probe logs `DWELL <tag>`.

- **The frame is CPU game-thread bound everywhere**: game thread ~100%, render thread 15-28%, GPU 35-47% (GPU time 4-6 ms,
  RTX 4080 SUPER). Even an empty open-sea view in vanilla shows Game 12 ms vs GPU 2.9 ms. LODs, culls and draw distances
  only free GPU time this PC has spare; they do not move fps here.
- **Travel decay is game behaviour.** Same view before and after touring 7 spots (same route, same plugins):

  | view | Arini on | Arini off (vanilla) |
  |---|---|---|
  | Mangalia-centre coords, high camera | 92.2 -> 72.2 fps (+3.0 ms) | 113.0 -> 92.5 (+2.0 ms) |
  | same, low camera | 87.3 -> 69.0 (+3.0 ms) | 119.0 -> 92.2 (+2.4 ms) |
  | Jeju control | 72.6 -> 60.0 (+2.9 ms) | 91.0 -> 71.9 (+2.9 ms) |

  Holding ONE spot for 27 min stays flat (~90 fps at Mangalia centre), so it is travel, not time. The profile diff
  shows the new work in a chain next to the Chaos physics code (exe+1622590 -> exe+1d38800 / exe+1d57520). Not ours to fix
  from a pak.
- **What the island itself costs is a steady ~2-3 ms of game thread everywhere**, also at Jeju and over open sea far from
  its content (same spot before travel: 8.9 vs 10.9 ms, Jeju 11.0 vs 13.8 ms). A global cost, so the suspects are global:
  the 64k always-loaded persistent StaticMeshActors (Movable on the client) and ~10k persistent BP clones, the 70k-node
  road graph (traffic agent paths ~4,800 nodes), MTMI_POP_* 3x population. Ticks are NOT it (TickCost at Mangalia: actors
  2.6 ms, components 0.85 ms, the traffic system 0.13 ms). Not yet bisected.
- **Do not byte-patch the client SMA blob's Mobility to Static (0).** All 64,018 blobs patched in the built map ->
  `LowLevelFatalError AsyncLoading.cpp:3561` at load (10 Dec 01:55). A Static client SMA needs the typed (server-style)
  props, not the raw blob.
- The 1,420 traffic agents are the game's own pool (SpawnSettings Small 250 / Special 5 / Truck 50 / Bus 50, scaled by
  the density option), not set by the pak.

### The road graph's SIZE is the island's steady cost; thinned in road_nav (10 Dec 2026)

Bisected one map patch + only-pack per session, same spot route (`dc_work/perf/perf_run.py`, results_*.json):
- **Population** back to vanilla (250 / 50): ~0 ms. Not it (the save keeps its residents, so it may understate).
- **Our 52,826 nav nodes stripped** from MotorTownNavigation_1 (road actors kept): -1.0 to -2.4 ms at EVERY spot,
  open sea included. That is most of the island's 2-3 ms.
- **Same graph, traffic kept off our nodes** (`MTMI_NAV_SPREAD=0`): 0 ms. It does not scale with traffic.
- **Profile** (gt_profile 300 s, full vs stripped, 90 vs 100 fps): no single hot function; the difference is spread
  thin over many functions. Not a cheap lever (flags, IslandId, shoulder): it is the node/edge count itself.
- **Shipped:** `road_nav.thin_points` keeps a node at road ends, where the 3D heading turned 3 deg, and at least every
  50 m; all lanes of a road keep the same points (`MTMI_NAV_THIN=0` = every point). 52,826 -> 42,546 nodes, 85.6k ->
  74.8k edges, same networks ("10 -> main island + 2 apart"), same crossroads, same 134 one-way-only lanes.
  Result: about -0.45 ms (+4-6% fps); jobs from the 0-job save unchanged (2,713 at min 11, 8 Dec ref 2,680).
  Mangalia's roads were already simplified by roads_export, so most remaining nodes are road ends x lanes.

## ONE mod, ONE plugin: BoaterTown (15 Dec 2026)

The user's decision: the island (Arini, Mangalia, seabed, reef, racetracks) and Boater Town's content ship as ONE pak, and
the island's plugins as ONE DLL, both named by **`MTMI_RELEASE_NAME`** in `.env` (working name `BoaterTown`; the final
name, maybe "Behind the Waves", was still being asked). Renaming = change that one value, rebuild the plugin
(`mt_loader/build.bat` or `build_boatertown.bat`) and `build.bat --only-pack`. Unset = the old two-pak behaviour.

- **Pak:** `qxZap_<name>_P.pak`. The `qxZap_` prefix stays (mods.json vanilla layer), so it sorts exactly where
  `qxZap_Arini_P` did: nothing installed sorts between them, still patch index 0, CapEcon/compats still mount after it.
  The staging folder stays `Arini_P/` (mods.json `mod_name`); only the deployed name changes (mt_paths `DEPLOY_PAK_NAME`
  when layer = vanilla and MOD_NAME is the base one; build.bat `DEPLOYED`; modp.bat; verify_build). mods.py adds
  `qxZap_<name>_P` to every layer's own-output exclusions.
- **Merge:** modp.bat, base layer only: `merge_pak.py add Arini_P BoaterTown_P` hard-links BoaterTown's staging files
  the island lacks into Arini_P, repak packs, `merge_pak.py undo` takes exactly those out again (list in
  `Arini_P.merged.txt`, beside the folder). So Arini_P/ never keeps BoaterTown's files and BoaterTown_P/ stays
  buildable on its own. modp also moves the superseded `qxZap_Arini_P.pak` / `BoaterTown_P.pak` to Content\_disabled_paks.
- **Overlap** (repak list of both installed paks, 15 Dec: 31,612 + 723 entries): 16 paths. The 12 `DC/BoaterTown/*OilRig*`
  /`Pontoon` files are byte-identical. `ModA5551A` (Harbor Depot) and `ModE7DA8F` (DP classes) differ: **the island's copy
  wins**, which is what the game already loaded (qxZap_Arini_P sorted after BoaterTown_P). `.vehicles_staged.json`:
  island's. Edit those two points in delivery_points.json, not boat_dps.py.
- **Boats build:** `build_boats.sh` still builds `BoaterTown_P/` and its pak, but with MTMI_RELEASE_NAME set it no longer
  deploys it alone; run `build.bat --only-pack` afterwards. Same rule as before: never during an Arini build.
- **Plugin:** `mt_plugin_<name>.dll` = sea + swim + boats (incl. swallow) + owner_share + boater_town + water_physics +
  **rental_grace** (new, in namespace `rentalgrace`, `RentalGraceInit` from sea.cpp; no mt_plugin_RentalGrace.dll any
  more). Every part keeps its own ini (swim.ini, boats.ini, boater_town.ini, boatertown_points.ini, water_physics.ini,
  rental_grace.ini, sea.ini) and its own Disabled switch; one log, plugins\logs\<name>\. Watches from different parts
  are separate callbacks (the loader dedups only the same fn+ctx), and only boats patches code (summon level check), so
  nothing double-hooks inside the DLL. Outside it: if an old `mt_plugin_Sea/Swim/Boats/WaterPhysics/RentalGrace.dll`
  is still in plugins\, that part stays off and the log says so. Not merged: Sonar (never installed or released),
  Helicopter (shelved), and every probe/dev plugin (DpProbe, LampProbe, bus/reef probes, ServerMover, mangalia_traffic,
  Coordinates, POITeleport). The MoreTuning-family plugins (CapEcon, ECU, MTNet, ...) are separate products.
- **CustomPak.ini:** a new pak name starts disabled. Locally: add it to [CustomPakAccepted] and [CustomPakStateV2] with
  `UserEnabled=True` and `LastSeenFingerprint` = file size. Players: enable it once in Mods [Review].
- **Dedicated server:** keeps its own `Arini_Server_P.pak` (a server cook: versioned, client paks cannot host). Boats on
  the server need a server cook of the boat assets; until then the server has no Boater Town content, as before.
  The server agent owns the server's plugins; the new DLL's old-DLL guard switches off the parts its stale
  mt_plugin_Sea.dll / WaterPhysics.dll would double.
- **Release:** `D:\MT\MoreTuning\Release\stage_0720.py` lists one mod download `<name>` and one plugin download
  `<name> (plugin)` instead of Arini Map / Boater Town / Sea / Boater Town (plugin); `stage_0720.py only "<name>"
  "<name> (plugin)"` restages just those two without wiping the release folder.

## Mangalia, 15 Dec 2026: zebras, the lake boardwalk, floating plants, parking spaces

- **Zebras.** The bars started 0.6 m in from one kerb on a 1.2 m pitch. That gave 5 bars on a 6.4 m crossing, one of them
  on the yellow centre line. Two more faults showed up when every crossing was checked:
  - **Snapped positions.** layout.py snapped each crossing to the next road vertex. 1,255 crossings sat 0-6 m from a
    junction centre, 28 of them inside it. They are now interpolated at CROSS_AT (layout.json changes only in
    `crosswalks`).
  - **Straight bars on curves.** They cut the centre line.

  `surface.zebra_offsets` now gives each half of the crossing a whole number of 0.5 m bars on a 1.0 m pitch, mirrored
  (2 lanes 3+3, 4 lanes 7+7). `zebra_axis` bends them with the road, simplified to 5 mm: 13 points per bar doubled the
  surface's triangles. `zebra_check.py` is part of surface.py's gate. All 7,981 crossings pass: count, mirrored, off the
  centre line, wholly on the asphalt. Blender has no shapely, so blender_proto keeps an inline copy of zebra_offsets.
- **The boardwalk is generated** (`drape.boardwalk`, added in surface.drape_job to the tile holding the curve's middle).
  It replaces the stretched vanilla SM_Pier_01 modules and deck rails in city_shard. It consists of:
  - a closed deck solid (planks, fascia, underside) between the points where the conformed ground reaches the deck top
    minus 3 cm (`deck_span`);
  - posts and two swept rails per side;
  - pile pairs with a cross beam every 3 m, each pile 0.5 m into the lake bed at its own spot (`drape.lower`). The old
    piles stopped 1.5 m under the water.

  The draped path stops 1 cm inside the deck end (`greens` subtracts the footprint). Renders are in
  `renders/bw15/`.
- **Plants are grounded from below.** greenery_shard and lake_life looked up the nearest 4 m grid point, so plants on
  the lake banks floated by up to 3.15 m (5,917 of them). `ground_fit.ground` = bilinear minus a quarter of the quad's
  twist, so a plant never floats whichever diagonal UE picks. `ground_fit.walkway_free` keeps every plant off the draped
  paths (+0.5 m) and 3.5 m from the boardwalk's whole curve; 3,200 lake plants were dropped.
  `foliage_ground_check.py` now reads 0 floating and 0 on walkways.
- **Parking spaces.** `city_shard.parking_stalls` places PARKING_PER_LOT = 6 `ParkingSmall` actors per car park: 162 in
  all, between neighbouring painted lines in the row nearest a street. Vanilla's box is 8 x 4 m along +X, so each actor
  is scaled to its stall (5 m along the lines, the measured 2.7 m across). The box edges sit exactly on the lines.
  Shard rows carry `bp_scale: true`; only then does import_meshes pass a BP placeholder's scale through, so every other
  placeholder's scale is still discarded. They are persistent-level actors (map icons) inside Mangalia's box, so they get
  no shadow cells. 6 per lot keeps the icon count small (world-map Slate vertex crash, 806FB3C3287F).


## Dedicated server: traffic is the config's NPCVehicleDensity; only our plugins (15 Dec 2026)

- **The server's own `DedicatedServerConfig.json` had `"NPCVehicleDensity": 10.0`** (10x vanilla, since before 20 Nov;
  `.prebal`/`.premodveh` copies say 1.0). That, not the map, is why one player in Mangalia drew ~250 AI cars and the server
  fell to ~29 fps. It is a server-side setting only: no pak, no client change, no effect on cell parity. Backup of the
  10.0 config: `DedicatedServerConfig.json.bak_2026-12-15_density10`.
- Measured with one client parked 7 min at the Mangalia ring (-2075620, -1183630) and 5 min in Jeju city (-32162, -118437),
  `dc_work/server_test` + the test-only ServerMover plugin (server-side TP via the game's ServerTeleportCharacter with
  bCharge=1, AI counts, server fps from GetWorldDeltaSeconds, which returns a DOUBLE in UE 5.5):

  | density | Mangalia AI cars within 1 km (min 1..7) | within 300 m | server fps Mangalia | Jeju cars | jobs |
  |---|---|---|---|---|---|
  | 10 (S1) | 36 / 99 / 203 / 261 / 227 / 210 / 217, about half stopped | up to 188 | ~29 (10 Dec session) | 52-93 | 1,847 |
  | 1 (S2) | 6 / 28 / 61 / 90 / 91 / 94 / 91, nearly all moving | up to 30 | 50-60 (mins 40-56) | 4-5 | 1,908 |

- On a server every agent with a player near it materializes, so with one player all of the island's share of the pool
  stands round that player; density scales the pool. Cargo jobs do not depend on it.
- **Server plugins:** only this mod's are loaded (BoaterTown, Sea, WaterPhysics). The 13 general plugins (BigServers,
  CapitalistEconomy, CompanySizeUnlimited, CustomPlates, CustomWheelScale, ECUTuning, Helicopter, MTNet, MoreAttachments,
  MotortownConnect, SearchBox, SmokeFactory, VehicleParker) are in `Binaries/Win64/_plugins_removed_2026-12-15/`; the
  loader only reads `plugins\*.dll`. The server's BoaterTown/Sea are the 16 Nov builds (no swallow code).
- B1171 movement is client-authoritative: a server K2_TeleportTo snaps back; the server-side ServerTeleportCharacter
  (bCharge=1, 100 money) sticks. The client-side RPC with bCharge=0 is rejected.
- **Bus stops have clear corridors** (user, 15 Dec). `layout.clear_bus_corridors` clears a corridor per shelter: the
  bay's length (or the shelter's, if it slid past the bay) plus 2 m each way, from the road back to 1.5 m behind the
  shelter. Lamps, hydrants, benches and bins are moved along the street to 1 m past the nearer corridor end; trees are
  removed. First run: 462 lamps, 240 benches, 241 bins and 31 hydrants moved, none removed. The gate check is
  "props in bus-stop corridors" = 0 (asserted). Street trees already kept 6 m off the bays, so the surface mesh (tree
  pits) is unchanged. Arini's 25 stops are hand-placed in the editor level and are not touched.

## Bus passengers: generated, but bound for Jeju (15 Dec 2026)

User: routes work, but no passenger ever boards at an Arini or Mangalia stop. Census mode in `mt_loader/plugins/bus_probe.cpp`
(`BP_STANDS="x,y,z,secs,label;..."` in `dc_work/metropolis/bus_probe_run.py`), 0-job save:
- **Passengers ARE generated at our stops**, like vanilla: ours 289-325 waiting on 153-166 of 268 stops, vanilla 166-184 on
  70-87 of 181. Each is a `ResidentBusStopPassenger_*` MTAICharacter standing 1.5-6 m from its shelter (`MTBusStop.Net_Passengers`).
- **Our stops are set up like vanilla**: own ParkingMeshComponent/PassengerSpawnBoxComponent (no foreign pointers), Terminal
  set (JejuBusTerminal_MOD / _MOD_2), ZoneVolume set, period 3..10, 449 sorted legs. All 265 are `BusStop_03_C` clones (the
  registry's `source_actor` "BusStop_01_C_0" is the vanilla "Oedo" stop, class BusStop_03_C; harmless).
- **The cause**: every passenger's `MTPassengerComponent.Net_BusPassengerParams.DestinationBusStop` is a VANILLA Jeju stop
  (JejuHospital, Seong-SanHighschool3, HallimBusTerminal, ...): residents' Work/Home POIs are drawn world-wide. No Arini or
  Mangalia route reached any vanilla stop, so they wait for ever. Props between shelter and bay are not it (Arini has none).
- **Fix (bus_routes.json, 15 Dec)**: two connector routes sharing the three vanilla terminals with Jeju's own routes, so a
  passenger can transfer (`MTBusPassengerParams.TransferBusStop` exists): `Arini_Jeju_Link` (Arini Central Terminal,
  Hallim BusTerminal, JejuBusTerminal, Gang-Jung Terminal) and `Mangalia_Jeju_Link` (Mangalia Terminal, Arini North
  Terminal, Hallim BusTerminal, JejuBusTerminal). Vanilla stop labels mostly come in pairs (both road sides) and fail
  `add-bus-routes` as ambiguous; the terminals are unique. UNPROVEN in game: whether the planner transfers them.
- **Map icons**: `DataAsset/MapIcons` has a `BusTerminal` row only (ActorClass MTBusStop, `ActorTagsAnyStatic`
  ["BusTerminal"], filter `BusJob`, widget W_BusTerminalIcon). Plain stops have NO map icon in vanilla either (they show as
  BusJobMarker icons on an active route). Our cloned terminals carry `Tags=[BusTerminal]` + `BusStopFlags=[Terminal]` like
  vanilla's; check them on the world map with the Bus Job filter on before digging further.
- **Probe traps**: (1) a plugin `ServerTeleportCharacter` across the map hung the game for good (game thread in a SleepEx loop
  under the BusProbe call, cdb `-pv`), the swallow probe's trap again: census stands now move the pawn directly. (2) A fault
  in a `run_on_game_thread` callback leaves the queue dead: read component fields, never `process_event` a stop's component
  pointer. (3) `autobench.close_game` used to taskkill the game after 90 s; it now waits 8 min and leaves a hung game for a
  human (`bus_probe_run.py` has its own WM_CLOSE-only close). No harness may kill the game.

### Mangalia is hand-edited in its own district levels (15 Dec 2026)

`/Game/Mangalia/Mangalia_<Port|N_West|N_Mid|N_East|S_West|S_Mid|S_East>` (MTMapAddon, non-WP .umaps, testeziarna
untouched) hold the city from
`mp_Mangalia_00000.jsonl` as StaticMeshActors at editor coords (world - MTMI_OFFSET): buildings (tower floors `_f` / roofs
`_r` attached to their base), the Agigea port, terrain tiles, bridge, lamps, props and every marker (DP/spawner/POI/BusStop/
Zone), in Mangalia/... outliner folders. Built by `make_edit_levels.ps1` -> `w_level_import.py` in `ue_level_worker.py`
(UE_LEVEL_WORKER_LEVEL=/Game/AddonMap; a `-run=pythonscript` commandlet CRASHES in `new_level_from_template`: no level
editor; and LOADING an existing one to rebuild it crashed it, so `-Replace` moves the old .umap to
handedit_backup/levels_<time>/ and builds fresh). User guide: `dc_work/metropolis/EDITING_MANGALIA.md`.
- **Why districts:** all 61k in ONE level spawned quadratically in the editor (50k actors after 50 min, 29 GB, the
  worker timed out). Port = Agigea labels; the rest split at the median Y, each half in three equal-count X bands
  (~10k each); floors/roofs always follow their base. Each level also carries View copies of the other districts' terrain.
- **Export:** from_editor streams every Content/Mangalia/Mangalia_*.umap into testeziarna for ue.py only (`mangalia_sublevel.py` before and after ue.py,
  so map.py captures as before), and refuses to build while testeziarna or any /Game/Mangalia/ level is dirty. `get_all_level_actors` includes
  streamed sub-level actors (tested). Once sm_* carries `Mangalia_*` labels, import_meshes skips the shard (the existing
  rule). Keep the shard FILE: its presence gates the seabed-under-the-island filters.
- **marker_only** round-trips as the actor tag `MarkerOnly` (ue.py writes `"marker_only": true`), **bp_scale** (the 607
  parking stalls) as `BpScale`. `MANGALIA_SHARD_DIR=dc_work/metropolis/stage` builds/checks from a staged city.
- ue.py also skips the outliner folder `Mangalia/View` (street-surface tiles from mpfol_mangalia_furn + the level's light):
  reference only.
- **No ExponentialHeightFog in a Mangalia level:** ue.py copies the FIRST height fog in the world onto Jeju's fog, so a second
  one streamed in could replace the island's weather. The import deletes the template's fog.
- Still generated, not in the level: streets (surface mesh + roads_metropolis.json), greenery/furniture/lake/deco foliage,
  the seabed, the world-map paint. Moving a building leaves its roof deco (mpfol_mangalia_deco) behind. Generator re-runs
  that change mp_Mangalia are ignored by builds while the level exists.
- Check: `handedit_check.py <ue.py export of the level>` (shard skipped + every row back, 1 cm / rotation / scale).
- `open_mangalia_editor.bat` (the one-time task "MTMapAddon - Mangalia edit 22h") opens Mangalia_Port framed on it (`frame_mangalia.py` via -ExecCmds); it refuses if
  an editor is already running.
- The editor offers to restore `testeziarna_Auto9` (autosave from 2 Dec 19:44, newer than the saved level). It is the
  user's choice: never dismiss that dialog on their behalf for good. If a test editor must get past it, back up
  `Saved/Autosaves/PackageRestoreData.json` first and put it back afterwards (copy in dc_work/metropolis/handedit_backup/).
  A test launch also rewrites `[EditorStartup] LastLevel` in Saved/Config/WindowsEditor/EditorPerProjectUserSettings.ini.

## Waves: the swell as a spectrum (15 Dec 2026, WavesLab, untested in game)

"Lines of water going against something" was the sea-wide levels term: T_SeaWaveLevels x TWO plane waves (180 m toward
200 deg, 75 m toward 230 deg, h up to ~7.5 m), plus whitecaps drawn on each wave's crest line and Z-only WPO (flat
shading). `dc_work/waves/spectrum.py` replaces them with two groups (7 long 110-240 m, 9 short 40-110 m, crossing
directions). Every frequency is an integer harmonic of a 1200 s loop, so the plugin sends one wrapped phase
(`SeaSpectrum.x`). The same table is written as `mt_loader/plugins/sea_spectrum.hpp` and Crisp Sky's
`sea_spectrum.json` (`CRISP_SPECTRUM=1` in wave_zones.py). The material also gets swell normals and a normal-only chop
set (no physics). The plugin rides the spectrum only while the material names `SeaSpectrum`, so removing
`CrispWavesLab_1_P.pak` brings back the two swells. Plan, ranking and the next levers (bake direction/chop channels,
beach shoaling, displaced wakes): `dc_work/waves/WAVES_PLAN.md`. Chain: spectrum.py -> cook_waveslab.sh ->
build_plugin.bat (out_waves) -> waves_lab.py deploy|remove|restore-dll.

## Boats, 15 Dec 2026: sea inside the superyacht's cabins, the ferry's see-through arch

- **Superyacht:** the sea showed in the lower-deck cabins because its dry boxes stopped at waterline + 20 cm (102). Those
  boxes are `dry_boxes_bvh.py` round 16. The cabins run floor 75 / ceiling 240 against a waterline of 82, so every crest
  showed above the floor. The boxes also left a 45 cm strip along the port hull. `dry_boxes_bvh.py` now does three things:
  - `HOLD` is a dict (prefix -> band top) and puts the yacht in it with a top of 245, under the salon floor;
  - `ROOMS` adds one box per cabin, both sides (yacht_polish `XS`, from z 66), grown out to the skin by bisection under
    the walled leak test;
  - the fit verifies the ROUNDED box (rounding moved the check lattice, and a walled box failed the final assert).

  No mesh, material or plugin change: the boxes go into `vehicles_boats.json` "dry" (`blender -b -P dry_boxes_bvh.py --
  --only Boat_SuperYacht --write`), then into the row through boat_rows.py. Written 15 Dec: 18 boxes, all verified. The cabins reach the skin at
  |y| 491..507, and cabin coverage is 100% at the floor and 99.8% above it. The run takes ~25 min, most of it in grow_room:
  each leak check walks ~20k lattice points, and the output is buffered until exit.
- **Ferry:** `ferry.py`'s arch caps were wound against the arch, so every edge still had two faces and the closed check
  passed, but orient_outward (whole islands only) left the 2 x 24 cap faces inside-out and UE culled them. Fixed in
  ferry.py, and `finish()` now asserts consistent winding. `dc_work/factory/ferry/fix_winding.py` repaired the shipped FBX
  in place (`SM_Ferry_fixed.fbx`, `SM_Ferry_Walk_fixed.fbx`; DecalUV kept). Rule: "closed" is not enough, check winding
  too. Re-imported with reimport_keep.py (scale 1.0, LODs/67 hulls/5 sockets kept) and cooked 15 Dec. The editor asset's
  stored bounds were +-1275 cm against geometry of +-1255 (stale, no bounds extension; its export matches the FBX),
  so the run passes RK_BB with the true box.
- Evidence renders: `dc_work/boats_r13/yachtwater_renders.py` (yacht cabin before/after, ferry arch with backface culling).

## Mangalia round 2 (15 Dec 2026, after the user played the 15:08 build)

- **From tonight, Mangalia's placed actors live in the hand-edit district levels** (/Game/Mangalia/Mangalia_*), rebuilt
  from the 18:37 shard. Any later generator change to placed actors (buildings, markers, spawners, parking, POIs,
  lamps) must be applied to THOSE LEVELS, not to `mp_Mangalia_00000.jsonl`: builds skip the shard once the levels are
  exported. Generated-only things (street surface, foliage shards, roads_metropolis, the seabed) are unaffected.
- **Grass tilt:** `ground_fit.tilt` returned (atan a, atan b) with roll's sign flipped, so plants leant AGAINST any
  cross-fall. It now solves the exact rotator whose up axis is the terrain normal (UE up after pitch P, roll R =
  (-cosR sinP, sinR, cosR cosP)), and its self-test checks that for several yaws.
- **Draped paths** sit `drape.TOP` = 10 cm over the ground (was 4 cm). Plants keep `ground_fit.WALK_CLEAR` = 1.2 m off
  their edges (was 0.5 m). `BW_ENDZ` follows TOP, so the path still ends 2 cm over the deck.
- **Parking:** `city_shard.PARKING_TOTAL` = 600 (607 after rounding). Picked at random over every car park, in
  proportion to each lot's stall count, one map icon each, capped for the world-map Slate crash (806FB3C3287F).
- **Bus bays:** 30 m straight plus 12 m tapers (`layout_bay.py`; were 40 + 15), so a 54 m opening. `bay_sweep.py`
  checks a 12 m bus (R 10.5 m) in and out, with at most 0.4 m of tail swing over the 15 cm kerb. A 10 m taper broke the
  kerb-angle check on curved pieces. The bay change re-rolls the buildings next to the bays.
- **Bus stop target:** BusStop_03's stopping box (`BusStopInteractionMesh`, the ParkingMeshComponent) sits 3 m in front
  of its shelter. Mangalia's shelters stand 3.6 m behind the bay kerb, so the box was on the sidewalk.
  `clone_bp_actors` gives every BusStop inside Mangalia's box `component_edits` RelativeLocation (0, -520, 0): onto
  the bay lane. Applied by POSITION, so it also holds for stops coming back from the levels.
- **Boardwalk timber** (`drape.boardwalk`):
  - boards 15 cm +- 1.2 cm wide with 12 mm gaps, each its own closed box, with height (+-4 mm), angle, end and colour
    jitter;
  - two joists the boards sit 4 mm into, and side boards;
  - posts slightly out of plumb, rails as separate lengths between posts;
  - piles with a wet lower part 1 cm proud of the dry part, a cap beam per pair.

  Every piece carries UVs (U along it per 2 m, V across per 0.25 m) for the wood grain.
- **Surface material `M_MP_Surface`** (`w_surface_mat.py`, ue_worker; replaces M_SB_Prop on the surface tiles):
  - **One Custom HLSL node; vertex ALPHA is the kind** (`blender_proto.surface_kind`, from the face colour): asphalt,
    paving, kerb stone, road paint, wood, plain. The face-colour thresholds are asserted, and 99% of the random board
    colours classify as wood.
  - **Textures:** tex_gen.py's periodic procedural maps. M = albedo factor / AO / roughness, plus N; data, not sRGB.
  - **Projection:** asphalt and pavers from above on the island grid (design.YAW), kerb stone triplanar, wood by UV.
  - **Normal** in WORLD space (`tangent_space_normal` off): the tiles have no usable tangents.
  - **Wheel tracks:** the surface now ships UV0, which on road tops is (signed metres from the road's centre line,
    1 / 0 for no tracks) from `surface.street_uv`. The material darkens lane centre +- 0.8 m every 3.5 m.
  - **Import:** w_import_city sets full-precision UVs on the surface tiles.
  - **Preview:** `render_surface_mat.py` (Blender) mirrors the material.
- **Round 2 (15 Dec evening, the user kept the spectrum).** In the same lab pak, each layer gated by a material name, as
  the spectrum is:
  - **Beach waves** (`SeaShoreBounds`): `mt_loader/tools/sea_shore_bake.py` writes `dc_work/waves/sea_shore/`
    (2048 x 2048, distance to shore in 16 bit, amplitude, steepness; installed as `plugins\sea_shore.bin` + the lab's
    `T_SeaShore`). Decode per texel BEFORE bilinear: the GPU cannot filter a 16-bit split.
  - **Breakers, swash and contact foam**: global distance field < 1.2 m. The game ships `r.GenerateMeshDistanceFields=True`.
  - **Displaced wakes** (`WakeLift`): the same 32 wake slots; `boats.cpp wakeHeight` = `WAKE_LIFT_HLSL`, keep them
    identical.
  - **Chop normals**: the master's live Normal is set inside `SetWaveAttributes`, NOT in WaterAttributes. The master's own
    SetMaterialAttributes_0 writes a constant normal into empty attributes. Hence `MF_CrispSetWaveAttributes`.
  - `unreal.log` info lines are DROPPED in the SkyLab pythonscript commandlet: log diagnostics with `log_warning`.
  - A cooked material function is a stub: grep parameter names in the cooked MASTER, never in an MF.
  - `cmd //c start /wait` does not return the script's exit code: check the script's own "ok" line.

## Mangalia, 16 Dec 2026: the dock trench filled, a coarse surface bottom, stone along the street

- **Agigea dock:** the dredged berth basin (`design.CHANNELS`) also cut the land BEHIND the quay, a trench to -45 m from
  the dock face to 50-130 m inland. `terrain_field.py` (DOCK_BEHIND 1 m, DOCK_BLEND 40 m, DOCK_REACH 300 m) now raises the
  ground behind the quay to city level (5 m) over the quay's length plus 2 m, blended out over 40 m; the water side
  stays dredged. Only `SM_MP_Terrain_07_00` / `07_01` changed; `w_import_city.py` takes `NAMES={...}` to re-import just
  those (the open editor locks the rest). Rerun `drape.py --conform` after any terrain_field change.
  Second pass the same night (user: "a straight cut of dirt", a vertical cliff from 5 m to -45 m at the dock's ends):
  the fill now falls back to the bed over DOCK_SLOPE 75 m (smoothstep, flush with the original bed), measured from
  the land block, so it rounds the ends and corners; only the face line along the quay (behind its walls) keeps a
  step, and the berth keeps full depth except DOCK_KEEP_FADE 40 m at each end (160 m clear for a 145 m ship; agigea.py
  berth check 38 m vs 30.6 m). Tiles 07_00, 07_01, 08_00, 08_01.
  Third pass (user: the S-curve "feels like a massive cut" and falls the wrong way; the ORIGINAL coast was right, it
  only had to reach the dock): `terrain_field.py` now shifts the coast's signed distance d near the dock just enough
  that land at 5 m reaches the deck's BACK edge, and re-evaluates the original embankment + underwater profile with the
  shifted d (falls toward the sea as before; ~0 to -4 m under the deck). The shift tapers to 0 over DOCK_TAPER 150 m
  past the deck's ends. The berth/channel are re-dredged seaward of the face (a 2 m step along the quay, widening to a
  120 m seaward slope past the ends). Raise only: checked against the pre-dock field (min difference 0).
- **Surface triangles** (user: too many): one coarse bottom per connected group of faces instead of a copy under every
  face, and wall columns split only at heights other walls use at that vertex (tile-border vertices keep every level).
  The group's bottom is CHECKED: its triangles must close exactly against the group's outline (no new vertex, no missing
  edge), else that group keeps per-face bottoms. An area test instead (first try) dropped long thin strips: 278 open
  edges. Draped paths: coarse bottom per part, `_full_bottom` where the outline pinches. 5.73M -> ~4.2M triangles.
- **Stone along the street** (user: pavers acting weird where sidewalk pieces meet; sides need a kerb look):
  `surface.street_uv` gives paving/kerb/rim tops UV (s along the nearest street chain, 1000 + lateral m) and kerb/side
  walls (s, 2000 + metres below the wall top); streets are road pieces linemerged through plain joints, so s runs on
  and the seam is only where the nearest street changes (junction corners). M_MP_Surface reads the flags: pavers and kerb
  stone follow the street, kerb faces map (s, height) with a joint every 1 m and a 2.5 cm top-bevel darkening; the
  outer sides (COL side) are kerb kind (blender_proto.surface_kind). Draped paths keep the grid / triplanar.
- **Draped path tops from ONE linework** (`drape._tris_pair`): path and bevel cut apart put vertices 1 mm apart where
  their shared edge crossed a 2 m cell line (non-manifold tops, 149 gate errors). Now: whole grid lines (clipped ones
  ending ON an edge were not noded into it) + both boundaries, unioned at grid_size 1 mm (a plain set_precision left
  duplicate copies that polygonize dropped as cut edges = holes in the path), faces classified by point-in-polygon.

### Mangalia round 4 (16 Dec 2026): shade jumps were smooth normals; the dead spur

- **Shade jumps at tile and piece borders were the FBX NORMALS.** Since Blender 4.1 a mesh built from script is SMOOTH by
  default (no `sharp_face` attribute), so `blender_proto --export-surface` (mesh_smooth_type FACE notwithstanding) wrote
  normals averaged over tops, kerb faces and bottoms at every shared vertex; the long CDT triangles spread the tilt over
  whole roads, and each tile/piece is triangulated differently. A plain grey material showed the same jump, so it was
  never the material. Now `polygons.foreach_set("use_smooth", 0)` (also in render_surface_mat). Any script-built mesh
  exported for UE needs the same unless it is meant to be smooth (the terrain is).
- **Step faces:** the 5-10 mm edge of paint/patches/potholes took kerb colour (a grey sliver round every marking);
  `surface.step_col` gives steps under STEP_KERB 5 cm the upper face's colour. Wheel tracks are a fading weight (UV.y),
  car parks/patches only a shade off the asphalt, and the surface import keeps degenerate triangles (16k slivers < 2 mm).
- **The east spur (old tile 15_06) led nowhere:** the cul-de-sac toward the Navodari tanker jetty, which was never
  built. `layout.DROP_DEAD_ENDS` drops it as the LAST step, so buildings/parking/POIs/DPs do not re-roll (diffed). The
  Navodari_Tanker_Jetty DP stands on the ring itself, 20 m from the spur's root, so trucks still reach it.
- **The open editor locks the surface material.** testeziarna loads the Mangalia surface tiles (its Mangalia/View), so
  M_MP_Surface, its 8 textures and the tiles need the editor closed for any re-import.
- Render harness: `render_surface_mat.py` takes SURF_NPZ / TERRAIN_NPZ / SURF_OUT / SURF_R / NO_WATER / NO_PLANTS /
  PLAIN_SURF; a preview npz of a few tiles comes from scratch `preview_npz.py` (surface.build on chosen tiles), never
  surface.py --tiles (that overwrites surface_mesh.npz). The surface grid origin is U0 -4223.2, V0 -2640.8 (512 m).

### Mangalia's roundabouts are back, sized to the buildings (16 Dec 2026, staged, untested in game)

- **The 7 Dec rings never ran backwards in the graph.** Vanilla Jeju has its own roundabout: MotorTownRoad export 27417,
  labelled 회전교차로 ("roundabout"). It is ONE road actor with NumBackwardLanes 0, RoadFlags 16 (`IgnoreWrongWay`), and
  one lane with LateralDistance 0 that runs anticlockwise seen from above, the same way ours did. The arms join it at
  mid-ring crossroad nodes. Arm -> ring edges carry LowPriority (flags 15); ring -> exit edges carry 21. The claim that
  "vanilla's one-way roads all carry NoAI" was wrong. The vanilla graph has 55 one-way roads (lane sets (1,), (-1,),
  (1,2), (-2,-1)), most of them RoadFlags 0, i.e. open to traffic. One-way lanes sit CENTRED on the spline (0, or
  +-150 for two lanes).
- **What differed from vanilla** (all three are now fixed):
  - road_nav put the one lane 3 m right of the spline;
  - the ring had no IgnoreWrongWay flag;
  - the ring yielded to its arms (MTMI_NAV_RING_PRIO was off).

  The 6-8 km/h "cw" cars were most likely reversing (lamp_probe logs the VELOCITY sign, not the heading) or creeping
  while they yielded. This is not proven.
- **Changes made:**
  - `layout.info`: a one-way class is centred (wr = wl = lanes x lw / 2).
  - `road_nav`: when nb = 0, `offs` is centred. MTMI_NAV_RING_PRIO now defaults to 1.
  - The roundabout class carries flags 16.
- **`layout.ring_up` (RB_LATE = True)** builds the rings LAST, on the finished crossroad layout, so nothing re-rolls.
  Diffed against the 01:51 layout.json: buildings, POIs, DPs, parking, civic and spawners are identical. Road edits stay
  within 32.5 m of a ring centre. Lists that changed only at the rings: crosswalks, marks, sidewalks, bays (s shifted),
  props, traffic_lights.
- **Ring size per spot:**
  - The ring's asphalt reaches RB_WALK 3 m short of the nearest facade, at most 20 m.
  - The lane is 6 m wide; the spline (= lane) radius is outer - 3.
  - The island is the inner edge of the asphalt, with a 3 m apron (`surface.rb_kerb`). Planting scales with the island.
  - A spot with less than RB_MIN_OUT 13 m of room stays a crossroad. That left 18 rings and 9 crossroads (room
    5.8-12 m).
- **junction_check.islands** skips roundabout islands: the small rings are under ISLAND 400 m2.
- **What `ring_up_removed.json` lists:** 60 traffic lights (not placed: city_shard TRAFFIC_LIGHTS = False), 14 lamps,
  1 hydrant, 1 street tree.
- **`ring_up_handedit.json`** lists the level edits:
  - remove 6 `Mangalia_LampStreet` BPs that stand on the new asphalt;
  - optionally add 72 `Mangalia_RbBush_*` island bushes (BushBreak02/04);
  - the rings themselves.

  The rest are generated layers.
- **Not re-imported:** the terrain tiles. The conform moved up to 893 cells by at most 40 cm, all within 60 m of a ring,
  under the 0.5 m-deep surface walls.

## Traffic on Arini is Mangalia <-> Jeju transit; the A* only COSTS Offroad/NoAI (16 Dec 2026)

- **Cause, from the 16 Dec built graph:** Arini's roads keep their flags (roads_auto 74 x RoadFlags 3, 66 x 393; the causeway
  393), no Arini node is a traffic start or target. But Mangalia and Jeju meet ONLY through offroad nodes: with them cut, a
  BFS from vanilla reaches 0 of Mangalia's 33,302 nodes; the one vanilla junction is road 26942 at (-3746, 1232) m. The
  target picker is world-wide, so ~half the pool (Mangalia start + Jeju target, and back) drives across Arini.
- **The A* edge cost** (GetNeighbours, exe 0x57b88e0, vtable 0x8afac58; edge = {NodeIndex, Cost, Distance, Flags}, 16 B):
  seconds = Distance / speed + baked edge `Cost` + penalties. Entering an Offroad node (0x80) from a non-offroad one +6000;
  entering Dirt (0x100) +40; turn (edge 4) +10; U-turn (edge 0x40) +600; edge 0x20 +200, or +10 if either node is NoAI;
  Mud node (0x1000) caps speed at 10 cm/s, or x0.3 when the query's opts (graph+0xa8) have bit 8; with opts bit 4 a NoAI /
  0x800 node adds 8 s per metre (.data 0x9bda250, 16 with opts 0x20) and caps speed at 1 m/s. Only an edge with Flags
  0x80 is SKIPPED, for every query alike (no vanilla edge carries it). No vehicle class appears anywhere in the graph, so
  "only 4x4s on Arini" cannot be expressed in the map; a pak can only make Arini dearer, never closed to traffic alone.
  The 6000 s offroad step also means every cross-island query floods the whole cheaper graph first (the 10-18 min path
  warm-up and the shared-queue load).
- **Node flags fixed in road_nav** (`road_node_flags`, from the game's builder at exe 0x57b634f): RoadFlags bit -> node bit
  1->0x80, 2|4->0x100, 8->0x400, 0x80->0x800, 0x100->0x1000, 0x200->0x2000. The old `(RoadFlags & 0x1F) << 7` gave 393
  roads 0x480 (vanilla 0x1c80) and our roundabouts (16) node bit 0x800, i.e. a NoAI-style 8 s/m penalty on every ring.
- **Fix that stops the transit:** island-local traffic targets, `mt_loader/plugins/mangalia_traffic.cpp` (parked since 8 Dec,
  box still covers all of Mangalia's nodes). Its 8 Dec run showed no traffic over Arini but ~400 jobs vs ~2,700: re-test
  from the 0-job save before shipping it (and fold it into the release DLL).

### Mangalia, 16 Dec 2026: window bands fixed, interior mapping, shop fronts, street life (staged, not built)

- **"A window lit only in a band"** was two sashes with two ids: OfficeOld / CityHall sashes sit 6-8.5 cm apart and win_ids
  merged coplanar islands only within GAP 6 cm. GAP is 10 cm (the closest distinct windows: 11 cm Station, 13 cm
  OfficeSquare). Self-check: OfficeOld_Small_01 188 sashes -> 108 windows. `win_check.py` renders the four night
  elevations of any dumped mesh offline (renders/win16/).
- **Interior mapping** (`interior_hlsl.py`, used by w_windows.py for the emissive AND the base colour): a box room traced
  behind every window (walls, floor, ceiling, furniture, a ceiling lamp, curtains or blinds), a shop (STYLE 1, open
  7-22h) behind shop glass. win_ids now bakes each window cell's size into UV2's integer parts (5 cm units; frac = ids as
  before) and UV3 frac is the position in the window. `interior_preview.py` is a numpy port (keep the two in step) and
  compile-checks the HLSL with the Windows SDK's dxc (SM6) and fxc (SM5).
- **Shop fronts were open holes**: PolygonCity ships each shop's glass as SM_Bld_Shop_0N_Glass, never placed. w_windows.py
  makes `_Lit` copies on M_MP_ShopWindows (stage/lit_shopglass.json); street_life.py places them as foliage on every shop
  (Shop_06 has none). Window materials now set bUsedWithInstancedStaticMeshes.
- **`street_life.py` -> stage/mpfol_mangalia_life.jsonl** (~97k foliage instances, all vanilla meshes, no actors): shop
  awnings (Shop_Cover_04, only where the wall over the glass has room) / fascia boards / blade signs, window planters,
  balcony columns on old blocks (House_Canopy_01 slab + 3 scaled deck rails), bins, benches, bike racks, collection
  points (big containers + clothes bank), bollards at crossing landings, news/mail boxes, utility boxes, planters, cafe
  sets, phones, kiosks. Asserts: not on asphalt (poi_check.streets), not within 30 m of a shelter, not on a crossing,
  every mesh in the vanilla pak, no numbered-FName package (SM_clothes_bin_2 was caught). Facade props are placed from the
  SHARD's building rows (like deco.py), so a building the user moved in a level leaves them behind.
  `facade_preview.py` draws the facade props as their bounds boxes on the real building geometry; `street_life_plot.py`
  the plan. Mesh bounds offline: `MTBPInjector dump-mesh-bounds --xyz` on D:\MT\Output\Exports cooked assets.

## Mangalia, 16 Dec 2026 evening: the level merge and the play-test street fixes (staged, not built)

- **Level merge** (`dc_work/metropolis/level_merge.py` -> `level_merge/level_merge.json`, applied by `level_merge_apply.py`
  in a level worker per district or the open editor, never automatically). Three-way: base = the shard the levels were
  built from (closest: `static_meshes_parts_bak_2026-12-16_r3`), level = the per-district exports (smmang_*), new = the
  staged shard. Rows match by label+transform, then mesh+transform under another label (city_shard numbers buildings in
  layout order: one dropped building renumbers all later ones), then label+nearest (a move). User edits win; a level
  row matching an older shard is generator drift, not an edit. The user's real edits are all in Mangalia_Port: the whole
  port +1.76 m world Y, the deck +59 cm, 3 cranes +20 m X, 3 pieces added; semantic conflicts with the dock terrain fix
  are in `level_merge/flagged_for_user.json`. `w_merge_placeholders.py` (ue_worker) makes missing /Game/DC/Actors meshes.
- **Never change the layout's bay geometry before the buildings are placed**: one shared RNG, so 3.0 -> 3.5 m re-rolled
  8,700 buildings. Bays are rolled at layout_bay.BAY_W_ROLL and widened at the end (`layout.widen_bays`).
- **Roundabouts at vanilla's AI-safe size** (user, 16 Dec: clear buildings for them). Vanilla's roundabout (nav graph of
  road 27417): ring 23.5-36.5 m, tightest ring turn 24.8 m, exits turn 90-100 deg at their node. Ours were 10-15 m with
  leads up to 63 deg off radial. ring_up now builds a 24 m ring, clears every building within 30 m (stable building
  `id`s; layout.json `buildings_cleared`, whose RNG draws city_shard replays), leads end radial and must curve >= 20 m
  (lead lengths 16/24/32 m tried), and skips a spot with a civic/retail/depot building, delivery point, bus stop or
  civic yard in the way or more than RB_MAX_CLEAR buildings. 22 rings, 100 buildings cleared. Gate: rb_curvature.py.
- **The port follows the user's level** (dock.py): the quay 1.245 m landward/along, the deck +59 cm; terrain_field uses
  the moved face, the spur and the terrain climb 2 % over 30 m to the deck top (surface.dock_solids, drape.conform,
  roads_export z). agigea.py still places the original; the level is the source.
- **Floating things were stale decoration**: mpfol_mangalia_deco was from 7 Dec; 15,404 of 201,097 instances hung over
  buildings that had since moved. `ship_check.py` checks meshes ship and that deco stands on a building; rerun deco.py
  after any layout or building change. Buildings now sit on the lowest ground under their footprint (city_shard).
- surface.py: shared `street_outline` (poi_check uses it), BETWEEN strips paved, kerb stones (`kerbtop`), dropped kerbs
  at every zebra (notch + `ramp_solid` wedge, 8 mm upstand), grates/cracks/broken pavers (`life_marks`, flat or a 2 cm
  dip on the paving only), roundabout apron in paving. drape.conform raises the terrain to 1 cm under the paving top
  4-8 m from any asphalt (no lip at the sidewalk's edge). blender_proto.asphalt_one ships car parks/patches in the road tint.

## Mangalia lobbies without glass; foliage shadow flicker (16 Dec 2026 night, after the 22:00 play test)

- **Open lobbies = the tower bases' own glass, never placed.** `SM_Bld_OfficeSquare_Base_01` (1,132 placed) and
  `SM_Bld_OfficeRound_Base_01` (668) ship their ground-floor glass as separate `..._Base_01_Glass` meshes (same pivot),
  exactly like the shops' `SM_Bld_Shop_0N_Glass`. Ray test on the dumped geometry (horizontal rays at 0.6-4 m): the square
  base alone leaves 102 of 158 face rays running > 1.5 m inside, base + glass at offset 0 leaves 0. Both bases DO have a
  floor (square z 12 cm, round 72 cm, full coverage, single LOD), and the terrain lies under it at every placement
  (square: 98.5% below, max 7 cm over); "no floor" is not in these meshes. Nothing else in the city is open: shops (glassed
  since 16 Dec), Shop_06, Station_01, OfficeOld (1.6 m door recesses) are closed. Not lit / not checked in game:
  StreetRacer `SM_Bld_RepairShop_Large_01` (1,022) and `SM_Bld_Warehouse_01` (2,739) also ship unplaced
  `_Glass` / `_Door_0N` / `GarageDoor_01` pieces (vanilla pak), whose pivots are NOT the building's (RepairShop glass is
  centred at z 0) -- the open garage fronts are a candidate if the report was about those.
- Fix: `w_base_glass.py` (ue_worker; only the two copies, on the existing M_MP_ShopWindows, without w_windows.py's material
  rebuild) -> `/Game/DC/Metropolis/Lit/SM_Bld_Office{Square,Round}_Base_01_Glass_Lit` (interior-mapped, 36/37 windows),
  listed in `stage/lit_shopglass.json`; w_windows.py `BASE_GLASS` makes them on a full rerun too. `street_life.py` places one
  on every base row (+1,800 instances in `stage/mpfol_mangalia_life.jsonl`, nothing else changed). The shard rows and the
  hand-edit levels agree on all 1,800 bases (10 cm / 1 deg).
- **Foliage shadows, what is proven offline:** (1) the hidden collision-cell copies cast nothing (a built `folc` cell's
  FISMC carries bVisible=false, bHiddenInGame=true, CastShadow=false, no bCastHiddenShadow -> no scene proxy). (2) HISM
  shadow passes pick the SAME LOD as the main view (UE 5.5 source: the shadow depth view keeps the camera's origin and
  projection, HierarchicalInstancedStaticMesh.cpp LOD planes), so no main/shadow LOD mismatch. (3) No foliage material has
  Dithered LOD Transition (M_Leaves/_Static, M_Trunk/_Static, M_Grass_02/_Static, M_Corn/_Static): every LOD change is a
  hard pop per HISM cluster. (4) The 3 Nov LOD rules make shadow casting change at those pops: grass shadows only at LOD0
  (screen 0.2 = ~9x its radius, a few metres), wheat only at LOD0 (0.4, ~3 m), corn to LOD1 (0.15), and trees/bushes swap
  wind (WPO) for the _Static material at LOD2 (0.2, ~50 m). (5) MT runs CSM (r.Shadow.Virtual.Enable defaults 0, MT's ini
  never sets it) plus distance-field shadows past the dynamic range.
- Suspected, in order: the grass/wheat shadow ring popping per cluster round the player; the tree WPO->static swap at
  LOD2; WPO-swaying masked leaves in CSM (texel shimmer, inherent); Crisp Sky's sun ContactShadowLength 0.03 (screen-space,
  on swaying masked foliage). Pak-side step 1: `MTMI_FOLIAGE_NO_SHADOW=sm_mp_surf,sm_grass_clump,sm_wheatplant` (FISMC
  CastShadow=false; rebuilds every cell holding grass). Step 2 if trees still pop: Dithered LOD Transition on the four
  master pairs (M_Leaves and M_Trunk are vanilla masters we do not ship yet; foliage.DitheredLOD is on by default).

### Mangalia, 16 Dec 2026 night: the dock ramp removed, terrain through the asphalt, lines stop at zebras (staged)

From the user's play of the 22:00 build.
- **Agigea entrance:** the 30 m ramp to the +59 cm deck is GONE everywhere it was applied: surface.dock_solids
  (+ slope_solid, dock_box), drape.conform's rise term, roads_export's spline z lift, dock.rise(). The spur, its paving,
  its spline and the terrain stay at plain city level; the user levels the deck side in the Mangalia_Port level ("drop
  that stupid ramp"). dock.py keeps only the shifted quay (terrain_field's dock fill and the berth dredging are
  unchanged). The 21:31 smmang_Port export still has the pontoons +59 cm and the back-edge walls' tops at +58 cm over
  the road top, so a step there is the level's, not ours to fix.
- **"Asphalt holes, z collision" / pieces that don't blend = the TERRAIN coming through the street surface.** PAVE_LIP
  (16 Dec) put it 1 cm under the paving top (above the 2 cm broken-paver dips and 0.4 cm under kerb ramps) and up to
  CZ + 0.14 under asphalt that is not in carriage_mask (car parks' edges, yards, alleys, bus drives: 14 cm ABOVE the
  asphalt in the worst spot); the 4 m quads' twist adds a few cm. Now `drape.py --conform` reads the built
  surface_mesh.npz (its flat street tops depend on layout.json only) and keeps every grid point of a quad touching a top
  `drape.CLEAR` = 5 cm under the lowest such top (`surface_ceiling`, PIL raster at 0.5 m, min per quad and corner);
  PAVE_LIP 0.10. surface.py gates it ("terrain points within 0.05 m under the surface"): after a LAYOUT change run
  conform -> surface.py -> conform -> surface.py (the first conform uses the old mesh).
- **M_MP_Surface world position** is taken relative to the island centre in LWC (Subtract before the Custom node):
  at ~2.2e6 cm a float position steps 0.25 cm, about one texel of the 2 m asphalt map. Probable part of "weird asphalt
  texture"; unverified in game (w_surface_mat.py must be re-run with the user's editor closed: it locks the material).
- **Road lines stop ZEB_LINE_GAP = 1 m short of every painted zebra** (lane dashes, edge and centre lines; crumbs under
  0.14 / 0.2 m2 dropped); asserted in surface.regions.
- Renders: dc_work/metropolis/renders/port16_{lot,dock,zebra}_before_after.png (render_surface_mat.py).

## Distant shadow flicker is global: the only global shadow change was Crisp Sky's sun (17 Dec 2026, staged)

User, after the 16 Dec 23:48 build (grass/wheat already `MTMI_FOLIAGE_NO_SHADOW`): distant shadows flicker everywhere, not
only in Mangalia. What every installed pak changes that touches shadows (repak list of all of them, 17 Dec):
- **No shadow cvar ships anywhere.** The only `Config/` file is qxZap_BoaterTown_P's UserEngine.ini, holding
  `r.SupportLocalFogVolumes = 1` alone. The user's own Engine.ini has none; vanilla DefaultScalability only sets
  `r.Shadow.DistanceScale=0.3` at ShadowQuality 1.
- **MTSunSky (CrispSky_P) is the only pak that ships the sun.** Vanilla sun: CSM `DynamicShadowDistanceMovableLight` 5000
  (50 m!, 3 cascades), then distance-field shadows to `DistanceFieldShadowDistance` 30000 (300 m), plus ONE far cascade to
  `FarShadowDistance` 100000 for bCastFarShadow casters, `LightSourceAngle` 3.0, no contact shadows. Crisp Sky changed
  exactly two: `ContactShadowLength` 0.03 and `LightSourceAngle` 2.0.
- Contact shadows are a SCREEN-space ray march (length 0.03 = 3% of the screen, `bContactShadowLengthInWS` off), with no
  distance limit: far away 3% of the screen spans metres, so every distant pixel self-shadows from the depth buffer with
  per-pixel jitter -- noise that TAA/TSR cannot hold. The source angle only affects the DF band (50-300 m: half-res cone
  trace, upsampled temporally; sharper = more visible aliasing) and contact shadows; CSM PCF ignores it.
- Not ours: the game's day runs 30 real minutes (`GameMode_DriveTimeOfDayMinutes`), so the sun turns ~0.2 deg/s and the
  single 1 km far cascade swims continuously. Our injected meshes do not set bCastFarShadow (Program.cs never writes it).

Fix (staged, not deployed): `D:/CrispSky/build/CrispSky_P.pak.staged_shadow` = the installed CrispSky_P (identical to
`build/stage_mangcalm`, md5-checked) with ONLY MTSunSky changed: ContactShadowLength removed, LightSourceAngle 3.0
(vanilla). Read back: PostProcess blendable and every other sun value unchanged. `build.py` LOOK "sun" now
`{"LightSourceAngle": 3.0}` (backup build.py.bak_2026-12-17_shadow). Deploy = copy it over Paks\CrispSky_P.pak and set
CustomPak.ini LastSeenFingerprint to 28217271. If distant shadows still flicker with it, what is left is vanilla (the far
cascade under a moving sun, DF shadows); next levers would be Dithered LOD Transition on M_Leaves/M_Trunk(+_Static)
(ue_worker, vanilla masters we do not ship yet) or a far-cascade/DF change in the sun, each one game test.

## Dead delivery points: the template ACTOR overrides the class (17 Dec 2026, staged, not built)

DpProbe logs (jobs per sender class, `plugins/logs/DpProbe`) showed 26 of our points never offering a job. Three causes:
- **Instance overrides on the cloned template actor win over our class default.** `LiquidSupplier_2` carries its own
  `ProductionConfigs` (CrudeOil -> -, - -> Fuel), `DemandConfigs` and `MaxStorage 50`: all 11 `liquid` points made Fuel x35
  whatever their recipes said (Oil_Rig_North never made crude). `Warehouse_Ranch` carries `StorageConfigs` + `MaxStorage 200`:
  `set-dp-storage` never applied to any `warehouse` point, so a 5000-unit recipe (West Fishing Grounds' Fuel/CrudeOil) never
  fit and never ran. Check with `inspect-export --name <source_actor>` on vanilla Jeju_World. Fix: bp_registry gives every
  DP `actor_edits {"drop": "ProductionConfigs,DemandConfigs[,StorageConfigs,MaxStorage when "storage" is set]"}`.
- **Supermarket_C's CDO ships only to Errand points** (`DestinationTypes [Errand]`, plus a not-same-zone limit). Errand =
  `Resident_C`, which receives within 5 km (`MaxDeliveryReceiveDistance`); none stands on Arini or Mangalia, so all 24
  `supermarket` points (Mangalia supermarkets/lobbies/Tomis Mall/Ovidiu, MicroVille, Dorna markets, Cheese Shop, Abandoned
  Market) offered nothing. clone_bp_actors `_drop_cdo_props` takes `Destination*` off their class (uasset-json round trip);
  `"keep_destinations": true` opts out. Pizza/Burger (Food) likewise had only residents: Mamaia Resort now takes them.
- Recipe inputs only warehouse passive supply ever made (AppleBox, CarrotBox, SnackBox, ChilliPallet, PotatoPallet): the
  Mangalia Food Hub makes them on a timer. GroceryBox (deprecated) -> GroceryBag; Tomis Mall's Sofa_02/Bed_02 -> _01.
A player-free probe never shows input-fed production (nobody delivers): read "sent 0" only for points with a timer recipe.

14 Mangalia DPs (`layout["dps"]`: Navodari x4, Food Hub, Logistics Park, Waste & Power, Midia, Tomis Mall/Tower Sites,
Ovidiu, Mamaia) stood ON the carriageway: `dc_work/metropolis/level_merge/level_merge_dp.json` moves them 5.5 m behind the
kerb (or into a car park within 30 m); apply with `LEVEL_MERGE_JSON=` + level_merge_apply.py. Arini markers on road
centrelines (user's level): `dc_work/econ/arini_dp_on_road.json`, proposal only. Ship test: West Fishing Grounds and the
Harbor Depot both make/accept SunflowerSeed (the only grain row) + Fuel, X -> X. economy_report/dp_chain now read smmang_*.

### Mangalia, 17 Dec 2026: the window glitch was a mirrored room, buildings turned to the street, AC off the glass

From the user's play of the 16 Dec 23:48 build.
- **"Z-index glitch on lit windows" = the interior room mirrored left-right.** No coplanar geometry anywhere: every lit
  mesh, every shop/lobby glass against its building and every placement were checked (scratch coplanar scans, 0 on the
  blocks). The cause: win_ids takes a window's normal as cross(p1-p0, p2-p0), which in UE points INWARD (front faces
  wind the other way), so UV3.x runs along cross(n_out, Z). The shader built its room axis as cross(Z, n_out): the
  horizontal parallax ran backwards and the room seemed to pop out of the wall. `interior_hlsl` now uses
  ua = cross(n, Z), va = cross(ua, n), with the same change in the numpy port. `axis_check.py` asserts the bake and
  the shader agree and renders `renders/win17/axis_before_after.png`. `w_windows_code.py` (ue_worker, 9 s) rewrites only
  the Custom-node code of the three window materials. It already ran; the meshes are unchanged and need no re-bake.
  Rule: any shader reading win_ids' UVs uses the outward normal crossed with Z, in that order.
- **Fronts are measured, not assumed.** layout.py turns every frontage building's local -Y to the street. The meshes say:
  - Shop_01-06 front +Y (glass mesh / shutter);
  - OfficeOld_Small/Large_02 have windows and a door on +Y ONLY (three blank party walls);
  - RepairShop_Large_01 front +Y (garage bays);
  - houses: the side with the most glass or the garage.

  Before: 11,402 of 15,514 street-side buildings showed the street their back or a blank wall. `bldg_fronts.py`:
  - turns 180 deg about the footprint centre (8,220);
  - turns 90 deg with the street face kept on its line, only with no neighbour and no road corridor hit (1,986);
  - houses with no room get the largest preset that fits with its front on the street (1,170);
  - OfficeOld _02 on a corner (1,215) or inside a block (2,326) becomes its _01 twin (same bounds, windows all round).

  13,718 level moves in all, Port untouched, 0 new footprint overlaps. `fronts_check.py`: 53 still face away (no room).
  Outputs:
  - `level_merge/level_merge_fronts.json`, applied with LEVEL_MERGE_JSON;
  - `stage/bldg_fronts_fix.json`, which city_shard and street_life read so reruns keep the turns;
  - the patched stage shard (`--shard`);
  - plots in `renders/fronts17/`.

  Civic buildings (yards, spawners) and towers are not judged.
- **Wall AC units avoid windows** (`deco.window_mask`): glass cells from stage/win_geom plus a 20 cm frame, and no cell
  recessed behind the facade plane. Before: 40.5 % of 54,877 units sat on glass (`ac_check.py`); after: 2 of 33,033.
- Order in the chain: apply level_merge_fronts.json to the levels, export them, then build. The installed deco/life
  shards already follow the turned buildings (glass 4,736/4,736 on their building, ship_check 0 floating).
- The OfficeSquare_04 floor stack overlaps 5 mm per floor (mesh 750.5 cm, stacked at 750). It is a frame-only band,
  with no glass in it, and was left alone.

### Agigea port extras: EV chargers, ferry causeway, ship pier, ship bays, ship garage (17 Dec 2026, staged, untested in game)

`dc_work/metropolis/port_extras.py` generates everything from the Mangalia_Port export (smmang_Port) and writes
`level_merge/level_merge_port.json` (applied with `LEVEL_MERGE_JSON=dc_work\metropolis\level_merge\level_merge_port.json`, which
level_merge_apply.py and w_merge_placeholders.py both read, repo-relative), `port_meshes.json`, `port_extras.json`.
- **SM_BT_Pontoon's pivot is its TOP** (bounds z -50..0). The deck top is the pontoons' Z (editor 310.8 = 5.05 m over the
  sea), not Z + 60 cm as flagged_for_user.json said. So agigea.py's bollards (`SM_Prop_Barrier_Bollard_01`, which is only a
  66 cm octagonal base plate, 7 cm thick) floated 60 cm over the deck: the user's "rings standing out of the dock". All 15
  are removed. The quay-wall tops (SM_Env_PortEdge_01, +30 cm over their origin) stand 59 cm over the deck all round, a
  kerb; the user lowered two back-face pieces to Z 281 where the spur enters. The merge lowers three more the same way
  (to 3 cm under the deck top) where the piers meet the deck: west k=8, north k=22 and k=23.
- **The middle pump** is agigea.py's `GasStation` (a 95, b -30). It sits in the **N_West** level (its label never matched
  the PORT prefixes), so the merge removes it there. The user's pumps are GasStation_Quay (moved) and GasStation_Quay2 (added).
- **EV chargers:** bp_registry `EVCharger` = vanilla EVCharger_02 (`EVCharger_C_0`, Jeju persistent level), inject_into_main
  like GasStation; placeholder /Game/DC/Actors/EVCharger. One stands 4 m landward of each user pump. The plugin's
  boatertown_points.ini [S2] already spawns one at Dasa the same way.
- **Ferry causeway SM_MP_FerryPier** (west end face): a 9.4 m ramp from the deck down 3.05 m over 40 m (7.6 %) to a
  24 x 30 m landing 2 m over the sea, with kerbs; the catamaran lies stern-to its seaward edge (>= 5.4 m of water).
  **Ship pier SM_MP_ShipPier** (north-east corner): 9.4 x 202 m at deck height. Both are closed solids down to 2 m under the
  lowest bottom, collision = mesh. Checks: closed + winding + volume per solid, no coplanar overlapping faces (inside each mesh
  and against the deck top / pontoon ends / wall faces). Blender: `port_blender.py` (FBX + renders/port17_*.png);
  import: `w_import_port.py` (ue_worker, /Game/DC/Metropolis/Port, M_SB_Prop, vertex colours).
- **Ship dealer bays:** `Dealership_C0701_ContainerShip` (west of the pier) and `Dealership_C0705_OilTanker` (east), bow
  out (yaw -135), sterns at b 55 (clear of the loading berth), 4 m off the pier walls, Z = each row's Dasa BoatBay arrow
  height (sea + 11.98 / 12.33 m). Depth >= 39.9 / 35.3 m against the 30.6 m rule. They go through import_meshes' Dealership_
  path into the persistent level (C0701/C0705 resolve through the installed tables); the Dasa bays are cell bays, so a
  persistent-level boat dealer is new.
- **Ship garage = plugin [G3]** in mt_loader/out/plugins/boatertown_points.ini (MTGarageActor zone, Flags 3, 270 x 40 m,
  X out to sea), east of the bays: a ship summoned either way round has >= 30.6 m of water.
- **"Bottom" = max(terrain_field z, -seabed_lib depth).** Far out, the seabed floor (33-42 m) lies ABOVE the terrain
  field (-100 m), so checking only the terrain overstates the depth.
- **World map:** map_paint drew each -45 deg pontoon as a 20 m map-square, so 27% of the deck showed as sea between the
  squares (the "missing spots", blamed on the containers). Each pontoon is now its own turned plate (+30 cm overlap). The
  painted coast (design.coast) also left sea between the deck's back edge and the dock fill, so it is filled now
  (`land_poly`). The piers are painted from `map_polys`. Before/after: renders/port17_map_before_after.png.

### Mangalia, 17 Dec 2026: the 23:48 play test -- splines, rolled edges, clean wear, track UVs, junction zebras (staged)

- **Spline height.** Measured on the data: roads_metropolis splines were CZ + 0.10 = 4 cm over the asphalt top (surface zr
  = CZ + 0.06; cooked SM_MP_Surf bounds and the foliage row Z agree). There is no 0.5 m offset in the files: the road actor's
  root IS the spline (CloneBatch sets its RelativeLocation), road_nav nodes take the spline Z, and vanilla's heightmap reads
  max node Z + 0.99..1.05 m per cell, the same +1 m road_nav bakes for ours, so vanilla nodes sit at their road top too.
  `roads_export.ROAD_TOP` = 0.06: splines now sit exactly on the asphalt (506 cm over SEA). If cars still drop 0.5 m in game,
  the drop is the game's spawn, not the data.
- **Rolled asphalt edges** (`surface.shoulder_mesh`, `SH_PROF`): a road-level outline edge with nothing beside it (ring and
  park cuts, car parks and yards past the paving band, alleys) was a vertical wall in kerb-stone colour (`side`); it is now
  a shoulder in asphalt colour (`COL["shoulder"]`, kind asphalt) curving 0.56 m down into the ground over 1.5 m, with a
  floor strip under it. One mitre per vertex shared by both edges; caps against wall columns, pinches and tile borders;
  an edge whose floor edge would run backwards (concave corner on a short edge) caps both ends -- a folded shoulder's
  floor faced UP and drape's ceiling took it for a top (terrain lowered 0.6 m), so `surface_ceiling` also skips the
  shoulder colour. Road-level kerb-stone walls 29,232 -> 4,744 triangles (the rest: tile-border edges and paving walls).
- **Wear whole or not at all** (`surface.whole_marks`, `LIFE_GAP` 0.25 m): patches/potholes only on the plain carriageway
  (0.5 m off the kerb), clear of paint, zebras, dropped kerbs and each other; gratings on the asphalt clear of all that;
  paver holes/cracks wholly on plain paving. Before, they were CLIPPED by paint and kerbs (a pothole between zebra bars).
  The dropped-kerb wedge's bottom is 2 cm into the notch (was 3 mm over it, under the 5 mm rule). Areas: patch 22,185 ->
  7,353 m2, pothole 1,703 -> 1,238 m2.
- **Track UVs** (`street_uv`, `track_cuts`): the wheel-track weight faded over the last 0.5 m to the kerb, so a triangle
  spanning kerb to kerb drew the whole road at 40 % beside full tracks wherever a lane dash put a vertex mid-road -- the
  "mismatch from one road to the next". Now full weight on the carriageway (half = the wider side, bus bays included),
  none on roundabouts, lateral read off the street chain, and lines across every junction arm at 16 / 26 m (the fade's
  ends) keep triangles from reaching between arms. Wrong track UV at triangle centres (tiles 01_05 + 02_03): 20.9 % -> 0.8 %
  of the road area (scratch metric). Needs the surface FBX re-exported; the material is unchanged.
- **Zebras on junction arms only** (`zebra_check.junction_only`, called as layout.py's last step and once via
  `zebra_check.py --apply` on layout.json): every arm where a boulevard/ring/arterial meets; at local junctions only the
  crossings across one street. 7,903 -> 4,007 (painted 7,888 -> 4,007); dropped kerbs 14,570 -> 6,890. New gate
  "zebra away from a junction". street_life's bollards still follow the old list until street_life.py is rerun.
- Triangles 5.74 M -> 4.55 M. The conform changed 6,488 terrain points by <= 9 cm (ramps/holes gone): terrain tiles need
  re-import with the surface.

### Mangalia windows: interior mapping removed, lighting only (17 Dec 2026, after the 03:22 build)

User: "interiors of buildings are still glitchy, remove that crap and just keep lighting". `interior_hlsl.py` (same name,
same `code(mode, style)` and pins, so w_windows.py and the material graphs are unchanged) is now lighting only:
- per window: occupancy by hour, a 2 h re-decision with fade, dusk switching, warm/neutral/cool colour and brightness by hash;
- emissive = luma(E) x 0.5 x colour x that state (0.5 was picked to match the old lit room; shops open 7-22h, a little
  glow by day). Base colour = B, passed straight through.

The room, shop shelves, curtains/blinds and the UV2 size / N / V inputs are no longer read. The pins stay wired, so the
UV bakes need no rerun. `interior_preview.py` mirrors it; dxc/fxc compile clean. `w_windows_code.py` ran via ue_worker
(3 materials written); a full `w_windows.py` rerun now brings back lighting only.
Before/after: `renders/win17/nointerior_before_after.png`. Needs a cook of /Game/DC/Metropolis/Lit. `axis_check.py`'s
render (IP_OLD_AXES) is obsolete; its axis assert still holds.

### Cargo round 2: round 1 did not break acceptance; the "no cargo" session was the saved-job stall (17 Dec 2026)

User after the 03:22 build: "can't carry cargo in many places". DpProbe, 03:23 (pre-round-1 save) vs 01:12 (old pak):
- **Every point still accepts and offers.** Per-point min-12 dumps, before/after: demand rows unchanged except the 11
  `liquid` points, which lost the template's CrudeOil demand (intended) and now take their recipe inputs. A point with no
  DemandConfigs still receives jobs for its recipe inputs (24 supermarket-template points, "PRODUCER-ONLY" in the dump, 13-33
  jobs in each). Senders: all 24 supermarket points now offer (34-89 jobs each, were 0), liquid points ship their own
  cargo, West Fishing Grounds ships CrudeOil/Fuel/grain. Total jobs 2,754 (16 Dec) -> 3,243 at min 14; Mangalia<->Jeju share
  14% (was 10-13%).
- **The user's 09:59 session** loaded a save holding 3,124 jobs, 2,992 of them without a route; they drained to 0 by min 9 and
  none regenerated to the session's end (min 12). The 01:12 run on the OLD pak did exactly the same (2,185 restored, 1,988
  without route, 0 from min 8 to 14), while runs restoring < 900 jobs grew normally. So: a save carrying ~2,000+ jobs stalls
  generation (path queue), independent of round 1. Not fixed; the lever would be fewer open jobs per point (MaxDeliveries
  through `actor_edits`), which needs a probe from the 0-job save first.
- **Real dead pair: Mangalia Pizza/Burger.** Food rows have MaxDeliveryDistance (Pizza 2 km, Burger 1 km, min 100 m); Mamaia
  Resort is 2.6 km away, so its round-1 food demand never drew a job (both sat at full stock). The food demand moved to the
  four Tomis lobbies (0.4-0.7 km). Check `MaxDeliveryDistance` in CargoImport/cargos/catalog.json before pairing food.

### Agigea port extras, round 2 (17 Dec 2026, after the 03:22 play test; staged, untested in game)

User: the ship pier/bays "do not fit nicely" -> removed; the ferry ramp ran ALONG the island -> it now runs straight out to
sea; it must look like the dock. `port_extras.py` (rewritten; round 1 in port_extras.py.bak_2026-12-17_port2) writes
`level_merge/level_merge_port2.json` against the 02:34 exports (round 1 applied):
- removes SM_MP_ShipPier, both ship Dealership_ bays and the old SM_MP_FerryPier; the three wall pieces round 1 lowered
  (`Mangalia_Agigea_246/114/117`) go back to Z 339.79; plugin [G3] is gone from mt_loader/out/plugins/boatertown_points.ini.
- **Ferry landing from the dock's own pieces:** two SM_BT_Pontoon plates (tops 2 m over the sea, frame a -125..-85,
  b 40..64) walled with SM_Env_PortEdge_01 on all four sides (three 20 m courses, tops 3 cm under the plates), the sea face
  north; the catamaran lies stern-to at b 68, bow out to sea (39.7 m of water).
- **SM_MP_FerryRamp**: one closed slab + 2 kerbs on SM_BT_Pontoon's own material
  (MI_TexturedBody_PolygonStreetRacer) with every UV on the pontoon's atlas texel (0.091, 0.721) -- the pontoon is a
  12-triangle box with a single-texel UV, so the ramp is exactly its colour. From a 2 m lip on the deck (north wall piece
  k=1, `Mangalia_Agigea_051`, lowered to Z 277.79 under it) down 3.05 m over 40 m (7.6 %) onto the landing, on six
  SM_Bld_Concrete_Pillar_01 piles to the bottom (tops 10 cm inside the slab over their whole footprint).
- `GasStation_Ferry` and `Mangalia_Agigea_EVCharger_Ferry` on the landing's east side (yaw as GasStation_Quay).
- Renders renders/port17b_*.png (true piece boxes from the plan). Old assets SM_MP_FerryPier / SM_MP_ShipPier stay in
  /Game/DC/Metropolis/Port until the plan is applied (deleting them first would leave the level actors meshless, and
  level_merge_apply could no longer resolve them for removal).

### Crash D2910E41DC17 (17 Dec 2026 10:11): D3D12 RHI on a parallel-translate worker, not the map's systems

AV reading 0x58, 734 s into the session. Faulting thread: "Background Worker #14", a task-graph worker. Use `.ecxr; kn`.
The CrashContext's first thread listing is the GameThread (+1cedcc9, Blueprint VM) and is NOT the faulting thread.
The chain: RHI parallel translate (exe 0x317b60a -> 0x31836b0) -> D3D12 context -> 0x3007a20, the descriptor
cache's SRV loop (`r14+0x33b0` = state cache). That loop calls 0x3043540, a per-GPU residency update going into
0x301de10, the residency set, on the view's +0x90 field. That field held 0x20, i.e. null+0x20: a view whose resource
is gone or whose memory was reused, still bound in a command list. No plugin module and no road-graph frame is on it.
BackgroundThreadPool #1 sat in the A* (0x57bd822 -> 0x57beae8 -> 0x57c31f9). That is normal async routing and
not the faulting thread.

Plugin logs for that second:
- 10:11:39: a Boat_Fisher_Kd01 spawned at 0,0,0.
- 10:11:46: the swimmer jumped 8.5 km, from the Mangalia port (-2127046, -1174211) to (-1435132, -673804), and a
  400 ms "loading" hitch (+9.8k objects) followed.
- 10:11:47: GC freed 140k objects.
- Then the crash.

So it was a mass stream-out plus GC, and the next frame's parallel translate bound a freed resource. This is the
same family as 806FB3C3287F (D3D12, null+0x20), but a different path, and it was a first occurrence (no other crash
folder has this hash or frame). Nothing from the 17 Dec build changes render resources at runtime.
Confirm it by repeating that teleport, ideally from the same save, a few times. If it reproduces, switch
`r.RHICmd.ParallelTranslate.Enable=0` on for one run. If it then stops, it is engine timing. If not, bisect the
streamed-out content (the Mangalia district cells, the lit window materials).

### Road graph check of every delivery point; dead lane ends get U-turns (17 Dec 2026, staged)

Offline against the 03:22 build's graph (`raw-export --name MotorTownNavigation_1 --dump`, road_nav.split; 60,985 nodes):
- **A road path is not a hard gate.** Jobs from points with no road node near (West Fishing Grounds 4.9 km, Oil Rig North
  9.1 km, Galati) carry PathDistance 0 and exist anyway; -1 = route still pending (the restored-save backlog).
- **Mangalia's 37 points are all fine:** nearest node 7-26 m, two-way connected to vanilla's main island.
- **Our graph had 44 dead lane ends and 44 dead lane starts**: cul-de-sacs and road ends meeting another road mid-span
  (join_close only links DIFFERENT networks). 2,055 of our nodes could not reach main or not be reached from it, and 21 Arini
  points had such a node nearest (e.g. MicroVille, Braila, Galati, Beach Lumbering, East Water Store). Vanilla turns its dead
  ends with U-turn edges (Flags 64, 113 of them); ours had 0. Two orphan Arini tile roads (Road_Auto_015, _132; 65 / 90 m
  off) were separate networks; _015 is the nearest road to Trap Cave and the Hospital.
- **Fix:** `road_nav.uturn_dead_ends` (after join_close; `MTMI_NAV_UTURN=0` = off): each dead lane end U-turns into its
  road's opposite lane starting within 20 m, leftovers join another road within 60 m, a piece still off the main island is
  bridged both ways within 200 m. Simulated on the built graph: 44 U-turns, 2 bridges, 2,055 -> 0 of our nodes off main.
  Self-test added. No marker moved (the user's 4 Arini markers stay).

### Mangalia, 17 Dec 2026 round 2 (03:22 build): asphalt from coordinates only, the gaps between pieces (staged)

- **The asphalt already mapped from the island's coordinates** (world position - island centre, in LWC, since 16 Dec
  night). The ONLY per-road input left in M_MP_Surface's asphalt/paint was the worn wheel tracks drawn from UV0 (per-road
  lateral, a different road nearest at every join), so they are gone from `w_surface_mat.py` (rebuilt via ue_worker
  17 Dec 10:34, exit 0) and from the Blender mirror. street_uv still writes the road UV; nothing reads it for asphalt.
  The rolled edge (COL shoulder) ships in the road's own tint (`blender_proto.asphalt_one`). Pavers/kerbs keep the
  street-following UV (their own 16 Dec fix).
- **Measured gaps** (`surface_gaps.py <npz> <out.json>`: morphological close 0.6 m of the city's up-facing union, a gap =
  enclosed >= 85 %; `surface_gapclass.py <npz> <json>` classes them). The street partition itself had NONE except the
  roundabout islands: `island_solid` stood 1 cm inside the asphalt's hole, a crack round all 22 rings (601 + 235 slivers,
  5.2 m2). The rest were draped park/pocket paths ending or running beside the street paving, leaving a wedge of grass
  (largest 5.0 and 4.4 m2 at the park's east edge, 1.2 m wide). Fixes: island outer wall ON the hole (walls back to back);
  `drape.path_solid` folds any gap under 2 x `JOIN` (1.5 m) between a path and the street into the path. City-wide,
  without the boardwalk's designed board gaps: 868 gaps / 14.9 m2 -> 31 / 0.21 m2 (each <= 2 cm wide, between path
  pieces). No tile-border mismatch exists (open/non-manifold edges 0 over all tiles welded); sidewalk-shorter-than-asphalt
  does not occur in the partition (paving is one band round the whole carriageway).
- Gate green: open edges 0, draped 0, degenerate 0, terrain clearance 0 (after conform -> surface; the conform moved 847
  terrain points by <= 5 mm, under the widened path tops). 4.78 M triangles.

### Mangalia EV chargers: a level-merge plan (17 Dec 2026, staged, NOT applied)

`dc_work/metropolis/ev_chargers.py` -> `level_merge/level_merge_ev.json` (apply later with
`LEVEL_MERGE_JSON=dc_work\metropolis\level_merge\level_merge_ev.json` + level_merge_apply.py) and `renders/ev17/ev_lots.png`.
68 `Mangalia_EVCharger_NNN` adds (`/Game/DC/Actors/EVCharger`, bp_registry EVCharger): 20 at the 10 petrol stations (one
8.5 m beyond each pump of the level's FuelPump pair, 3 m toward the building), 48 at car parks (2 per lot, edge-row stalls
that carry a Mangalia_Parking actor, nearest the lot's entrance; 0.7 m past the stall HEAD, on the lot's 3.5 m border
strip). Checks: 0 on the carriageway, 0 in a building footprint (level positions AND level_merge_fronts targets), closest
pair 2.7 m, none within 1 m of another actor, clear of parking boxes and lot drives.
- **Orientation: the game's car side is local +X.** Vanilla EVCharger_02 = mesh Objects/Fuel/Mesh/EVCharger (X -63..32,
  Y -75..63 cm) + `InteractionCube` at (+167, 0, 69) cm, scale 1.5. FuelPump_01A instead has its cubes at Y +-250, which is
  what the GasStation placeholder (cube to -Y 270) shows. So the plan points the actor's +X into the stall; the EVCharger
  PLACEHOLDER (a GasStation copy) then shows its cube 90 deg off, along the stall head. Fix the placeholder mesh (cube
  along +X, 0.9..2.4 m) rather than the yaw; it is editor-only, nothing ships from it.

### Racetracks, 17 Dec 2026: garage lane, pumps/chargers, night lighting, furnishing, the paddock/lane seam (staged)

- **The "gap" between paddock and pit lane was two z-fights, not a hole** (`dc_work/racetrack/rt17/gap_check.py`: top
  surfaces of the paddock vs the lane rastered at 5 cm; in plan they overlap 0.5 m everywhere). GPA: the slab ran straight
  from 1 cm under the lane to its own level, so at the lane's edge it was only 2.2 mm under it (31k cells / 79 m2 within
  5 mm). Speedway: the oval_inside dirt left the lane's edge at 12% and crossed the paddock top (1 cm under the lane)
  0.1-0.2 m out, a brown sliver over the concrete (18k cells). Fixes: meshgen.buildings gives the GPA paddock row a point
  at the lane's edge 1 cm under the lane and one 0.3 m on (min separation now 10 mm); oval_inside puts the first dirt point
  of every pit row beside the paddock 3 cm out and 4 cm down (wrap-around at sample N-1 -> 0 matters: `% N5`). After: 0/0.
  Only 4 meshes changed (GPA_Paddock, Speedway_Track_00/18/19): `meshgen.FIXED_R32` ships them under
  /Game/Racetrack/<course>/R32 (`import_r32.py`, cooked). All 238 meshes still closed.
- **Trap: an OBJ read back into UE coordinates is MIRRORED in y**, so face windings reverse: the up-facing (outward +Z)
  faces have a cross-product normal with z < 0. The first raster took slab BOTTOMS as tops (equal slab thickness hid it
  in the gap numbers; the access road's 29 m embankment gave it away).
- **`design/rt17_extras.py`** (called last in make_level_placements): every new thing is checked against the surface it
  stands on (`rt17_surf.py`, 0.5 m top raster of the generated meshes, cached in rt17/surf_<course>.npz), the pit building,
  all placements, fence/barrier footings (fence_lines.json) and the access roads.
  - Paddock back row (12 m from the back fence): 3 GasStation + 8 Garage (14 m apart) + 3 EVCharger (car side +X toward
    the paddock); front: one pump (X across the lane) + one charger in each gap >= 14 m between pit-building blocks (GPA 4,
    Speedway 3). Map icons: GPA 22 (+ the old Workshop), Speedway 20.
  - Lighting: greedy cover of targets every 5 m (track centre + both edges, pit lane edges, paddock 5 m grid, every access
    road edge incl. the service rings) with LampFlood outside the barriers / on the apron at the pit wall, LampStreet by the
    lane, on the paddock and beside the roads. "Lit" = within 28 m horizontally (inside the vanilla lamps' 30 m
    attenuation; floods only in front). New lamps GPA 471 (203 street, 268 flood), Speedway 393 (161, 232). Lit
    14-16% -> 98.7% / 98.5% of targets; track 98.0 / 96.7%, the rest is outside 25 m gravel traps and the pit straight
    (max 30.5 / 34.4 m). Within 20 m: track ~46%, paddock 92%. The service rings take ~2/3 of the street lamps: drop
    their targets in `targets()` if the actor count matters (all are inject_into_main persistent actors).
  - Furnishing ("Life" folders): marshal posts (pole flag + tyre stack) outside the barrier at corners, food carts /
    toilets / benches / umbrellas by the spectator lots and stand paths, tents, barrels, pit boxes, scissor lifts, bins,
    dumpsters and a windsock on the paddock's back strip; only ProRacer meshes present in the cooked output (asserted).
  - Plots: rt17/{GPA,Speedway}_{top,night,paddock}.png; numbers in rt17/report.json.
- New lamps/furnishing are a foliage-exclusion chain of their own (5 m / 4 m discs, foliage_exclusion.py).
- **The user's road pieces near the GPA clear their foliage too** (18 Dec 2026): `foliage_exclusion.user_road_rasters`
  reads the export (road_tiles.json triangles for SM_Env_DirtRoad/SnowRoad tiles, sm_*.jsonl + cooked bounds for the
  SM_Env_Dirt_Edge_* patches) within `USER_AREA_PAD` 500 m of the GPA. All foliage goes within 2.5 m (+1.5 m feather),
  trees/bushes/big rocks within 4 m (+2 m feather). The feather is baked into the bit raster per 0.5 m cell with a fixed
  seed, so the reader is unchanged and the build and the editor script drop the same instances. After an export:
  `python foliage_exclusion.py --user-roads` (refreshes only those rasters, ~6 s). Report/plot/editor guide:
  dc_work/racetrack/rt18_gpafol/. testeziarna is NOT World Partition (one IFA, persistent level): the 16 Dec
  folex_editor script is the proven scripted route there; the "don't script foliage deletion" rule is for WP maps.

### The user's track edits are the truth (17 Dec 2026)
`shard_sync.py` rewrote the EXPORTED racetrack rows from level_placements.json after the user had moved the GPA station,
added 7 pieces and deleted 10, so the build shipped our layout over theirs and had to be redone. Now:
- `shard_sync.py` refuses without `--force` (only for a placement change the user has not yet synced/saved/exported).
- `place_sync.py` first compares the level with `level_placements.synced.json` (what the level was last synced from;
  rewritten after every complete sync). Any move, delete or ADDED actor of the user's is recorded in `rt17/user_edits.json`
  and the sync stops without touching the level. `make_level_placements.py` applies the edits last (adds included).
- With the editor closed, `state_from_export.py` builds the same level state from the export (static_meshes_parts),
  then `user_edits.py capture level_placements.synced.json ../rt17/level_state_export.json` and `user_edits.py check`.
- Build chains never sync generated rows over a fresh export. Also: env vars a PowerShell script sets (UE_LEVEL_WORKER_LEVEL)
  stay set for the next script in the same session -- from_editor then exported a Mangalia district instead of testeziarna.

## Stalled delivery points: template caps and multi-output recipes (18 Dec 2026, staged, not built)

User: "production stopped because there's too much". A recipe stops when ANY of its outputs is at its cap, and a point
only empties when a player hauls, so every unhauled point stops in the end (vanilla too). What made ours stop EARLY:
- **Caps came from the template.** Only points with `"storage"` dropped the template actor's StorageConfigs/MaxStorage.
  The rest ran on: supermarket CDO MaxStorage 3 + SmallPackage 5 + GroceryBag 30 (17 points), Warehouse_Ranch's instance
  (a Farm_Ranch_C!) SmallPackage 3 / LargePackage 10 / Fuel 20 / MaxStorage 200 (5), LiquidSupplier_2's instance MaxStorage
  50 (7), LogSupply 20, FastFood/Pizza/Burger 30. CapEcon multiplies every cap x10 at runtime (`[Storage] Multiplier`, also
  why DpProbe shows demand caps 10x the CDO), so e.g. Dorna Old Market's CheeseBox stopped at 50 (42 at the 00:51 dump).
  `output_storage_cap` was never wired. Now bp_registry derives `storage` = {every output: output_storage_cap or 500}
  when a point names none, so the template caps are always dropped.
- **Multi-output from-nothing recipes** (18 of them: Dorna Old Market, East Gas Station, Midia RoRo, Logistics Park, the
  Navodari points, Pizza/Burger...) froze every output once the least-hauled one filled. `_split_free_outputs` makes one
  recipe per output (each config has its own progress, `Net_ProductionStatuses`); recipes with inputs stay whole.
- **PizzaCounter2_2 / BurgerCounter2_2 carry an InputInventoryShare** to a vanilla Jeju point; the Mangalia clones drew on
  its input stock. `InputInventoryShare` is now dropped from every clone without its own `inventory_share`.
Every output of ours had jobs offered in the 17/18 Dec probes (none is unhaulable); what remains is balance: ~20 GroceryBag
producers against 5 takers, and the Harbor Depot / West Fishing Grounds / Oil Rig stocks growing ~10k/min without a cap
in reach (500000 x10).

### Mangalia, 18 Dec 2026: lit windows ruled out as a material bug, props placed on the jittered buildings, lamp lenses glow (staged)

- **The window shader is constant per window (proven).** On all 47 shipped `_Lit` meshes: 1 LOD, full-precision UVs, 0
  triangles with mixed UV2 ids (read in a worker); every input of `interior_hlsl` is constant per window or per object. No
  two building/glass actors share a transform (5 cm scan over the smmang/mpfol shards). Same-plane lit-vs-unlit faces inside
  a mesh exist only in SM_Hospital, SM_WarehouseLarge_01/02 and House_Preset_11 (5 placements). Glass meshes are not
  coplanar with their buildings.
- **What was colliding: the 17 Dec anti-z-fight jitter.** `jitter_open_level.py` moved every level building by up to
  +-0.8 cm and scaled it by +0.05-0.2 % per axis about its pivot. deco.py and street_life.py still placed props against the
  SHARD transforms. So 43 % of 195k facades stood >= 1 cm out of where their props had been put 1 cm in front: fire escapes,
  AC units, planters, rails and canopies sank into the walls (12k facades within 1 mm of a prop's back), and the 4,736 lit
  shop and lobby glass panes were up to 3 cm off their openings. `deco.level_rows()` / `deco.on_level()` now place against
  the level exports (by actor label; the levels are the truth), with per-axis scale; the glass takes its building's scale.
  Glass vs building after the rerun: <= 0.15 cm, scale 5e-6. Rerun deco.py and street_life.py after every level export
  that moves buildings.
- **Street lamps.** The wooden-base lamps are the 3,000 `LampStreet` BPs (Streetlamp_09 = PolygonGangWarfare
  SM_Prop_Light_Pole_02 + SpotLight, `city_shard.LAMP_BP_CAP`). The metal ones are 8,310 PolygonTown
  `SM_Prop_Streetlamp_01` foliage posts with no light at all. `w_streetlamp_lit.py` (ue_worker) makes
  `/Game/DC/Metropolis/Lit/SM_Prop_Streetlamp_01_Lit` on `M_MP_StreetlampTown`: the lens (one atlas UV point, 0.5498,
  0.95898) glows by the windows' night rule, `LampGain` 20. It is emissive only, so it costs no lights and no actors. The
  furn shard and `city_shard.FURN["lamp"]` point at it. Real light on every post would mean +8,310 persistent BPs; scaled
  from the 7 Dec 600 -> 3000 measurement (-0.74 ms), that is about +2.6 ms, i.e. roughly 84 -> 68 fps at the centre. Not done.

## 18 Dec 2026 b: waterline from the plugin, gradient-noise foam, dithered foliage LODs (staged, untested in game)

- **Waterline 35 deg over the horizon with the eye above the water:** the underwater post process summed its own
  surface (engine depth + zones + spectrum + shore) and read >= 1.5 m high; with CRISP_WATERLINE an eye judged "under"
  tints the whole frame. Now `CRISP_EYESEA=1`: boats.cpp `eyeSeaFeed()` sets `CrispEyeSea = (sea::surface at the eye, 1)`
  on the underwater MID every frame (the gut: eye + 8 m), and the PP's line is `ES.x - NP.z + Margin + rip`; ES.y = 0
  (no plugin) keeps the old sum. Why the PP's own sum is high is NOT found -- if it matters elsewhere (murk depth D), look there.
- **"Cubes" in the swimmer trail = value noise on a square lattice**, thresholded steeply. `CRISP_GRADNOISE=1`
  (crisp_water_assets.py `gradify`) swaps it for gradient noise on a lattice turned 0.6 rad in the wake and the
  shore/contact foam. Whitecaps keep theirs.
- **Far foliage flicker:** no foliage master had Dithered LOD Transition (hard pops per HISM cluster + the wind ->
  _Static swap at LOD2). `dc_work/editor/w_dither_foliage.py` (ue_worker) turns it on for M_Grass_02/M_Corn (+ _Static)
  and M_Leaves_Static/M_Trunk_Static (we ship those), and makes `/Game/DC/Materials/Dither/M_Leaves_D`, `M_Trunk_D` + MI
  copies for the GAME's M_Leaves/M_Trunk (never ship those: every vanilla tree would change); only our 17
  DC/Meshes/Nature(Green) trees/bushes point at them, DC/MI_Leaf_01_Winter_01 is reparented. New assets were staged by
  hand into Arini_P (sync_cooked never adds); a full build's mesh walk adds them itself.
- Deploy: `dc_work/deploy_18dec_b.ps1` (waits for the game to close): lab pak, `mt_loader/out_eyesea` DLL, --only-pack.

### Hand pickup is MTCargo.bCanPickup, never weight (18 Dec 2026, staged, not built)

User: "why can I pick up a 2-ton Roman lead ingot by hand". `MTCargo.bCanPickup` defaults to FALSE (UHTHeaderDump
MTCargo.cpp); every vanilla hand cargo class sets it on its CDO (SmallBox, AppleBox, Crate_01, GroceryBag, TrashBag, Pizza,
MilitarySupplyBox_Empty...), while containers, coils, logs, pallets, sofas and Trash_Big do not. WeightRange plays no part:
the treasure actors are all copies of MilitarySupplyBox_Empty (bCanPickup true), so the 2 t floor (HEAVY_MIN_KG) only made
things heavy. `treasure_cargo.py` now gives every item its research.json mass and drops bCanPickup from the class default
of items over CARRY_MAX_KG 25 (25 of 55: winch/crane only); `BP_TR_HeavyCrate` (the box without it) is
SunkenTreasureHeavy's ActorClass. Slowdown: the only data knob is `MTCharacterMovementComponent.MaxWalkSpeedWithHeavyObject`
(200 on MotorTownCharacterBP), tied to `MTItemRow.bIsHeavy` held ITEMS, not cargo; nothing in a cargo row or MTCargo keys
movement on mass, so "slow while carrying cargo" would need a plugin.

## 18 Dec 2026 round 3 (afternoon): shadows, windows, light pools, wakes, see-through, sub, carry limit (staged f build)

- **Distant shadow flicker on every mesh (50-300 m), Cinematic changes nothing:** UE 5.5 source (D:/Program Files/Epic
  Games/UE_5.5/Engine/Source): DF shadows trace at HALF resolution (r.DFFullResolution 0 at every scalability tier), one
  ray per 2x2 tile from one depth texel, no history -- TAA jitter flips whole tiles at silhouettes. The far cascade
  (50 m-1 km, landscape) is CO_Min-combined over the same band and re-rendered every frame for the moving sun, and the DF
  band starts 7 m before CSM ends. Fix: Crisp Sky sun r4 (FarShadowCascadeCount 0, RayStartOffsetDepthScale 0.01,
  CRISP_SHADOW=3 = r3) spliced into the installed CrispSky_P (build/splice_r4: only MTSunSky swapped), plus cvars
  r.DFFullResolution 1, r.HeightFieldShadowing 1 (landscape 50-300 m), 4096 CSM, foliage.LODDistanceScale 2 as
  boater_town.cpp consoleVars() DEFAULTS -- a UserEngine.ini inside a pak is NOT proven to reach a client; the plugin's
  ExecuteConsoleCommand route is (log "console variable set:"). An ini [ConsoleVariables] section replaces the defaults.
  Next diagnostic if it persists: r.DistanceFieldShadowing 0 (then it is CSM crawl or Lumen GI).
- **Windows:** per-window FIXED hash threshold vs occupancy x building factor x night (no re-rolls, toggles ~2x a night,
  1-2 game-min fade), colours 38% 4000 K / 34% 6000 K / 20% 2800 K / 8% dim, atlas luminance only a glass mask, floor
  height in the hash (tower floors differ), distance blend 120-300 m. City lit share 35% at 19h -> 8% at 3h.
- **Metal street lamps** (8,310 foliage posts, no real light): fake light pools `SM_MP_LightPool` box + `M_MP_LightPool`
  (additive, depth-reconstructed ground point, night rule) as `mpfol_mangalia_lightpool.jsonl` (dc_work/metropolis/
  lightpool.py, w_lightpool.py). PoolGain 2.0 untested.
- **Wakes round 6 (CRISP_WAKE6):** sticky stern band from the stern, spreads to ~2.2 beams, erodes only after 70% life,
  strength from hull/speed; Kelvin arms full; swimmer = smooth ribbon. Plugin r9: ship points ~12 per life (segments to
  40 m, wakeHeight 45 m), life ~4 hull lengths, wakePush reuses dead/expiring slots first. Plugin and pak go together.
- **See-through:** swimmer pinned to the float line at the surface ([Swim] SurfacePin); camPushOut lifts the camera out
  of crests up to 3 m (the engine's underwater PP is OFF above its own flat surface, so a camera inside a drawn crest
  looks through the underside); dry boxes more than 30 cm under the drawn water no longer clip it ([Depth] DryAwash);
  CRISP_SEETHRU: the swell margin over a box top only near/inside a dry box.
- **Sub shake:** the boat physics ran ~1.8x per game frame at uneven moments (sea tick 110-118/s at 60 fps), a dived sub
  is held by the plugin's lift alone -> half its weight of kick per frame. Now one dt per game frame (GetFrameCount).
  Surface swell fades with hull depth (exp(-d/32 m)). Radar (sub_dash.hpp) draws hull outlines.
- **Hand carry:** MTCargo.bCanPickup (default false) decides, not weight. Treasure classes were copies of
  MilitarySupplyBox_Empty (true). treasure_cargo.py CARRY_MAX_KG = 25 drops it; real weights from research.json.

## Far forest: every tree as a distant dot (18 Dec 2026, staged, not built)

User idea: see ALL of Arini's (and Mangalia's) trees from afar as low, pixelated dots. Trees cull at 1.8-2.0 km
(MTMI_FOLIAGE_CULL_START/END; no per-mesh tree override), so beyond that the island read bare.
- **Design: one merged mesh per 1024 m tile**, 179 persistent StaticMeshActors (Arini 146 + Mangalia 33). One closed
  tetrahedron per occupied grid cell (tallest tree, crown cover, mean colour, per-blob shade, jittered off the grid),
  4 LODs with doubling cells 16/32/64/128 m at screen sizes 1.0/0.35/0.18/0.09, so a blob stays ~5 px wide. 1.91 M
  trees+bushes -> 1.83 M / 520 k / 138 k / 36 k tris per LOD; ~75 MB GPU all LODs (4 verts per blob: legacy tangents,
  MikkT split them to 7). No collision, no shadow (every section), no distance field. Billboards per tree were rejected
  (~415 B RAM per instance = ~790 MB), HLOD needs an editor rebuild of Jeju.
- **M_FarForest** (default lit, vertex colour, roughness 1, specular 0): masked, DitherTemporalAA fade IN by pixel
  distance to the camera, FadeStart 175000 + FadeLength 25000 (params). Re-tune it if the trees' cull ever changes.
- Chain: `dc_work/farforest/farforest.py` (blobs + stats, `--view X Y Z`) -> `blender -b -P export_fbx.py` (stage/fbx,
  manifest.json, stage/ff_farforest_00000.jsonl) -> `ue_worker.py -f w_import_farforest.py` (/Game/DC/FarForest, checks
  tris/screen sizes/verts per tile) -> `cook_dirs.py /Game/DC/FarForest` -> copy the shard to static_meshes_parts/
  (never during a build) -> build. Vertex colours are written LINEAR: the FBX value reaches the VertexColor node raw.
- import_meshes gives `/Game/DC/FarForest/` draw_distance 0 like the racetracks (inject-static's SMC blob otherwise
  writes CachedMaxDrawDistance 1 km). Jeju_World has a CullDistanceVolume_0 (11 entries), but UE only applies volumes
  when components are (re)constructed; a cooked SMA keeps its blob's CachedMaxDrawDistance (0 = FLT_MAX). The blob
  writes no LDMaxDrawDistance / bNeverDistanceCull (both default).
- Renders: dc_work/farforest/compare_{hill,sea,seanear}.png (render_far.py).
- **Round 2 (18 Dec evening, after the user's first look).** "Patchy depending on where you stand" is mostly real: from
  the Speedway infield (`viewshed.py oval`, plan in viewshed_oval.png) 148k real trees are drawn within 2 km and the far
  blobs behind them are hidden by that forest wall (141 of 116,620 visible past it) or by the plateau's cliff (11,228
  over terrain alone); the plateau and mountain carry few trees, so "only parts of the mountain" is the foliage itself.
  Built map checked: all 179 SMAs present, draw_distance 0. Real trees cull at 1.8-2.0 km x r.ViewDistanceScale
  (BaseScalability Low 0.4 / Med 0.6 / High 0.8 / Epic 1.0; MT's Cine 3.0), so below Epic a ring between the trees'
  cull and the 1.75 km fade shows neither. Fixes: load_trees applies inject_foliage_cells' culls (waterline, racetrack
  footprints, under Mangalia: 2,223 trees, 178 tiles now), coarse LODs get a minimum blob height (MIN_H 15/25/40 m,
  ~3 px at each LOD's far end; 21-25% of the blobs seen from the sea / Mangalia were under 2 px).
- **Quality scaling: `detail_mode` on the injected SMC** (BuildSmcData writes DetailMode, slot 180, one byte after
  the transform; parsed back by UAssetAPI, sizes +3 B). import_meshes sets it for /Game/DC/FarForest/ from
  MTMI_FARFOREST_DETAIL (default 1 = hidden on Effects Low only; 3 = Epic/Cine only; -1 = none). r.DetailMode comes
  from EffectsQuality (Low 0, Medium/High 1, Epic/Cine 3), so Medium and High cannot be told apart. It saves draw
  time only: a hidden component's mesh still loads. The layer is ~82 MB VRAM, a few MB RAM: not the 10 GB.

## The water ships in BoaterTown; Crisp Sky is no dependency (18 Dec 2026, staged)

User: "Boater Town should have everything about the boats and the water." The water is 9 cooked assets: `CrispSky/`
M_CrispWater, MF_CrispWaterAttributes/Clip/HeightVS, T_SeaShore, **T_SeaWaveLevels**, and `Env/Materials/`
Water_Material_Ocean(_LOD), Water_UnderWater_PostProcess_Volume. Everything else they import is vanilla (Engine,
`/Water/` plugin content, Env). The lab never shipped T_SeaWaveLevels, so without Crisp Sky the material saw full waves
everywhere while the plugin rode sea_levels.bin. Crisp Sky's sky side (MTSunSky, M/MI_CrispSharpen, stars, CloudPreset,
IT_Flashlight) imports no water asset, so the split is clean.

- `dc_work/waves/fold_water.py stage` copies the last good cook (lab stage + T_SeaWaveLevels from the cook output, the
  latter only if that cook made the same M_CrispWater) into `BoaterTown_P/MotorTown/Content/` (build_boats.sh wipes only
  DC/Cars/DataAsset/Objects there); `check` resolves every package import against BoaterTown_P/, Arini_P/ and the vanilla
  pak list; `retire` (game closed, after `build.bat --only-pack`) moves CrispWavesLab_1_P out of Paks, disables its
  CustomPak.ini entry and sets qxZap_BoaterTown_P's fingerprint.
- Load order: `qxZap_BoaterTown_P` and `CrispSky_P` are both patch index 0, so the filename decides and `q` > `C`: ours win
  with both installed; Crisp Sky alone keeps its own older water. No other installed pak ships these paths.
- M_CrispWater imports `/Game/CrispSky/MF_CrispSetWaveAttributes`, which no cook ever produced; the lab ran in game without
  it (a cooked MF is a stub). Add it to cook_waveslab.sh's -MAP and fold_water picks it up.
- Future water cooks: `cook_waveslab.sh` -> `fold_water.py stage` -> `check` -> `build.bat --only-pack`.
- The release's plugin download ships only the DLL: `sea_levels.bin` / `sea_shore.bin` (and the inis) are not in it.

### The Mangalia link runs under the sea floor (18 Dec 2026, staged, untested in game)

User: AI cars "floating above the water" between the islands. Mangalia <-> Jeju agents MUST cross the link (it is the only
connection; its 393 flags only add cost), and edge flag 0x80 (the only hard skip in the A*) applies to every query, cargo
and GPS included, so taking the link out of traffic's graph would split the networks again (the 7 Dec job starvation).
`roads_export.link_profile` instead resamples the link every 5 m and gives it a hidden z: on the ground over land, 5 m
under the sea floor (`seabed_lib.depth`, max'd with Mangalia's terrain field) over water, grade <= 2, kinks rounded over
30 m, both ends unchanged so road_nav joins exactly as before ("our networks 14 -> main island + 2 apart", offline on the
vanilla graph, same before/after). Deepest -115 m, above the nav heightmap's floor (origin Z -43875 game cm; asserted).
Still visible: ~60 m at the Arini causeway tip, where cars climb out of 109 m of water to the road end.
`water_physics.cpp` skips splash and wake for a vehicle wholly 3 m under the surface (otherwise every hidden car would
draw a wake on the surface). Untested: whether a materialized roamer near a player turns physical under the floor
(it would fall through, nothing to land on).

## Arini's LocalFogVolumes are ground fog now (19 Dec 2026, editor level saved, not built)

- **A LocalFogVolume is always a SPHERE of radius max(scale) x 500 cm** (`LocalFogVolumeSceneProxy::UpdateComponentTransform`).
  The 11 volumes were scaled e.g. 600 x 66 x 5 to flatten them: the engine made 3 km spheres of them, mostly buried, whose
  tops stood over the mountains as domes; radial 0.6-1.9 per metre made the small ones fully opaque balls.
- **The engine multiplies the two terms**: coverage = (1 - e^-radial) x (1 - e^-height) in unit-sphere space, then raised
  to R in metres (LocalFogVolumeCommon.ush). Height fog alone draws NOTHING; radial alone is the sphere. Height falloff is
  per unit sphere x 0.01, so the scale height is H = R / (falloff x 0.01). Port + scenarios:
  `dc_work/editor/handedit_backup/levels_2026-12-18_fog/lfv_model.py`.
- Now: R 700 m (scale 140 uniform), centre 3 m over the lowest land under it (100 m trace grid, `plan.py` picks the spot
  near each old volume that covers most ground within 40 m of that floor), radial 0.005, height 7.0 (= 0.01/m at the
  floor), falloff 4667 (H 15 m), offset 0, phase G 0.3, albedo (0.95, 0.97, 1.0). Modeled: 46 % at 200 m / 74 % at 400 m
  at eye height, ~9 % at 200 m from 40 m up, 22 % looking straight down. ue.py and the injector already carry every
  property; the next `ue.py` export rewrites static_meshes_parts/fog_volumes.json. Old level: same folder, testeziarna.umap.
- **Round 3 (19 Dec): colours by tree family.** "Green from afar, white when I get there": the snow set's blob colour
  was a 55/45 mix of green and snow, which reads green, so every winter stand past the real trees' range showed green
  (white near, green far, white near the next ridge...). Now the snow set (/Game/DC/Meshes/Nature/, MI_Leaf_01_Winter_01)
  is white (SNOW_RGB 0.80/0.84/0.87 x a per-species factor), NatureGreen keeps its greens, and blobs() groups by (cell,
  family): a border cell gets one blob of each family at every LOD, so no blob averages white and green and the border
  cannot move with distance (asserted in farforest.py main). 468k / 134k / 36k / 9.5k blobs, ~84 MB. Plan view:
  colours_border_plan.png; renders from 2.3 / 4.8 / 9.8 km: colours_border_distances.png (south*_far[_before].png,
  render_far.py FF_MOD=farforest_r2 FF_TAG=_before for the old colours).

**20 Dec 2026: lower and thinner** (user: too much, too high). Since the 19 Dec FIX build the game shipped the OLD volumes
again, byte-identical to the 0.7.19 release (checked in the Sept 13 `Arini_P.pak` and the 20 Dec 21:25 built map; Jeju's
height fog identical too), i.e. 3 km / 900 m / 500 m spheres with H = R/10 (300 m tall) -- opaque domes in the model. Now:
the 19 Dec positions (700 m spheres, centre 3 m over the lowest land in reach), radial 0.005, height 1.0, falloff 14000
(H 5 m); `LocalFogVolume` (the mountain-top spot) radial 0.012, falloff 17500 (H 4 m). Modelled (`dc_work/editor/fog_20dec/
model20.py`): eye 2 m over the floor 20 % at 200 m (top 42 %), 19 Dec rework 48 %; seen from afar the layer is gone by
+20-40 m (rework still 91 % at +40 m); straight down 2 %. A long chord saturates any thin fog, so the far look is set by H,
not density. `make20.py` writes fog_volumes.json AND `dc_work/editor/fog_apply_20dec.py` (same numbers, for the open level
via ue_exec; values embedded so a stale export cannot feed it back). Ship without a full build:
`fog_20dec/patch_built_map.py` patches the built map's 11 components in one run-chain (`set-component-props --outer`, new),
then `build.bat --only-pack`.

**Forest veil (20 Dec 2026 b, staged for the next full build).** 20 `ForestFogN` volumes in
`static_meshes_parts/fog_volumes_extra.json` (import_meshes appends it to fog_volumes.json; an editor export never touches
it, the user's level holds none). Placed by `fog_20dec/plan_forest.py` on farforest's 64 m tree cells: densest forest whose
ground lies -30..+60 m of the centre, >= 80 % land in the sphere (a veil over open water shows its round edge), 1.2 km apart,
clear of the 11 low volumes; centre z = 25th percentile of the forest floor nearby. 800 m spheres, radial 0.002, height 1.0,
falloff 2667 (H 30 m; trees are 18-33 m): eye in the forest 6 % at 200 m, across a spot from afar 74 / 56 / 31 / 10 / 0 % at
+2 / 30 / 60 / 100 / 200 m, 39 % / 12 % at half / 0.8 R off centre, 3 % from above. Covers 28.5 % of the island's trees.
**Never more than 32 volumes per view** (`r.LocalFogVolume.TileMaxInstanceCount` 32; beyond it the farthest are dropped):
11 + 20 = 31, make_forest asserts it.
Shipped onto the built map the same night with `MTBPInjector add-fog-volumes --cell <built map> --output X
--mappings M --json fog_volumes.json,fog_volumes_extra.json --offset -512003:123148:-22180` (editor -> world, `--flag value`
only: an `=`-form flag is a different key and was silently ignored, the verb now refuses it): adds only the volumes the map
lacks, sets FogAlbedo on the rest, patches the actor list; ~80 s, then --only-pack. It shares `InjectFogVolumes` with
inject-static (output byte-identical to before on the vanilla map with the 11).

## Delivered containers: `MTDeliveryPoint.bConsumeContainer` (19 Dec 2026, staged, not built)

User: a container delivered to a port came back as an EMPTY container you had to haul home. The game decides it per receiving
point: `bConsumeContainer` (UHT dump MTDeliveryPoint.h). Only vanilla `Container_ExportImport_C`'s CDO sets it (checked on all
86 DP CDOs in vanilla_extract); everywhere else a delivered container stays as an actor with `MTCargo.Net_bIsEmptyContainer`
(mass `EmptyContainerMass`). None of our templates is Container_ExportImport, so every point of ours returned empties.
`bp_registry._expand_dp_entry` now adds `"bool": "bConsumeContainer=1"` to the clone's `actor_edits` on every point a
container can be delivered TO (a recipe input / input_type `Container` / a demand entry naming a CargoType Container row);
`"keep_empty_container": true` opts a point out. 11 points (19 Dec): the ports plus Dorna Beer Factory, Dorna Old Market,
Dish Tower. UAssetAPI writes an appended bool in schema order (tested on a Warehouse CDO copy). Needs the clone stage
(build.bat full, or the clone_bp_actors step) -- it is an instance property on the persistent-level actors.
Trap found the same night: `python maritime_ports.py` with ANY argument but `demo` runs main() and rewrites
delivery_points.json, resetting Oil_Rig_North from SINGLES (20/120 s, cap 5000) -- the hand-set 2000/30 s was restored.

### DEFINITIVE: a fast-built static mesh cooks WITHOUT its distance field (19 Dec 2026)

`StaticMesh.build_from_static_mesh_descriptions(mds)` defaults to `bFastBuild=True`, which saves `bDoFastBuild=1` (a plain
UPROPERTY: Python can neither read nor clear it) and `NeverStream=1`. Every Mangalia `_Lit` copy (w_windows.py) cooked with a
~1 KB `.ubulk` against the original's 0.8-2.9 MB: for a 1-LOD mesh the `.ubulk` IS the distance field's streamable mips
(vanilla SM_Prop_Streetlamp_01 and its plain-duplicate _Lit: 28,984 both). So the 48k lit buildings had no mesh DF and their
shadows popped in the 50-300 m DF band. Fix: `build_from_static_mesh_descriptions(mds, False, False)` + `never_stream`
False, on a FRESH duplicate of the original (`w_windows.fresh_copy`; an old copy keeps the sticky flag).
`w_lit_df_fix.py` re-made all 47 with identical window UVs (asserted); after the cook all 40 buildings' `.ubulk` equal the
originals' to the byte. The 7 shop/lobby glass copies now carry a DF (47 KB-1.1 MB) where the originals' translucent glass
has none (0.4-19 KB): their material is opaque, so DF now matches what CSM already draws. Same fast-build call, not fixed:
`containers/w_containers.py`. Grep `grep -a -l bDoFastBuild Content/**/*.uasset` to find any other such asset.

### Mangalia lit buildings get LODs; lamps: no missing lights in the data, the park had none (19 Dec 2026, staged)

- **LODs for the 40 `_Lit` buildings** (user: "from a distance they don't look nice lit up"). They and their PolygonCity/Town
  originals were all single-LOD. `w_windows.add_lods` (run by `w_lit_lod.py` -> w_windows_code + w_lit_df_fix with
  `LIT_LODS`, fresh full build, DF kept, LOD0 window UVs asserted identical): quadric reduction 100/50/25/12 % (>= 2000 verts;
  3 LODs >= 600, else a 100 % LOD1), switched by DISTANCE: screen = 1.78 x radius / d for 200 / 600 / 1500 m. Reduction merges
  faces across windows, so LOD1+ sections point at new slots `<slot>_Far` on `M_MP_CityWindows_Far` / `M_MP_GlassWindows_Far`:
  `interior_hlsl.code(..., far=True)` takes the window cell from the LOCAL facade position (in-plane axes of the dominant
  local normal, 1.85 x 3 m, + facade side; inputs L = LocalPosition, NL = VertexNormalWS world->local) -- no ids, and no face
  lies on a cell edge. Same p, colours, mean blend; the window materials have dithered LOD transition, so the switch swaps
  which windows are lit, not how many. The mean blend moved from 120-300 m to 500-900 m (near and far) -- windows now read
  as windows to ~700 m. Each LOD is checked (ProceduralMeshLibrary): total area within 12 % of LOD0 and window area >= 60 %,
  else a milder chain (60/40/25, 75/55), last a 100 % LOD1 (material swap only). Quadric reduction INFLATED the tower floors
  (OfficeRound_01 LOD1 3.9x the area, Square_0N 1.7-2x, OfficeOld_*_01 1.2x) and ate House_Preset_11's glass (8 % at 50/25/12),
  so OfficeRound_01-04, OfficeSquare_01-04, OfficeOld_Large/Small_01, Shop_05/06 and the square roof keep full geometry at LOD1;
  the rest reduce (houses, civic and warehouses 60/40/25 or 50/25/12).
  Shop/lobby glass stays single-LOD. `interior_preview.py --far` renders near vs far (renders/litlod19).
- **"Wooden poles without a light" is not in the data.** Read-only scan of the built Jeju_World (19 Dec 18:45): 11,718
  Streetlamp_09 clones, every one with its SpotLight child, identical props; every LampStreet placeholder of every shard has
  a clone within 1 m (0 gaps); no pole mesh ships as a plain mesh. The lamp BPs' `MTComponentLOD` (in _Base_Light) has
  `BudgetType = ActiveLight` and RegisterDistance 500 m: the game lights only a budget of lamps (cvar `mh.budgetActiveLights`,
  default unknown) and Mangalia now has ~11.7k lamps, so the dark poles are most likely over budget. Test in game with the
  console, then put the value in boater_town.cpp consoleVars() defaults.
- **The park had no light at all**: layout.json `park.lamps` (88) was never consumed. `lamp_fix.py` -> stage/
  mp_MangaliaLampFix_00000.jsonl (LampStreet, labels MangaliaLampFix_NNNNN): 288 along the park paths (22 m, alternating
  sides, 2.9 m from the centre line), 5 round the plaza rim, 10 on the boardwalk deck 1.5 m off its centre line; off paths,
  lake + 1.5 m, streets, trees, 10 m from any lamp. `--built <tsv>` also re-adds any placeholder whose clone is missing (0 now).

## Fishing nets, shops and factory attachments (20 Dec 2026, staged; design dc_work/fishing/FISHING_DESIGN.md)

- **A shop's stock is `RawAssets/ItemSellers_Jeju_World.json`**, one entry per seller, not the vendor blueprint. Biker 02
  (`Costume_Biker_02`) has one seller, sourceActorGuid `DC9664614977D2D7FAD448AD69729299`. CB Radio already ships a whole
  copy of the file; two paks shipping it means the later one wins, so seller additions belong in one merged copy.
- **Free-placed attachments** (Maja's bull bars, ambulance lights) are Items rows `ItemType VehicleAttachment` with
  `AttachmentPartActorClass` and `InteractionTargetActorClasses` (which vehicle classes accept it). The toggle is
  `MTInteractable` ToggleLight + `MTLightControl` (`Net_bLightOn`, replicated); Maja's BP plays a Timeline off `IsLightOn`.
- **Factory-fitted attachments** (Tavan/Brutus ambulance): vehicle row `Parts[AttachmentN] = DefaultAttachment` plus
  `PartValues[AttachmentN] = {Int64Values [0, 8], StringValues [<item key>, <variant>], VectorValues [location cm,
  rotation]}`. Injector: `edit-row-map --field Parts --set` + `set-row-partvalues --slot EMTVehiclePartSlot::AttachmentN`.
- **Every boat row lists `Attachment` in NotSupportedPartTypes** (the 27 Nov static-parts patch): no attachment fits a boat
  until it is taken out of that list.
- The framework owns the merged `ItemSellers_Jeju_World.json` (20 Dec 2026): never ship that file from our paks.
- **A cloned SCS component keeps the SOURCE class's archetype** (24 Dec 2026): CloneBatch moved CDO subobjects onto the
  target class but left `<var>_GEN_VARIABLE` templates on the vanilla class, and the cooked loader serializes against
  TemplateIndex (AsyncLoading.cpp), so the dive/boat shops sold the Biker stand's SellItems (Costume_Biker_02) and drew its
  mesh. Spec `scs_archetypes` (set by clone_bp_actors for `rename_class_only` entries) retargets them to the new class.
- Fishing chain written: FreshFish / FreshFishReef / FreshFishDeep rows (one net sack = one load), 10 fishing docks
  (sack -> LiveFish_01), live-fish buyers on Jeju, Arini and in Mangalia, the North Oil Rig on live fish + fuel
  (`dc_work/fishing/fish_config.py`, idempotent).
  The plugin part is `mt_loader/plugins/fishing.hpp`, built only into `mt_loader/out_fish` (build_fish.bat), not wired.
- **Plugin-spawned StaticMeshActor: SetStaticMesh / SetCollisionEnabled are COMPONENT functions** (21 Dec 2026). Looked up
  as `findFn("SetStaticMesh", "StaticMeshActor")` they are null and the actor silently carries no mesh -- the fishing net
  was invisible in four deploys because of it. Call them on the actor's `StaticMeshComponent` (Movable first: a Static
  component refuses SetStaticMesh at run time). A material drawn on an ISM needs `bUsedWithInstancedStaticMeshes` saved.
- **Attachment light switches are flipped by the game too** (21 Dec 2026): boats.cpp `lightsWithEngine` and the game's seat
  entry toggle every MTLightControl of a vehicle, attachments included, sometimes ~1 s before the driver change is
  visible. fishing.hpp lets a flip wait 0.8 s and drops it if the engine or driver changes in that window.
- fishing.hpp v8: the net is its own towed body (rope from the hook's shackle, water drag, floats on the sea, winch pays
  out / reels in); `dc_work/fishing/tow_sim.py` mirrors it and `render_tow.py` renders it. Existing boats of a FactoryFit
  class get the crane once through `ServerSetVehicleParts` (plugins\fishing_fitted.txt), untested in game.
- **A plugin-spawned StaticMeshActor is culled by Jeju's CullDistanceVolume_0 at ~10 m** (21 Dec 2026): UE sizes it at
  construction, while the component is still Static with empty bounds (size-0 bucket), and never re-evaluates after
  SetStaticMesh / Movable. Call `SetCullDistance(0)` on the component after setting the mesh (fishing.hpp meshActor;
  proof: dc_work/fishing/cull_check.py decodes the volume). The game also recreates a far boat's attachments, so plugin
  state per attachment must be keyed by (vehicle id, slot), never by the component pointer.
- **Vehicle attachments are NOT replicated actors** (21 Dec 2026): an attachment (AttachmentPartActorClass, parent Actor)
  is spawned on every machine by the boat's `MTVehicleAttachmentPartComponent`, so its own components are local objects.
  `Server_ToggleLight` with such a component arrives on the server as null: only the host can toggle it. The replicated,
  boat-owned switch is the part component's `LightControl`; the server allows it for anyone who may drive the vehicle,
  within 30 m (exe+0x5700f60). fishing.hpp `hookToggle` re-sends crane presses for it.
- **A vehicle attachment gets controls in the control list Slide's way (23 Dec 2026)**: the 0.7.21 ToggleLight press never
  reached the server at all. Slide's attachments (SlideZone_Attachments_P) add replicated MTVehicleDoorComponents (and a
  seat / winch) to the VEHICLE on the server (AddComponentByClass + SetIsReplicated, socket name as identity), and every
  machine writes the doors' settings and a seat's Controls (ControlType Door, ComponentName = the door's object name,
  DoorControl +-1). fishing.hpp now does the same on the boat's driver seat; dc_work/fishing/FISHING_DESIGN.md section 22.

## RAM pass (22 Dec 2026, staged; measure tonight with perf_run.py)

User: ~10 GB RAM on their PC, 20+ GB on a friend's lower-spec PC looking over far foliage; target ~4x less.
Estimates from the shards and the staged pak (`dc_work/perf` scratch census), not yet measured in game:

- **WP residency is by grid SQUARE, the pads do nothing.** UE 5.5 `FSpatialHashStreamingGrid::GetCells` keeps a cell while
  its square touches the loading-range circle. Landscape grid = index 1, 409600 (MainGrid = 0, 25600; checked with
  `dump-streaming-grids` on vanilla Jeju). Everything we put there (trees, bushes, grass, crops, Mangalia furniture/deco,
  seabed floor tiles, Mangalia's street surface) stays loaded to ~4.1-4.6 km while trees draw to 2 km and grass to 400 m.
  Worst spot: ~1.66M land instances resident (747k of them grass), ~1.5 GB of floor-tile + surface meshes (disk size) at
  Mangalia.
- **Runtime knob, shipping-safe:** `wp.Runtime.OverrideRuntimeSpatialHashLoadingRange -grid=1 -range=<cm>` (an
  FAutoConsoleCommand outside `!UE_BUILD_SHIPPING`). The BoaterTown plugin now sends it per View Distance quality
  (`UGameUserSettings::GetViewDistanceQuality`), `boater_town.ini [Streaming] LandscapeRange=153600,204800,307200,0,0`
  (Low..Cinematic, 0 = map's own); an explicit line in `[ConsoleVariables]` wins. Vanilla terrain streams on the same grid:
  check the far landscape before lowering a default.
- **Short cells for small land meshes:** `MTMI_FOLIAGE_SHORT_MESHES` (path substrings) puts grass and Mangalia's small props
  into the seabed props' MainGrid short cells (1.30M instances; grass resident 747k -> ~99k). Guaranteed resident only within
  256 m, so each must cull by 25600 (inject_foliage_cells.py refuses otherwise): grass 170-240 m now.
- **Always loaded, untouched by the above:** ~73k persistent StaticMeshActors (62k Mangalia), ~23k persistent BP clones of
  which 12.7k street lamps (8,310 from `mp_MangaliaLampPost`, 18 Dec), and every mesh they reference (~2 GB on disk: Mangalia
  1.0 GB incl. terrain 855 MB, racetracks 0.52 GB, BoaterTown 0.15, far forest 0.1). Moving those into cells is the next
  structural cut, after measurement.
- `dc_work/perf/perf_run.py` samples the game's working set / private bytes every 3 s (results json: per spot + timeline);
  `spots_ram.txt` tours every area and returns to Jeju; `parts_variant.py` makes a filtered export copy for
  `MTMI_PARTS_DIR` A/B builds (e.g. no lamp BPs). PERF_PAK names the island pak (default qxZap_BoaterTown_P.pak).

## Scaffold ladder: the island added topic by topic (22 Dec 2026, night 23 Dec 03:00)

`dc_work/update_1222/scaffold/`: `steps.py` (S01 map edits .. S13 full .. S14 + Boater Town .. S15 + plugin; experiments
X09s stand-in Mangalia meshes, X09d no Mangalia draw distances), `build.py` (prebuilds every step pak into
`_steps_scaffold/<id>/`; each pak = the full build's assets + that step's Maps/), `night.py` (launches each, checks it
with mt_plugin_WorldProbe v2, measures RAM/VRAM/GT, tender probe last, restores, reports; `--dry-run` simulates the game,
`test_night.py` = offline tests), `night_scaffold.sh` (the scheduled entry). New build switches for step builds:
`MTMI_DROP_KEYS=<asset_key prefixes>` (clone_bp_actors leaves those BP families out), `MTMI_COURSES=0` (no race courses or
circuit GPS roads, clone_bp_actors and road_nav alike), parts_variant `--remap-paths sub=/Game/..Mesh.Mesh` (stand-in
meshes without missing files) and `--drop-files` for any file (roads*.json). WorldProbe v2 log lines are documented in
its header (`C <phase> <key> <n>`, `SETTLE`, `NEAR`, `DWELL`, `LAMPS`, `EXP`, `STALL`, `PING`).

### DEFINITIVE: the PersistentLevel actor count must be found once, while the level is typed (23 Dec 2026)

The 0.7.21 island ("Corrupt data found", then OutOfMemory for a negative size in ULevel::Serialize reading the URL) was
our injector writing the actor count 8 bytes early, over the level's own property tail. After the first patch of a batch
the level is a RawExport, and the append/slot-replace code then looked the count up by "largest count that reaches the
URL marker", which landed on the wrong int32 once enough persistent-level clones were added (S11 street lamps, S12
services). The clone log gave it away: `Replaced Actors[1]: 13894 -> 32882` (a slot that was not empty). Fix: the offset
found while the level is still a LevelExport is cached per asset (`RememberCountOff`/`CachedCountOff`), since adding actors
never moves it. Check a built map with inspect-export: PersistentLevel must read back as LevelExport, not RawExport.
Daytime/night tests: `dc_work/update_1222/scaffold/night.py` (SCAFFOLD_END=HH:MM for a window the user gives).

## 0.7.21 water: the game's swim surface is ours now; swallow prey; sub oxygen (23 Dec 2026, built out_water, untested in game)

- **The native swim decides its surface in exe+0x5a6af30** `bool(cmc, float* surfaceZ)` (overlaps the capsule with WaterBodies,
  writes the highest surface to CMC+0x100c). The mode update (exe+0x5a89bf0) swims below surfaceZ - WalkingDepthMargin and
  floats AT surfaceZ; false -> Falling. It never reads GlobalOceanHeight and never calls IsLocationUnderWater (0x5c0e410).
  The ocean body answers the flat -22374, while the drawn sea is lifted (SeaLiftOn) -- 12.7 m higher at -1707443 -996355 in
  the 16:50 log -- so swimmers floated metres under the drawn crests and the water above -22374 was paint. boats.cpp
  `hookSwimSurface` swaps the ocean's answer for sea::surface within 30 m of the sea level (other bodies: their own), holds a
  Swimming/Falling capsule inside a crest, refuses swimming in dry boxes. uwDetour (breath, intake) uses the same surface.
  `[Boats] SeaSurfaceSwim=0` = the game's own.
- **Swallow "no prey" = an uninitialised `Ref`.** `struct Ref` had no member defaults; the 22 Dec `Hunter::rpc/prey` were stack
  garbage, so preyOf() saw a dead client diver and every hunter left in its first frame. Ref now zero-defaults (idx -1).
- **Swimmer wake**: swim.cpp tests the capsule against the drawn surface (sea::surface - 150), not the flat level.
- **Sub oxygen** (boats.cpp `subair`): a tank per sub, `[Boats] SubOxygenMinutes` (60 person-minutes) drained per seated
  person under 1 m, full again in `SubOxygenRefillSeconds` (45) at the surface; keeps the local breath full and pays a
  returning swimmer's lack from the tank; empty -> gAirOutSub makes the cabin wet for the water test (the game's own
  drain and pass-out). Shown as "O2 nn%" + bar at the bottom of the depth dial (subdash::oxygenOf). Local only.
- **Crisp Sky for 0.7.21**: 0.7.21 changed Blueprints/MTSunSky, so the 0.7.20 CrispSky_P must not ship. Rebuilt with the
  721 mappings (D:/CrispSky/.env) and a fresh build/vanilla: D:/CrispSky/build/CrispSky_P.pak.staged_0721. The water assets
  in qxZap_BoaterTown_P are byte-identical to the approved lab cook and 0.7.21's vanilla ocean MIs are unchanged: no recook.

## Vendors, the Dasa Treasure Office, Agigea ship bays (23 Dec 2026, staged, not built)

- **`ItemSellers_*.json`'s `sourceActorGuid` is the actor's Extras FGuid** (count + label + FGuid + pad), written as UE's
  four uint32 A B C D in hex: the Biker 02 stand's `DC9664614977D2D7FAD448AD69729299` sits at byte 66 of its actor export in
  cell CVY80L8H0XRJU0QXPU3VYP939. CloneBatch gives every clone a random one, so a seller list naming our shops went stale
  each build: a clone spec / marker row `actor_guid` (32 hex) now fixes it (import_meshes -> clone_bp_actors -> CloneBatch;
  needs the MTBPInjector rebuild). `suits.py --sellers` writes our entries (`dc_work/suits/stage/item_sellers_boatertown.json`)
  for the framework session; we still never ship the file, and the menu itself is the vendor BP's SellItems (fish_items).
- **Vanilla quay decks are cell meshes, not landscape**: Dasa's `SM_Env_Ground_01/02` tiles are flat with the top at the pivot
  (world -22000), the landscape there is the sea floor (-24000). Hallim's fishing pier deck is -22295. Read them with
  `find-cell-wp` + `uasset-json` of the leaf cells; `survey_arini.json` and ground.npz know neither.
- `dc_work/metropolis/ship_bays.py` -> `level_merge/level_merge_ships.json`: 13 Dealership_ bays off Agigea, bows out, sterns at
  b 60 m, Z = the Dasa bay heights (kit_cars HAND_BAYS), water checked against 80 % of each height.
- The 19 Dec Port export has GasStation_Quay4/5 + EVCharger_4/5 and GasStation_Ferry2/3 + EVCharger_Ferry2/3 stacked UNDER the
  real ones (same X/Y, Z -0.8 .. -8.1 m over the sea): duplicates in the user's level, untouched.

### Mangalia traffic-light + pedestrian probe at the Ovidiu crossroad (23 Dec 2026, staged, untested in game)

- **Junction:** local x local 4-way at world (-2196672, -1143343, -21868) cm, 36 m from DP_Ovidiu_Supermarket (arms
  Road_Mangalia_local_00378/00379/02604/02605; not a roundabout). `dc_work/metropolis/pedestrians_lights/lights_export.py`
  writes stage/`mp_MangaliaTLProbe_00000.jsonl` (4 poles), `mangalia_lights.json` (the group) and
  `mp_MangaliaNavProbe_00000.jsonl` (navmesh box); `--install [--nav]` copies them into static_meshes_parts.
- **Poles:** bp_registry `TrafficLight` now clones vanilla `TrafficLightModular_C_UAID_345A60416115951E03_1292189816`
  (cell 8D0LVILFCV8FS5PGJQ0C0LCM1, 0.7.21) into the persistent level. That pole is the one Site 52 binds as
  `TrafficLight_TrafficLight_Pole-B` for its road-2822 approach; its yaw (-96.5) is that approach's heading (83.5) + 180,
  so the head faces the pole's +X. Poles stand on the far side, past the exit arm's zebra, 1.5 m outside the kerb.
- **Group:** `MTBPInjector add-traffic-groups --cell M --mappings U --json J` clones Site 52 (export 6152) + Root, rewrites
  Approaches / SignalBindings (soft path `/Game/Maps/Jeju/Jeju_World.Jeju_World:PersistentLevel.<pole clone>`), CBSD =
  roads + Root, appends to the actor list. Poles are found by their native Root's location (the BP actor reads back RAW
  without a preload). build.bat runs it after road_nav only with `MTMI_TRAFFIC_LIGHTS=1`. Offline on the full_staging map:
  PersistentLevel reads back as LevelExport, the group as a typed NormalExport with 4 approaches / 4 bindings.
- **CloneBatch fix:** an `actor_label` no longer synthesizes `PointName` on a class the mappings know has none
  (`ClassMayHave`); a TrafficLightModular_C clone with a label failed the whole write.
- **Pedestrians:** route A of PLAN.md, the cheapest test: bp_registry `NavBounds` = a same-package copy of vanilla's
  NavMeshBoundsVolume, 240 x 240 x 80 m over the junction (bp_scale 120/120/40). If Mangalia's residents / bus passengers
  start walking there, the missing runtime navmesh was the cause; the plugin crowd (route C) stays the real feature.
- **Night windows (interior_hlsl.py):** shops (STYLE 1, also the tower-lobby glass) are dark outside 7-22 h; past 500-900 m
  windows switch to on/off per 3 x 2 window BLOCK instead of the old `p * mean` even glow (which read as fully lit).

### Dive suits that did nothing, and the dive-shop clone crash (23 Dec 2026)

- **No suit mesh was in either pak** (`repak list` of BoaterTown_P.pak 17:46 and the installed qxZap_BoaterTown_P.pak: 0 files
  under DC/BoaterTown/Suits), while CharacterBodyParts_BoaterTown + Items_BoaterTown shipped and the DTF 99 pak's
  CharacterBodyParts / Items composites both list our tables. So rows resolved to a mesh that does not exist: no look, no
  shop preview. build_boats.sh now stages the suits right before `repak pack`, fatal if missing
  (`dc_work/update_1222/build_boats_0721.sh` has no suits line at all).
- **suits.hpp read slots, not the mesh**: 'asset +ffffffff' -- SkeletalMeshAsset is USkeletalMeshComponent's (the skinned
  base has SkinnedAsset). Fixed; "puts on" lines now say #index, controlled / no controller, and mesh vs slots. The 18:50
  log's six tier changes in 10 s look like the vendor's preview model, not the player.
- 0.7.21 never rewrites SwimmingSettings.Speed at run time (only the constructor, exe file 0x5a610fa, writes 300), so the
  plugin's write holds on whatever character it lands on.
- **Byte-renaming a class can rename a PROPERTY**: Biker_Female_01's SCS component variable is also `Biker_Female_01`,
  so DiveShopStand01_C lost it while the cloned level actor kept it -> `No valid property "Biker_Female_01"`. Registry
  `"rename_class_only": True` renames only `<name>_C` and `/<name>` (clone_bp_actors.prepare_mod_bp_class).
- Dive-shop marker: any actor using `/Game/DC/Actors/DiveShop` (dc_work/suits/w_diveshop_placeholder.py made it).
- **Climbing winches** (`mt_loader/plugins/climb_winch.hpp`, from sea.cpp after suits.hpp; build `mt_loader/build_climb.bat`
  -> out_climb, untested in game): the game's MTWinchComponent is a vehicle part pulling a physics body, useless on a
  kinematic character, so the rope is the plugin's: a taut rope sets CharacterMovement Velocity toward the hook, the cable
  is an engine CableComponent on the hip, the hook vanilla Winch_01_Hook. Any suit (`suits::suitOn`); climb.ini NeedSuit=0
  for anyone. Keys: Alt+Z / Alt+X (mouse X1 / X2) hook-release left / right, PageUp reel in, PageDown pay out, Alt+C both.

## Mangalia pedestrians: the plugin crowd; far windows round b (23 Dec 2026, built offline, untested in game)

- **Route A is dead** (a navmesh box over the Ovidiu junction made no resident walk), so the crowd is plugin decoration:
  `mt_loader/plugins/mang_crowd.hpp`, included by boater_town.cpp inside namespace boatertown, started from
  BoaterTownInit (`crowd::start()`); built by `mt_loader/build_crowd.bat` into `out_crowd\`. Local only, never
  replicated, nothing on a dedicated server (exe name). Ini: boater_town.ini `[Crowd]` Disabled, MaxWalkers (48), Radius
  (140 m), DensityScale, Collide (6), WalkAnimSpeed (150 cm/s), MeshYaw (-90), MeshZ (-90), Meshes.
- **Network:** `dc_work/metropolis/pedestrians_lights/walk_graph.py` -> `plugins\mangalia_walk.bin` (4.4 MB, format in
  the script's docstring, self-test asserts). Walk lines = surface.street_outline (roundabout islands filled) buffered
  2.4 m, kept only within 6 m of a layout sidewalk: one loop per block, never on asphalt. Layout sidewalk pieces are NOT
  usable as they are: 13 % of their centre points lie on the asphalt at junction mouths. Crosswalks join kerb to kerb;
  a zebra just ahead of an approach's stop line in static_meshes_parts/mangalia_lights.json carries that approach's light
  (Ovidiu has zebras on only 2 of its 4 arms: junction_only). Rerun after any layout or lights change.
- **Visuals:** the game's own SK_Character_* full-body meshes + `/Game/Characters/Animations/Walk` / `Idle` as single-node
  animations on a plain local Actor (capsule root + SkeletalMeshComponent); no pak assets. VisibilityBasedAnimTickOption
  = 4 (OnlyTickPoseWhenRendered); URO and fixed bounds are bitfields, their masks read from the FBoolProperty (located by
  bNeverDistanceCull's known mask 8). EMTTrafficLightState: Green 0, Red 1, RedBlinking 2, Yellow 3, YellowBlinking 4.
- **Tick:** BlueprintModifyCamera (once per frame by a 2 ms gap, like boats.cpp); its ViewLocation/ViewRotation are the
  camera. The log line `crowd: N walking ... our tick X us/frame` (every 60 s) is the plugin's own cost; the skeletal
  meshes' engine cost needs perf_run with [Crowd] Disabled on/off.
- `near` / `far` are windows.h macros: name no plugin variable that.
- **Far windows (interior_hlsl round b):** the "white wad" came from the glass mask saturate(lum(E) x 4) on the emissive
  atlas's LOW MIPS (glow blurred over the walls -> full glass), plus whole 3 x 2 blocks lit flat. Now: 25 % of 6-window
  floor runs dark (others p / 0.75), a per-floor dimmer, levels per window -> block mean -> p x mean by window cells per
  pixel (fwidth of the facade cell on the _Far material, distance on LOD0), box-filtered panes in dark frames on the far
  LODs, walls dimmed at night with distance. interior_preview.py --far renders before/after at the game's pixel scale with
  mip-sampled emissive (renders/far23).

## Wave drift, swimmer follow-through and the ship anchor (23 Dec 2026, out_drift, untested in game)

- **Swim surface lag was the cause of "jump to get down / dunked on the drop".** wsDetour's eased surface (0.7 s low-pass +
  120 cm/s cap) lagged the swell by ~70 cm and by metres wherever it moved faster than the cap. It is now a critically damped
  follower with the SWELL's own d/dt fed forward (`swellRateAt`: levels/zones/beach/wakes, not the Gerstner chop), so it moves
  with the swell exactly and only smooths the chop; SwimSurfaceRate (400) caps only the spring's correction. A Swimming body
  stays in up to [Boats] SwimSurfaceHold (40 cm) over that surface unless it rises > 2.5 m/s (a jump out), so an overshoot
  off a crest never becomes Falling.
- **`sea::current`** (sea_waves.hpp): orbital velocity A w cos(th) k^ e^-kd and Stokes drift A^2 w |k| k^ e^-2kd from the same
  levels spectrum / swells / zone waves as the surface. Spectrum numbers: drift 0.9 cm/s at h 1 m, 8 cm/s at 3 m, 50 cm/s at
  8 m (toward ~195 deg); orbital rms 29 / 86 / 215 cm/s.
- **Boats:** the hull's fore/aft and side drag act on velocity relative to the drift (so a free hull drifts at the water's
  speed, x wet share), [Boats] WaveDrift (1). Dealer boats excluded. Log: `wave drift: <class> N cm/s toward D deg ... push kN`.
- **Swimmers (game's native swim):** swim.cpp `carry()` moves the body by (orbital x WaveOrbit + drift x WaveDrift) x dt, swept
  (the game's swim brakes Velocity, which would eat a steady drift), and adds the swell's change of rise rate to Velocity.z
  ([Swim] WaveRide). Log: `swim drift: ...` every 10 s.
- **Anchor:** `mt_loader/plugins/anchor.hpp` + plan/asset list `dc_work/anchor/ANCHOR_PLAN.md`. Lever BTANC_A on the driver seat
  (fishing.hpp's lever helpers), controls "Anchor: drop / raise", tension-only spring to the traced bottom point applied at the
  hawse in sail(), CableComponent rope. [Anchor] AnyBoat=1 tests it on every boat before the BP_BT_Anchor asset exists.
  Coexistence with fishing.hpp's seatControls: anchor strips/re-appends only its own entries (by Door pointer) and re-checks
  every 2 s; fishing rebuilds from its first-seen count, so a list rebuilt by fishing loses the anchor entries for <= 2 s.

### A control list needs a ControlPanel seat and its MTControlPanel (23 Dec 2026)

Door controls appended to a DRIVER seat's `Controls` are never shown: the game draws the Tab list only for a seat with
`SeatType ControlPanel`, from that seat's `ControlPanel` object (`MTControlPanel {Controls, Actor}`), which the seat builds at
BeginPlay. A seat added at runtime began play empty, so Slide's attachments add a local seat with the Controls set first and
copy its ControlPanel over. fishing.hpp's deck control panel (shared with anchor.hpp) does this; see FISHING_DESIGN.md 23.


### Never keep() a world actor (23 Dec 2026)
api->keep() roots an object (AddToRoot). On a spawned ACTOR that keeps the old World alive when the world ends (exit to
desktop or menu, server travel): `LowLevelFatalError ReferenceChainSearch.cpp:2039 Fatal world leaks detected ... (root)
(Garbage) PostProcessVolume ...` -- the underwater-gap volume in boats.cpp did this. Actors are held by their level's actor
list; keep() is only for loaded ASSETS (meshes, materials, sounds) that nothing else references.

### Deck controls are drawn by the plugin; attachments bring their own (23 Dec 2026 c, untested in game)

The deck control panel seat (a box + interactable + ControlPanel seat on every boat) is gone: the trawler's crane collision
took its interaction, and every ship showed a box answering "no seats available". `mt_loader/plugins/deck_ui.hpp` draws the
list on the HUD canvas (AHUD.ReceiveDrawHUD watched) and sends `MotorTownPlayerController.ServerSetDoorControl` for the
replicated lever. A press on one of our attachments (Server_ToggleLight, swallowed) or K at it opens its controls; the Deck
Control Unit attachment gives K the whole boat. Nothing is added to a boat without the attachment that needs it. Anchors come
in three sizes with real mass (`[Anchor] MassS/M/L`): hanging, the wet weight pulls the bow down; on the bottom it holds at
most `HoldS/M/L` x its weight, then drags. The dive compressor feeds tank suits within its hose through
`BT_SuitsTopUpAir` (extern "C" in suits.hpp: boats.cpp is in `namespace boats`, sea.cpp's suits are not). Details:
dc_work/fishing/FISHING_DESIGN.md section 24, dc_work/anchor/ANCHOR_PLAN.md.

## Boater Town shops and crane rams (24 Dec 2026)

Shops split by stock: a `DiveShop` marker (mesh /Game/DC/Actors/DiveShop) sells the 20 suits + the dive compressor, a
`BoatShop` marker (/Game/DC/Actors/BoatShop) the nets, anchors and deck control unit; the Biker 02 stand is vanilla again.
Each is a persistent-level clone of the vanilla stand retargeted to its own byte-renamed class (bp_registry), so placing
one needs a full build (clone stage), never --only-pack. The net crane's rams are drawn per joint by fishing.hpp (see
dc_work/fishing/FISHING_DESIGN.md section 25); a CableComponent must be added deferred, its NumSegments/CableWidth set
before FinishAddComponent (`fishing::addCable`).

## Ships, 24 Dec 2026 (ships2, staged in mt_loader/out_ships2, untested in game)

- **An empty ship ran on half its physics.** boats.cpp scales push, fore/side/heave drag and pitch/roll damping by the hull's
  wet share `w = min(1, 2 x sub)`. A ship's light waterline is only 0.23-0.29 of its box (s0 = 1/Buoyancy), so empty it sat at
  w 0.25-0.6, flapping with every swell: half the thrust against the full mass (slow to pick up speed) and half the pitch
  damping (screws out of the water). Ships (m0 >= 1,000 t) now count as fully wet from 0.8 x s0; laden (sub > 0.5) unchanged.
  The game's speed needle shows the body's TOTAL speed, wave heave and orbital motion included: the status line's
  `N km/h (ahead A)` has N jumping 4-14 while A rises smoothly. Read A.
- **Ballast:** a ship with DesignLoadT pumps in `[Boats.<class>] BallastT` tonnes (default 0.35 x DesignLoadT, 0 = off) less
  the cargo aboard, eased over 40 s, pressing at `BallastAft` (0.4) of the half length aft, low: sits deeper and trimmed by
  the stern. A force, not mass; dealer ships get none. Log: `boat X: ballast N t (cargo C t, empty E t)`.
- **A joint on a shifted boat binds Body, but its parts stay on Mesh.** UE 5.5 takes a joint frame from a welded
  component's transform (it has no physics object of its own) and binds the weld parent, so `--component2 Mesh` on a boat
  shifted by `shift-root-children` was off by the shift. boats_with_mounts.py now changes only the joints' `--component2`
  to Body; the 23 Dec version also hung SideRamp / SternRamp(Lower) on Body and the container ship's ramp vanished. Vanilla
  never hangs a simulated part off the root.
- **The world save keeps every jointed part's pose by constraint NAME** (`FMTSaveGameWorldVehicleConstraint`: ConstraintName,
  Position, ComponentTransform) and puts the part back there on load; the joint frames are then taken from that pose. So an
  owned vehicle saved with a lost or misplaced part keeps it lost through every blueprint fix, while the dealer's fresh copy
  looks right (the Coastal Freighter's ramp, 24 Dec). After changing a joint, rename it (boats_with_mounts.py appends `B`
  to the container ship's and ferry's joints) and test on a newly bought vehicle too.
- **applySwitches runs 10 times a second** (boatVisuals' bookkeeping tick), not only on a press: anything it "forgets"
  there is re-written at 10 Hz. The 23 Dec forget of the tail-lamp / reverse-spot / beacon states is now done only on a real
  switch change or the ignition's flip.
- **West Fishing Grounds** had the Warehouse template's 1.5 m InteractionCube at the waterline: `"span"` to its own marker
  (80 x 80 m, -4.7..+11 m around the sea) in delivery_points.json; a span may name its own key.

## Boats tow only to garages that fit them (24 Dec 2026, staged, untested in game)

Tow to Garage (0.7.21 exe+0x60a2030, read by another session) takes the nearest MTGarageActor that passes: large vehicle
(VehicleTypeFlags bit 4) needs GarageFlags bit 1; a non-empty row `GarageGameplayTagQuery` must match the garage's
`GameplayTags` (empty = any garage, which sent boats to inland car garages); plus a garage check and a free-space check.
- `boat_rows.py` gives every boat row ANY( Vehicle.Boat.<Size> ) via the new injector verb `set-row-tag-query` (clones
  vanilla Terra's ANY( Vehicle.MineTruck ) from Vehicles.uasset). Size by hull length (`garage_size`, overridable with
  `"garage_size"` in the boat spec): < 15 m Small (tender, speedboat, fishing boat, sub), < 100 m Medium (tug, trawler,
  yacht, coasters, ferry), else Large (the four 145 m ships). The helicopter keeps an empty query.
- `boater_town.cpp` tags each `[G*]` garage before FinishSpawning, on every machine: `Sizes=` (default Small,Medium,Large;
  `none` = no boat) -> Vehicle.Boat.<Size>, via Conv_StringToName + BlueprintGameplayTagLibrary::AddGameplayTag with the
  container passed by reference (engine-allocated arrays only). Log: "garage Gn ... N boat size tag(s)".
- The tags are NOT registered: MT's DefaultGameplayTags.ini has ClearInvalidTags=False, so they survive load, and a query
  compares names. No vanilla Jeju_World garage carries any Vehicle.Boat tag, so every vanilla/cloned garage refuses boats.

## Water culled under the lifted sea; radar ships fade like the dots (24 Dec 2026, out_water2, untested in game)

- **"Water only in some places / the seafloor see-through" = frustum culling of the water mesh tiles.** UE culls each tile
  by its bounds: the flat level +- the body's `GetMaxWaveHeight()` (wave asset + `MaxWaveHeightOffset`; the game's set =
  64 cm, offset 0 per the "sea: the engine's max wave height" log line). Since the 22 Dec lift the material draws the sea
  up to 2 x zoneTrough over that: 12.9 m lift (crests ~26 m) on 77 % of the levels map, ~0 within 150 m of coasts. With the
  camera on a lifted sea the tiles near the boat fell below the frustum: no water there, the floor seen through, fine
  again near a coast. Measured lift at today's teleport spots: Dasa/Mangalia quays 0-7 cm, -1076367 1192110 2.9 m,
  -1707443 -996355 8.5 m (`dc_work/waves/lift_check.py`'s `Sea.lift`). Not the cause: the 8 km local-tessellation window
  (UpdateMargin 3 km re-centres it every 1 km, and on a teleport the next frame), the streaming range (ocean and WaterZone
  are persistent-level actors), eye-sea feed / underwater gap (the log shows them switching only within cm of the surface).
- Fix, boats.cpp `seaBoundsFeed()`: writes the ocean component's `MaxWaveHeightOffset` = 2 x the map's deepest trough
  + 1 m (sampled 400 x 400 over the levels map + zone centres), then `r.Water.WaterMesh.ForceRebuildMeshPerFrame 1`
  for 0.3 s and back to 0. `[Boats] SeaBoundsPad` cm (-1 auto, 0 off). Log: `sea bounds: ... offset 0 -> N cm`.
  Side effects read from UE 5.5 source: the far mesh (beyond the window) sits at base - max wave height, so that much
  lower; the engine's underwater-PP fudge box grows (only when the camera already touches the ocean's collision box);
  `FSolverSafeWaterBodyData` lifts UBuoyancyComponent planes, which no MT class uses (UHT dump). A map-side alternative
  is setting MaxWaveHeightOffset in `water-zone` at build time.
- Radar (sub_dash.hpp): other hulls now ping with the yellow dots' rule (exp(-behind/45), gone under 0.03); before they
  never went below 45 % brightness. The own hull stays drawn.

## Boat feel, 24 Dec 2026 (boatfx, mt_loader/out_boatfx, untested in game)

From a 2,000 hp speedboat session (log 2026-12-24_12-49: 0 % under at pitch -10, a second later -36 / -58 deg).
- **Displaced wake, smooth and from the bow** (Crisp Sky `CRISP_WAKE17`, boats.cpp `wakeHeight` when the material names
  `WakeBow`): the lift ridge used to appear at FULL height the instant a point passed the stern (b = s - len > 0, a step).
  Now it starts at the bow, its arm drawn from the stem to the beam over the first quarter hull (as the foam's arms),
  amplitude smoothstepped in over 0.4 hull lengths, at least 90 cm wide, decaying only behind the stern; transverse waves
  stay behind the stern. A boat still never rides its own (r12). Without the new cook the plugin keeps the old formula
  (it switches on the `WakeBow` name), so plugin and pak can ship separately. Cost: wakeHeight 0.38 us worst case
  (32 live slots, sample inside two wakes), 0.22 us far from any wake, same for both formulas (offline bench); ~30-40
  calls per boat per frame = ~15 us. The material formula has the same op count as before.
- **Airborne pitch** (sail, before the `sub <= 0` return; `[Boats] AirPitch` 3/s, 0 = off, `AirNoseUpDeg` 4): a small
  hull (< 25 m, < 1,000 t, not a sub) over 8 m/s and under 2 % wet eases its pitch toward clamp(flight path, -3, 14 deg) +
  4 deg; a nose-down turn beyond that is removed, a nose-up turn keeps its momentum until 15 deg over. While launching
  (sub < 0.35, rising off the surface, > 8 m/s ahead) the tilt damping and the righting lose their nose-DOWN component:
  the tilt damping followed `swellSpin`, which turns nose-down over every crest. Not done: moving the mass centre aft
  (gravity has no lever about it in the air, and it would change every dealer bay's float trim). Suspect left in place:
  the thrust point sits 8 cm above the speedboat's mass centre (z 22 vs 14 cm), so thrust x engK pitches it nose-down a
  little whenever the screw is wet.
- **Hull rush sound** (sea_sound.hpp `rush`, `[Sound] RushVolume` 1): the game's own `SC_Tire_Water` cue (looping; its
  params MaxSpeed m/s, DeltaSpeed m/s burst, Water 0..1 = x0..2) attached to the nearest MaxWakes boats beside the Spray
  hiss, set 10x/s: speed, a slam burst from the water climbing the hull, silent in the air. And a SC_Splash slap when a
  fast hull rises INTO a wave face (the old hop rule needed vel.z < -0.8 m/s, so it never heard a face hit).
- Re-stage after `cook_waveslab.sh` (now exports CRISP_WAKE17=1): `MF_CrispWaterHeightVS`, `M_CrispWater`,
  `Water_Material_Ocean`, `Water_Material_Ocean_LOD` (fold_water.py stage copies the whole lab set).

## Deck control panel rework; why K and F did nothing (24 Dec 2026, out_deckui, untested in game)

- **F never reached us.** The 23 Dec c panel opened on a press of our attachments by watching `Server_ToggleLight`, which
  0.7.21 never calls for an attachment press (FISHING_DESIGN 22): no log of any session has a press line. deck_ui.hpp now
  reads the interact key itself (`[DeckPanel] UseKey`, default F): on foot within `UseReach` (3.5 m) of a Deck Control Unit
  attachment opens that boat's panel. Log: `deck controls: interact at the Deck Control Unit (N m)`.
- **K "did nothing" = the old canvas list** (it opened; logs show open/close a second apart, no row ever clicked in the
  24 Dec 12:49 session). Replaced by a window in the ECU-tuning look of `dc_work/deck_ui_design/deck_ui.html`: drag by the
  title bar, Back + X, K / Esc close, cursor only while open (UI-only input mode). Overview = hull top view from the boat's
  tune box with each attachment where it sits, the unit's reach (`[DeckPanel] UnitReach`, 30 m) dashed, out-of-reach
  greyed; plus a list. Pages: crane (arm / bundle / net / all steps, bars from armK / lowK / openK, locks from fishing.hpp's
  gates), anchor (phase, chain out, dig-in bar), compressor (start/stop, the local diver's tank-suit air via new
  `BT_SuitsAirOf` in suits.hpp). Without a unit, K at an attachment (8 m) opens just its page.
- **ServerSetDoorControl's rule, read from the 0.7.21 exe**: impl exe+0x5cc2ac0 (vtable slot 0x1d20 of the PC vtable
  0x8ea8e78, found via StaticRegisterNatives 0x5927910 -> StaticClass 0x5911340 -> InternalConstructor 0x5916930 -> ctor
  0x5c3b6e0) -> ValidateDoorAccess 0x5d09d00: the door's owner must be a vehicle the player may use (0x5c76640) and the PC's
  pawn within 3000 cm of the VEHICLE'S ORIGIN (0x5cdaed0; failure logs "ValidateDoorAccess too far"). The 23 Dec comment
  "levers on the driver seat so the reach check finds the driver" was wrong: the lever's position does not matter. The
  panel tells a client beyond 30 m before sending; the authority still sets a refused lever directly. A ship's stern is
  beyond 30 m of its origin: clients must work deck gear from midships or the helm.
- Build: `mt_loader/build_deckui.bat` -> `out_deckui/` (copy of build_0721.bat, CRLF matters: an LF-only .bat is "not
  recognized" by cmd).

## Mangalia + Dasa fixes from the 24 Dec 2026 play test (staged, untested in game)

- **Park boardwalk falls through in places = the surface tiles' collision cells.** Every `SM_MP_Surf_*` tile is ONE 512 m
  foliage instance (origin at the tile centre); under MTMI_FOLIAGE_SPLIT_COLLISION its collision went to a MainGrid L1
  cell that streams only round the pivot (+ COLL_PAD), exactly the seabed floor-tile trap of 20 Nov. On land the terrain
  6 cm under the surface hid it; the lake boardwalk (tile 04_04) has water under it. `inject_foliage_cells.is_floor_tile`
  now also matches `/SM_MP_Surf_`: the tiles keep their collision in their long-range render cells (server too).
- **"Gap" at the boardwalk ends** was vertical: the bank falls away sideways, so the path edges met the deck 15-25 cm under
  its top and the deck's end face showed. `drape.path_solid(..., decks)` lifts the path to deck top + 2 cm within
  `BW_RAMP` 4 m of the deck's end edges (`drape.deck_ends`), bevel included (the start end meets the path's bevel).
  Done 24 Dec: surface.py (green) -> blender_proto --export-surface -> ue_worker w_import_city `ONLY='surface';
  NAMES={'SM_MP_Surf_04_04'}` -> cook_dirs of that one package (only 04_04 changed). The tile spans -365..+698 m round
  its pivot, which is why its old collision cell could not cover it.
- **World map:** map_paint draws the boardwalk (deck span, >= 2 px, path colour) after the park paths.
- **No pedestrians in the park:** the walk graph already had the park (5,371 park nodes, installed bin = stage bin). The
  crowd switched itself off for the whole session on ONE failed spawn (`kMax = 0`, logs 11:41 and 13:00): walkers already
  made kept walking where they were, nobody was ever made anywhere new. mang_crowd.hpp now retries after 5 s and stops
  only after 8 failures in a row, and logs which step failed. Built to `mt_loader/out_mang` (build_mang.bat).
- **Cargo too deep at Mangalia points:** markers sit 5 cm under the paving; `z_offset` 25 on the 32 Mangalia points in
  delivery_points.json (Agigea_Terminal left alone: its marker is 60 cm over the deck).
- **AI turns too soon:** road_nav's 23 Dec crossroad setback is scaled by `MTMI_NAV_SETBACK_SCALE` (default 0.5).
- **Dasa Treasure Office:** its marker stood 91 cm over the -22000 quay deck (`z_offset` -70 -> 20 cm over it). Its
  recipes were already inputs-only; the pickups came from the template: `Warehouse_C`'s class default has PassiveSupplies
  (LargePackage + SmallPackage) and the Warehouse_Ranch instance SupplyContractOverrides. New delivery_points.json flag
  `"drop_only": true` drops both (bp_registry actor_edits + clone_bp_actors `_drop_cdo_props`). Every other warehouse-
  template point still offers those passive packages.

## Ships, 24 Dec 2026 b: inverted paint, mirror rails, reverse spot, rear camera, turbos (staged)

- **"Hull white, superstructure brown" on the four big ships = faces swapped between Body_0 and Body_1.** The anchor-r2
  re-import of `SM_ContainerShip_Hull` / `HullSolid` (reimport_keep.py from the editor's OWN FBX export, 24 Dec 01:56) came
  back with the hull faces in slot `Body_1` and the superstructure in `Body_0`. An editor FBX export names materials by
  material (`M_Body`, `M_Body_3`), not by slot, so the re-import matched by order. Both slots are M_Body, so reimport_keep's
  (name, material) set check passed. ColorSlots paint by slot NAME, so Hull (58:36:22) went on the superstructure and
  Superstructure (170 grey) on the hull. Found by diffing `StaticMaterials` (slot name vs UV densities) against the
  pre-update pak `Content/_disabled_paks/qxZap_BoaterTown_P.pak.preupdate_2026-12-22`. The blueprint was identical.
  Fixed: `dc_work/ships_1224/w_fix_hull_slots.py` (rule: the slot whose faces carry UV0 is Body_0). reimport_keep.py now
  also compares triangles per slot name before and after, and fails if they move (more than 25 %).
- **Mirror metal on ship parts:** `M_DC_DashChrome` (metallic 1, roughness 0.18) and `M_DC_CoasterMetal` sat in the
  "Chrome" slot of 33 ferry, trawler and coaster meshes (rails, door frames, gangways, rams, wheel, radar).
  `w_chrome_to_body.py` puts M_Body there. boats_with_mounts.py gives those four boats a `Chrome` = "Rails" paint channel
  (185:187:190). `M_BT_Galvanised` covers the net cranes, anchors and deck gear, which are attachments with no paint
  channel; it changed to metallic 0.35 and base roughness 0.6 (w_crane_mats.py too). It cooks with
  `cook_dirs.py /Game/DC/BoaterTown/Fishing/M_BT_Galvanised`, and fish_stage ships it.
  Still matte metal, left alone: `M_DC_BTDMatteMetal` (0.35 / 0.62) on the sub, yacht interior and tug/fisher radars.
- **The big ships' stern light** was `QX_DeckLight3/4` (aft of the bridge, aimed astern), lit with the headlights. They are
  now `QX_ReverseSpot1/2`, which hatch_rams.hpp shows only in reverse with the engine running: 15 m reach, cone 28/12,
  intensity 100000, pitch -12, hidden at build time. No plugin change was needed.
- **Rear camera** (`QX_BoatCam_Back`, big ships) sat inside the stern nav lamp (SM_BT_ShipNavLights, z 1216-1267). It is
  now at hull z 1420, 2 m over the stern deck (top 1221), with the same x and aim. Its housing in SM_BT_ContainerShipCamRig
  stays where it was.
- **Turbos:** vanilla fits a factory turbo through the row's `Parts[Turbocharger]` (Terra:
  `Turbocharger_HeavyMachine_Stock`). Our boats are VehicleType Truck, so `Turbocharger_HeavyDuty_Stock` and `_Stage1` fit.
  The ten marine diesels get `HeavyDuty_Stock`, and Turbocharger is out of their NotSupportedPartTypes. The speedboat may
  take one but has none from the factory. The outboards (naturally aspirated) and the electric sub get none.
  `apply_ship_part_types.py` reads `BOATS_CFG` (build_boats_0721.sh passes vehicles_boats_0721.json). Without it, the old
  list in vehicles_boats.json would close the slot again.
- **Plugin gap (boats.cpp, not changed here):** `enginePowerK` learns the stock power whenever the FACTORY ENGINE key is
  fitted. That power includes whatever turbo is fitted, so a Stage 1 turbo on the factory engine is learned as the new
  stock, and k stays 1: thrust ignores the turbo upgrade. The fix is to learn the stock power only when the Turbocharger
  part matches the row's factory `Parts[Turbocharger]` too (part slot Turbocharger in Net_Parts). The old [EngineStock]
  values in boats.ini are re-learned by themselves (more than 1 % off).

## Aircraft lab: the Mi-8 helicopter (24 Dec 2026, staged, untested in game)

Aircraft ship in the update AFTER Boater Town. The lab is `dc_work/aircraft/` (LAB.md: install, controls); nothing of it
is in a release pak or installed by a script.
- **The vehicle already ships, shelved**: row `C0710_Helicopter`, blueprint `Helicopter_Mi8Kd` (vehicles_boats.json, Kuda
  base, 7 t, `MainRotor` / `TailRotor` mesh components at the hubs, hidden wheels at the gear) are in qxZap_BoaterTown_P;
  only its bay is held back (kit_cars HAND_BAYS `"shelved"`). So the lab pak `AircraftLab_1_P.pak` is ONE cell: the bay's
  cell (0MGM0D, which also holds the oil tanker's bay) rebuilt from vanilla with both bays (`build_lab.py`). Injecting
  onto the installed copy instead named the new spawn point `MTDealerVehicleSpawnPoint_MOD_0` a second time (inject-static
  numbers from 0), two actors of one name in one level: build cells from vanilla. Patch index 1 makes the lab's copy win;
  rebuild it after every Boater Town build.
- **Flight = `mt_loader/plugins/heli.hpp`** (namespace heli, `HeliInit`), built alone by `build_heli.bat` into
  `out_heli/mt_plugin_AircraftLab.dll` with an offline math self-test. Next update: include it into sea.cpp like suits.hpp
  and call `heli::HeliInit` -- no boats.cpp hook is needed. The boats' recipe without the water: velocity-change
  impulses on the simulating root once per game frame (mass-independent), lift on the body's up vector from a
  vertical-speed hold (Space / Ctrl / hold), W/S pitch, A/D yaw, auto-level, drag, a hover brake; "landed" = no forces, so
  it stands and taxis on its wheels. Keys only from the vehicle's own local driver; the boats' `simulatesHere` rule.
- **The Nov 2026 helicopter.cpp's "the body does not simulate" was a misread**: it took `IsSimulatingPhysics`' result
  from byte 0 of the parameter block, which is the `BoneName` argument; the result sits after it (`off(fn, "ReturnValue")`).
  Everything that plugin built on it (writing the height and rotation itself, the "shaking") is obsolete.

## Explorer suit for the climbing winches (24 Dec 2026, previews only, awaiting the user's OK)

- One tier `Explorer` x 4 colourways (Olive, Sand, Orange, Red), 8,000 each: `Costume_BT_Explorer_<C>` -> body `BT_Explorer_<C>`
  -> `/Game/DC/BoaterTown/Suits/SK_BT_Explorer_<C>`, same route as the dive suits, sold at the dive shops (`shop_items()` = ITEM_KEYS).
  Model: `suit_models.py ... Explorer` (`explorer_kit`: helmet + headlamp, climbing harness with leg loops, belay loop, carabiners,
  chalk bag, pack with rope coils, leather boots; softshell panels and cargo pockets in `paint`). Builds game-named bones directly.
  Previews `C:\Users\Milea\Downloads\BT_explorer_*.png`. `band()` fix: an empty sector now takes the nearest outline point
  (it fell back to a 15 cm radius = "wings" on low-poly thighs); dive suits are unaffected unless rebuilt.
- **`suits.py EXPLORER_ON = False`** until approved and cooked: while off, rows/stock/stage check are as before, so a boats
  build in between is unchanged.
- Plugin (`mt_loader/build_explorer.bat` -> `out_explorer`, built, untested in game): suits.hpp `Explorer` entry (no swim/oxygen
  change, walk x1.05, `kick=false` = no fin-kick montage); climb_winch.hpp `[General] NeedSuit` 1 = Explorer suit only (default),
  2 = any Boater Town suit, 0 = anyone. No fall-damage perk: the game has none for characters (no reflected health/fall field,
  no `mh.*` fall cvar in 0.7.21; only `mh.charcterImpact*` for being hit by vehicles).
- After approval: (1) `EXPLORER_ON = True`; (2) `python dc_work/editor/ue_worker.py "SUIT_TIERS=['Explorer']; exec(open(r'D:/MTLiveMap/dc_work/suits/w_import_suits.py').read())"`
  (keeps M_BT_Suit and the dive MIs); (3) `MSYS_NO_PATHCONV=1 python cook_dirs.py /Game/DC/BoaterTown/Suits`;
  (4) `python -X utf8 dc_work/suits/suits.py BoaterTown_P/MotorTown/Content` and `python -X utf8 dc_work/fishing/fish_items.py BoaterTown_P/MotorTown/Content`
  (body + item rows); (5) `python -X utf8 dc_work/suits/suits.py --diveshop` (stock 25) and `--sellers` (hand to the framework);
  (6) `python -X utf8 dc_work/suits/suits.py --stage`; then the usual boats build/pack + the out_explorer DLL.

## The world-map capture is tiled (24 Dec 2026)

map.py no longer renders one size x size target (20-40 GB of commit at MTMI_MAP_SCALE=2; a failed run left a 0-byte
map.png). The same ortho camera shoots `TILE_PX` squares (2048, `.env` MTMI_MAP_TILE) plus a 64 px margin that is cropped
away, each exported to `static_meshes_parts/map_tiles/`, and `map_stitch.py` (plain Python: the editor's has no PIL)
pastes them into the SAME image: same size_px, same world rectangle, tile camera at
`min + (x0 - margin + rt/2) * uu_per_px` with rt even, so every pixel sits where the full capture put it.
- Per-frame / screen-sized effects are off on the capture (`TILE_FLAGS_OFF`: TemporalAA, EyeAdaptation, Bloom, Vignette,
  MotionBlur, LensFlares, Grain): they would differ per tile and show as seams.
- map.py is a generator under ue_level_worker (the driver passes `__levelworker__` and runs `LEVELWORKER_STEPS`, one
  frame per yield): a whole-frame warm-up capture, 240 frames for the materials to compile, then the tiles. from_editor
  therefore runs map.py ONCE (was twice), and refuses a map.png that does not open at map_bounds' size.
- map.png and map_bounds.json are written only by map_stitch: to `.tmp`, re-opened and decoded, then os.replace (a
  hard-linked map.png gets a new file; a black tile fails the stitch). A failed run leaves the last good map.
- `python map_stitch.py --selftest` checks the crop/paste maths.
- **Round 2 (same day, after the 13:37 test: no cursor, window "awful"):** `Canvas.K2_DrawLine` with a thickness draws
  SQUARE CAPS reaching thickness/2 past each end, so a box drawn as one thick line came out its own height too wide (every
  card, the hull fill). `deck_ui.hpp rect()` now draws along the longer side, shortened by half the thickness. Engine Roboto
  at scale 1 is ~13 px: text is x1.6. Window 900 x ~500 (overview) / 600 x content (pages), at 9 % from the top (the chat
  log is bottom left). Cursor: `bShowMouseCursor` / `bEnableClickEvents` / `bEnableMouseOverEvents` are bitfields, found
  by FBoolProperty mask and re-written every frame while open; if something clears the cursor bit the UI input mode is set
  again, and once 0.4 s after opening; if Windows reports the system cursor hidden the panel draws its own arrow. Log
  lines: `cursor bits ...`, `the game cleared bShowMouseCursor`, `3 s open: cursor moved N px, system cursor ...`.
  Offline preview of the same rect math: `dc_work/deck_ui_design/preview_canvas.py` (PIL, writes a PNG).

### Mangalia crowd round 2: ragdolls, own paces, the size probe (24 Dec 2026, out_crowd2, untested in game)

- **Hit by a vehicle -> ragdoll** (`mang_crowd.hpp` `hitCheck` / `ragdoll`): every frame, vehicles within 60 m of the camera
  faster than `[Crowd] HitKmh` (9) are tested against walkers as an oriented box from the vehicle root's own `GetLocalBounds`
  (cached; 5 x 2.2 m fallback) + 35 cm. A hit walker stops walking; its mesh simulates on its own physics asset (every
  `SK_Character_*` carries one: `SK_Character_*_PhysicsAsset`, 16 bodies with constraints), anim tick forced on, URO off,
  thrown with the car's velocity + 2 m/s sideways + a lift. Its bodies block **WorldStatic only**: cars, players and walkers
  never touch them, so no vehicle is pushed or damaged. After `RagdollSeconds` (8) out of view (25 s max) the actor is
  destroyed (`K2_DestroyActor`) and the slot is remade by the normal out-of-view spawn. Log: "crowd: a walker was hit at N
  km/h" and 1.5 s later "ragdoll pelvis X m from where it was hit" -- 0.0 m there means the simulation did not take.
- **Own pace:** each walker keeps 0.75-1.3x of 1.3 m/s (elderly 0.85 m/s) for life (+-10% per stretch as before); the Walk
  clip's rate follows (WalkAnimSpeed). Walkers still follow a slower one when there is no room to pass.
- **"It goes smaller when I stand in front of it": not found offline, probed.** In front of a player a walker stops and
  plays Idle. The skeleton (SK_MTCharacter) retargets ROOT translation from the clip (Animation), Pelvis AnimationScaled,
  the other 54 bones Skeleton, so only a root offset/scale between the vanilla Walk and Idle can change a body's size on our
  single-node playback (the game plays them through IdleRun_2D only). The first walker within 12 m in each clip logs
  "crowd size: Walk/Idle root (x,y,z) scale s, head N cm over the feet"; if Idle differs from Walk by > 2% or 3 cm, Idle walkers
  get a compensating mesh transform ("Idle walkers compensated"). If the log says "no root difference", the shrink is
  elsewhere: next suspects are the 6 nearest walkers' Pawn-blocking capsules (MTSpringArmComponent's probe channel unknown)
  and the walkers' mesh scale 1.0 against the player's 0.9 (MotorTownCharacterBP CharacterMesh0 RelativeScale3D 0.9, Z -85).
- Build: `mt_loader/build_crowd2.bat` (a fresh copy of build_0721.bat) -> `out_crowd2\`.

## Exploration prototype: the winch shaft (24 Dec 2026, its own DLL, not in the release)

`mt_loader/plugins/explore.cpp` -> `mt_plugin_Explore.dll` (`mt_loader/build_explore.bat` -> `out_explore\`). On/off:
`python dc_work/explore/explore_toggle.py on|off` (game closed), or `plugins\explore.ini [General] Disabled=1`.
- **No cook, no pak, no map change:** within `BuildRange` (300 m) of an Arini forest clearing (editor -541818 45577,
  ~232 m over the sea on a mountain plateau; no tree within 8 m of the footprint -- crowns poke through walls -- and no other foliage within 4 m) the plugin traces the ground (15 hits, highest
  + 5 cm = floor) and spawns the site as StaticMeshActors from meshes that already ship: engine `/Engine/BasicShapes/Cube`
  and `Cylinder` (both in the game pak) with `MI_GroundRock_01` / `MI_StoneWall_01` / `MI_StoneTile_01`, `SM_Cliff_01`
  dressing, PointLights in candelas on one host actor. Beyond 2 x BuildRange it all goes. Local only, nothing saved.
- **One source:** `dc_work/explore/shaft_layout.py` writes `explore_layout.inc` + `layout.json` and asserts: no coplanar
  visible faces, the walking route clear, doors shut/open as meant, dressing off the walls and the #tp spot.
  `render_layout.py` (Blender) -> `Downloads\explore_*.png`. Walls are cut into <= 3 m cubes (the cube's 0..1 UVs).
- **Play:** a 12 m tower, three glowing pegs + two rest ledges up its west face (climb_winch.hpp hooks any solid), an
  anchor beam over the open shaft; down below an arch into the vault: jump steps to a ledge with a sealed alcove, three
  pressure plates. The lamp over the plate to step on k-th blinks k times; wrong order = red flash and reset. Solved: the
  alcove and north wall doors sink, and `[General] Treasures` (default JeweledCrown,GoldenMask) appear as MTCargoSpawner
  clones (swallow.hpp lootAt's recipe, bSetTargetDeliveryPoint) -> Dasa Treasure Office. Once per session (TreasureOnce).
- **Probe:** `python dc_work/explore/explore_probe_run.py` (takes GAME_LOCK, saves aside/back, WM_CLOSE only):
  `plugins\explore_probe.txt` makes the plugin teleport through the site and log `SHOT <tag>` / `PROBE ...` lines.

## Placed meshes into cells: MTMI_SMA_CELLS (24 Dec 2026, staged, default OFF, untested in game)

Persistent today (16:18 build inputs): 64,531 StaticMeshActors, 1,125 meshes (~1.7 GB cooked on disk). Mangalia's
buildings are 55,061 of them (48,735 `_Lit` copies + 6,326 StreetRacer/construction), 153 MB of meshes. The racetracks
are only 689 rows but 561 MB; Mangalia's 149 terrain tiles are 254 MB. Everything else is Arini roads, props and ground.

- **Route B, not A.** Instancing (route A) was ruled out on the evidence. 59k of the 64.5k rows use materials never
  proven on an ISM: the vanilla Synty masters cannot be given `bUsedWithInstancedStaticMeshes` from a pak. The window
  shader hashes `ObjectPositionWS`, which an ISM shares across all its instances. So the rows stay StaticMeshActors.
  `inject_foliage_cells.inject_sma` runs inject-static into the foliage RENDER cell of each row's 256 m tile (Landscape
  grid, resident to the Landscape range: 1.5/2/3/4.1 km by quality). It keeps material, window variation,
  LDMaxDrawDistance and collision. A tile with no land foliage gets a render cell holding one EMPTY FISMC.
  inject-static on a cell is the same path the test bays and Boater Town's pontoon have shipped on since November.
- **Rules (`import_meshes.sma_cell_reason`).** A row moves unless one of these holds:
  - it is a marker (`_mk`), a `Harbour_` row or a promoted rock (those keep their own paths);
  - its `draw_distance` is 0 (racetracks, far forest, city proxy);
  - its path is in `MTMI_SMA_KEEP` (terrain, racetracks, far forest, city proxy, `/DC/Meshes/Landscape/`, VRS
    `/Env/Ground/`: Arini's silhouette);
  - its LD draw is over 3 km;
  - its bounds are unknown;
  - its radius is 512 m or more;
  - it has no LD draw and stands at least 30 m tall or 100 m wide, unless its name says ground/road/quay
    (`MTMI_SMA_GROUND`).

  Bounds come from the cooked mesh (`dump-mesh-bounds`, falling back to the FModel export).
- **Split:** 59,952 to cells (Mangalia buildings 54,761, Arini road tiles 1,624, props/env/buildings ~2,500, seabed 144,
  port 375) and 4,579 kept persistent.
- **Roads:** MotorTownRoad ACTORS stay persistent, and must. Each `MTRoadGraphNode.Road` in `MotorTownNavigation_1` is
  an int32 export index into the persistent level (road_nav.py `NODE`), and GPS/traffic route on that graph. The
  minimap draws road actors live (crash 806FB3C3287F; vanilla keeps all 478 in the persistent level), and they carry no
  mesh. What streams is the road MESHES: the Arini road tiles (now cells) and Mangalia's street surface (foliage cells
  already).
- **Offline, verified 24 Dec:**
  - Switch off: the mesh shards are byte-identical to the build's.
  - Switch on: 794 cells (69 new), and `dc_work/perf/check_sma_cells.py` passes. Every moved row sits in exactly one
    cell (count by mesh), each cell holds exactly its StaticMeshActors with their mesh imports, and the
    PersistentLevel reads back typed.
  - The persistent map drops from 303,267 to 183,363 exports and from 127 to 100 MB. inject-static takes 35 s instead
    of 69 s.
  - Self-test: `dc_work/perf/test_sma_cells.py`.
- **Known limits:**
  - On Cinematic (r.ViewDistanceScale 3) the 1.8 km city buildings would draw to 5.4 km, but they unload past 4.1 km.
    The city proxy covers the skyline.
  - Arini props had no draw limit and now vanish beyond the residency (>= 1.5 km on Low).
  - Server layer (`MTMI_NO_FOLIAGE`): the switch turns itself off there, so the server keeps those meshes persistent.
    Run a two-client server test before release.
- **Delta cache:** a cell that gets actors is rewritten by `os.replace`, never in place, so `.foliage_cache`'s hard links
  keep the foliage-only bytes. The temp file sits beside the cell: os.replace cannot cross drives (work dir C:, staging D:).

## Deck Control panel: tested in the real game by a harness; drawn from the mockup's own pixels (24 Dec 2026)

- **Harness** `dc_work/deck_ui_design/deck_probe.py` (one subcommand per call, the session stays open between them):
  `start` (takes `dc_work/GAME_LOCK`, copies Worlds\0 + Characters + the installed DLL aside, installs
  `mt_loader/out_decktest`, launches through Steam, clicks into the world WITHOUT waiting for MTNet's leaderboard request
  -- 0.7.21 often never sends it -- and teleports beside the Deck Control Unit), `key F|K|X|ESC`, `click <hit label>`
  (hit rects come from the plugin), `move`, `drag`, `shot <tag>` (game window WITH the real cursor drawn in -- PIL's grab
  leaves the cursor out, so "no cursor" can not be judged from a plain screenshot), `compare <tag> <mockup state js>`
  (mockup and game panel side by side), `log`, `stop` (WM_CLOSE only, DLL + saves restored, lock released).
  One code-change cycle (build, stop, start, open, shoot) is ~4 min.
- **Test hook**: `build_decktest.bat` = build_deckui.bat with `/DDECK_PROBE`; deck_ui.hpp then reads
  `plugins\deck_probe.cmd` (WHERE, GOUNIT, OPEN, DUMP = canvas size + every hit rect, STATE = crane K values + levers).
- **The look is the mockup's pixels**: `sprites.py` has Chromium render deck_ui.html into pieces (a panel base per page
  and per lock-note combination, buttons in n/h/on/lock/done, rows, markers, notes, number glyphs) + `layout.txt`
  (rects at 1080p). The plugin loads them at run time from `plugins\deck_ui\` with
  `KismetRenderingLibrary.ImportFileAsTexture2D` (no cook, no pak) and draws them with `Canvas.K2_DrawTexture`
  (BLEND_Translucent) x canvasH/1080. Per frame only bar fills, the crane side view's arm/cable/cage/net and the values
  are drawn. **The release must ship `plugins\deck_ui\` (228 files) with the DLL**; without it the old canvas drawing is
  used (logged "no plugins\deck_ui\layout.txt"). Sprite pages: overview + net crane; anchor and compressor pages are still
  the canvas drawing (no boat in the save to test them, and the mockup's anchor/compressor models differ from the plugin's).
- Verified in game (24 Dec, Fish Trawler): F and X at the unit open it, K toggles, X button and Esc close, Back, title-bar
  drag, every crane button drives its lever (extend/retract, lower/raise, expand, raise also closes the net, reel in,
  release pulses E off/on because fishing.hpp releases on the switch-ON edge). Cursor visible and kept in the window
  (`SetInputMode_UIOnlyEx` InMouseLockMode=LockAlways: it left for the next monitor), camera no longer turns while open
  (`SetIgnoreLookInput`). Game cursor hidden again after closing.
- Known: Esc also opens the game's own menu (the game takes Esc in UI-only mode); UMG HUD (minimap, quest line,
  crosshair) draws ON TOP of an AHUD canvas, so the panel opens centred, away from them. On the host,
  `ServerSetDoorControl` does not move our levers (the 0.7.21 ValidateDoorAccess passes on distance, cause unknown); the
  authority sets the lever directly (logged only). Clients still depend on that RPC: test with two clients.
- **Proven in game 24 Dec 18:22** (probe, no crash): site built (139 pieces, 11 lights), wrong plate resets, right order
  opens both doors, both treasures spawned with destination `Mod03F7C2_C`. Untested: climbing with the winch, carrying
  the treasure to Dasa, multiplayer.
- **A spawned StaticMeshActor gets its mesh, material and Movable BEFORE FinishSpawningActor.** Set after it, the component
  kept its empty mesh's bounds (a point at its centre) and whole wall blocks were culled whenever that point was hidden:
  holes in walls, a room invisible through a door, view by view. fishing.hpp/climb_winch.hpp set them after (small meshes,
  not noticed there).

### Mangalia crowd round 3: walkers get back up after a ragdoll (24 Dec 2026, out_crowd3, untested in game)

- `mang_crowd.hpp` `getUp` / `upTick`: once the pelvis has moved < 25 cm/s for `[Crowd] StillSeconds` (1) after
  `GetUpSeconds` (4; `HardDownSeconds` 14 above `HardKmh` 50; +0-40 % each), the mesh stops simulating, is re-attached to
  the capsule (K2_AttachToComponent, SnapToTarget) with its MeshZ/MeshYaw relative transform, the actor goes to the pelvis
  (z = pelvis + 80 cm), facing pelvis -> head, plays `GetUpAnim` (vanilla `Knockdown`, 2.13 s: the snowball buff's fall and
  rise, which part is the rise is UNCHECKED, hence `GetUpFrom` 0.9 s / `GetUpTime` 1.3 s; `none` = straight to Idle), stands
  in Idle `DazedSeconds` (1.5, x2 after a hard hit), walks straight to the nearest non-kerb walk node within 40 m, then
  pickEdge as usual. `MaxDownSeconds` (30): gets up even if still twitching. No node within 40 m: despawned when out of
  view (60 s last resort). Ragdoll collision rules unchanged (WorldStatic only). Logs: "gets up after N s".
- Ragdoll logs (24 Dec 21:00) show the capsule stays at the hit spot while the pelvis lands 6-32 m away: the actor must be
  moved to the pelvis, never the other way.
- EMS job idea (design only): ambulance passengers are native -- `UMTAICharacterSystem.AmbulancePassengers` (count from
  `MTAICharacterSpawnConfig.NumAmbulancePassengers`), each an AMTCharacter whose `MTPassengerComponent.Net_PassengerType`
  = Ambulance, destination an `AmbulanceDropOff` POI, payment `EMoneyTransactionType::AmbulancePassenger`. No
  BlueprintCallable spawn exists. Feasible route (authority only): on a hit above HardKmh take one of the system's own
  AmbulancePassengers (reflected array), teleport it to the body and rewrite Net_StartLocation / Net_Distance /
  Net_Payment, then end our walker. Spawning a fresh MTAICharacter with a hand-filled component is riskier (marker,
  interaction mesh and dialogue are set up by the native spawn path).

### Mangalia crowd round 4: no walker stands for good (25 Dec 2026, out_combined, untested in game)
- Causes found: a player standing ON the walk line (|lane + side| <= 75 cm leaves no room past them) stopped walkers for good and
  queued every walker behind them (they follow at the speed of the one ahead: 0); two walkers that saw each other ahead with no room
  did the same; a parked car within 8 m of a zebra held it closed until the 45 s give-up; 285 lone nodes and ~370 tiny islands of the
  walk graph were spawnable (a walker paced a few metres or vanished).
- Fixes: `turnBack` after 8-14 s standing in the walking state (same spot, the other way); only a MOVING car (> 0.5 m/s) closes a
  zebra within 8 m; unsignalled kerbs give up after 30 s (lights 45 s); walk_graph.py marks islands under STRAY_MIN 30 nodes kind
  bit 8, never spawned on (gatherNear, nearestNode `kind & 9`), self-test asserts it.
- `dc_work/metropolis/pedestrians_lights/crowd_sim.py [bin] [--old] [--seed= --nw= --area=]`: Python port of the walker logic on the
  real graph; asserts no standstill over 60 s and none over 30 s outside a kerb wait or pause. --old reproduces 1,190 s standstills.

## Tug2: radar fade, helm view, powered-hull yaw/trim, gentler displaced wakes (24 Dec 2026, out_tug2, untested in game)

- **Radar ping rule (sub_dash.hpp `ping`)**: time since the sweep passed = behind / 360 x SweepSeconds; brightness
  (1 - t / (0.75 x SweepSeconds))^1.5 -- 1 at the pass, 0.54 a quarter on, 0.19 at half a turn, 0 at three quarters (the
  user's rule: seen in quarters 1-2, gone at 3). Dots and hull outlines both. exp(-behind/150) lit everything.
- **The tug's helm camera was too high and close**: CockpitCamera 182,-68.5,541.7 (88 cm over the seat) put the gauges
  (SM_Tugboat_Dash sockets Niddle_*, world ~241,-51,491) 39 deg under the eye, outside the 103 deg FOV; only the radar pod's
  top showed. Now 170,-68.5,526 (Kuda's own seat/camera ratio): gauges 25 deg down. QX_BoatRadar turned yaw +25 toward the
  driver (component rot about the pod's panel point, 1 cm out along the dash face normal); radar_points.json `comp_loc`/`yaw`,
  add_boat_radar.py emits them. Tug entry `_tug2_24dec` in vehicles_boats.json (+ _0721). Needs a boats build.
- **Utility slots on the tug are inside the crew room** (cabinet_walls.py on a fresh hull dump, 24 Dec: back gaps 0.6 cm,
  walls at |y| 341). The "attachments outside the hull" report was not reproduced: the 21:09 AttachmentTweaks log shows a
  vehicle with 2 attachments spanning y +-850 (hull +-694) -- most likely the 2.5x Big Trawler Net Crane, which
  fish_items.py also offers the tug (BIG regex). Ask the user which attachment before changing anything.
- **Powered hull (boats.cpp sail)**: the push went in at the stern box point on the centre line, below the mass centre,
  x engK -- with a 13,098 hp engine (thrust x5) the bow rose 9-12 deg, and on a heeled hull the low point swung sideways and
  the push yawed the boat. Now the thrust point is put in line with the mass centre along the hull's right (no yaw/roll from
  thrust), and only push / engK (the factory engine's share) acts at the stern; the rest at the mass centre. The wave drift's
  share of the hull drag (drag x the water's speed) is applied at the mass centre too (mid was 24 cm fore of it on the tug),
  so drift never yaws a hull. Rudder wash x sqrt(engK). AirPitch/`launching` never applied to the tug (2 x h.e.x >= 25 m).
  The tug in that log had calm water (drift 0.0 cm/s), so the pull came from the thrust, not the drift.
- **Displaced wake height (wakeHeight, CRISP_WAKE17 branch)**: amp = Q.w x clamp(0.02 len, 6, 60) cm (was 0.03, 8, 90)
  x (Fr > 0.6 ? max(0.35, 0.6 / Fr) : 1) -- a planing hull leaves less. Until Crisp Sky is recooked the drawn water is higher
  than the physics; the material change: in crisp_water_assets.py's WAKE17 block, the amp replacement becomes
  `float fr0 = spd / sqrt(980.0 * len); float amp = cQ.w * clamp(0.02 * len, 6.0, 60.0) * (fr0 > 0.6 ? max(0.35, 0.6 / fr0) : 1.0) * f * f / sqrt(1.0 + max(bt, 0.0) / len) * ramp * lerp(Bow, 1.0, saturate(s / len));`

## Net crane and deck panel, crane2 round 2 (24 Dec 2026 evening; plugin in mt_loader/out_crane2, untested in game)

Details: dc_work/fishing/FISHING_DESIGN.md section 26.
- **Esc belongs to the open panel.** deck_ui.hpp subclasses the game window's WndProc while the panel is open (`escHook`) and
  drops WM_KEYDOWN/WM_KEYUP/WM_CHAR for Esc. The game reads keys from window messages, while GetAsyncKeyState (which closes
  the panel) still sees the key. The subclass is removed on close if it is still the outermost one.
- **On the host the panel sets levers directly** (Net_DoorProgress + Net_CurrentSlide). ServerSetDoorControl never moved
  our levers on a host, so every press used to wait 1.2 s for the checkPending fallback ("retract feels unresponsive").
  Clients still go through the RPC and its 30 m rule.
- **Header name**: the vehicle row's VehicleName (the row found by VehicleClass in the Vehicles composite, boats.cpp's
  table helpers, converted with Conv_TextToString). A player's own garage name is not on the vehicle actor (it lives in
  player data, FMTPlayerDataVehicle.VehicleName), so it is not shown.
- Panel bars have no knob (read-only status, not sliders). Release needs only the net home. Reel in works whenever anything
  is out.
- **Never draw a long plugin rope with a CableComponent**: its bounds come from its particles, so it is culled from some
  angles and trails its ends. Use the wire mesh stretched between two points each frame (fishing.hpp `lineSpan`).
  anchor.hpp still uses `addCable`, which now sets SolverIterations 6 before registration.
- `deck_probe.py` was not run this round (the user was playing).

## Boat bays that never shipped; Agigea pumps, shops, repair dock (24 Dec 2026, markers3)

- **Why none of the user's new boat bays existed:** the 16:39 boats build ran `kit_cars.py bays` on the new export, which died on
  `assert pick, "bay ContainerShip: no MainGrid level 1-5 cell holds it"`; `| tail -1` in build_boats_0721.sh hid it and the
  script packed on, so the 13:30 cells (old Dasa spots) shipped. Open-sea ship spots (the user's freighter, tanker, grain carrier)
  lie in no MainGrid L1-5 cell. Fixed: `_bay_cells` skips them, `bays()` writes them to **`boat_bays_main.json`** (world coords),
  which **import_meshes reads beside dealership_modifications.json** -> MTDealerVehicleSpawnPoints in Jeju_World's persistent
  level at the next island build. `dc_work/update_1222/patch_bays_main.py` puts them into the already built Arini_P map (refuses
  twice) for a `--only-pack`. bays() also deletes BoaterTown_P cells no bay uses any more (they kept shipping old bays), and the
  build stops if the bays step fails (log dc_work/build_boats_bays.log). build_boats.sh (the old script) still has `| tail -1`.
- `editor_bays()` keys ONE bay per vehicle by label `BoatBay_<new_id>`; a vehicle needs a HAND_BAYS entry to get one at all.
  GrainCarrier (C0706) is back in HAND_BAYS (user, 24 Dec). Persistent-level boat dealers are new: untested in game.
- **Mangalia_Port:** the 10 stacked pumps/chargers (GasStation_Quay3-5, _Ferry2-3, EVCharger_3-5, _Ferry2-3) are deliberate (the
  user: every vehicle type gets one). Never "clean" them. Restored from handedit_backup/Mangalia_Port.umap.bak_2026-12-24_pumps
  (it differed from the deleted state by exactly those 10). The Dive + Boat shop now stand on the right of the dock's entrance
  road (Shops/DiveShop_Agigea, Shops/BoatShop_Agigea; markers3/w_agigea_shops.py), floor 5.17 m over the sea, no base.
- **Repair dock proposal** (not imported): dc_work/metropolis/repair_dock/repair_dock_preview.py -> Downloads/BT_repairdock_*.png.
  Floating dry dock east of the Agigea quay, axis out to sea; G6 would move to local (u -125, v -2278) = world (-2339618, -1511540).

## Dive suits round 3: fin kick on the right bones, head lamps, slower swim (24 Dec 2026, out_suits3, untested in game)

- **A cooked AnimSequence addresses bones by SKELETON INDEX, not name.** The fin kick loaded and played (log 21:17:21) but had
  been keyed on the suits' stand-in `/Game/Characters/Models/Skeletons/SK_MTCharacter` (50 bones from the suit FBX, neck/head/jaw
  at 5-9 where the game has the left arm). Any anim for the game's skeleton must be keyed on a skeleton in the GAME's order:
  `dc_work/suits/anim/w_finkick_skel.py` builds `/Game/DC/BoaterTown/SuitsAnimSkel/SK_MTCharacter` from MoreTuning's
  `D:/MT/SwimCook/gltf/stage63.gltf` (first 63 game bones, depth-first = game order, asserted); `w_import_finkick.py` takes
  `FK_SKEL` = that path. The folder is as long as `/Game/Characters/Models/Skeletons`, so `suits.py patch_finkick` (in `--stage`,
  or alone `--stage-anim`) byte-renames the cooked anim's skeleton import to the game's (the loader ignores name hashes).
  The suit MESHES are fine on the 50-bone stand-in: a mesh maps to its skeleton by name at run time.
  Chain: w_finkick_skel.py -> `ue_worker "FK_SKEL='/Game/DC/BoaterTown/SuitsAnimSkel/SK_MTCharacter'; exec(open(...w_import_finkick.py).read())"`
  -> `cook_dirs.py .../Anim/A_BT_FinKick .../Anim/AM_BT_FinKick` -> `suits.py --stage-anim` -> pack. The AnimBP (0.7.21) has the
  DefaultSlot on top of its main state machine (the one with BS_Swimming), so a DefaultSlot montage does replace the swim pose.
  suits.hpp logs Montage_Play's length ("= DID NOT START" if 0) and how often the game stopped it.
- **Head lamp** (suits.hpp `headLamp`): one SpotLight on the mesh's `head` bone, no shadows, 4000 cd / 30 m / 30 deg
  (`[Lamp]` in suits.ini). Scuba/TechDiver/Rebreather: on by itself once the head is 0.5 m under the flat sea (off above 0.1 m);
  Explorer: key only; Wetsuit/Freediver: none (`[Tier] HeadLamp` 0/1/2). Alt+L flips it until the next under/over change.
  Head bone frame (vanilla rest): +Z forward, +Y down. Local per machine.
- **Swim speeds** were 1.25-1.6x (a Rebreather swimmer logged 4.8 m/s). Now 1.05 (wetsuit), 1.15 (freediver), 1.1 (tank suits),
  vertical per vertical_sim.py (dive 123-159 cm/s vs vanilla 116). The installed `plugins\suits.ini` OVERRIDES the code defaults:
  ship `out_suits3/plugins/suits.ini` with the DLL.
- Technical Diver vs Rebreather Diver differ only in air (x150 vs x400) and price (60k vs 180k); both drain faster with depth.
- **Round b, same evening:** the net v2 (mouth frame) is cooked and staged in BoaterTown_P. The panel has a tow-depth row
  with presets on two new levers per crane (BTNET<slot>_P/_Q), with limits from the floor and the rope, and drag rises with depth.
  The new sprite set is in `dc_work/deck_ui_design/sprites_crane2`; it must replace `plugins\deck_ui\` together with this
  DLL (the DLL draws row 4 from the new layout). Any component a plugin adds at run time needs SetCullDistance(0) as well
  as SetBoundsScale, or Jeju's cull volume can hide it at ~10 m.
- **Radar antennas had collision on every boat** (user, 24 Dec night: players bumped into the spinning radar). The build ops
  set only `BodyInstance.CollisionProfileName=NoCollision`, which the cooked game does not apply: the built tug's QX_Radar
  read CollisionEnabled unset (= QueryAndPhysics), ObjectType Vehicle, the CargoSpace sample's block responses. Rule: a
  mesh component meant to have no collision needs `set-collision --export X_GEN_VARIABLE --enabled NoCollision --profile
  NoCollision` (as HullInner). boats_with_mounts.py `no_collision_radars` now appends that for every vehicle-mesh-component
  whose name or mesh says radar/antenna/mast (QX_Radar on 12 boats, QX_BoatRadar screens, the fishing boat's and sub's
  masts); vehicles_boats_0721.json patched to match. Any other component relying on the profile name alone has the same bug.

## Big-ship windows and black bow triangles: the anchor-r2 FBX round trip (24 Dec 2026, shipwin, cooked, not yet staged)

- **Missing / half windows:** `SM_ContainerShip_Hull` and `HullSolid` (container ship; oil tanker, grain and ore carriers)
  had 22 DOUBLE-SIDED wheelhouse windows (two faces per pane, opposite winding). The anchor-r2 round trip (UE FBX export ->
  Blender -> re-import) kept only one face of each: UE's export welds both sides onto the same control points and Blender's
  FBX import drops a face whose vertices another face already uses, keeping the inner or the outer side at random. About
  half the top windows then faced inward: invisible from outside, the dark inner shell showing through as black panes (aft
  of the bridge especially). Rule: **never round-trip a mesh with coincident faces through Blender**; check faces per slot
  against the original (a centroid Counter, not a set). `dc_work/ships_1224/restore_window_backfaces.py` (twins from
  `window_backfaces.json`, the UE-cm centroids) put them back; window faces now match the pre-update mesh exactly.
- **Black triangles at the bow:** the HullInner shells (21 Dec, the hull facing inward) still carried the two modelled
  anchors the hulls lost on 24 Dec. Inside out, they drew as black anchors on the bow flanks. Stripped with
  `strip_anchors.py`; inner vs hull now match triangle for triangle. Any hull geometry change must regenerate its
  `HullInner` too.
- Fix: `dc_work/ships_1224/w_shipwin_fix.py` (ue_worker; reimport_keep + LOD build settings kept + w_fix_hull_slots check +
  inner re-import). The hulls' stored bounds were stale (+5 cm x, +17 cm z over the geometry): RK_BB = the geometry box.
  Backups: `dc_work/ships_1224/backup_2026-12-24_shipwin/`. Evidence: `render_shipwin.py` (Workbench from the assets' own
  LOD0 dumps, back faces culled) -> Downloads `BT_shipwin_*_before_after.png`.
- Not changed, noted: the hulls' cooked distance field is half the pre-update resolution (mip0 37^3 bricks vs 73^3, ubulk
  12 MB vs 55 MB). Same build settings (two-sided, scale 2); the pre-update cook ran with r.DistanceFields.MaxPerMeshResolution
  512 from somewhere (no ini here sets it; the default 256 gives 37). Only distant DF shadows use it.
- Coasters / ferry / trawler were not round-tripped (only their Chrome slot material changed) and are not affected.
- **Round 3 (24 Dec night):** crane meshes without hoses are cooked and staged. Release drops hand-load sacks onto the deck.
  Net depth is a -/+ control: lever flips, counted by the authority and published in Net_LightColor.B. The panel puts the
  steps in order under Full deploy / Full retract. New sprites are in `dc_work/deck_ui_design/sprites_crane2` (they replace
  `plugins\deck_ui\`, matched to this DLL).
- **A cargo spawner made at run time never spawned** (fishing 21 Dec + 24 Dec, swallow r8): the game spawns from
  MTDeliverySystem.CargoSpawners. fishing.hpp now appends the spawner to that list in place, untested. A cargo with no
  Net_DestinationActor shows its row at 0,0 and pays 0. MTCargo.Net_Payment is an FMTShadowedInt64 {BaseValue,
  ShadowedValue} whose encoding is unknown: do not write it raw.
- **Round 4:** the deck panel opens with F only (at the unit, or within 4.5 m of an attachment for its page); Esc and X close.
  The overview hull is drawn from the row's hull box at the ship's own proportions. The sprites in
  `dc_work/deck_ui_design/sprites_crane2` were regenerated for it (the base page has no hull, footer "Esc / X"). Never run
  the deck probe on the user's world: they do not want their save changed or restored.

## Mangalia Airport (24-25 Dec 2026, installed for the next full build; untested in game)

`dc_work/metropolis/airport/airport.py` (one script, all asserted) -> `airport_layout.json`, `airport_mesh.npz` (platform),
`airport_terminal.npz` (terminal), `airport_bays.json`, `stage/mp_MangaliaAirport_00000.jsonl`; `airport_blender.py` ->
`fbx/airport/SM_MP_Airport(Terminal).fbx` + `Downloads/night_airport2_*.png`; `w_import_airport.py` (ue_worker) ->
`/Game/DC/Metropolis/Airport/`; `cook_dirs.py /Game/DC/Metropolis/Airport`; `stage_install.py` ships it.
- **Size (user, 25 Dec, after a 1.6 km / 53 ha first design was "massive"):** sized for the planes we add with room to
  grow, nothing more. Runway 1,100 x 30 m (13/31, 30 m overruns): the airliner lifts off in ~300 m, so x3.5 covers an
  aborted take-off / long landing and a heavier type later. 2 m beside each runway edge holds only the 0.5 m runway lights
  (the 33 m span overhangs 1.5 m). One taxiway, a 4-stand apron (stands 45 m apart), one hangar, a 40-car park, tower,
  fuel. 12.4 ha, hugging the coast in the bay just north of the east tip (causeway 45 m).
- **Round 3 layout (user, 25 Dec):** TWO connectors (v 365, 820) and between them, on the airport side, a parallel taxi
  lane (u 3830) giving access to the 4 gate stands, the aircraft DEALER PARK (3 for-sale bays, yellow-boxed, same nose line;
  coordinates only until aircraft ship) and 2 hangars whose doors (open ends) face the lane, each with a vanilla Garage
  repair zone inside. 2 helipads (28 m, ring + H) on the landside north of the loop. Fuel/EV past the hangars. 18.6 ha.
  `solid()` snaps revetment offset points onto the true mitred offset ring: a collinear ring vertex within REV_RUN of a
  reflex corner otherwise offsets past the corner and the ring crosses itself. All coordinates: airport_bays.json.
- **Round 4 (user, 25 Dec):** one left-to-right flow along v (left = threshold 13, the NW end): connector A (DEPARTURE,
  at threshold 13) - 2 hangars (doors to the lane, repair zone inside) - dealer park (3 bays) - 4 gates at the terminal -
  4 helipads + the tower - connector B (ARRIVAL exit). The taxi lane is one-way toward A (arrows). Mirror = flip the v
  order of the facilities and swap CONNECT_V. Airside is FENCED: vanilla SM_fence_105 (4 m) panels 1.5 m inside its edge,
  SM_fence_103a (1 m) across the runway ends (under the approach), broken only by the terminal and a service gate at the
  road's end (Service_Gate spline onto the apron, a dead end: road_nav U-turn). Fence panels are persistent SMA rows:
  SM_fence_105 is a NUMBERED name (FName number), never put it in a foliage shard.
- **Lights:** RunwayLight BPs every 30 m; `SM_MP_AirportLights` (generated lenses + approach posts in the sea, no
  collision) on `M_MP_AirportLights` (`w_airport_lights_mat.py`: emissive = vertex colour x LightGain; vertex alpha < 1 =
  the lens's phase in a 1.6 s sequenced flash, approach bars sweep toward each threshold, runway-side lights in the
  departure direction); blue taxi-lane / connector edge lights; 13 LampFlood, 10 LampWall in the terminal.
- **Roleplay seats** are vanilla sittable benches (bp_registry SeatRow = Seats_01, 6 MTSeats, sitters face +Y): gate
  lounges, gate agents, check-in agents, the security post, 3 operations consoles (a walled room at the terminal's north
  end, consoles facing the apron), ground crew under a shelter by the hangars. The tower cab (vanilla mesh, interior
  unknown) is a marked position only. All listed in airport_bays.json "roleplay_seats".
- **Greenery + landside light (25 Dec):** `airport/airport_green.py` -> `stage/mpfol_mangalia_airportgreen.jsonl` (in
  stage_install FILES): greenery_shard's rules and Arini's NatureGreen set on the platform's landside, the causeway verges
  and the Mangalia coast within 250 m of the causeway; never inside the fence (+4 m) or the runway's approach corridors
  (300 m x 1.5 km), 3 m from every placed thing; plants on the platform stand at TOP, not on the terrain under it. Every
  landside light is a LampFlood aimed at its road / the forecourt / the bus bay (user: "spotlights, not the straight
  things"); no LampStreet at the airport.
- **Round 5 (user walked v4 in game, 25 Dec ~02:50):** the fence panel's pivot is the START of its 4 m run along local
  -Y (it was placed at the end: every run lost 4 m and overshot its corner -- "missing fence sections"); no EV chargers
  (no electric aircraft), one GasStation beside each stand (6 m past the wingtip, refuel while boarding); no grass on the
  platform (it "shape-shifted"; trees/bushes stay); no SM_Airport_Sign_01 (it is Jeju's "Welcome to Jeju" board); the
  tower moved deep inside the fence (past connector B, asserted > 15 m from the fence). Terminal: glass panes in every
  window (a second material slot "Glass" -> vanilla /Game/AssetsvilleTown2/Materials/MI_GlassBasic), a raised central
  hall with a clerestory, a landside canopy over the drop-off / bus bay, gate canopies, vanilla belts / planters / bins /
  vending machines, ceiling light panels (lights mesh, steady warm). `terminal_mesh()` asserts no two boxes overlap.
- **Mesh dumps of the editor project can re-save StarterContent:** two ue_worker runs on 25 Dec ~01:30 also wrote ~265
  StarterContent packages incl. 3 StarterContent .umaps (something left them dirty on load); later runs wrote only their
  own 3 packages.
- **Terminal = a generated mesh with a walkable interior** (`terminal_boxes()`, every part its own closed box, none
  overlapping on a visible plane): 165 x 28 x 7 m, landside wall with 3 entrance doors and window bays, a hall with
  check-in desks, a 3.2 m partition with a security gap (2 vanilla SM_Security_01), the gate lounge with vanilla SM_Seats_01
  rows and a desk per gate, airside wall with a 4 m GATE DOOR opposite each stand. Windows are open bays (no glass).
  `check_walkable()` asserts hall -> lounge connectivity. On M_MP_Surface (plain-colour kinds). No interior lights.
- **Gate boarding points:** `BusStop_Mangalia_Airport_Gate_1..4`, shelters 1.6 m outside each gate door, open side to the
  stand; clone_bp_actors' Mangalia rule moves each stopping box 3.75 m out (onto the stand, by the aircraft's tail).
  Coordinates per stand in airport_bays.json. The landside stop `BusStop_Mangalia_Airport` + bus route `Mangalia_Airport`.
- **The sea there is flat already:** the wave bake's calm zone reaches ~1.5 km off Mangalia; lift 0.00 over the platform.
- **Really connected:** the old Navodari spur's junction on the ring, (3432.34, 455.0), still existed and its corridor
  to the coast was clear. `airport.py --patch` appended to layout.json a 2+2 arterial piece (kind "spur": the dead-end
  gate's exemption) to u 3605; roads_export.py appends the airport's splines (causeway starts at that end to the cm):
  ring junction 4-way, causeway -> landside 4-way, forecourt T. MTMI_AIRPORT=0 drops them (roads_export, map_paint).
- **drape.conform keeps the terrain under the whole platform** (`airport.conform_keep()`): flattened to city level the
  shore would sit 4.5 cm under the top. Surface tiles 14_05/14_06/15_06 and terrain tiles 14_06/15_05/15_06 changed with
  the road piece (15_06's furn row: airport.py `surface_rows()`).
- **Placed vanilla:** PolygonMilitary SM_Bld_Hangar_01 (arched, open both Y ends, opening 19 x 6.5 m: small aircraft only),
  SM_Bld_ControlTower_01 + _Glass_01 (same pivot), SM_Airport_Sign_01, DP `Mangalia_Airport_Cargo` (warehouse template:
  AirlineMealPallet/Fuel/BoxPallete_01 in, SmallBox out), GasStation + EVCharger + Garage on the apron, LampFlood,
  LampStreet, 3 ParkingSmall, `RunwayLight` x58 (bp_registry key: Jeju's own RunwayLight_01, MTBreakable with an emissive
  lens, source SM_Prop_Runway_Light_108 in cell EHCNX7CH0X3LWAKIVC31SQUZX). clone_bp_actors' MANGALIA_BOX includes the
  airport's revetment ring (no shadow cells).
- **Aircraft bays** are coordinates only (stands at u 3792, nose +u = world yaw -45): aircraft ship next update.
- **No district level:** the airport ships from its shard (label `MangaliaAirport`, skipped once a level carries
  `MangaliaAirport_*` actors).
- **Mesh dumps:** `airport/w_dump_military.py` (ue_worker, UE_PROJECT = the `sunete` project, the only one holding
  PolygonMilitary sources) and `w_dump_city.py` (MTMapAddon), read-only -> airport/geom/*.json; `geom_sheet.py` renders a
  mesh's four sides. `ProceduralMeshLibrary.get_section_from_static_mesh` works in a commandlet.
- **Jeju's airport (vanilla), for flights later:** at about (-780, -1390) m game (cells 5KGA7XDVG0TQGD2TN25723HZX and
  neighbours): runway of /Game/Road/SM_Airstrip_0N road meshes (10.75 m wide!) + SM_AirstripLine/Number_13/31,
  RunwayLight_01 breakables, ControlTower_02A/B BPs, a terminal of PolygonShops modular walls with SM_Belt_*/
  SM_Security_01/Seats, bus stops JejuAirport1F/1F2/3F. No delivery point takes AirlineMealPallet there (Gu-Jwa Food
  Factory sends it to Store/Warehouse). Passenger flights could reuse the bus-job system: a bus route between a stop on
  each apron (e.g. `BusStop_Mangalia_Airport_Apron` and a new stop on Jeju's apron, both clones of BusStop_03 with the
  stopping box on the stand) driven by an aircraft that carries an MTBusComponent + passenger seats; residents already
  pick world-wide destinations, so an air route that reaches JejuAirport3F gives them a transfer. Unproven: whether
  MTBusComponent works on a non-bus vehicle class. A cargo DP at Jeju's terminal = a persistent-level DP clone.

## Aircraft lab: planes, the Mi-8 and the flight plugin (24-25 Dec 2026 night, lab only)

`dc_work/aircraft/LAB.md` is the guide (build chain, install, controls, harness). Facts a future session needs:
- **Lab pak, own DLL.** `AircraftLab_1_P.pak` (patch index 1) + `mt_plugin_AircraftLab.dll` (`mt_loader/plugins/heli.hpp`, one header:
  helicopter, plane, wind, water, HUD, probe). Rows `C0730_Cessna`, `C0731_Airliner`, `C0732_HeliLab` in `Vehicles_Biceps` (listed by the
  DTF composite, shipped by no installed pak) -- lab only; a release needs a registered aircraft table.
- **Never run `build_vehicles.py` bare.** It has no argument parsing (`--help` runs it) and writes the island's `Arini_P` staging (it did,
  24 Dec 22:46: tables rewritten, Crany dropped). Lab builds: `MTMI_MOD_NAME=dc_work/aircraft/AircraftLab_1_P ... --config vehicles_air.json`.
- **A vehicle wheel with `StaticMesh=None` never touches the ground.** The physics wheel's size comes from its mesh (a 1 m circle) x the
  component scale; with no mesh the body rests on its collision hull and the engine revs freely. Keep the base's wheel mesh hidden
  (`bHiddenInGame`) and set `RelativeScale3D` = wheel diameter in m, centre z = radius. Boater Town's Mi-8 still has the bad wheels; the lab
  pak overrides its blueprint.
- **`DifferentialComponentName=None` LOCKS a wheel** (0.45 g of thrust crept at 1 km/h). Plane mains stay driven.
- **Body collision must not reach the gear.** Convex decomposition of a whole aircraft body hugged the tyres/pods/tail, so it sat on its
  hull. `prep_export.py` writes hand-shaped UCX boxes (fuselage, wing, tail; never below the belly), imported with `one_convex_hull_per_ucx`.
- **Centre of mass:** `PrimitiveComponent.SetCenterOfMass(offset)` at runtime (heli.hpp `setCom`, `[Cessna] CenterOfMassX` etc.) puts it just
  ahead of the main gear; the hull's own was behind it (airliner 102 cm vs mains 475).
- **Engine start from a plugin:** `MTEngineComponent.SetStarterOn(true)` did nothing; the harness holds the real E key ~3 s.
- **A long vehicle teleport (K2_SetActorLocationAndRotation, 12 km) threw the driver out and froze the vehicle** ("not simulating").
- Mi-8 proven in game: dealer bay -> ENTER+ServerRent seats the player, E, take-off, 55 m hover, 90 km/h forward, yaw, descent, landing,
  and on calm sea water: lands, floats ("ON THE WATER"), takes off again (heli.hpp `buoyancy`, flat sea -22374).
- Jeju runway lights (vanilla `RunwayLight_01`): "Military Base" R1 centre (-52868, -57407) z -15495 along X 315 m, cluttered with parked
  military planes/crates; "Jeju Airport" R2 group (-92275, -145336) z -21895 yaw -30.2 is an apron next to a fence. Neither is a clean
  runway; the Mangalia airport (1,600 x 30 m, stands in `dc_work/metropolis/airport/airport_bays.json`) is the real home. Vanilla has no
  cell there, so its bays must be island-build `Dealership_<key>` placeholders -- and the island build resolves C0730/C0731 only while the
  lab pak (their table) is installed.

- **air2 (25 Dec, the user's review; `mt_loader/out_air2`, untested in game; plan `dc_work/aircraft/PLAN_1225.md`).** Keys:
  plane Shift/Ctrl throttle (an engine model with spool-up/run-down drives thrust, prop and the game's own `MTVehicle.Throttle`),
  W/S elevator, A/D ailerons, N/K rudder, Space brakes, ; flaps, ' gear, F1 panel; helicopter Shift/Ctrl collective (lift force
  along the mast), W/S/A/D cyclic with no attitude limit, N/K tail rotor (air3: the only keys vanilla DefaultInput.ini binds
  nowhere; Z = Interact2/exit, C = camera, G = voice, V = gear down, Q/E taken). air4: Ctrl held at zero throttle/collective on the ground = slow reverse (8 km/h), never in the air.
  air5: yaw/rudder on [ ] (user), lagged rotor-authority-scaled heli rates, no debug on the HUD, instrument panel v2
  (dc_work/aircraft/dash/make_dash2.py + make_faces.py; the horizon is a live render target on slot AttFace). Plan: PLAN_1225.md. Gearbox held in neutral always.
  Those keys are swallowed from the game window while flying (deck_ui's WndProc recipe). Rotors turn on wall time from the HUD
  draw too (the tick queue missed frames = the "stutter"). Floating is per aircraft (`FloatVolume` m^3, Archimedes); 0 sinks.
  Every aircraft row carries the gameplay tag `Vehicle.Aircraft` (CB Radio aircraft range). The ship-to-be helicopter is our
  `dc_work/factory/aircraft/heli_medium.py`, not the pack Mi-8; look pass `dc_work/aircraft/look_r4.py` awaits approval.
## Perf A/B harness for 0.7.21, sun shadows and the night of 25 Dec 2026 (perf agent)

- **perf_run.py is stale on 0.7.21**: it waits for MTNet's leaderboard request (often never sent) and reads fps from
  `logs\Performance\` (the plugin is `PerformanceTown` since 18 Dec). Use `dc_work/perf/perf_ab.py <label> <pak|installed>
  [extra tour file]`: WorldProbe tour (pawn teleports, DWELL fps/maxdt), RAM/VRAM/GT samplers, screenshots, scaffold
  night.py's helpers. Safety, all learned the hard way tonight:
  - GAME_LOCK taken with O_EXCL and re-read 10 s later (other harnesses wrote over a held lock twice); only our own lock is
    ever removed.
  - saves: Worlds\0 + Characters copied aside, restored as an exact tree, verified by sha256.
  - CustomPak.ini: read only when it has both sections (it was EMPTY twice at a session end), written atomically (temp +
    os.replace, read back), and only the lines this session changed are undone (others add entries meanwhile). A launch
    aborts if any `IncompleteBootDisabled=True` line, a non-zero `[CustomPakBootSentinel] Count`, or BoaterTown disabled.
  - **0.7.21 disabled EVERY mod once** (`[CustomPakAccepted] Count=0`, 68 IncompleteBootDisabled lines) after the ini had
    been empty: a session then runs vanilla while looking fine. Check `res["mods_after"]` / the island content in shots.
  - pak swap restores the installed pak only if it is still the swapped one (someone may deploy meanwhile).
  Env: PERF_SPOTS, PERF_EXTRA (tour lines), PERF_DWELL, PERF_GTPROF=tag:s, PERF_EXTRA_DLLS, PERF_CVARS, PERF_SHADOW,
  PERF_SHIP, PERF_DONE, PERF_DISABLE_PAKS=CrispSky_P.pak (one session only).
- **mt_plugin_CvarProbe** (`mt_loader/plugins/cvar_probe.cpp`, `build_perf.bat` -> out_perf, test only): logs cvar values
  (`plugins\cvar_probe.txt`); shadow mode (`plugins\perf_shadow.txt`: SPOT/CVAR/SUN/COMPS lines) holds 16:00 and weather
  index 0 per shot (`ClientSetWeatherIndex`, the day runs 48x), shoots pitch -10/-35/-60, toggles cvars / live sun setters /
  `SUN PROP` raw writes, dumps every PrimitiveComponent's shadow bits + material blend/shading model; ship mode counts
  MTCargo per carrying actor and measures cargo ticks off / hidden.
- **Missing sun shadows far from the map centre = Crisp Sky** (proven 25 Dec, Dasa 17 km out, 16:00, weather 0, mods on):
  CrispSky_P on -> no character/roof shadows; disabled for one session -> crisp shadows. Jeju centre shadows either way.
  Not the ships (all parts CastShadow/bCastDynamicShadow=1, opaque default-lit), not the r4 sun values (written back live:
  no change; RayStartOffsetDepthScale reads 0.003 live), not CSM distance/cascades, PP materials, water, DF shadows.
  Live game values: CSM only (r.Shadow.Virtual.Enable 0), sun Movable, CSM 5000 cm x r.Shadow.DistanceScale 0.85,
  3 cascades, DF to 300 m, sg.ShadowQuality 2. Which Crisp component: see shadow10 result below.
- Ships: the user's loaded container ship (305 cargos) never loads from the save: boats' spawn-check detour logs
  `EstimatedBytes=59084>49152`; given to the boats owner. Persistent dealer boats load at map start (ore carrier seen).
- World slot: paths `%sSaveGames/Worlds/%d`, `Characters/%d.sav`; character slot = GameUserSettings `LastPlayredCharcterSlot`,
  the world index comes from code (path builder exe+0x5b6aeb0). No test slot yet.
- Variant builds: `dc_work/perf/sma_variant_build.py` (snapshot Arini_P, build --skip-pack --skip-build, modp into
  sma_ab/pak, mirror back). modp also leaves its pak as `D:\MTLiveMap\Arini_P.pak`. Other agents change inputs mid-night;
  `MTMI_SKIP_BUS_ROUTES=1` when bus_routes.json names an unexported stop.
- Numbers (23:08 install, 00:30, pawn view, 1920x1009, density 4.0): fps 51-71 (Mangalia 51-55, Arini 68-71, Jeju 58),
  GT 105-107% everywhere, private 14.2 GB peak, VRAM 8.1 GB. BoaterTown plugin's own cost ~0.5 ms/frame (sea tick 0.36,
  tick grid 0.07, fishing 0.04, crowd 0.04).

## Dive suits: animations, head lamp, refill (suits3, 24-25 Dec 2026)

- **A cooked AnimSequence addresses bones by SKELETON INDEX, not name.** The suits' stand-in
  `/Game/Characters/Models/Skeletons/SK_MTCharacter` (50 bones, from the suit FBX) is NOT in the game's bone order: fine for
  meshes (they map by name at run time), wrong for anims. Anims are keyed on `/Game/DC/BoaterTown/SuitsAnimSkel/SK_MTCharacter`
  (`dc_work/suits/anim/w_finkick_skel.py`, from `D:/MT/SwimCook/gltf/stage63.gltf` = the game's first 63 bones, order asserted).
  That path is as long as `/Game/Characters/Models/Skeletons`, so `suits.py patch_finkick` byte-renames the cooked import to
  the game's skeleton when staging (`--stage`, or `--stage-anim` for just the anims and the lamp).
- **Fin anims** (`finkick.py` -> keys.json; `w_import_finkick.py` with `FK_SKEL` / `FK_SEQ` / `FK_MONTAGE` via ue_worker):
  - `A/AM_BT_FinKick`: flutter kick plus an out-sweep arm stroke; the recovery arcs the hands out and forward.
  - `A/AM_BT_FinTread`: the game's own Swimming_Idle body, with small slow leg down-pushes.
  - suits.hpp plays the kick above 70 cm/s (stops below 30) at rate 0.7-1.0, otherwise the tread, in DefaultSlot.
  - The 0.7.21 AnimBP has DefaultSlot on top of its main state machine (the one with BS_Swimming).
- **Swim speeds** are 1.05x / 1.15x / 1.1x (wetsuit / freediver / tank suits; was 1.25-1.6x). Vertical speeds come from
  `vertical_sim.py`. The installed `plugins\suits.ini` OVERRIDES the code defaults: ship `out_suits3/plugins/suits.ini` with
  the DLL.
- **Head lamp** (Scuba / TechDiver / Rebreather: on automatically under 0.5 m; Explorer: key only; Alt+L flips it):
  - Model: `SM_BT_HeadLamp` (`dc_work/suits/headlamp.py` -> `w_import_headlamp.py`). A band ray-cast onto the skull with
    both ends inside a mount block, built in the character MESH's space.
  - Attachment: suits.hpp adds it to the `head` bone with the head's inverse rest transform (quat (0.7071,0,0,0.7071),
    loc (0,156.911,0.484)). Lens slot 1 swaps between `M_BT_LampLensOn` and `M_BT_LampLensOff`.
  - Light: one SpotLight per character, head-local (0,-16.65,18.43). Shadows, volumetric scattering and volumetric shadow
    are all off, reach 25 m.
  - On 0.7.21, SetAttenuationRadius is on LocalLightComponent, not PointLightComponent.
- **Bone FNames from a plugin:** `api->name_index("head")` returns 0 for a bone that exists. The lookup is case-sensitive and
  the pool keeps the casing it met first. Read the name from the mesh instead: `GetBoneName(i)` over `GetNumBones`, compared
  in lower case (suits.hpp `headBone`).
- **Straps:** suit_models.py `skull_ray` / `skull_strap` / `ribbon` make flat straps hugging the skull. The skull is read at
  the strap's top, middle and bottom edge and the farthest point is taken. The mask strap leaves the skirt at both frame sides
  and runs round the back. PLASTIC and HOSE paint is plain matte.
- **Refill:** the game refills any breath in 5 s at the surface. Tank suits refill over `[Tier] RefillMinutes` instead
  (Scuba 3, TechDiver 6, Rebreather 12). The dive compressor (`BT_SuitsTopUpAir`) still fills them at once.

## Boat dealer bays, Agigea pumps, the rejected repair dock (24-25 Dec 2026, markers3)

- **Boat bay rule (user):** in plugins/coordinates.csv a ship is logged as a BACK point, then a FRONT point, then the noted line.
  Spawn = the hull's CENTRE (actor frame `boat.hull` x-range) on their midpoint, yaw back -> front, Z = sea (-22374) - waterline;
  a single point (or the two coasters' stern-line rule) keeps its bay. `dc_work/editor/markers3/bays_midpoint.py` prints old vs
  new, `--write` writes bays_mid.json + boat_bays_main.json; markers_1224/plan.py holds the note parsing.
- **Every Boater Town dealer bay is in Jeju_World's PERSISTENT level** (a rented boat vanished ~300 m out when its bay's streamed
  cell unloaded; owned boats were fine). `MTMI_MOD_NAME=BoaterTown_P python kit_cars.py bays` writes all bays (export positions,
  `BoatBay_<new_id>` arrows, one per vehicle, needs a HAND_BAYS entry) to `boat_bays_main.json`, which import_meshes reads beside
  dealership_modifications.json, and deletes every bay cell from BoaterTown_P/_Generated_. `KIT_BAYS_DRY=1` prints only. So bays
  ship only with a full island build after the bays step (`dc_work/update_1222/patch_bays_main.py` patches a built map once, and
  refuses a map already patched). Persistent dealer boats load at map start.
- Why the 24 Dec bays never shipped: the bays step crashed on open-sea spots (no MainGrid L1-5 cell) and `| tail -1` in
  build_boats_0721.sh hid it, so stale cells shipped. That script now stops on a failed bays step; build_boats.sh still pipes it.
- **Mangalia_Port pumps:** the stacked pumps/chargers (GasStation_Quay2/4/5 + EVCharger_2/4/5, the ferry stacks) are the user's,
  deliberate (every vehicle type gets one): never clean them. The only removals were GasStation_Quay3 + Mangalia_Agigea_EVCharger_3,
  which faced inward (yaw 180 off the row). Dive + Boat shop stand right of the dock's entrance road (Shops/*_Agigea).
- **Repair dock REJECTED in game** (no depth, higher than the quay, not joined, flat tiles, crude crane). It leaves Mangalia_Port
  (markers3/w_port_nodock.py); [G6] (staged mt_loader/out/plugins/boatertown_points.ini) and BoatPoint_G6 (testeziarna,
  markers3/w_g6_back.py) are back at world (-2349234.4, -1521829.5), yaw -135; `bash dc_work/editor/markers3/run_when_free.sh`
  runs both once the game is closed and dc_work/BUILD_LOCK is gone. SM_MP_RepairDock stays on disk, unreferenced. A future dock
  must use the quay's own kit: deck top = pontoon tops (5.05 m over the sea), SM_BT_Pontoon's material, joined edge to edge to the
  deck, SM_Env_PortEdge_01 wall courses with real thickness, bollards/fenders/ladders/stairs, vanilla cranes, no flat colour boxes.
- A level worker cannot run while the game is up (free commit fell to 6 GB loading even Mangalia_Port).

### Walk graph keeps out of placed buildings (25 Dec 2026, staged dc_work/metropolis/stage/mangalia_walk.bin)

- `walk_graph.py` takes footprints from the CURRENT level exports (`static_meshes_parts/smmang_*`) + `mp_MangaliaAirport_00000.jsonl`,
  never the old shard: every placed mesh whose cooked bounds (MTBPInjector dump-mesh-bounds) span 0.3-2.0 m over the paving is an
  oriented box; `_Terrain_`/`_Surf_` tiles excluded (their bounds span hills); GasStation / EVCharger / DiveShop / BoatShop
  placeholders get fixed boxes (`FOOT_PH`). Boxes within 3 m of a walk line become keep_clear obstacles; edges still through a
  box are cut. Before: 10 edges crossed the Agigea Dive/Fishing shops; after: none near any port shop, pump, charger or container.
- Airport: a 90-node loop 2 m inside the terminal forecourt paving (airport_layout.json), its own small network.
- Rerun after EVERY level export (~5 min), never while one is being written (a half-written smmang set gives almost no boxes).

## Tug2 rounds 2-7: radar collision, ship physics by size, cargo-ship load limit, streamed-out vehicles, prop spray, WakeCurve (25 Dec 2026, out_tug2)

- **A collision profile NAME alone does nothing in the cooked game.** Components with only
  `BodyInstance.CollisionProfileName=NoCollision` kept QueryAndPhysics (CollisionEnabled unset), ObjectType Vehicle and
  the CargoSpace sample's block responses -- the ships' spinning radars blocked walkers. Write CollisionEnabled itself:
  `set-collision --export X_GEN_VARIABLE --enabled NoCollision --profile NoCollision` (as HullInner).
  boats_with_mounts.py `no_collision_radars` appends that for every vehicle-mesh-component whose name or mesh says
  radar/antenna/mast, skipping classes starting `Sub_`. A mesh with no simple collision blocks nothing whatever the
  component says: SM_BTD_SubMast and SM_BTD_Radar are complex-as-simple now (cooked 25 Dec).
- **The sub's add-ons are solid on purpose** (`_tug2r3_sub_solid`): SubRudder/SubPlanes Pawn=Block (physics kept), the
  sub's BTDetails (mast) and QX_Radar QueryOnly blocking pawns/vehicles/cargo. Ships' spinning radars stay NoCollision.
- **sub_dash.hpp seenFrom**: the vehicle you sit in skips the facing test. It read the component-to-bounds direction as
  the face normal, and SM_Sub_Instruments' bulk lies forward of its origin, so the seated sub's gauges were dropped
  (dark, painted only now and then). The O2 bar sits inside the depth face (thick-line caps count: corners 218 of 246).
- **Wave response by hull size** (boats.cpp sail): size = max((L - 20 m) / 100 m, (log10 t - 2) / 2.3), 0..1 (tug 0.29,
  coasters ~0.5, 145 m ships 1; `[Boats.<class>] WaveSize`). Column surfaces bridged toward the hull mean (0.85 size) and
  toward the sea's 20 s mean (gain 1 - 0.75 size); swell plane flattened alike; tilt and heave damping x (1 + 2 size).
- **Displacement hulls (50 t+) with a stronger engine**: push x (1 + (installed/factory - 1) x `PowerUse` 0.25), drag over
  the stock top ~ (v/top)^(`PowerExp` - 1), 6 -- the x5 tug ~29 km/h, not 58. Push eased with `ThrottleLag`
  (0.3 + 3 size s). Side drag and rudder push act 70% of the way up to the mass centre's height (mild heel). Tug low-speed
  turning: `[Boats.Tugboat_DC_Kuda1] TurnInertia=2.5` if needed (not set; formula gives 4.9).
- **Contact clip** (`ContactAccel`, cm/s2): caps the per-tick gain in horizontal speed/yaw rate on 20 t+ hulls. Default
  OFF since 25 Dec (the user: "small bumps SHOULD shove ships").
- **Spawn check payload limit**: the check (0x5c818b0 on 1171) also sums 16 B per MTVehicleSpawnParams array element plus
  string sizes and refuses over 0xC000 (`cmp r8, 0xC000; jle`, +0xc12) -- "EstimatedBytes=62934>49152 ... Cargos=330", the
  loaded container ship gone on every reload. Its callers are only the server-side spawn RPC implementations
  (ServerSpawnVehicle 0x5cc81b0, ServerChangeVehicle(Delegated) via 0x5c4fde0, ServerSpawnDrivingModeVehicles 0x5cc6300,
  0x5cc7e30), so it judges a payload that already arrived: not a save or packet format. hookValidator raises it to 0x40000.
  A client's RPC over UE's 64 KB partial-bunch limit is still dropped by the net driver, as before. Confirmed in game.
  A dedicated server needs this plugin build, or it still refuses those ships.
- **A rented/test-driven dealer vehicle leaves the world with its dealer's cell**: the game spawns dealer vehicles into the
  bay's world-partition cell; driven out of that cell's range they get EndPlay reason 3 (RemovedFromWorld), the driver is
  put out and the rental ends (the 21 Nov "590 m test drive" is the same). Owned vehicles (persistent level) are not
  affected; the real fix is boat dealer bays in the persistent level. The streamed-out actor lives on ~45 s, so boats.cpp
  watches ReceiveEndPlay/BeginPlay for floated boats (`inWorld`): no dry boxes, sub cabin or water slots after EndPlay.
- **Propeller breaking the surface** (`propThrash`): in gear, pedal > 0.15, engine on, the screw sample 40 cm under to
  80 cm over the drawn sea: NS_WaterSpray_Point at the screw every 0.12 s and a type-2 foam ring every 0.5 s, near a player.
- **CRISP_WAKE18 / WakeCurve** (crisp_water_assets.py after the WAKE17 block, exported in cook_waveslab.sh): the lift's bow
  arm h = lerp(old, 0.5 beam sin(pi/2 sat(s / 0.35 len)), Crv) + max(bt, 0) spread; wr = lerp(clamp(0.05 len, 90, 600),
  clamp(0.08 len, 120, 600), Crv) x (1 + min(s / 2len, 3)); strength max(Q.w, 0.5 sat(Fr / 0.35)); amp clamp(0.02 len, 6,
  60) x (Fr > 0.6 ? max(0.35, 0.6 / Fr) : 1). boats.cpp wakeHeight follows when the name `WakeCurve` exists -- keep both
  identical. Cooked and folded into BoaterTown_P 25 Dec 02:41 (fold_water check OK).
- **Ship shadow report (code reading, 25 Dec)**: nothing of ours touches shadow/lighting/material flags on ship
  components; all hull slots are opaque default-lit. Untested lead: Dasa is ~17 km from the origin -- compare land beside
  the display before suspecting the ship.

### Net crane and deck panel: what holds after crane2 rounds 3-6 (24-25 Dec 2026)

Details: dc_work/fishing/FISHING_DESIGN.md section 26.
- **Panel keys:** F only. F at a Deck Control Unit (3.5 m) opens the whole panel; F within 4.5 m of one of our attachments
  opens that attachment's page. Esc and X close; there is no K. While the panel is open, the game window's Esc messages are
  swallowed by a WndProc subclass (deck_ui.hpp `escHook`), so Esc never opens the game menu.
- **Overview hull:** drawn by the plugin from the vehicle row's hull box (stern lo.x, bow hi.x, beam lo.y..hi.y; +X is the bow)
  at one scale, so the ship keeps its own length/beam ratio. Bow to the right, pointed over the front 30 %; attachments are
  placed on the same scale. The sprite base page has no hull.
- **Crane page:** Full deploy / Full retract, then one button per step in this order: Extend arm, Lower cage, Expand / Close net,
  Raise cage, Retract arm, Release catch. The full buttons throw every step lever at once, and fishing.hpp's gates run the
  steps in order. Status bars are read-only (no knob).
- **Net depth:** a -/+ 2 m control. Each FLIP of lever BTNET<slot>_P adds 2 m and each flip of _Q subtracts 2 m; the authority
  counts the flips and never writes those levers. The depth reaches clients in the boat-side switch's Net_LightColor.B
  (100 + m). Limits are applied silently: sea floor minus the net's height minus 3 m, and 2x the net's rope. Drag rises 5 %
  per metre of depth.
- **Levers on the host:** the panel writes Net_DoorProgress directly. ServerSetDoorControl never moves our levers on a host.
- **Release catch:** sacks go onto the DECK under the hook, traced down to the deck (over the hull box if the trace finds
  nothing, never inside the hull). One sack every 0.6 s, 1.8 m apart, kinematic for 0.4 s, then simulating. Each sack weighs
  150-600 kg (the row's weight range). The expand lever goes back off after a release.
- **Strapping:** the game straps only cargo that sits inside a vehicle cargo space ("Cargo must be loaded"); on the trawler
  that is the hold box.
- **Cargo spawners made at run time never spawned:** the game spawns from MTDeliverySystem.CargoSpawners. fishing.hpp appends
  its spawner to that array in place (spare capacity only) and removes it again before destroying the spawner (untested).
  A cargo with no Net_DestinationActor shows its row at 0,0 and pays 0. MTCargo.Net_Payment is an FMTShadowedInt64 whose
  encoding is unknown, so never write it raw.
- **Components added at run time to a vehicle ATTACHMENT actor never rendered** (cause unknown); StaticMeshActors made by
  fishing.hpp `meshActor` do render. The crane ropes are therefore separate line actors attached to the crane.
- **SetCullDistance(0) does nothing when LDMaxDrawDistance is already 0**, so Jeju's cull volume's CachedMaxDrawDistance
  stays (often 1000 cm). Write CachedMaxDrawDistance = 0 and toggle visibility (`neverCull`). This applies to plugin-made
  parts and to an attachment blueprint's own parts.
- **Crane scale:** read it from a crane part's world scale (GetComponentScale). Never compute it as actor scale x a guessed
  relative scale: that once gave x6.25 and a gap at the hook. The big crane's actor is never scaled.
- **Factory crane = shop crane:** the trawler must factory-fit `Attachment_BT_NetCrane` (the shop item, x2.5 by CraneScale),
  not ...NetCraneBig. The plugin's FactoryFit default is fixed. The vehicle row (vehicles_boats_0721.json part_values,
  Attachment0) still needs the same change, followed by a rebuild of the vehicle tables.
- **Crane look:** the crane meshes have no hoses, clamps or rams. M_BT_PaintedSteel and M_BT_PaintedSteelBig are flat matte
  charcoal and M_BT_Galvanised is flat grey (`w_flat_mats.py`), with no textures. Crane parts ignore the Camera channel.
- The trawl net is the v2 mesh with a mouth frame (net_v2.py). The catch sack has lengthwise ropes, a belly hoop and a base
  ring. The catch fills at x sqrt(net size).

## Exploration site: the procedural rock mesa (25 Dec 2026, explore2)

- **Player abilities, measured in game** (explore probe `measure`, flat pad, 0.7.21): walk 600 cm/s, sprint (Shift) 900;
  jump apex +184 cm; jump length 555-656 cm walking, 481-559 sprinting (takeoff height to takeoff height); MaxAcceleration
  2048, AirControl 0.2, BrakingDecelerationFalling 0 (a jump is steered, not shortened, in the air); MaxStepHeight 45;
  WalkableFloorZ 0.71 (44.8 deg); capsule r 39 / half height 86; **no fall damage** (40 m lands at 27.9 m/s, no ragdoll).
  Design rules asserted in `dc_work/explore/cave_sdf.py`: gaps 70-80 % of 555, rises <= 124, platforms >= 100 cm, and a
  platform must be deep along the jump (a full-speed jump lands 455-656 cm past the edge) unless a wall stops the overshoot.
- **Pipeline** (the user rejected cube builds: "2008 Roblox squares"): `cave_sdf.py` (signed-distance field on a 20 cm grid:
  a core + ~340 rotated random CONVEX rock chunks -- boxes read as bricks, plain noise as cauliflower -- minus carved tubes and
  domes with FLAT floors, caves kept >= 2.2 m inside the envelope, a 0.85-cell blur against marching-cube stair-steps, marching
  cubes, 9 chunks; writes `mt_loader/plugins/explore_layout.inc`) -> `cave_blend.py` (Blender: mirror y + re-wind, decimate 0.2,
  flat shading, FBX) -> `w_import_cave.py` (ue_worker; the FBX is x100, import scale 0.01; CTF_USE_COMPLEX_AS_SIMPLE) ->
  `cook_dirs.py /Game/DC/Explore` -> repak `dc_work/explore/lab/ExploreLab_P.pak` (78 MB, lab only). The plugin draws the chunks
  with the game's `MI_Rock_Triplanar` (world-projected, no UVs needed) and adds boulder doors, stone plates, lights, MTCargoSpawner
  treasure (-> Dasa Treasure Office) and FALL ZONES (below a height in a box: teleported back to that stretch's start).
  Installing it needs the DLL (`mt_loader/out_explore2`, build_explore2.bat) AND the lab pak enabled in CustomPak.ini.
- Vanilla rock/cliff meshes (SM_Cliff_*, SM_Env_Cliff_*, PolygonNature rocks) all use complex-as-simple collision.
- **Site: pick it from `dc_work/seabed_v2/survey_arini.json`** (first hit from above, 25 m grid: ramps and buildings count).
  A clearing with no trees or props can still sit on Arini's scale-11 `SM_Env_Snow_Edge_Ramp_01` hills, whose surfaces came
  4-13 m up inside the caves. Site now: editor -338750 -123750 (3.5 m spread over 125 m).
- **A StaticMeshActor spawned with STATIC mobility set before FinishSpawning has no collision**: spawn Movable, and set
  QueryAndPhysics + Block all explicitly. Set mesh, material, mobility and collision before FinishSpawning.
- **The climbing rope's top**: `UCableComponent` reads EndLocation in AttachEndTo's component, and an empty AttachEndTo is the
  OWNER's ROOT (the capsule), so the top swung with the character's yaw. climb_winch.hpp pins it with
  `SetAttachEndToComponent(hook mesh component)`, EndLocation 0. `SetCastShadows` lives on `LightComponentBase`.
- **Test harness** `dc_work/explore/explore2_run.py <measure,site,climb> [min]`: GAME_LOCK created exclusively (mode "x",
  re-read after 10 s); Worlds\0 + Characters hashed, restored and verified; DLLs, climb.ini, explore.ini, CustomPak.ini put back
  byte for byte; "DO <tag> <keys>" plugin log lines are held as keys; the probe sets noon. Untested: a winch-lowered descent.
- **Explorer suit + merchant**: `EXPLORER_ON = True`, SK_BT_Explorer_* cooked and staged into BoaterTown_P (rerun
  `suit_models.py -- <out> <ren> Explorer` first if its textures are missing). bp_registry `ExplorerShop` (ExplorerStand01_C,
  the BoatShop recipe, sells the 4 explorer suits; `suits.py --explorershop`, placeholder `/Game/DC/Actors/ExplorerShop`); its
  Mangalia_Port row is `dc_work/metropolis/level_merge/level_merge_explorer.json` (not applied; needs a full build).
- **Round 4 (25 Dec 2026, explore3, after the user's in-game review; DLLs in `mt_loader/out_explore3`, untested in game):**
  - One route, no maze: crack -> rope down to the drop ledge -> corridor with one crevasse -> plate hall -> its boulder
    (door 2, opens on the plates) -> corridor -> pillar chasm -> switch on the far landing -> cave boulder (door 0, plates +
    switch) -> treasure -> ramp out (door 1). Torches only along the route; hints by `ClientShowSystemMessage` once per stage
    (`kHints`, cave_sdf `HINTS`). Plan: `Downloads/explore3_route_plan.png` (`EX_PLAN=<png> python cave_sdf.py`).
  - No crawling: the game has NO crouch/crawl animation (none in the pak list), so instead every route point has >= 2.35 m
    of air over a 70 cm band in the SDF, and >= 2.0 m straight up on the DECIMATED mesh (cave_blend asserts both).
  - No teleports inside: pits have catch floors (`CATCH` = F - 2.5 m, deeper than a jump) with rock steps (<= 38 cm) or a
    ramp tunnel back up. The one zone left is out of bounds (under the ground) -> the climb's foot.
  - Blend: local z `SINK` (4 m) is the terrain (plugin: baseZ = median ground - kSink), a talus slope 4.5 m up the wall that
    dives under the terrain ~7.5 m out (a talus left at ground level made a 92 x 80 m rock plate), scree blocks on it.
    Materials: chunk slot 0 = `/Game/Env/Materials/MI_Dolharubang_01` (faces with rock above: caves), slot 1 =
    `MI_Dolharubang_01_Snow` (sky-facing, decided by a ray up in cave_blend). Both are the game's M_TriplanarMaster (world
    projected, no UVs); Use_Snow lays T_Snow_BC on up-facing faces statically (no MPC/weather). A re-import keeps an existing
    slot name (slot 0 stays "Rock").
  - Rope: Winch_01_Hook's mesh is 27 cm off its pivot (bounds centre (16.9,-20.8,3.3)), modelled in place on the winch. The
    hook now lies along the rope with its point end (local x 26.8) on the hit and the cable end pinned at local (7.6,-20.84,
    3.31). Which end is the eye is inferred (low x, toward the drum), not seen: if the rope meets the hook's curve, swap
    kHookEye/kHookTip in climb_winch.hpp.
  - `#day` / `#night` in chat: `mt_loader/plugins/chat_time.hpp` in the BoaterTown DLL (sea.cpp), `[ChatTime]` in
    boater_town.ini. Reads W_Chat_C's OnTextCommitted (the path Coordinates logged 176 times on 0.7.21), sets the clock with
    ClientSetTimeOfDay (Time Keys' tested recipe), blocks the line on ServerSendChat. Local clock: SP/host real, a client on
    someone else's server gets the server's back.
- **Round 5 (25 Dec 2026, user): Explorer is SELF-CONTAINED** -- ExploreLab_P (`/Game/DC/Explore` + its own tables
  `Items_Explore` / `CharacterBodyParts_Explore`, built by `dc_work/explore/explore_items.py`) and `mt_plugin_Explore.dll`; nothing
  of it in the island or Boater Town paks. Design + options: `dc_work/explore/EXPLORER_DESIGN.md`. Moved out: suits.py
  `EXPLORER_ON = False`, bp_registry ExplorerShop gone (import_meshes SKIP_KEYS drops the Agigea marker), climb_winch.hpp now in
  the Explore DLL (suit = costume slot key `Costume_EX_Explorer_*`). The DLL spawns the merchant (`/Game/DC/Explore/Merchant/
  ExplorerStand01`, the vanilla stand byte-renamed whole-path at equal length), draws the expedition-map window (hold
  `EX_ExpeditionMap`, or Alt+M), the metal tracker readout, and flies the parachute (`EX_Parachute` = the flare's row: dropping it
  in a fall is the rip cord and the consumption). Caves are pitch dark (no lights), the plate order is chiselled stones, the
  treasure cave's only exit is a ceiling shaft (winch up). The items need the DataTable Framework to list the two tables.
  Cutting entrances into terrain is impossible in a cooked game (material holes don't cut other meshes; landscape holes are
  WP-cell edits; Arini has no landscape) -- every dungeon is our own landform holding the entrance.
- **Round 6 (25 Dec 2026, explore4, after the user's play; `mt_loader/out_explore4`, untested in game):** the three Explorer
  items have their OWN icon (`/Game/DC/Explore/Icons/T_EX_Icon_*`, CB Radio's texture settings), mesh with a UCX box hull
  (`dc_work/explore/items_mesh.py` -> `w_import_items.py`) and hand actor (`/Game/DC/Explore/Items/IT_EX_*`, copies of vanilla
  IT_TireRepairKit, CB Radio's recipe: rename the package, `_C`, `Default__` and the mesh import only -- renaming
  ExecuteUbergraph_ broke the write). The vendor no longer sells the flashlight. Vanilla icons in our rows showed nothing in
  the shop (cause not found; the row data equals vanilla's), so own assets everywhere. The expedition map's accept key is
  **K** (F is the game's interact key and took the map out of the hand); keys are latched by a 10 ms thread (a tap between
  two 100 ms ticks was lost); no Alt+M. The tracker points nowhere before an accept, then to the cave mouth, then inside to
  the treasure. Mesa: the floating top boulders are gone; a broad cave mouth at the foot (north side, kMouth) leads in.
- **Round 7 (25 Dec 2026, explore5, `mt_loader/out_explore5`, untested in game): the metal tracker's sound.** The user
  approved six recordings of `dc_work/explore/detector_synth.py`; `mt_loader/plugins/explore_detector.hpp` is its C++ port,
  sample for sample (offline rms per case matches the script within 3 %), streamed with waveOut (winmm) on its own thread
  while the tracker is in the hand -- outside the game's mixer, so the volume sliders do not reach it (`explore.ini [Tracker]
  Volume`). Hum when idle, blips when facing a target (faster/louder closer), a steady tone on top, low-passed + echo when the
  player is under the sea. Targets: the quest target and every `BP_TR_*` treasure (seabed included). The tracker mesh and icon
  are tilted (held like a real detector, coil level).

### Sun shadows: the cause is CrispSky_P's MTSunSky blueprint (25 Dec 2026 09:00, perf agent)
Follow-up to the section above, same night. Proven at Dasa, 16:00, weather index 0, with the island and all other mods on:
- **CrispSky_P installed (staged_0721):** no sun shadows.
- **CrispSky_P disabled:** shadows.
- **CrispSky_P with only `Blueprints/MTSunSky` removed** (repacked, swapped for one session): shadows.
So it's that blueprint, but none of its runtime-reachable parts:
- the live sun's values (FarShadowCascadeCount, FarShadowDistance, CSM distance, cascades, distribution;
  RayStartOffsetDepthScale already reads 0.003);
- volumetric clouds and their shadow map, sky atmosphere, height fog, volumetric fog, local fog;
- r.LocalExposure, AO, Lumen GI, GI/reflection method, PP materials.
Next for the Crisp owner: rebuild MTSunSky from the current vanilla and re-apply the LOOK edits one at a time (pp block,
sky block, sun block) with the same Dasa check. `dc_work/perf/perf_ab.py` takes `PERF_SWAP_PAK2=CrispSky_P.pak=<path>`
(fingerprint set and undone automatically) and `PERF_SHADOW=dc_work/perf/shadow_tests12.txt` for that check.
Sub-cell streaming A/B (MTMI_SMA_CELLS=1 vs off, same inputs, 08:18/08:37): about -1.2 GB private RAM and +1.5 to +3.5 fps
outside Mangalia; at Mangalia about the same fps and -0.3 to -1.0 GB; peak 14.7 -> 14.2 GB; world load 20 -> 17 s. Daylight
far-skyline pop-in was not judged (night shots). Tables: `dc_work/perf/ab_table_base_sma.txt`.

## Wakes, waterline band, ship lights, foliage DF shadows (25 Dec 2026, water3; out_water3 + CRISP_WAKE19, untested in game)

- **Displaced-wake "pyramids" and "circles" were the segment partition.** Each segment of a wake chain drew the slab across
  ITSELF (u in [0,1]). Where the track bends (turns, or the lead point jittering sideways), neighbouring slabs overlapped
  on the inside (the ridge summed twice, sharp-edged once the water mesh samples it) and left a notch on the outside. On a
  turn every slab's inner side ran through the turn's centre, so the inner arm (offset > turn radius) became a ring round
  the centre. CRISP_WAKE19 = boats.cpp `wnSwept`: the cut at each point is the plane across its stored heading Q.xy, shared
  by both segments meeting there and turning with the heading in between (u solves dot(P - C(u), q(u)) = 0). Each water
  point belongs to one segment; the inner side of a turn reaches only the turn radius. Ridge width = 1/4 of Kelvin's
  divergent wavelength (2/3 x 2 pi U^2/g, <= 2 L, >= 1.5 m: no narrower than the water mesh's spacing), arms decay as
  (1 + bt/L)^-1/3, transverse crests are Kelvin's curved ones and fade past Fr 0.6 as (0.6/Fr)^2. Name `WakeSwept` (gain,
  default 1) tells the plugin. Offline before/after: `dc_work/waves/wake19_preview.py` -> Downloads `BT_wake19_*.png`.
  The plugin now also rewrites the live head's heading and speed every tick (the cut at the bow needs it).
- **wakePush evicted chain HEADS** (the start-up self-check "wake slot reuse (took 31, the tail is 0)" had been failing):
  `linked` marked the points something links back to, i.e. every point but the newest. Now `linked` = the point links to
  a live older point of its own chain, so only tails (and lone points) are evicted.
- **First-person waterline band:** the underwater PP splits each pixel by its point on a 20 cm virtual lens against
  CrispEyeSea, so an eye within ~15 cm of the water (a swimmer on the float line) drew a waterline across the view.
  eyeSeaFeed keeps an eye state (5 cm hysteresis) and feeds the height beyond the lens's reach: all dry or all under.
  `[Boats] WaterlineSnap` cm (40; 0 = the old split).
- **Ship lights coming and going with the view:** a light component is not culled by the view, so the game switches them.
  MTVehicle has Transient `LOD2/3/4UnregisterComponents`, applied at the vehicle LOD that UMTVehicleLOD works out each HUD
  draw (a 145 m hull's origin leaves the screen when you look ahead from the bow). At LOD0 the plugin takes every light
  component out of those lists (`keepLightsRegistered`, logs "light(s) kept out of its vehicle-LOD unregister lists" --
  if that line never appears, this was not the cause). `[Boats] KeepLightsRegistered=0` = the game's way.
- **Foliage shadows with no foliage:** the distance-field scene holds every ISM instance whatever its cull distance (UE 5.5
  reads InstanceDrawDistance only in Nanite/GPU-scene culling, not DF), so meshes culled before the sun's DF shadow range
  (300 m) kept casting DF shadows. inject_foliage_cells writes `df_shadow 0` -> FISMC bAffectDistanceFieldLighting false for
  any mesh whose cull end is under `MTMI_FOLIAGE_DF_SHADOW_CM` (30000; 0 = off). They still cast inside CSM (~42 m).
  Needs MTBPInjector (rebuilt) and a foliage rebuild of the affected cells.

### Net crane crane7 (25 Dec 2026): never attach plugin actors to the crane
Plugin-spawned actors ATTACHED (K2_AttachToActor) to a vehicle attachment's child actor did not render (the whip and the
hanging sack, two rounds); free actors and components on free actors always did. Every crane rope is now a component of one
free actor, world-placed per frame; endpoints come from the same transforms the meshes get (`dc_work/fishing/hook_check.py`
proves it offline). Details: dc_work/fishing/FISHING_DESIGN.md section 27.

### Hull-length wakes: side push when turning, face crest when drifting (25 Dec 2026, water4; out_water4 + CRISP_WAKE20, untested in game)
User: steering a long ship, the waves should come from its whole length and follow the speed. Still ONE chain per hull (no
extra slots): each point also carries the hull's bow and stern station speeds along the hull's right (drift + yaw rate x
arm), packed by wakeNote into S.x = 0.45 tanh(v/500) (a boat is now |S.x| < 0.5; the foam reads > 0.5 as a swimmer, so it is
unchanged) and the fraction of P.w = floor(arm width) + 0.5 + 0.49 tanh(v/500) (the foam reads P.w as a width). CRISP_WAKE20 /
boats.cpp `wnSide` (name `WakeSide`) add: per side the strongest station push raises a crest at the hull side once the hull has
passed, carried out at the Kelvin divergent wavelength's group speed (min(cap, 1.5 v^2/2g), cap = min(60, 0.02 L) cm); the
other side gets a trough hugging the hull; a blunt hull (band across the motion > extent along it: sideways drift) gets a
crest along its whole leading face and a trough behind the trailing face (the plugin puts its point bl x wr0 ahead). The
band across the motion is the hull's true extent now (was capped at the beam). Straight ahead = WAKE19 exactly (asserted).
Packing is only written when the material names WakeSide (an old pak's lift skips S.x != 0). Remote boats pass yaw 0
(drift only). Preview: `dc_work/waves/wake20_preview.py` -> Downloads `BT_wake20_*.png`.

## Perf harness, 25 Dec 2026 evening (perf agent)

- **perf_ab.py never touches saves now** (user rule): no copy, no restore; the game plays the save as it is.
- **A load crash leaves `[CustomPakBootSentinel] Count=N` in CustomPak.ini**, and the next boot then disables every mod
  (IncompleteBootDisabled). perf_ab aborts on it; reset it to `Count=0` (atomic write) only once the crashing pak is gone.
- **CvarProbe actor mode** (`PERF_ACTOR=dc_work/perf/actor_lamps.txt`, with `PERF_EXTRA_DLLS=mt_loader\out_perf\mt_plugin_CvarProbe.dll`,
  `PERF_SPOTS=none`, `PERF_DONE="ACTOR DONE"`): per SPOT, fps with a class family as is, with its actor+component ticks off,
  then destroyed (`NODESTROY` = ticks only, for characters). The no-build answer to "what do the 12k persistent lamp BPs cost".
- **BoaterTown plugin, out_perf2:** a second tick in the same frame now returns at once (the 8 ms pump gave ~1.4 ticks a
  frame at 60 fps and every per-frame part ran twice); the treasure/spawner tick grid passes at 2 Hz once settled; the
  `sea tick` log line names skipped ticks and the worst ms per part (10Hz, feeds, dash, life, swallow, fish+anchor, sail).
- **Measured 25 Dec 19:16 (nolamps build):** the 12,054 persistent Streetlamp_09 BPs are not the frame cost. With their ticks
  off, and then destroyed, fps fell at every spot by the usual travel decay and showed no gain above it. Moving them into
  cells is not worth a build. A one-phase-per-spot order cannot separate effects under 2-3 fps from the decay: use A-B-A.
- **Never install a DLL built from the current plugins/ source without a load test:** at 19:10 the source crashed at
  world load in attbox::itemKg <- fishing::leversOk <- deckui::tick (null read).

## Build Python and the 25 Dec 2026 speed pass

- **The build's `python` is NOT the Store 3.11.** On this PC `python` on PATH resolves to
  `%LOCALAPPDATA%\hermes\hermes-agent\venv` (3.11.9 base, numpy 2.4.3, pillow 12.2, scipy 1.17.1, skimage 0.26). The
  Store 3.11 (numpy 2.2.6, skimage 0.25.2) gives DIFFERENT road_tiles output (213 roads instead of 161). Compare
  against the hermes venv, never the Store one.
- **`.venv315`** (repo, gitignored): python.org CPython 3.15.3 + numpy 2.5.5, scipy 1.18.1, pillow 13.0, shapely 2.2,
  scikit-image 0.27.0rc1 (0.26 has no cp315 wheel), capstone, matplotlib, psutil, pefile, networkx. Its road_tiles
  output is byte-identical to the 18:24 hermes build. Switch: `MTMI_PYTHON=<repo>\.venv315\Scripts\python.exe` in
  .env; build.bat/modp.bat put its folder first on PATH for that run. Unset = PATH python, as before (the default).
- **Code wins (each checked):** `mt_paths.pak_list` caches `repak list` per pak on disk (WORK_DIR/pak_lists, key
  name+size+mtime): effective_asset listed every pak per asset (877 repak runs, ~20 s in import_meshes; 5b 34->10 s,
  5b2 48->20 s); results identical old vs new. import_meshes `_copy_if_changed` skips the sha256 when size and mtime
  match (copy2 keeps mtime). clone_bp_actors caches cell-file existence (250k stats, ~11 s). road_tiles skips itself
  when `roads_auto.stamp` matches a hash of its inputs (tiles, script, offset, map frame/image): 90-130 s -> 0, output
  unchanged. Real builds: 17.8 min (13:39) -> 13.4 min (20:12); NOTE the 20:12 build already ran on .venv315 (the
  default was switched early, then reverted), so that number mixes the code wins with 3.15. The 3.11 vs 3.15 comparison
  on a quiet CPU is unfinished; 3.15 passed every verify check in that build.
- **Most build time is MTBPInjector (C#), not Python:** clone_bp_actors 90 % waiting on the injector, road_nav's own
  Python ~5 s CPU of ~130 s. Benchmarks must run a COPY of MTBPInjector\bin (running the repo's bin locks
  UAssetAPI.dll and breaks the next build's step 0) and a frozen copy of static_meshes_parts (exports land mid-run).

### Laden ships sink to their load line; big hulls push bigger wakes (25 Dec 2026, water5; out_water5, untested in game)
- **Buoyancy:** cargo IS counted (the game puts strapped cargo on the body: 21:31 log 10,581 t on the 5,751 t container ship),
  but boats4's waterplane slope (row hull box 145 x 32.6 m x 0.75 = ~3,600 t per metre) sank +4,800 t only 29% -> 33% of the
  box (~1.3 m). A hull with DesignLoadT now uses the slope that puts the design cargo at `[Boats.<class>] LoadLineShare` (0.8)
  of the box: +4,800 t 49% (~4 m deeper), 12,000 t 80%. Hulls without DesignLoadT (coasters, trawler, ferry) keep the
  waterplane slope. Offline: Downloads `BT_water5_ship_buoyancy.png`.
- **Wakes (still CRISP_WAKE20 / wnSide):** size = sat((L - 30 m) / 90 m): strength floor + 0.5 size sat(Fr/0.2), height cap
  60 + 60 size cm, ridge >= 3% of L wide, transverse full from Fr 0.4 - 0.15 size; the plugin's wedge is Kelvin's 19.47 deg
  at every Fr below the planing narrowing (a slow ship drew 9 deg). Size 0 (<= 30 m) is byte-identical (asserted on a tug).
- **SetWorldScale3D's parameter is `NewScale`** (25 Dec 2026): looking it up as "NewScale3D" returned -1, so plugins wrote the
  scale outside the parameter block and the engine got a zero scale -- invisible components with every other sign of life
  (spawned, placed, visible flag on). Never memcpy at an unchecked `off()`: a -1 also writes one byte before the buffer.

## Generated rows handed to editor levels: `level_owned.json` (26 Dec 2026)

Guide: `dc_work/metropolis/SCENE_SYNC.md`. The airport, the cage bay and the aircraft bays are actors in
`/Game/Mangalia/Mangalia_Airport`. `import_meshes.level_owned` skips a generated `mp_*` row once the level that took it over has
an export newer than the hand-over (the `mp_<Label>_` label rule alone drops a whole shard as soon as ONE district carries it).
Merge plans whose add rows carry `"shard"` hand themselves over in `level_merge_apply.py`. The editor folder
`Mangalia/Airport/AircraftBays` exports to `dc_work/aircraft/mp_AircraftBays_00000.jsonl`, outside the build's folder.
Vanilla meshes the project lacks: `airport/standins.py` reads their geometry from the pak, grey stand-ins at the game's own
path; they never ship (`_is_vanilla`). Build new meshes in `ue_worker`: doing it in `ue_level_worker` killed the editor silently.
Check: `scene_check.py`.

### Race cars: engine voices, and slot names on a re-import (26 Dec 2026, staged for the boats build, untested in game)
- `race_drive.VOICE`: each BT_* engine has a vanilla sound cue, a torque curve, a backfire rate and (rally) the factory turbo's
  share. For the flat-plane V8, V10, straight-eight and kart, `write_assets` clones the vanilla cue as `SC_BT_*` and divides
  its RPM axis by a factor (firing strokes per turn: ours / the recording's), so the note is right at every speed. The waves
  stay vanilla. Read back with `dc_work/cars_1226/engine_check.py`.
- **A classic FBX re-import keeps the asset's old slot NAMES.** New slots come in under an old name (DashAlu as DashTrim, TailLight
  as LeftTailLight, which would flash with the indicators). Delete the asset first (import_car_dash.py does for themed
  dashes), then compare triangles per slot: `dc_work/cars_1226/w_slots27.py` (ue_worker) + `slots_fbx.py` (Blender).
- After re-cooking GravelStorm / LumenLMP / Biceps, run `python dc_work/cars_1225/wipers/car_wipers.py install` again.

### Container ship stairs as on the tug (26 Dec 2026, untested in game)
- One vehicle door per side (`Stair3Stbd/Port`, closed = stowed) + the game's own fold-out. The fold-out turns 180 deg x smoothstep((door - r0) / (r1 - r0)),
  clamped (exe+0x61fb5c0), so a NEGATIVE r0 is fine: the fold is already moving when the door starts, which keeps the long part off the plating.
- Sliding extensions are plain meshes under the fold-out, moved by the plugin on every machine from the door's replicated state/angle (no doors on doors, nothing
  new replicated). A door command stays in force until a 0: `stairs3.hpp` latches one press into the whole sequence.
- `MTLadderComponent` is an ordinary vehicle component (vanilla `VehicleLadder` on tankers/fire engine): X towards the vehicle, Z up the ladder, TopLandingFootOffset in its own (tilted) frame.
- Move a few vertices of an editor mesh with its mesh description (`s3_bollards.py`), never an FBX round trip (it drops coincident faces). LODs, slots and collision asserted after.
- Saved container cargo carries CargoSpaceIndex + its own Location/Rotation: whether a loaded box snaps to a moved slot is unknown.

### Oil rig life layer: motion by material, no plugin (26 Dec 2026, untested in game)
- `/Game/DC/BoaterTown/Rig/SM_BT_RigLife` (`dc_work/rig/r26/build.py` -> `w_import.py` -> cook_dirs) sits at each SM_BT_OilRig's transform: helideck
  paint, lamps, lit windows, and a second hoist, slewing crane, radar and flare flame that move in the shader. `w_level.py` adds it + 8 LampFlood per rig.
- **Rigid motion without a plugin:** a copy of M_SB_PlantWind with the wind inputs at 0 and a Custom node in SimpleGrassWind's AdditionalWPO; vertex
  alpha = part id. Rotate VertexNormalWS by the same angle, extend the mesh bounds over the sweep, distance field scale 0. Verified in the editor.
- The lifeboats' orange is cell (0,4) of T_BT_OilRig_Palette.png, painted by hand: a rerun of rig_prep.py loses it.

### The North Oil Rig's zone, residents per zone, helicopter bus jobs (26 Dec 2026, untested in game)
- **Residents of a zone** (0.7.21 exe+0x5a42611 / 0x5a518a0): NumResidents x (the zone's POIs / all zones' POIs), rounded up after small rate bonuses, plus
  a random 0-20 %. So the count of `Home_`/`Work_` markers in a zone sets its people, and adding POIs anywhere dilutes the rest: raise
  `MTMI_POP_RESIDENTS` in the same proportion (144 rig POIs in ~2,280 -> 800 for ~50 on the rig, the others unchanged).
- Zone "North Oil Rig" (8 `Zone_NorthOilRig_NN` corners, one volume) replaces The Hoard (kept in zones.json `_zones_removed`); its POIs stand on open decks:
  `dc_work/rig/r26/rigzone_vox.py` + `rigzone_layout.py` -> rigzone.json -> `w_rigzone.py` (testeziarna, Mangalia_Airport) via `dc_work/levels_rigzone.sh`.
- **A vehicle takes bus routes when its row has `bIsBusable` AND a `BusLicense` part** (`Parts[BusLicense] = BusLicense0`; the part's support test reads the
  flag, exe+0x5d82234). BusComponentClass on the blueprint alone gives no bus component. Set on C0732_HeliLab only.
- A stop's box is `BusStopInteractionMesh` (native default: 0, -200, 0, scale 5 x 2 x 1.5); clone_bp_actors `HELI_STOPS` moves it onto a landing pad and makes it 16 x 16.

## Fog and weather at run time (26 Dec 2026; notes in dc_work/weather/WEATHER.md)
- `UMTEnv` (world subsystem) rewrites the level height fog's FogDensity and StartDistance every frame from the weather config. Its SECOND layer (`SetSecondFogData`) is
  ours to use; `mt_plugin_StormWeather.dll` (own ini, live) puts Arini's mountain fog there, by camera altitude and snow zone.
- A LocalFogVolume spawned by a plugin keeps drawing its class defaults (an opaque dome) until a setter CHANGES a value: raw writes before FinishSpawning are too late.
- To blank the game's maps, use SetRenderTranslation (off screen): RenderOpacity is ignored by their native painting, Visibility Hidden traps the open map.
- Other plugins ask for wind/storm/jam through `include/bt_weather.h` (`btWeather`), which answers false when the plugin is absent.

## Frame time, 26 Dec 2026 evening: what the island really cost (dc_work/perf/EVE_1226.md)

- The frame is one CPU game thread; GPU time never decided it on this PC. Tools: `dc_work/perf/perf_lab.py` (one session, live
  commands), `gt2.py` (true unwinding sampler of the game thread: `show`, `diff`, `tree`).
- **Never switch a tick off while it is cooling down.** An actor tick with an interval sits in UE's cooling-down linked list;
  SetActorTickEnabled(false) then walks the whole list (0.5-1 ms with 5,000 entries). The seabed's 5,369 spawners took ~8 min after
  every load to fall asleep, with ~2,000 item ticks a frame meanwhile. boats.cpp `coolingSweep` switches each one off in the frame
  right after it ran, when removal is cheap (all asleep in 11 s).
- **The game walks every LOADED street lamp each frame** (0.59 ms for 12,000). `MTMI_LAMP_CELLS=1` (default OFF until played) puts
  LampStreet / LampFlood / LampWall into their tile's foliage render cell. Client only: MTMI_NO_FOLIAGE=1 keeps them persistent.
- **MTVehicleWiperComponent ticks on every car, parked and dry: 1.1 ms, in vanilla too.** Fix in performance.cpp (MoreTuning's file),
  `performance_town.ini [Performance] Wipers=1`.
- A plugin loop over all characters each frame costs too: suits and the seat check now look at each resident every 8th tick.
- **Trees by View Distance:** `boater_town.ini [Streaming] TreeDistance=50000,80000,0,0,0` (Low..Cinematic, cm, 0 = no limit), read
  every 10 s, no build. The far forest's fade follows it, so there is no bare ring. It saves GPU only (300 m against no limit = 1.5 ms
  of 30 at 300 % resolution), nothing on a CPU-bound PC.
- In a plugin, never call a function that scans all objects inside a loop over all objects (it froze the game for minutes), and a
  `continue` in an iterator loop needs its `++it`.
- **Storms, 27 Dec round (built, not seen in game):** `StormWeather_P.pak` (M_StormCloud = a ray-marched thunderhead in a box, M_StormRain = streaks round the camera, 3 thunder sounds) +
  `storm_sky.hpp`; the storm lowers MTSunSky's own intensity fields and puts them back. The wind dial is gone (user). Chain: `dc_work/weather/ue/build_assets.py` -> `pack.sh`.
- **A material cooked in a scratch project needs `bShareMaterialShaderCode=False`** (`-ini:Game:` override, as cook_waveslab.sh): otherwise the shaders go to a ShaderArchive beside the
  pak's files and the game draws the default material. A 10 KB .uexp for a big material is the sign.
- **Storm Weather round three (27 Dec, not seen in game):** the game makes a NEW WorldMapWidget per map opened, so anything done to map widgets must also be done to their class defaults
  and templates (and always undone: they outlive a world). `BT_Storms` + boats.cpp `stormSea()` put storms into the water material's free wave zones: rougher sea without a water cook, drawn = ridden.
  `ZoneWave.p` (phase) keeps a moving zone's waves in place. Helper scripts go in an own subfolder: Temp and the scratchpad are shared by all agents.

## Map round 3 (27 Dec 2026, staged, untested in game)
- **UE's FBX import stores V as 1 - V.** M_MP_Surface's street UV flags (V < -5) never matched, so gratings, pavers and kerb joints fell through (white drain patches). Fixed in the HLSL; drains are now real meshes (`dc_work/metropolis/drains.py`).
- **Snow:** instanced snowy rocks need an ISM-ready material, the snow edges need vanilla Mat_Road_Snow: two materials now (materials.json `Arini_SnowRock`, `Arini_SnowWild`). The editor shows both grey: its Mat_Road_Snow is not the game's.
- **A console-set `r.ViewDistanceScale` locks the View Distance menu** for the session; the Performance plugin's governor no longer touches it.
- **Bus stop rules (0.7.21 exe):** a bus has arrived when it stands (< 1 m/s) with its bounds overlapping the stop's `BusStopInteractionMesh` box; boarding has no distance check on the client; passengers spawn at a random point of `PassengerSpawnBoxComponent`; AI buses drive to the interaction box's CENTRE, so never move a vanilla one, only scale / turn it. Clones: `clone_bp_actors.TERMINAL_STOP_EDITS`; vanilla JejuAirport1F: build.bat step 5. bus_routes.json `"#<ExportName>"` names a stop by actor when two share a label. Check: `dc_work/metropolis/airport/terminal_stop_check.py`.

### Props vanishing up close: the 1 km short cells sat half a square off (27 Dec 2026, map4, not built)
- 0.7.21's MainGrid levels above 0 are non-aligned: L3 squares are centred on multiples of 1024 m. `fols4` cells were still grouped on 0.7.20's lattice, so each was keyed to a square
  holding a quarter of its content: 46 % of Mangalia's props were unloaded while you stood at them, yet drew from inside the keyed square. `short_square()` groups on the real lattice;
  `register_cells_batch` fails the build if short content reaches far outside its square. Content bounds do not load a cell, its grid square does.
- `sm_tree` culls at 3 km x r.ViewDistanceScale (`MTMI_FOLIAGE_CULL_OVERRIDES`); boater_town.cpp `treeEnd` must carry the same number, or the far forest starts in the wrong place.

### How the game picks what you interact with, cargo included (27 Dec 2026, read from 0.7.21 exe+0x5a871c5)
- First a BOX on channel Interaction, half extents 50 x 50 x 100 cm, centred 50 cm ahead of the character: everything in it counts, with NO wall check. So
  picking something up through a wall from within ~1 m is vanilla, on any vehicle.
- Then a camera ray (500-600 cm and more, LineTraceMulti, Interaction, simple collision) that stops at the first blocking hit. Our Walk meshes block it, but
  complex-as-simple trimeshes are ONE-SIDED to rays: from the back of a face it went through (fishing boat 19.5 % of wall rays, others 0-3 %). All ten
  `SM_*_Walk` now have double-sided collision geometry (`dc_work/boats_r13/w_walk_sided.py`; do it again after a re-import; check: `walk_sided_check.py`).

### One bus stop per airport, and air cargo (27 Dec 2026, untested in game)
- **A stop's box can be scaled and turned freely, but its centre must stay on a bus bay** (AI buses drive to the centre). So one big stop = a symmetric box round the
  landside bay. "Mangalia Airport" (`AIRPORT_STOP_EDITS`, 490 x 164 m) covers the road, 4 gates and 4 pads; "Jeju Airport" is vanilla `JejuAirport1F` (build.bat strip
  268 x 40 m to our pad). The other shelters are scenery (`MangaliaAirport_GateShelter_N`, `*_HeliShelter`): a `BusStop_` label makes a stop again.
- `bus_routes.json` `stop_names` renames a VANILLA stop (BusStopName -> ModLabels entry, table imported by the injector); inline text would show as a missing entry.
- A `span` may name its own point: `margin` = half length, `width`, `yaw` (world), `offset_m` (world). `Mangalia_Airport_Cargo` / `Jeju_Airport_Cargo` use it.
- Air freight loop: each side makes three goods the other takes and hands on 1:1 to trucks. Goods over 1.1 m tall do not fit the airliner's belly.
- Check + plot: `dc_work/metropolis/airport/terminal_stop_check.py <png>`. Build: `dc_work/round_map5.sh`.

### The mod stands alone: no More Tuning rows or assets (27 Dec 2026, untested in game)
- Marine engines and gears are our own rows (`BT_...`, `dc_work/standalone/standalone.py` MARINE) and our own copies of the assets and sounds
  (`/Game/DC/BoaterTown/Drv`, `Drive/Box`, `Drive/Snd`: same-length path swaps). `standalone.py` checks every row part and every real asset reference
  before `build_boats_0721.sh` packs, and stops it. A name in an asset's name map is not a reference: 0.7.x cooked files keep unused ones.
- Boats bought earlier carry `C0001_...` parts: fishing.hpp `marineSwap` refits them only where More Tuning is missing.
- **A vehicle without engine and fuel, vanilla's way** (trailers, the rescue cage): `bHasDriverSeat=0`, Engine component without `EngineData`,
  `FuelTankCapacityInLiter=0`, no Engine / Transmission / FinalDriveRatio / CoolantRadiator in the row.

### Bus passengers, "{Place}", airport freight, repair shops, street wear (27 Dec 2026, t3, untested in game)
- **How residents pick a stop (0.7.21 exe+0x5a5011b):** the stop nearest to the POI they leave, then any stop within `mh.busPassengerStartBusStopShareDistance`
  (game 100 m) of THAT stop, at random, weighted by the buses running a route through it. People = residents (`MTMI_POP_RESIDENTS`), not stops: more stops only
  spread them thinner. boater_town.cpp sets the distance to 600 m (host / server side), so a line somebody drives fills up. A POI outside every zone gets nobody.
- `dc_work/metropolis/bus_thin.py` plans 240 -> 59 Mangalia stops (~480 m apart); bus_routes.json already uses only the ones that stay. The removal is a level edit
  that waits for the user's OK: `level_merge/level_merge_busstops.json`.
- **"{Place}" in a shown name:** FastFood / Pizza / Burger templates carry `PointName.Pattern` "{Brand} {Place}" + ArgumentNames; CloneBatch only rewrote Texts.
  It now keeps Texts alone and refuses a label with a brace.
- **Freight that flies:** `Air*` cargoes (CargoType None) are made and taken by the two airport points only. Never let either airport take a plain cargo the other hands on.
- `GarageLarge` (bp_registry) = a repair shop for trucks: `GarageFlags=1`, zone 16 x 6 m along the marker's +X. Plan + check: `dc_work/metropolis/repair_shops/find_lots.py`.
- `surface.wear_marks`: each street has its own condition (0.15-4). Everything on the road is flat; only broken pavers dip 2 cm. Rates are the `num(...)` calls; watch the triangle total.

### Repair places by kind of vehicle: garage_rule.hpp (28 Dec 2026, untested in game)
- Planes and helicopters only at their own garages, boats only at boat garages, everything else at neither. The kind is the tag already in the data: the row's GarageGameplayTagQuery and the
  garage's GameplayTags, only `Vehicle.Boat.*` / `Vehicle.Aircraft.*` counting; no or unreadable tag = car / car garage. So a new boat or aircraft garage must be tagged, a car garage must not be.
- `mt_loader/plugins/garage_rule.hpp` is compiled into BoaterTown and AircraftLab; the first in the process runs it (mutex + event with the pid), never two patches at exe+0x60a363f. Tow = one more
  question in the game's loop. Driving in = the garage's InteractionCube loses its collision on this machine while you sit in the wrong vehicle, looked at twice a second, so it comes back by itself.
  Calling a vehicle up on foot is as in the game.
- Never install its DLL next to an AircraftLab older than the one that includes it (that one patches the same bytes itself; whichever comes second finds no match and switches its part off).
- In plugins `small`, `near`, `far` are windows.h macros, and a function named `apply` taking a std::vector is ambiguous with std::apply.

### Cars: seats, police extras, part exhausts (28 Dec 2026, untested in game)
- **Feet through the floor = the sitting body is too big for a low car.** `car_fixes.POSE` holds each car's final seat, eye and body scale, measured with the game's own sitting
  body (`dc_work/cars_m5/feet.py`, pictures `look5.py`, both take an override json). Vanilla soles sit -13..+2 cm to the floor. New car: measure, add a POSE row.
- `bHighBeamOnly` does nothing. A lamp for high beam only = a factory-fitted `Attachment_Light_*` (row Parts AttachmentN + PartValues int64 `[pattern, 2]`; 8 = with the siren), written by
  `boat_rows.py` from an entry's `part_values`. The siren choice is the class default array `SirenSounds` (injector path edit `--objects "Prop=/Game/A@Class:/Game/B@Class"`).
- The game reads `Exhaust*` sockets only on the BODY. Pipes on a tuning part: refs `part_sockets` -> sockets `ExhaustPart_N` on the part mesh, followed by the plugin `exhaust_follow.hpp`.
- The same row name in two parents of a composite table is no error, the later parent wins: `DragTire` ships in our table with More Tuning's own values.
- Raising a car by `DefaultRideHeightAdjust` adds droop, and long droop throws the nose up (Oval King): lower the wheel mounts instead.

### Ground physics, one actor out of a vanilla cell, a lighter street mesh (28 Dec 2026, untested in game)
- **"Grass drives like asphalt":** a `PhysMaterial` import must carry the class package `/Script/MotorTown` (class MTPhysicalMaterial) and stand in the material's CreateBeforeSerializationDependencies, else the
  loader may leave it null and the parent's surface wins. `LinkPhysMat` in Program.cs does both; `dc_work/physmat/audit.py` lists every ground mesh, its material and its surface.
- `MTBPInjector clear-cell-actor` empties one actor's slot in a vanilla cell (4 bytes; vanilla has empty slots too). build.bat uses it for the plane on Jeju airport's runway, client and server cell.
- `surface.py`: cracks are their own thin closed keels (`crack_solid`), never cut into the street: one crack in the linework made whole tiles fall back to a bottom per face. Draped paths use the terrain's own 4 m quads (`drape.ORG_U/V`).
- Bus stops: 181 removed from the Mangalia levels (`level_merge_busstops.json`), 60 left, the airport's included. Before/after check: `dc_work/metropolis/bus_plan/after.py`.

### Air freight pay, taxi turns, calling vehicles up (28 Dec 2026, prepared, not built)
- **Cargo pays per ROAD km, also when flown:** Mangalia <-> Jeju is 59.9 km by road, 22.7 km in a straight line, and a freighter takes ~157 pieces. So air goods pay 8-9 per km, not 250-300 (~77,000 a load).
- **Every garage / parking call-up is `MotorTownPlayerController.ServerChangeVehicle`;** a non-zero return from its watch refuses it. garage_rule.hpp judges it now. `ServerChangeToCompanyVehicle` is not covered.
- `dc_work/metropolis/airport/taxi_check.py` drives the airliner's wheels and wings along the taxi lines: run it after any airport.py change. Apply step: `dc_work/taxiturn_go.sh`, then level export and a full build.

### "LOADING ..." after a teleport: cells load largest first (28 Dec 2026, read from 0.7.21, fix untested in game)
- The game holds a character while any streaming cell within 5 m of it is not shown (a vehicle: half its length + 10 m; `UWorldPartitionSubsystem::IsStreamingCompleted`, exe+0x5c0da00). The engine loads 4 cells at a time,
  sorted by cell SIZE over the whole ring, so the small MainGrid L0/L1 cells under the feet came last of our 300-550. Measured: ~55 s at Mangalia. `wp.Runtime.RuntimeSpatialHashSortUsingCellExtent 0` puts them in the first ~10-35
  (simulated on the shipped map; boater_town.cpp consoleVars, a [ConsoleVariables] line wins). More cells per ring = a longer queue, so a wider LandscapeRange makes it worse, not better.
- The game's own teleports block until everything is in (3-4 s freeze, `mh.teleportFlushStreaming`); `#tp` does not. Its join gate heals itself, a later hold does not.
- `loading_watch.hpp` logs the missing cells when a player hangs on one spot for over 5 s ("LOADING: ... missing: ...").

### Mangalia grass, mine banks, what slows the towers (28 Dec 2026, prepared, not built)
- Mangalia's ground is the seabed's `M_SB_Floor`, which has no surface: materials.json `Mangalia_Grass` gives the terrain tiles and the airport's Grass slot their own instance with dirt physics. The seabed keeps the old one.
- `dc_work/restaurants/mine_banks.py` makes one closed earth bank per highland mine and sinks heaps and rocks; `mine_see.py` counts rays from eye height that hit a back face. Apply: `dc_work/mines_go.sh`.
- The playable restaurants come ONLY from Restaurants_P.pak + mt_plugin_Restaurants.dll; without them only the delivery point stands there.
- Tower floors are one actor each (17,516 in 1,889 towers, only 100 mesh/height combinations). In a plugin never call `find_object` repeatedly: it searches every loaded object by name.

### Lamps readable by day, stiff sports cars (28 Dec 2026, untested in game)
- **The game switches a lamp with 3 (TurnLight / BrakeLight / ReverseLight); vanilla's 15 units are ~5 % of sunlight by day and white at dusk.** Our lamp materials divide by the camera's exposure
  (`EyeAdaptationInverse`), so they look the same at any hour. `dc_work/cars_sig/w_lamps.py` builds the five materials and sets them by slot name; `lampset.py` says which lens each car has when off. Cars whose red
  lamp flashes have `Left/RightTailLight` faces and `euro_tail` false in info.json; every other car needs `euro_tail` true.
- `race_drive.STIFF_28` / `car_fixes.STIFF` hold the stiff springs; ride height never moves. Table + check: `dc_work/cars_sig/susp_table.py old.json new.json`.
- All car imports in one go: `dc_work/cars_sig/ship.sh` (CARS, PARTS, DASH, COOK=1), through `dc_work/UE_LOCK`. Python cannot read a convex hull's VertexData; `export_text()` can.

### Between players: what reaches a guest (28 Dec 2026, first two-player test, dc_work/tests/tommy_1228/COMPARE.md)
- **A value a plugin writes raw into a replicated field never reaches a guest (0 of 16), and a replicated actor made by a plugin never appears there.** bt_net messages always arrive (reliable, 60-90 ms there and back).
- A door the game drives in manual mode (ServerSetDoorControl) never moves `Net_DoorProgress`; each accepted press adds 1 to the byte `Net_DoorMotionSeq` and leaves `Net_DoorState` 1/2 (on) or 3/0 (off). Read those.
- `boat_sync.hpp` (channel "BOAT" in the BoaterTown DLL): levers, catch, net depth and the swallowing creatures go host -> guests. New state that others must see goes there, never into a game field.
- "Waiting for the other player's permission." is the game's ServerAttachWinch, not our levers. Who may use a boat's levers is the owner's setting (everyone / party / owner) plus 30 m from its centre.

### Preload arcs, building with our own test paks installed, merging (29 Dec 2026)
- **A property whose import is not in its export's dependency lists loads as null whenever that import is slow** (the trawler without a hull, 1 load in ~6 on a slower PC). Vanilla has none. `python dc_work/tests/object_arcs.py [--fix] <staging root>`; MTBPInjector run-chain writes them itself now.
- `mt_paths.effective_asset` takes the installed winner, minus our own pak NAMES only: our loose test paks (`TrawlerArcs_3_P`, `*_2_P`) are read as "another mod" and edited twice (Crany failed). Aircraft rows C0730-C0733 resolve only with `AircraftLab_1_P.pak` installed. `dc_work/round_1229_island.sh` does both and puts everything back.
- `dc_work/mp_pack/merge2.py` = the one shipped pak (island + labs, preload fix, every file proven by hash). `dc_work/tests/install_mp4.py [undo]` installs it.
- After a new boat item: rerun `fish_bp.py` and `fish_items.py dc_work/fishing/stage/Content` before the boats build, or the shop check stops it.
