# Round 29 Dec, user's play test ~10:40 (his words, dictated; sorted by topic)
DECK
- "range check for the deck control units doesn't seem to work. I'm not exactly sure if this is happening because I have multiple, but at the back of the ship I can control something at the bow."
POLICE STATION
- "from the police station we're definitely missing from the parking lot some spawners, like a small spawner somewhere ... we have like van 1 and van 2. How about this? Parking spots 10, 9, and 8. Make them parking spots, so that way you can spawn something there. And the rest we'll keep those slots in the future to have purchasable vehicles."
- "absolutely everything [works] besides the police spotlights for the light bars. That is the only missing thing."
MAP
- "on the minimap, the European and the American car dealerships, they're like grass, not buildings on the minimap."
- "you removed the test places near DASA. True, but you also left out here slightly more. There's a bunch of spawns around there. I think there's a spawn for the helicopter around that area. Might want to drop that one. And also inside the DASA harbor, we have 2 shops. We have the diving shop and the ship shop. Drop it."
TYRES (factory-fitted, in the row's Parts)
- normal sports cars (BMWs and such): "should all be the KM425, the super street performance tire. In most of the instances"
- something faster/stronger but heavier (a G-Wagon, an M5), and hypercars / supercars (the Ford GT): KM215
- track cars (GT3, the Brooklands, the Vertex Formula): KM210, the track tyres
- normal cars that are not sports cars: "something much more normal, the performance low profile tire from Vanilla, KM245 or the KM430"
- "I think the M5 doesn't come with the right wheels."
QUICKSILVER SUN ROADSTER (the only car with problems left)
- cannot see the dials on the dash because they collide with the steering wheel; "make the wheel slightly smaller, maybe"; the wheel might be too close to the driver too
- sun visors are floating. "Is there a cover version [closed roof]? If so, fine. Otherwise, grab that shit [take them out]."
- black spots at the rear where it connects with the bonnet
- also a normal car: normal tyres, see above
- "Everything else about vehicles is fixed for the time being."
SHOPS
- electrician shop: way too much light, inside more than outside
- Explorer shop: beaming with light around, not crazy; shadows follow the walls, but reduce the intensity inside
- boat shop and dive shop: lamps at the top make no light at all, and a missing material. "Fix it up."
WHEELS (11:20): "can u bake rubber physics into the wheels we add in just like proxy did for proxy wheels?" + default tyre type of our vehicles to match.
FLASHLIGHT: "does not do anything in caves" -> explore_torch.hpp 900 / 2500 cd underground. SUBMARINE: crash on tp -> null entry in kKit (explore_wrecks2_wip.hpp).

## Build order (29 Dec, noon)
1. Cars helper done -> commit its files.
2. boats build, then `round_1229_island.sh` (full, clone + world map), game closed.
3. `build_lab.py` (aircraft, no Dasa helicopter bay any more).
4. `map_screen/build_pak.sh items` + `weather_radar/build_pak.sh items` again: both carry the item table, which got the police light rows after their picture refresh.
5. merge2.py, install with shop DLLs, publish.

## 29 Dec, 12:20 (user)
- "Hosted player session is not the same with dedicated server. There is still mp tests you gotta do" -> audit + test server + plan: dc_work/tests/DEDICATED_1229.md (helper). Both kinds of session must pass before release.
- Winches as real ropes, no rubber band (own plugin RealRope, all vehicles; helper).
- Harbor Sport "too grippy" -> KM425 (tyre.sh patches the running build).
