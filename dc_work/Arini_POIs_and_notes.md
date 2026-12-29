# Arini POIs and notes (14 Nov 2026)

Placed in the Arini editor level (folder POIs) by dc_work/editor/place_arini_pois.py.
Re-run in the UE Python console: exec(open(r"D:/MTLiveMap/dc_work/editor/place_arini_pois.py").read())
Game = editor + (-512003, 123148, -22180) cm. The level is not saved by the script.

| Spot | Game X | Game Y | Game Z | Editor X | Editor Y | Editor Z | Saved | Placed as |
|---|---|---|---|---|---|---|---|---|
| spot1 | 489154 | 1242702 | -22461 | 1001157 | 1119554 | -281 | 21:47 | POI_spot1 |
| spot2 | 488225 | 1241826 | -22459 | 1000228 | 1118678 | -279 | 21:48 | POI_spot2 |
| spot3 | 492432 | 1240138 | -22757 | 1004435 | 1116990 | -577 | 21:48 | POI_spot3 |
| spot4 | 245256 | 1562442 | -21236 | 757259 | 1439294 | 944 | 21:49 | POI_spot4 |
| spot5 | 245548 | 1563234 | -21225 | 757551 | 1440086 | 955 | 21:50 | POI_spot5 |
| spot6 | 247783 | 1561092 | -22720 | 759786 | 1437944 | -540 | 21:50 | POI_spot6 |
| spot7 | -818594 | 1177603 | -21902 | -306591 | 1054455 | 278 | 21:51 | POI_spot7 |
| spot8 | -819549 | 1177116 | -21912 | -307546 | 1053968 | 268 | 21:51 | POI_spot8 |
| spot9 | -822151 | 1190451 | -21902 | -310148 | 1067303 | 278 | 21:52 | POI_spot9 |
| spot10 | -820699 | 1194433 | -21902 | -308696 | 1071285 | 278 | 21:52 | POI_spot10 |
| spot11 | 82736 | -574665 | -22673 | 594739 | -697813 | -493 | 21:54 | POI_spot11 + POI_OilRig (oil rig, at sea level) |
| spot12 | -10257 | 170355 | -22466 | 501746 | 47207 | -286 | 21:56 | POI_spot12 |
| spot13 | -337688 | -15159 | -22167 | 174315 | -138307 | 13 | 21:58 | POI_spot13 |
| spot14 | -339677 | -16349 | -22038 | 172326 | -139497 | 142 | 21:59 | POI_spot14 |
| spot15 | -126916 | -138211 | -22002 | 385087 | -261359 | 178 | 22:00 | POI_spot15 |
| spot16 | 260120 | 81567 | -22112 | 772123 | -41581 | 68 | 22:02 | POI_spot16 |
| spot17 | 260254 | 80349 | -22445 | 772257 | -42799 | -265 | 22:02 | POI_spot17 |
| spot18 | 391755 | 1013545 | -22276 | 903758 | 890397 | -96 | 22:04 | POI_spot18 |

Groups by position: spots 1-3, 4-6 (north), 7-10 (west, near the BoaterTown harbour), 11 (far south at sea: oil rig), 12-18 single spots.
Oil rig spot is a guess (spot11): change OILRIG_SPOT in the script and re-run to move it.

## Your notes (from our chat)

- BoaterTown becomes an Arini expansion: the plugin keeps the features, Arini gets the content. Both can still ship separately.
- Boat haulage: cargo by boat between islands and off the island.
- DASA harbour: pickup and delivery for boats AND cars in one place, linked, so cargo moves boat <-> truck (transfer point like the iron-ore warehouse: X in -> X out).
- Cargo chains: generators -> processing -> other destinations, interconnected (how it works: dc_work/CARGO_CHAINS.md).
- Recovery missions: the plugin spawns specific cars in the water; players recover them and deliver them.
- Treasure hunting: treasure meshes at random spots in the water; a new Treasure Hunter delivery point takes them. The cargo is the map's military supply boxes, spawned at chosen spots, not supplied by any pickup point.
- These spots become POIs. What each one should be (house, work place, bus stop, delivery point...) is still to decide.
- Swimming plugin: off until Sunday 15 Nov (moretuning-97 retries it).
