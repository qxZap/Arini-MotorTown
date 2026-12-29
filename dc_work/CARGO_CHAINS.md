# Cargo chains in Motor Town, and the Arini roadmap

Read from the 0.7.20 mappings and the vanilla delivery-point class defaults (14 Nov 2026).

## How a chain works

A delivery point (`MTDeliveryPoint`) does four things:
- **Produces** cargo with its recipes.
- **Stores** that cargo.
- **Offers** it as jobs to points that want it.
- **Accepts** cargo it needs.

A chain is simply one point's output being another point's input. No file holds a list of links: the game matches them up at runtime.

| Field | On | Does |
|---|---|---|
| `ProductionConfigs` | class default only (instances are ignored) | Recipes: inputs, outputs and time. A recipe with no inputs produces on a timer. |
| `DemandConfigs` | class default (instance override exists) | Accepts a cargo (by key, type or tag query) with its own `MaxStorage` and pay multiplier, without a recipe. Used by drop points and stores. |
| `MissionPointType` | class default | What kind of point it is: None, Errand, Warehouse, Courier, Store, Supermarket, Factory, Farm, Logging, Container, Construction, Mine, OilPump, GasStation, DropOff, Mailbox. |
| `DestinationTypes` / `DestinationExcludeTypes` / `DestinationCargoLimits` | point | Which point types this point's output may be sent to, and per-cargo limits. |
| `MaxDeliveryDistance`, `MaxDeliveryReceiveDistance`, `MaxDeliveries`, `MaxDeliveryReceiveCount` | point | How far its jobs reach, and how many are open at once. Each cargo row also has its own Min/MaxDeliveryDistance. |
| `StorageConfigs` (`CargoType`/`CargoKey`, `MaxStorage`, `MaxStorageRandomRange`), `MaxStorage` | point | Storage caps per cargo. This is the "~100 cap" AGENTS.md listed as unknown. |
| `InputInventoryShare` / `InputInventoryShareTarget` | **instance** | Links points so that several drop-off points feed one factory's input stock. |
| `bIsSender` / `bIsReceiver` | point | Turns sending or receiving off. |
| `MTDeliveryPointInventoryRatio` (component) | instance | One point/cargo binding (`DeliveryPoint`, `CargoKey`, `bInputInventory`); it can find the nearest point itself (`bAutoFindNearestDeliveryPoint`, max distance). |

The game also has a chain screen, `MTDeliveryPointChainWidget` (a DAG view), which draws these links. It's the easiest way to check a chain in game.

### Vanilla example: steel

```
Mine_IronOre (Mine)      timer 1 per 300 s, or Fuel 3 + Planks 1 -> 30 ore in 30 s
Mine_Coal (Mine)         same pattern
Mine_LimestoneRockQuarry LimestoneRock every 120 s  -> Factory_LimestoneProcessing -> Limestone
        |  trucks
        v
SteelMill_IronOreDrop / _CoalDrop / _LimestoneDrop   (DropOff, no recipe; DemandConfigs: one cargo, storage 200)
        |  InputInventoryShare on the placed actors: the drops' stock IS the mill's input
        v
SteelMill_Coil (Factory, storage 30)     Coal 30 + IronOre 20 + Limestone 5 -> SteelCoil_10t in 120 s
SteelMill_H-Beam (Factory)               Coal 12 + IronOre 8 + Limestone 2 -> lHBeam_6m
```

Copper works the same way: `Mine_CopperOre` → `CopperConcentrator` (30 ore → 1 concentrate) → `CopperRefinery` (3 concentrate → 1 rod coil).

**A transfer point** is `IronOreWarehouse` (type Warehouse, storage 200): IronOre 1 → IronOre 1 every 1 s. Ore delivered there by one vehicle becomes ore that another vehicle can pick up there. This is the pattern for a harbour.

## What our framework can do today

- **New points:** `delivery_points.json` makes a new delivery-point class per entry, with its own recipes (`MutateBpCdo` writes `ProductionConfigs` to the new class default). Clones are placed in the persistent level.
- **New cargo:** `new_cargos` adds cargo rows.
- **Not yet wired:** `InputInventoryShare` (instance links), `StorageConfigs`/`MaxStorage`, `DemandConfigs`, `DestinationTypes`, `MissionPointType`. All of these are plain properties now that their names are known; they go next to recipes in `MutateBpCdo`, and the instance links go into the clone step.

## DASA harbour: boat and truck in one place

Goal: cargo comes in by boat and leaves by truck, and the other way round, at one harbour.
1. **Transfer point:** clone the `IronOreWarehouse` pattern: a recipe X → X in 1 s per cargo that moves through the harbour, type Warehouse, a generous `MaxStorage`. Put the drop/pickup marker where both a boat and a truck can reach it.
2. **Two-mode docks:** if boats and trucks need separate spots, make two points (quay side, road side) with `InputInventoryShare` linking the quay drop to the road-side point, exactly as the steel mill's drops feed the mill.
3. **Routing:** set `DestinationTypes` so harbour output goes to inland factories and stores, and island factories send to the harbour.

### How to test a chain
1. **One cargo, short timers.** Build one producer (timer recipe, 10 s), one transfer point, one consumer, all close together.
2. **Check the chain screen** in game: it should show producer → harbour → consumer.
3. **Deliver once each way** (boat into the harbour, truck out). The harbour's storage should count up, then down.
4. **Then real values:** restore real timers and distances, raise `MaxDeliveryDistance` for inter-island routes, and check the job board offers them.
5. **Saves:** watch save/reload. Points are keyed by their GUID, which is fixed per key (see AGENTS.md), so don't rename keys once shipped.

## Arini roadmap (user, 14 Nov 2026)

- **BoaterTown becomes part of Arini.** It stays a separate plugin for the features (floating, swimming, boat garage); its content (boats, harbours, points of interest) becomes an Arini expansion. Both stay buildable on their own until then.
- **Boat haulage:** cargo by boat between islands and off the island, through harbours like DASA, linked to trucks as above.
- **Recovery missions:** the plugin spawns specific cars in the water; the player recovers them (winch, crane, drag ashore) and delivers them somewhere. Building blocks we already have: the Boats plugin's flood/salvage state (sunk, pulled out, drained), winches, and the BoaterTown plugin's delivery-point spawning.
- **Treasure hunting:** treasure meshes found at random in the water, delivered to a new "Treasure Hunter" point.
  - The cargo is the map's existing military supply boxes (`MilitarySupplyBox_01`), spawned at chosen spots, not supplied by any pickup point.
  - The Treasure Hunter point accepts them through `DemandConfigs`; no recipe is needed.
- **Points of interest:** the user's 18 saved spots are in `dc_work/arini_nodes.json` (placed in the editor as `Node_spot1`..`18`). What each one should become is still to be decided.
