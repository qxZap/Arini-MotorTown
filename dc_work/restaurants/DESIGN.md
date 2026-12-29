# Takeaway, playable restaurants, highland mines: design (27 Dec 2026)

Parts A and C are staged as sources for the next island build (27 Dec evening); part B is not approved and not started. No part has been seen in game. Look at `mockup.html` (also `Downloads\BT_restaurant_mockup.html`) and `Downloads\BT_mining_map.png`.
Everything marked **unproven** needs one small test in game before the real work.

## Staged for the next island build

- **In it:** 3 mines, the concentrator, Dorna Pizza, Golden Wok, Palazu Kebab, Palazu Bakery, 13 new cargo rows, new recipes at existing points, and the homes.
- **Homes switch:** `MTMI_HOMES` in `.env`: 0 none, 2 the test pair near Palazu (now), 999 all 66. Then a full island build.
- **Map icons of homes:** the icon table has no row for `Resident_C`, but the always-on point icons are drawn by game code I could not read. So the test pair decides.
- **Unreal level:** `/Game/Mangalia/Mangalia_Highland`, made 28 Dec 2026: mines, concentrator, shops, all 66 homes and the 3 bus terminals (202 actors). It is the source now: edit there, not in the `mp_Highland` / `mp_Takeaway` / `mp_BusTerminals` shards.
- **Waiting for the user:** moving the pizza and burger markers in `Mangalia_S_East` (`dc_work/metropolis/level_merge/level_merge_restaurants.json`).

**Test in this order**
1. The world loads.
2. The two homes by Palazu: a person at the door, an order from Palazu Pizza or Golden Wok, the pay, and whether the zoomed-in world map shows new icons.
3. A loaded dump truck on the copper way (20 %), then nickel and tin (29 %).
4. The ramps onto the mine pads.
5. The concentrator: 10 ore in, 4 concentrate out.
6. If all is well, `MTMI_HOMES=999` and build again.

## In short

| | What you get | Where it lives | Without the other mod |
|---|---|---|---|
| A. Takeaway | food and parcels to front doors, paid by time | the island build (points and cargo rows) | works alone |
| B. Restaurants | counter, order pool, three kitchens, co-op | own mod: pak + plugin, like the Electrician | no island: the Mangalia shops stay shut; one shop by vanilla Pizza Jeju keeps the mod useful |
| C. Mines and phones | three off-road mines down to phones in city shops | the island build | works alone |

A and C must be in the island build: only one pak can own `Jeju_World`, and delivery points sit in it. Neither needs B's plugin.

## A. Takeaway

**How vanilla does it** (0.7.21 game files)
- Homes are `Resident_C` points: 223 on Jeju. They take Food, SmallPackage and Furniture from up to 5 km.
- Pizza goes 100 m to 2 km, burgers 100 m to 1 km.
- The clock is in the cargo row: 30 s plus the route at 40 km/h (50 for the premium ones). In time pays a tip of 1-3 (premium pizza 1-4, signature burger 1-5). So "pay by time" already exists, no plugin needed. How the tip is worked out inside that range is not known.
- Vanilla pizza and burger shops have 12-44 homes within 2 km.

**What is missing here:** no `Resident_C` stands on Arini or Mangalia. Palazu Pizza and Palazu Burger sell only to four office lobbies. The roughly 20 grocery makers have five takers.

**Add these homes** (at existing `Home_` markers, which already stand at real doors)

| Place | Homes there now | Resident points | Food shop |
|---|---|---|---|
| Mangalia, round Palazu | 92 within 800 m, 410 within 1.6 km | 40 | Palazu Pizza and Burger (exist), Golden Wok, bakery |
| Dorna | 66 | 12 | new Dorna Pizza |
| MicroVille, Valley Trailer, Alpine Rescue, four more villages | 8-16 each | 2 each, 14 in all | none: groceries and parcels, up to 5 km |

66 in all. Limits:
- **Jobs:** a save with about 2,000 or more open jobs stopped making new ones (17 Dec). Give each home `MaxDeliveryReceiveCount` 3, so at most 198 more.
- **Map icons:** too many crashed the map once (806FB3C3287F). I do not know if homes draw one. Check on the first test.
- **Unproven:** `Resident_C` and `CourierService_C` were never cloned by us. Test one home first.

**New takeaway cargos.** Each is a copy of the pizza row (clock, tip, 2 km). In this first version all look like the vanilla grocery bag; the meshes below come later.

| Cargo | Mesh already in the vanilla pak | Shop |
|---|---|---|
| Noodles | `PolygonShops/Food/SM_Prop_Food_Takeaway_Bag_01` | Golden Wok (sign `SM_Prop_Sign_Chinese_Noodles_01`) |
| Kebab | same bag, `Kebab_Rotisserie_01` in the shop | kebab shop |
| Donuts | `PolygonPoliceStation/SM_Prop_Donut_Box_01` | bakery (`SM_donutsBoard_01`) |
| Coffee and croissant | `SM_Prop_Coffee_Cup_Tray_01`, `Food_Croissant_01` | bakery |

