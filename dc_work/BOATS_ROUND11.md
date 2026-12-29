# Boats round 11 (user, 14 Nov 2026, tug in game)

Liked: winches have collision and look right; the radar spins.

- [x] T1 Cargo hold: walls follow the hull 30 cm inside it (tug_body HOLDW), |y| 2.4 -> 2.4..4.2 (widens forward); cut/clear/collision in 0.25 m slices
- [~] T2 Stern floor: no crack found from above (red-background render); the hold floor was one 6.8 x 4.8 m face, now 0.25-0.5 m strips -- needs an in-game look
- [x] T3 Crew cabin windows: inside the cut is straight, outside it is curved -> a square edge; inside shows 2 windows per side,
      outside 3 -> every window open from inside, following its own outline
- [x] T4 Starboard Utility4 (and 5) at |y| 286 overlapped the aft cabinet wall by 9 cm -> 302.5 like port
- [x] T5 (cluster under the centre window, in front of the driver, off the trim plates by the side windows) Dash tablets sit behind black pieces on the ledge -> move them to the driver's side, clear of everything
- [x] T6 Helm seats: the right (passenger) one looks reversed -> mirror the left (driver) seat to the right
- [ ] T7 Mast beacons flash all together, too many -> sequential: greens, then reds (moretuning-d8, plugin)

SHIP (user, 14 Nov)
- [x] S1 (sides x -4800 |y| 1650 z 1268 fwd +-4 deg out; back on the stern rail x -7228 z 1262 pitch -35) Cameras: side ones at the far right / far left (the hull's widest beam), looking along the length; back one at the very
      stern, pointing down a little
- [x] S2 (driver seat +95 cm on a tall pedestal with a footrest; eye ~2055 = mid glass 1990-2115) Driver sits too low: head at the middle of the windshield, so the cameras and gauges read as easily
- [x] S3 (bridge back row PS3-6 removed, mess seats renumbered 13-16) Too many seats at the back of the captain's cabin -> drop the extras
- [x] S4 (QX_CabinLight3-6 mess quarters, 7/8 aft stairwell) No lights in the lower decks ("coastal thing"), you cannot walk around -> interior lights
- [x] S5 (console-wide sloped instrument face, 37.2 deg toward the driver, hinge on the console front edge, top on the sill, wedge in the console texel) Gauges (RPM etc.) not visible from the helm -> the panel up in the driver's sight line

## Round 11b (user, 14 Nov, after testing 11)
- [x] Ship first person inside the raised chair: CockpitCamera moved +95 cm with the DriverSeat (it is its own component)
- [ ] Ship doors/seats "no permission" (also third person; predates round 11) -> moretuning-d8's interact probe is installed, needs one test
- [x] Crash: same stack overflow as 12 Nov 22:31, both ~1 s after the Swim plugin's "jumped out of the water" next to a boat
- [x] Tug underside "grey, rubbery": broken split normals from the hold cuts -> faces round the cuts and every downward face get flat normals
- [x] Tug hatch "flew away", pivot mid-boat: import_tug.py's hatch socket calls sat inside a comment (TUGHATCH False) -> fixed
- [x] Hold: longer, not wider -> width back to |y| 2.4, x -9.38..1.9 (11.3 m, was 6.8) under the crew room; cargo space 11.91 x 4.98
- [x] Crew-room cabinet wall (Utility3) removed; a cabinet slot Utility9 inside the wheelhouse (aft port corner); U7 stays roof fuel
- [x] Crew doors 20% wider (DOORSTRETCH + DOORPOLY/holes/walls from the hinge edge)
- [x] Seat at the back of the wheelhouse (PassengerSeat1) removed; cannon seat faces forward (sat 90 deg left)
- [x] Tug console: the two black tablet boxes removed; one console on the front wall under the glass, 24 deg toward the driver
- [ ] Beacons slow cycle (red, 5 s, green, 5 s): moretuning-d8 shipped (Boats 9270dca)
- [ ] ESC/TC off on boats, cannon pushes the boat forward, prop upgrades not offered: asked moretuning-d8 (plugin/runtime side)
