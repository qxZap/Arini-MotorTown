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
