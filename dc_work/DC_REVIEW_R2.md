# Review round 2 (user, 14 Nov 2026) -- one vehicle at a time from here on

Process (user): fix the reported issues first, then go through the reviewed vehicles ONE BY ONE, test each in game;
keep notes of everything wrong. No more "many birds with one shot" batches.

## Open
- [ ] Stepside (SK_Pickup_01): small see-through corner still at the bed rail end (in-game screenshot 63), a grey
      see-through patch low on the same rail end
- [ ] Trail Wagon (SK_Offroad_02): regressions -- white AROUND the headlights instead of inside; bumper and guard-rail
      lamps no longer look like real lamps; wheels not fixed
- [ ] Lumen LMP: headlights fixed, but grey spots round their edges
- [ ] Exotic: rear still raised (render)
- [ ] Wedge Supercar: worse -- front slammed, rear raised a lot (round 1 applied ride_adj [+6 F, +17 R]: +17 lifted the rear)
- [ ] Dashboard colour channel: remove everywhere EXCEPT race cars (F1 / Vortex, GT3, LMP, rally)
- [ ] Viewer: an HTML page that loads a car's model and shows where things are -- seats / driver, dash, rear-view and
      side mirrors, interior lights, wheels -- so the user can give placement feedback without launching the game
- [ ] Tug: a tube/cable running from the stern hatch along the port side to near the crew cabin -> remove it and its collision

## Generic items to check per vehicle (round 1 list, now checked car by car)
glass, reverse light, rear-view mirror, side mirrors, dashboard position, interior light(s), seat position, ride height,
wheels (both faces), paint channels.

## Tug first (user, 14 Nov: "the first vehicle we fix is the tugboat, one by one")
- [x] Bow deck hose removed with its collision (tug_body DROPBOX 7th value = min length)
- [x] Dashboard: free-standing helm console on the wheelhouse floor, face 35-55 cm in front of the glass, 51 deg to the eye
- [x] Passenger (cannon) seat inside-out: mirrored after the normals recalc, winding reversed explicitly
- [x] Both helm seats +6 cm (sat "half inside the humps"), first-person camera with them
- [x] Cannon base open from below inside the wheelhouse: PLINTH bottom cap
- [x] Boarding-stair handrails flickering: posts 4 cm inside the 5 cm rail (were coplanar)
- [x] REVERTED: prop rows filling DRW/Rear meshes -> parts menu leaked to ~30 GB RAM, Kuda wheels, "invalid parts"
- [ ] Water cannon still pushes the tug forward (moretuning-d8)
- [ ] Prop upgrades (Large/XL) still not offered -- needs another approach than DRW/Rear meshes

