# Big ship (Coastal Freighter) -- checklist, user 14 Nov 2026

Status: [ ] open  [x] fixed and built (needs your in-game check)  [?] waiting on the Boats plugin session (moretuning-97)

1. [x] Dashboard (15 deg like the cars, dials/needles/screens proud of the face -- were recessed and hidden): dial text not visible -- needles move, numbers/limits hidden ("below the rest of the dashboard")
2. [?] Engine cannot idle (97: governor now every frame + MaK IdleThrottle 0.35, Boats f7fc7a7 / MoreTuning d0f98a61e)
3. [?] Leaving the captain seat drops you behind the boat (fix never fired: stock seats report index -1; now found by name DriverSeat, Boats f7fc7a7)
4. [x] Stairs r12: triangle rail per the user's sketch, no post at the hinge (every part cut at the hinge and closed on its own; checked: no open edges): shape (the triangle cut) + sides see-through (not full blocks)
5. [ ] Grey cubes round the tower block walking -- not found in the hull/parts renders: NEED A SCREENSHOT
6. [ ] Doors: no permission / cannot open (InteractVolume tried and REMOVED: it blocked entering the captain seat)
7. [x] Tower windows black: the pack paints them dark grey -> recoloured to the bridge glass blue (36 faces, RECOLOUR)
8. [x] Top section grey: the bridge-interior RETEX also hit the OUTER walls -> walls must face into the room now
9. [ ] Cannot board the ship
10. [?] Monitor cameras no longer show anything
11. [ ] Door frames square where the doors are rounded
12. [ ] Glass only from outside, none from inside
13. [ ] Stair control panels too far / don't work (the ramp's does); panel boxes x3 kept, InteractVolume removed
14. [ ] Deck spotlights aimed the wrong way (not on their holders); the front-left one near the bow tip is outside the boat
15. [x] r12: dashboard raised by its own height again, captain 8 cm forward + 6 cm up, monitor bar tilted 30 deg back
16. [x] r12: floods' brackets under the housing, bow floods moved inboard (y +-14.9 m)

## Crash 0x17fff8 (+19b9da9) -- moretuning-97's dump analysis, 14 Nov
FUObjectArray::IndexToObject on a destroyed object (InternalIndex -1): a weak pointer set from a dangling raw pointer, on the
game thread, no plugin frames; three times, each ~8 s after a boat first appears (when fitted parts / child actors spawn).
Suspects on our side: the ship's moved FrontDomeLightSlot (child actor FrontDomeLight_2m_C), cloned seats/doors, panel
interactables pointing at respawned objects. Boats layout dump turned off (DumpLayout=0) to separate it: if crashes go on,
it is the content.
Lead (5/5 crashes): each 1-3 s after the Swim plugin starts swimming / jumps out; the last 3 at BoaterTown garage G1's spot
(-893765 1154285, 1 m over the sea) right after a vehicle spawn -> Swim's SetMovementMode(Flying) on a stale floor contact
of the destroyed vehicle. Sent to moretuning-97 (Swim grace period / garage on the quay). Workaround: swim.ini Disabled=1.

## 15 Nov 2026 (Arini2 took over from the old Arini session)
- [x] Masses (game ~1.2x real): tug 455 t body (~480 t live), ship 5,950 t body (~6,000 t live), fishing boat 9 t, tender and
  speedboat 300 kg body (~1.1 t / ~1.4 t live). Boats plugin forces scale with m0, so handling is unchanged; reserve (k-1)*m0.
- [x] Spare wheels like the Zero bike: non-prop wheels have StaticMesh None, no fitted part, no query (all five boats).
- Still open on the ship: 5 grey cubes (needs a screenshot), 6 doors no permission, 9 can't board, 11 square door frames,
  12 glass from inside, 13 stair panels too far, 14 spotlights, props placement (3 props underwater?), parts-menu RAM leak.

## 15 Nov 2026 (later)
- Stair panels moved into the bridge's back (x -5960, y +-150, floor 1844); GwPanelSeatS SeatIndex 11 -> 17 (it shared the ramp panel's); 3x box scale dropped; gangways Interaction=Ignore. Ramp panel unchanged (it works). Awaiting game test.
- Parts-menu RAM leak suspect: the ship was the only boat with 5 wheels (Wheel4 added for a third prop). Centre prop dropped (user's call): Wheel2 now the starboard wing prop, Wheel4 gone, 4 wheels. boats.ini PropWheels = Wheel2,Wheel3 (moretuning-97). Centre shaft bracket on the hull is left bare.
- Fishing boat: drag 0.32 / thrust 0.32 (same 35 km/h, +44% push), via boat_physics "drag" override.
- 15 Nov: ROOT CAUSE of 6/9/13 (doors, boarding, panels): MT drops a vehicle's interactables beyond ~20 m from the actor origin (probe: 19.5 m works, 26.1 m not; moretuning-97's InteractProbe log). Origin moved into the tower by shift-root-children (+5500,0,-900, last op); Boats hull box + bay moved to match; all three panels on the bridge's back. Awaiting game test.
- Parts-menu leak: UObject count climbs (192k -> 521k in 50 s) when the parts screen opens; not the wheel count, not the wheelbase. Next: Boats plugin off (A/B).
- 15 Nov tower round (user list): ship/ship_tower.py (wired at the end of tug/build_ship_cmd.sh) replaces the crew block's walls on hull + walk: 12 cm closed-solid walls, one window size (0.9 x 0.75) with 2 cm glass panes (slot Windows), mess + new storage room (floor 14.2 m, second aft walkway, door DoorLoungeAft), Utility8/9 cabinets in it (Utility9 = the game's last slot). Bridge doors hinged on the forward edge (shipdoors_tug mirror + Tavan donors swapped); door frames cut to the rounded outline (tug_body DOORPOLY, "x@" X-walls, "!" outer corners). Panels on the console beside the dash (y -200 / +200 / +320). Exhaust sockets at the pipe mouths (-5360, +-380, 2232 pre-scale). Beacons on the mast's top cross-arm. Centre prop shaft removed (struts.py). Previews: factory/interior/tower_shot.py (NOPARTS=1 HULLFBX=...).
- Still open: grey boxes (no screenshot yet), prop centring (wait for moretuning-97's raw prop probe), parts-menu leak (loader class breakdown next run).

## 15 Nov round 2 (user: panels forward, door behind the captain, grey cube, wrong cutting, lifebuoys, z-fight)
- DoorBridgeAft: the pack's bridge aft opening (y +-0.525, z 16.96-19.18, wall -55.0..-54.28), DOORPOLY x@ frame, mesh = mess-door recipe 1.077 x 2.244, component at (-6039, -57.75, 1987.6).
- Panels x -5400 -> -5375.
- ship_tower.py cuts per loose part: lifebuoys/hooks/posts whole, <=10-face wall plates removed whole, shells split on the cut planes; pack skin within 6 mm of the new walls removed; side walls butt the end walls. zfight check (scratch zfight.py): 0 in the hull except 12 door-frame slivers <=20 cm2.
