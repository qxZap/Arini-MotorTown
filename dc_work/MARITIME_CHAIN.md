# Maritime supply chain (17-18 Nov 2026)

The source of truth is `maritime_ports.py` (the PORTS / SINGLES tables). It merges its points into delivery_points.json:
`python maritime_ports.py`, then the Arini build. Positions come from the editor markers. Awaiting the first in-game test.

## How a harbour works

> **23 Nov 2026:** superseded by the module doc of `maritime_ports.py`: ONE point per harbour (the quay's key), no
> InputInventoryShare, its InteractionCube stretched over quay + berth ("span"). The two-point "each lists the other"
> below was the 18 Nov share loop.

Each harbour is two ordinary delivery points that share one stock. The share is `InputInventoryShare`: the vanilla steel
mill carries `[its three drops]`, so it draws on their input stock. No new actor and no special class.
- **Quay point** (`<Port>` / `<Port>_Dock` marker, on the quay): trucks deliver and pick up here.
- **Water point** (`<Port>_Loading` marker, on the water): the vessel delivers and picks up here.
- Each lists the other in `inventory_share`. Cargo delivered on one side lands in the shared pool, and the OTHER side's
  10 s transfer recipe (X -> X) turns it into its own output.
- Because both sides draw on one pool, each cargo flows ONE way through a port: `sea_in` (boat in, truck out) or
  `sea_out` (truck in, boat out). `maritime_ports.py demo` asserts it.
- The receiving side gets `DemandConfigs` (copied from vanilla Factory_Raven, one entry per cargo), so it is offered as a
  destination. Every cargo held is capped at 5000 (`storage`), and `make` recipes keep cargo waiting for the boats.

## The ports

| Port | Boat brings in (to trucks) | Trucks bring in (to boats) | Made there |
|---|---|---|---|
| Dasa (hub, oil) | CrudeOil, LiveFish_01, Container_20ft | Container_40ft, Fuel | 4 x 40 ft / 5 min |
| South Gapa (grain, coal, iron) | IronOre | SunflowerSeed, CornPallet, Coal | 60 seed + 40 coal / 5 min |
| Gapa East Pier | LiveFish_01 | SmallBox, GiftBox_01 | |
| Daejin Port | LiveFish_01 | SmallBox, GroceryBag | |
| Seoguipo | BoxPallete_01, GroceryBag | OrangeBox | 20 oranges / 2 min |
| Oedo | SmallBox | AirlineMealPallet | 10 meals / 3 min |
| Hallim, Pyosun (fishing villages) | BoxPallete_01, Fuel | LiveFish_01 | 8 fish / 2 min |
| Galati (Arini) | SunflowerSeed, CornPallet, Coal, Container_40ft | IronOre, Container_20ft | (its own recipes kept) |
| Braila (Arini) | SunflowerSeed, CornPallet, Coal, Fuel | IronOre, Container_20ft | (its own recipes kept) |
| North Oil Rig (single, liquid) | | | 20 crude / 2 min |
| West Fishing Grounds (single, 5 km W of Dasa) | | | 10 fish / 1 min |

## The chains

- **Grain:** the Jeju farms and silos -> truck -> South Gapa quay -> dump/grain carrier -> Galati / Braila water -> truck
  -> Dorna Beer Factory (takes SunflowerSeed).
- **Iron, the other way:** Arini South Iron Quarry -> truck -> Galati / Braila quay -> ship -> South Gapa water -> truck
  -> the Jeju steel mill's iron-ore drops.
- **Coal:** the Jeju coal mines -> South Gapa -> ship -> Galati / Braila.
- **Oil:** North Oil Rig -> tanker -> Dasa water -> truck -> the Jeju refinery. Fuel: trucks -> Dasa -> tanker -> Braila.
- **Containers:** 20 ft come into Dasa by sea from Galati / Braila; 40 ft leave Dasa by sea for Galati.
- **Fish:** West Fishing Grounds, Hallim, Pyosun -> small boats -> Dasa / Gapa East Pier / Daejin -> truck -> the game's
  live-fish restaurants. moretuning-97's net-fishing loop fills the same boats.
- **Island supply:** pallets, groceries and fuel by tug to the small docks; oranges (Seoguipo) and airline meals (Oedo) back.

## Known limits / to check in game

- **Not enforced:** "small docks are tug-only" is a role, nothing in the game stops a big ship.
- **Distance caps:** MaxDeliveryDistance (point) and each cargo row's Min/MaxDeliveryDistance may cut the long routes
  (Rig -> Dasa is about 25 km). Check the job board first.
- **First test:** deliver one cargo into each side of one pair (Seoguipo) and watch the other side's stock count up.
  The chain screen (MTDeliveryPointChainWidget) should show the link.