## Tug, test 2 (user, 14 Nov)
- [x] The cable the user meant: the port deck pipe x -9..-5 model, |y| 2.45, z 1.9 (Trim) -- dropped; the bow hose stays removed
- [x] Widened crew doorways: the hull-number plate left in the top-forward corner -> CLEARBOX_LATE (after triangulation)
- [x] Crew seats off-centre: the Pro Racer seat is centred at X 0.6185, not 0.47 -> CrewSeat1-4 at |y| 63.8 / 200.2 cm
- [x] Interior (cabin) lights brighter: 4500 / 550 (they follow the interior-light switch now, moretuning-d8)
- [x] Cannon swung about a far pivot after NoCollision -> physics body, every channel Ignore
- [ ] Entering a crew seat teleports to the back of the boat (also the ship's captain seat exit) -> moretuning-d8 probe
- [ ] Flooring it: revs stall, wheels slow (moretuning-d8)
- [x] Stairs good, lights good, hatch hinge good, helm seat centred

## Ship (next vehicle, user's notes 14 Nov)
- [ ] Dashboard: the gauges collide with the console face built round them -- no dial faces visible, only the needles move;
      the top camera monitors show nothing (moretuning-d8 asked)
- [x] Captain seat / passengers not centred: ship_seats.py used the seat's X 0.47, it is 0.6185 (every seat 17 cm off)
- [ ] Not buoyant enough (sits too deep, no cargo); engine can't idle (moretuning-d8)
- [ ] Exit from the captain seat -> back of the ship; enter point (moretuning-d8 probe)
- [ ] "Crow's nest, left and right": spots left out by the door editing -> need a screenshot / location

## Tug, test 3 (user, 14 Nov)
- [x] The cable = the BEIGE rope on the port stern deck (426 faces, 204,183,154) -> DROPBOX_LATE; the dark rail removed by
      mistake in test 2 is back
- [x] Crew seats centred now, too low -> +6 cm (193.1)
- [x] Seat exits dump at the stern: moretuning-d8's probe -> leaving the ship's captain seat landed at x -73 m (stern tip):
      StandUp blocked by the seat meshes' own collision -> Helm/Crew/Ship seats ignore Pawn
- [x] Cannon pivot still wrong: set-collision --like had cloned CargoSpace's BodyInstance incl. MassInKgOverride=1 -> dropped
- [x] Stairs: the user's sketch -- cut at the hinge plane (triangle), so folding back does not clip; ship stairs +20%
- [x] Tug gauges not visible / ship dash "collides with itself": tilt baked in the mesh -> mesh upright, the BP's
      DashboardMeshRotation/Location tilt it about the hinge (the cars' way)
- [ ] Flooring: props slow down ("ESP / traction control") -- not moretuning-d8's thrust; status line now logs rpm

## Ship (next), test 3
- [ ] Parts menu still leaks RAM on the big ship (after the DRW revert) -- user suspects the Kuda wheels (Wheel4 clone?)
- [ ] Captain inside the seat: forward + up; tablets not facing the head; monitors dim/black (exposure?) -> lower, near the dash
- [ ] Doors: no permission / too far; can't use the ramp or stairs control panels (too far, same channel as the ramp?)
- [ ] Tower glass shows dark spots; grey cubes round it block walking; some detexturing
- [ ] 3 props wrongly placed (screenshot: underwater)
- [x] Stairs 20% longer

## Tug, test 4 (user, 14 Nov, 4 screenshots)
- [ ] Wheels stick much less ("way better"); "in general still wheel part issue" (parts menu?)
- [ ] Water-cannon pivot still wrong (CannonMount r12 did not fix it)
- [ ] Lower-deck crew door, inside: an extra plane/strip of the old frame left at the door after the 1.2 widening (pic 1)
- [ ] Utility slots: deck ones further INSIDE the boat, all in ONE row; drop the one behind the captain's cabinet
      (Utility9 in the wheelhouse, pic 3); the tanks look stretched in width -> taller/rounder
- [ ] Wheelhouse window cuts: looking down through the glass you see the ship -- nothing solid between glass and hull
      (sill/jamb not closed under the glass)
- [ ] Stairs: shape good, but see-through: hollow inner layers ("fake 3D") -> closed solids
- [ ] Stern: the flat chamfer panel inside the bulwark corner (pic 4) -> round it, more crew space
- [ ] Wheelhouse: more seats -- at the back, two facing two with a table between
## Ship, test 4
- [x] Stairs: correct shape
- [ ] Tower glass "turned from dark to white"
- [ ] Everything else still open (see SHIP_CHECKLIST)
## GENERAL RULE (user): anything 3D is a closed solid (box/prism), never a plane or open shell -- no gaps, no see-through
- [x] Capsize: user to moretuning-97 directly -- a capsized boat STAYS over and floods (Boats 2561581 / 3973039); cargo
      lift bug fixed (cargo added its own lift; deck cargo uncounted) -- the tug should carry a 10 t coil now
- [x] Utility: Utility9 (wheelhouse) dropped; deck slots one row |y| 302.5 (config, not built yet). Tank shape = the part's
      own mesh: "taller/rounder" needs the part identified (which one is fitted?)
- [ ] Wheelhouse leaks found by ray test (model m): slot at the front-wall foot x 2.26-2.38 z 3.64 (looking down at the
      front glass); lower corners of the wheelhouse door cuts |y| 2.08, x -0.15..0.77, z 3.9-4.4 -> closed filler solids
- [ ] Crew door ring (pic 1): asked the user open/closed + which part (render sent)
## Ship, test 4b (user): rescale test -- tower at today's size (1.1), the rest of the ship back to 1.0; ramp/stair cuts must
   stay wide enough. Side props wrongly placed (screenshot: prop under the hull side, blades in the hull edge)
## Tug r13b (deployed 14 Nov) -- needs the user's in-game check
- [x] Cargo space = the hold under the hatch only (7.19 m, x -10.17..-2.98)
- [x] Utility: wheelhouse slot gone, deck slots one row
- [x] Stairs: solid step blocks (full run, rise + 10 cm, into the stringers) -- no gaps between/under treads (tug + ship)
- [x] Wheelhouse floor slot under the front glass closed (FILLBOX 1.85..2.62, |y| 1.45, top 5 mm under the floor)
- [ ] Stern rounding: PARKED (user 14 Nov: "skip that removal of the back solid thing for now"); STERNROUND code kept in tug_body, not in build_cmd
- [x] Wheelhouse dinette: SM_BT_CabinSeats, CabinSeat1-4 two facing two + table (back of the wheelhouse, aft of the doors)
- [ ] Cannon pivot: moretuning-97's CannonProbe logs the transforms next session -> fix from data
- [ ] Crew door ring (pic 1): waiting for the user's answer
## Tug r13c (deployed 14 Nov)
- [x] Wheelhouse floor gaps: second filler at the front corners (dense ray test: no gaps left except the door openings)
- [x] Dinette seats: components on the seat centres (|y| 68.2, z +6 cm, like the crew seats)
- [x] Cannon: own SM_BT_CannonBase/Pitch, origin = axis = hinge socket -> turns in place whichever the game uses
- [x] Utility: stern slot (Utility8) dropped; the six slots inside the crew room (2 per side wall between windows, 2 on the aft wall)
- [ ] "Invalid parts" warning: the saved tug still has parts in removed slots -> garage restore / buy fresh
## Tug r14 (deployed 14 Nov)
- [x] Inside-out meshes fixed (orient.py, shared last step): cannon base/barrel, starboard stairs (tug + ship), tug prop legs,
      ship prop shaft -- the "see-through" stairs/cannon were faces pointing in after a mirror
- [x] Window frames v3: only the thin glass BEVEL strips (angled to their pane) duplicated as 1 cm Body_1 solids; strips in a
      pane's plane stay glass (v1 filled panes with white)
- [x] User's hull: starboard wheelhouse wall by the door rebuilt from the mirrored port side; stern block squeezed against the
      hull keeping its base (handedit/hull_fix.py); walk mesh regenerated from the hull
- [x] Utility tanks |y| 160, scale 0.85/1.0/2.0 (taller, narrower)
- [ ] Ship: seat exit now lands right behind the seat (user: OK); rest of the ship list unchanged
## Tug r14c (deployed 14 Nov)
- [x] "Half the windows have no glass": the editor import merged each pane's in/out glass twin (same points) and kept one
      side at random -> hull_fix adds the missing side 1 mm behind (989 twins); verified in the asset: 991 -> 1941 glass faces
- [x] Front two tanks (Utility2/6) lowered another 25 cm (93.1)
- [x] Window frames removed for now (user)
