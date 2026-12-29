# Boats round 9 (user via moretuning-d8, 13 Nov 2026, after the round-8b fix)

Liked: hull winch hooking works; side-stairs walk-through "perfect"; tug crew seats work (odd-looking, fine for now).

TUG
- [x] 1 Cargo bay: still z-fights between the main deck and the hold under it; "a lot of new squares ... collide with cargo".
      REBUILD clean: one floor, one hold, no overlapping slabs. RENDERS FIRST.
- [x] 2 The white border round the bay -> the deck colour, paintable: one deck material for floor + border
- [x] 3 Big winches (tug + ship) have no collision
- [x] 4 Crew doors: small grey spots at the corners; leftover glass of the nearby window inside the door cut
SHIP
- [x] 5 Winches higher still; a holder/pedestal under each; collision
- [x] 6 Spotlights: drop the random ones; deck floods on the hull and the superstructure where they make sense
- [ ] 7 Grey parts sticking out of the aft tower: remove or fit
- [ ] 8 Crew section: dark windows, not enterable, "no permissions": enterable like the tug's crew room
- [x] 9 Captain's cabin door: a cut but no door -- the tug's door, no new types
- [x] 10 Ship seats "make no sense, look awful" -> the tug's seats
- [x] 11 Tablets in both boats' cabins: map, speed, depth, fuel, heading (static screens; d8 drives live values later)
- [x] 12 Ship captain's cabin "all full white": finish like the tug's wheelhouse
Deploy: game closed only; cargo bay after renders are approved.

## Status (13 Nov)
- 1/2 cargo bay: hatch hole uncapped (HOLES 7th value 0), hold panels 7 cm under the deck, deck green = paint Body_2 "Deck"
  (@up), coaming/frame/lid on Body_2 too; renders sent on Telegram -- HOLD until approved
- 3 drum meshes get convex collision (both boats' winch parts); 5 ship drums +87 cm, winch bed sized to the 5.5 m drums
- 4 DOORPOLY: corner fills take the frame colour; the cut clears everything inside the outline through the wall's depth
- 6 ship: 10 QX_DeckLight floods in SM_BT_ShipFloods housings + QX_CabinLight1/2; old dome lamps/floods removed
- 7 likely the old dome-lamp housings (removed) -- confirm
- 8 waiting on d8 (which interaction says "no permissions")
- 9 ship doors = the tug's wheelhouse door (steps/shipdoors_tug.py)
- 10 19 Pro Racer seats (boatseats/ship_seats.py), benches/box chairs out of panels + walls
- 11 tablets: factory/tablets (T_DC_BoatTablet, M_DC_BoatTablet), tug ledge + ship console
- 12 bridge RETEX (tug_body env RETEX)
- Staged BoaterTown_P (game running). Also staged Biceps_P: roof/body parts removable on all 142 rows (dc_tables make_optional)