**More courier work:** homes also take parcels, groceries and furniture, so the same 66 points open those too, and `PhoneBox` from part C. Scooters: vanilla `DeliveryScooterSpawner` exists, never cloned by us; one per food street.

Risk: a new cargo row that no point uses crashes the load, so rows and points ship together (`safety_dps`).

## B. Playable restaurants

**Smallest version worth playing:** one shop (Golden Wok), one counter, two cook places, three dishes. Pizza and burger follow with the same code.

**One order, start to end**
1. F at the counter: people queue, the front one says what he wants, **Take order**.
2. The order goes on the board for everybody. **Take this one**: it is yours, the others see your name.
3. Cook it. **Give** hands one station to a mate, for example you the wok and he the noodle pot.
4. Back at the counter, **Hand over**: paid.

**The kitchens** (all three playable in the mockup)

| Kitchen | Stations | What you do | Differs by dish | What you see |
|---|---|---|---|---|
| Chinese | noodle pot, wok, five bowls | bring to the boil and drop the noodles; fry and toss; lift the noodles; box it | thin or thick noodles, ingredients, wok heat | bubbles, steam, noodles turn yellow, foam rises and boils over; food browns, dark smoke if not tossed |
| Pizza | dough bench, stone oven | hold to roll the dough; sauce and toppings; bake; take out | crust, toppings, 240 or 300 degrees | dough grows to the ring and tears; cheese melts, crust browns, smoke |
| Burger | grill with a hot and a gentle side, fryer, assembly | lay and flip the meat; fries down and up; stack as ordered | one or two patties, fries, stack | meat and fries change colour, smoke when burnt |

**Tolerance.** Done = 100 %. Full marks from 75 to 125 % (wok 65 to 145 %, pizza 78 to 122 %), then falling to nothing at 170-205 %. Wrong or missing ingredient: noodles lose 40 % of the ingredients' part, a wrong pizza topping 12 % of the toppings' part.

**Pay** = menu price x quality x speed
- quality: 0.5 + 0.7 x quality; under 30 % the guest refuses, no money
- speed: 1.25 while more than half his patience is left, then falling to 0.7

| Beef noodles, price 700 | Pay |
|---|---|
| perfect and quick | 1,050 |
| quality 79 %, quick | 920 |
| quality 50 %, a quarter of the patience left | 580 |
| quality 25 % | 0 |

Alone you get all of it. Together: 40 % to the counter, 60 % shared by stations cooked. Capitalist Economy's factor comes on top, as for the Electrician (its easy jobs pay 2,000-4,050, driving included).

**Several players**
- The server or host owns the list: orders, who holds what, quality, pay. A client only asks: "take 14", "give the wok to Mia", "14 finished".
- Requests are handled one after another. An order or station that has a holder is refused, so two people can never both get it. The mockup has this same rule and tests it.
- Left the server, or walked over 25 m away: his orders and stations go free. Half-cooked food is lost.
- Quality is worked out on the cook's PC and capped by the server (0-100 %, never faster than the dish can cook). Someone could still cheat; fine among friends.

**Messages: the honest state.** The Electrician has no messaging at all. Jobs come from the clock, repairs are known only to the PC that did them, and a client on somebody else's server gets **no pay**. So this part is new.

| Route | State |
|---|---|
| Steam messages between players (CB Radio uses it) | used by our plugin; good for a player who hosts. The dedicated server has no part in it today |
| Hidden chat line to the server (`ServerSendChat`) | the function exists, but our loader does not see the player controller's network calls (noted in boats.cpp), so it needs its own hook. Unproven |
| Replicated levers (deck panel) | tied to a vehicle within 30 m. Not suitable |
| Pay to a client (`ClientGiveReward`) | works for the host's own player. To another player: unproven |

Plan: a small test plugin with one claimable order, first host plus one guest, then the dedicated server. No restaurant before that works. A server without the plugin keeps the shop shut, so nobody earns by himself on it.

**People queueing.** The Mangalia walkers are drawn on each PC separately and already have walk and idle animations. Standing in a queue is a new, small behaviour: the server sends the guest list, every PC shows the same people in the same places. Not tested. They stay out of the street crowd's count.

**Kitchen props**

| Already in the vanilla pak | To model |
|---|---|
| `PolygonShops`: pizza ovens (2), grill, deep fryer and net, stove with oven, prep tables (4), counter with food tubs, extractor, sink, drinks machine, menu screens, cash registers, knife, kebab spit | wok with handle |
| Food: raw and cooked patty, bun, lettuce, tomato, onion, bacon, fries, pizza dough / raw / cooked, burger box, takeaway bag, bowl, tray | noodle basket |
| Pots: `SM_kitchenPot_02`, `SM_Prop_CookingPot_01_Preset`; pan `SM_kitchenPan_001`; `SM_Prop_CuttingBoard_01` | noodles: raw, cooked, in the box |
| Signs: noodles, pizza, burger; `SM_Prop_Food_Truck_01` parts (stove, fryer) | paper noodle box, pizza shovel, spatula, ladle |

