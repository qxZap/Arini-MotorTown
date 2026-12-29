# DC QA tracker (round of 6 Nov 2026, afternoon)

Status: [ ] open, [x] done in the next build, [-] parked

## General
- [x] Low/high beam: a side with two bulbs = one low, one high (vanilla slot `HeadLight_HighBeam`). Thunder Coupe, Wedge Supercar
- [x] Pop-ups that are high beams only (Velocity R / F40): the pods light on high beam, the lower lamps are the low beams
- [x] Pop-up "white strips" around the lamp: Velocity R, Razorback
- [x] Tailgates open 90 degrees to flat, not hanging down (Crew Hauler and every pickup)
- [x] Tailgate cut incomplete, see-through when down: Sherpa Six, Ironcrest Crew, Dune Runner (less), Crew Hauler (least)
- [x] Pickup wheel-arch flares walk-through (no hull)
- [ ] Off-road tyres and rims way off. Checked: OffroadWheel_01 and Stinger rims are both 1 m meshes, so not the rim size. Need a screenshot (side + behind) to see if it's track offset, tyre physics radius or scale
- [~] Civilian versions: Warden GT (LP_Veh_Muscle_21C, Race Red, no light bar, Stinger base, C0398) kitted, needs import + build. Police Interceptor civilian: its light bar is modelled into the game's Body mesh; needs that mesh exported, the bar cut and re-imported (MTPoliceVehicle SCS node removable)

## Per car
- [ ] Crew Hauler: one bonnet part is walk-through
- [x] Pony Coupe: headlights land on a front piece by the turn lights; the real bulbs do nothing. Rear fender amber should be a turn signal
- [x] Thunder Coupe: two bulbs per side (low + high). No reverse light (maybe the rear logo is what lit)
- [ ] Wedge Supercar: low/high split; its spotlight is wrong; sits on the ground (suspension)
- [ ] Cargo Van: door cut wrong (pieces stay on the body), nothing behind the doors
- [x] Velocity R (F40): white strips; pods = high beam only; tail/brake layout feels reversed, check the real F40
- [x] Sunrise GT: cut wrong, turn signals barely visible, tail lamp lights too many dots (check the real car)
- [x] Razorback: white strips; side ambers dead; badly cut pieces; reverse lights misplaced; a lamp missing
- [x] Shadow Wedge: lower lamps are fog/high beam; pod over-rotates; reverse badly cut; tail and turn not separated
- [x] Kaiju Turbo: the small corner triangles at the reverse lamps are still there
- [~] Cruiser II (solo seat done; wheel/fender + legs open): front wheel not under its arch / not on the steering pivot; one seat only (no passenger); legs should reach the pegs

## Done this round, notes
- Pony Coupe: the real lamps (dark slits 30 cm behind the bumper) light; low beam outer, high beam inner. Rear fender amber still open
- Wedge Supercar: low/high split done; spotlight + ride height still open
- Kaiju: the spikes now take the bumper's own look (they were painted Body_0, body-coloured on a black bumper)
- Cruiser II: passenger interaction removed (solo saddle)
- Lights start just outside their lens (user's method: lit faces' centre + normal x lens depth); signals aimed down their lens
- Parked: Warden civilian + Police Interceptor civilian need a second kit without the light bar (small pipeline addition)
- Parked: Cruiser II front wheel. Fork + fender ride on the handlebar (raked axis) while the game steers the wheel about a vertical one; split fork/fender onto FrontArmStaticMesh
- Parked: Shadow Wedge pod "goes further than it should" = the pack's own raised pose (fit 0.0 cm)

## Later (user's method, 6 Nov 2026)
- See-through check for every mesh, moving or not: factory/gaps.py written (weld by position, open-edge loops -> gaps.json with centre/perimeter/size). Doors and tailgates come out closed (0 holes). Bodies list the open underside too: next is filtering by visibility

## Confirmed good
Obsidian Ray and Crimson Rotor pop-ups ("purely amazing"). Warden Pursuit is a Mustang again. Plates fixed.
Sherpa Six pivot "okay now". Thunder Coupe brake, turn and fender amber work.
