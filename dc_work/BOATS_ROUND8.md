# Boats round 8 (user, 13 Nov 2026, tug in game)

- [x] R1 Sea showing inside the stern hold ("glitching" under the hatch): hold floor -0.85 -> -0.15 m (x1.1 = -17 cm UE), was 92 cm under the waterline
- [x] R2 Buoyancy +15%: tug waterline 0 -> -70 (1.62 -> 1.86, 62% -> 54% under)
- [x] R3 Wheelhouse doors: small see-through still; the strip round the door glass is see-through against the boat
- [x] R4 Deck lamps: bulb cut out of each lamp housing, emissive, a spotlight at the bulb aimed OUTWARD (all point forward now)
- [x] R5 Water cannon floats above the cabin roof: lower it onto the roof (or move to the bow)
- [x] R6 Water cannon sprays regardless / no water supply -> asked moretuning-d8
- [ ] R7 Interior: no tablets / gauges -> boat dashboards (tug + ship panel with tablets; small boats RPM dash)
- [x] R8 Interior lights a bit dim (headlights/high beam: liked, keep)
- [x] R9 Crew door: lower hitbox too big; widen door + opening for room; lower section dark spots -> one colour
- [x] R10 Crew deck bench -> real seats (find in the packs)
- [x] R11 Stern hatch lid bigger than its hole, presses into the deck: cut it to sit IN the opening like the doors
- [ ] R12 UV mapping of decals: check and normalise
- [x] R13 Renders to the user on Telegram for approval
- [x] R14 Swimming animation stops after jumping in / not following waves (also boats) -> moretuning-d8
- Liked: the crew door (opening, hinge, cuts), glass mostly fine, high beam.

## Done (13 Nov)
- R3: wheelhouse door jambs ran only to y 1.85, the panel is at 1.792 -> a 6 cm see-through band; now 1.785
- R9: the pack's own door-frame sides sat 2 mm behind our jamb (z-fight = "dark spots"); dropped along every DOORPOLY edge.
  Doors' collision = one box. Widening the crew doorways tried and DROPPED: the slab is the pack's own, the opening outgrew it
- R4: globes -> HeadLight slot (tug_body GLOBES); QX_DeckLight1-8 plain spots (MTVehicleHeadLight is re-aimed forward by the game)
- R8: QX_CabinLight1/2 point lights (crew room, wheelhouse); d8 asked to switch QX_* with headlights / interior switch
- R5: cannon z 521.5 -> 487.7 (base foot on the roof peak, 3 cm in)
- R6: WaterTank (Brutus tank, Water, 10 m3); d8 adds the sea refill
- R10: SM_BT_CrewSeats (2 Pro Racer pairs facing aft), CrewSeat1-4 moved to (96.1, +-80.3/+-183.7, 187.1)
- R11: lid split at z 1.47 (tug/hatch_inset.py): plate inset 1.2 cm = lid, sides = fixed SM_Tugboat_HatchFrame
- R14: d8 fixed swim montage restart + Gerstner waves (untested)
- Staged BoaterTown_P (game was running); renders sent on Telegram
## Open
- R7 boat dashboards; R12 decal UVs; ship not touched this round