I read names in the pak list, I did not open the meshes: sizes and pivots are unchecked. The cooking is drawn in the window (pictures, like the deck panel), so the props are only the room.

Keys: F opens, Esc or X closes, mouse for everything. Nothing on screen when the window is shut.

## C. Highland mines to phones

**Three mines, no road to any of them.** Final positions, measured on the exported ground (`highland_sites.json`).

| | Nickel | Tin | Copper |
|---|---|---|---|
| Editor position (m) | -6091, 2573 | -6595, 3317 | -4924, 1798 |
| Off-road to the concentrator | 2.5 km | 3.4 km | 1.3 km |
| Steepest climb | 29 % | 29 % | 20 % |
| Steepest side slope | 36 % | 27 % | 15 % |
| Trees and bushes cleared from the lane | 110 | 194 | 99 |

- Copper moved 300 m from the spot on the map picture: the ground there was too uneven for a pad.
- The concentrator is at -5361, 613, with a 60 m way to the road. The mine ways never come nearer than 65 m to a road.
- Each site has a levelled pad and a ramp (9-23 %). The ways are not paved, only a lane without trees.
- Unproven: whether a loaded dump truck gets up 29 % on snow and dirt.

**The chain** (`chain.py` checks it: every input has a source, every product a taker, homes on or off)

| Step | Where | In | Out |
|---|---|---|---|
| 1 dig | three new mines | nothing (as Iron Quarry: 4 per 2 min) | nickel, tin, copper ore |
| 2 concentrate | new Highland Concentrator | 10 ore | 4 concentrate |
| 3 metal | South Depot (exists) | 3 concentrate | 2 battery pallets, 2 solder pallets, or 6 copper coils |
| 4 over the sea | Braila Port, Agigea Terminal (exist) | same goods in and out | |
| 5 circuit boards | Navodari Steel Works (exists) | 1 copper coil, 5 plastic (made in Navodari) | 6 circuit board pallets |
| 6 phones | Mangalia Logistics Park (exists) | 2 boards, 1 solder, 1 battery | 4 phone pallets |
| 7 shops | Tomis Mall (exists) | 1 phone pallet | 10 phone parcels |
| 8 homes | the points of part A | 1 phone parcel | |

- **Reused from vanilla:** copper concentrate, copper coil, plastic, and the new 0.7.21 `CircuitBoardPallet` with its exact recipe (`Factory_Electronics_Biyang`).
- South Depot already turns 3 copper ore into 2 coils. Through the concentrator 10 ore give 8 coils instead of about 6.7, so the stop is worth it.
- **Nine new cargo rows** (and four foods from part A): copper, tin and nickel ore (copies of the vanilla copper ore; copper has its own row so vanilla copper pay stays as it is: dump load, same surface), two concentrates, battery, solder and phone pallets, phone parcel. Copies of existing cargos, so no new model is needed; own looks can come later.
- Four new points; existing ones get recipes. Without part A the parcels have no taker: then the mall just sells the phone pallet.

**Pay per unit**

| Cargo | Proposal | Beside |
|---|---|---|
| Copper / nickel / tin ore (2.2-2.8 t) | 3,100 / 5,100 / 6,600 flat | vanilla copper ore about 650 per km: this is three times that for each off-road km |
| Concentrates | vanilla copper concentrate, 540 per km | same |
| Battery, solder pallet | 800 per km | copper coil 800 |
| Phone pallet | 280 per km, fragile | circuit boards 280 |
| Phone parcel | 150 + 250 per km | grocery bag 150 + 200 |

Ore must be flat pay: the game counts road distance, and there is no road. Our own `pricing.py` would give about 176,000-225,000 per ore unit; I left it because one dump load would then beat everything else in the game.

## Order to build

1. **Island build** with the mines, shops and two test homes (staged).
2. **All 66 homes** once the pair works.
3. **Message test**: one shared order, host plus guest, then dedicated server.
4. **Golden Wok**, then pizza and burger kitchens.

## Your choices

| Question | I recommend |
|---|---|
| Restaurants with or without the dedicated server at first? | host plus guests first, server as soon as the test passes |
| Cooked food also feeds the takeaway stock? | later, not in the first version |

## Files
`mockup.src.html` + `make_mockup.py` -> `mockup.html`; `test_mockup.py` plays it with a real mouse. `highland.py` (sites, homes, shops, all checks) -> the two shards and `highland_sites.json`; `chain.py --write` (cargo rows and recipes); `w_highland_assets.py`, `w_highland_level.py` (Unreal). Old: `mining_spots.py`, `mining_map.py`, `mining_routes.json` (the picture's positions).
