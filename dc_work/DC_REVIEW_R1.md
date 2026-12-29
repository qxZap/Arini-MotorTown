# DC cars review round 1 (user, 13 Nov 2026)

User note: when something rides too high/low the user gives the in-game suspension offsets that made it look right
("+6 front -3 back" = what they dialled in) -> bake those into the car so it looks right at 0.

## GENERAL RULES (apply to every car)
- [ ] G1 Light spots: for EVERY emissive lamp area, measure its real shape/position and put the light just in front of
      it (outside the body, same side: a right lamp's light on the right), never colliding with the car.
- [ ] G2 Interior light: ONE, centred in the cabin at the roof, pointing down (slight tilt for the shape). Two only for
      4-5 seaters with a rear row (front between driver/passenger + rear between the rear seats). None on race/rally
      cars. Hardtop/removable roof: on the windshield header so it still looks right roofless, or only with the hardtop.
- [ ] G3 Rear-view mirror (cars that have/can have one): roof top-centre right before the windshield, not on the glass.
- [ ] G4 Side mirrors: use the model's own mirror glass (its own material/colour) cut out cleanly as the functional
      mirror at its exact position; no extra mirrors added in the wrong place. Missing on almost every car.
- [ ] G5 Glass double-sided on every vehicle (windshields see-through from inside: Biceps, Oval King, ...).
- [ ] G6 Wheels: inner AND outer faces (see-through/white spots from inside: Trail Wagon, Exotic, Brooklands, Vortex);
      rim-to-tyre fit checked on both faces, not only the outer.
- [ ] G7 Paint channels listed only if painting them changes something (no Body_2/Accent/Dash/Window Trim slots that
      paint nothing; window trim -> body colour). Every car that should be paintable must actually be.
- [ ] G8 Part de-dup: identical parts across body kits (same bumper in two kits) dropped; clean, renumbered listing.
- [ ] G9 Aero sim: from each part's MESH compute drag coefficient + front/rear downforce (generic: mesh in -> tuning out),
      by part type (front bumper, roof, spoiler, ...).
- [ ] G10 Sport cars: stiffer suspension overall; race cars stiff.
- [ ] G11 Race/naked cars: no spotlights except tail + brake (F1, kart, Brooklands: none at all except as stated).
      No reverse light on NASCAR/Le Mans; no turn signals on Le Mans / naked bike.
- [ ] G12 Single-seaters: no passenger seat interaction (Vortex, Oval King: seat interaction with no seat).
- [ ] G13 Cut parts (tailgates etc.): redo with the boat lessons -- no see-through, no cutting into lamps, clean filled
      edges. Stepside Pickup's tailgate cut eats the tail lights.
- [ ] G14 Seating: drivers sink into cushions/backrests on many cars -> sit ON the seat (raise / move forward).

## PER CAR
GravelStorm (rally): seat too low; wheel up a bit; driver too deep in seat; add reverse light; drop interior light;
  rear-view mirror on glass -> top middle; side mirrors; headlight lights only half the lamp -> full lamp;
  drivetrain AWD only (no 4L). Nav + dash good.
WedgeSupercar: front slammed -> +6 F +17 R; rear-view mirror mesh exists but no component; side mirrors; dash too close
  to the wheel -> in the car's dash; character too big; 2 interior lights -> 1, centred top (one is outside the car).
ZapSport (bike): seat too far back; add foot pegs/holders; dash doesn't turn with the steering; drop turn + reverse
  spotlights (naked bike); handlebar not on the steering (turnable) component; headlight lights the whole lamp housing.
LumenLMP: front slammed -> +6 F -3 R; seat too high; headlights cut wrong (grey spot, front bumper 1); rear bumper 1 only:
  add reverse + tail lights; add exhaust; drop turn signals (Le Mans).
GrandTourer: reverse spotlight on the roof -> at the back; side amber/red marker near the rear bumper (used as stop
  light now) -> make it a turn signal; headlights/high beam = whole front bumper -> only the front lamps; driver sits in
  the steering wheel; too high -> -8 F -7 R. Other turn signals good.
TrailWagon: wheels see-through from inside; no reverse light; front bumper: keep stock, bumper 2 = the one with the two
  lights; roof upgrade still has dark hatches -> make it a roof rack cargo space; interior lights: 2 (front + rear);
  driver + rear seats too low (hips into cushion); rear tailgate = small storage (~5-10 slots); side mirrors;
  drivetrain 4H / 4L / 4L locked only (no RWD).
Biceps: wheel higher, seat higher (driver + both passengers + rear); side mirrors; rear-view mirror on glass; interior
  light only with hardtop else drop; -2 F -2 R; windshield see-through from inside.
Exotic (Huracan-like): wheel inner faces; AWD; spotlights wrong, 2 interior lights -> 1; dash not integrated; needs nav;
  rear-view mirror wrong; driver/passenger too deep in seat; too high -> -4 F; roof removable -> mirror + interior light
  on the windshield header; hood 4 extra white light spot -> not a light; no dash colouring; drop window trim colour
  (body colour); drop Body_2 unless real.
VortexFormula (F1): scraping -> +5 F +9 R; only tail + brake lights; rear light purple -> red; rim not fitting tyre
  (inner side); wheel faces; mirrors required + working; passenger interaction with no seat; seat a touch lower;
  halo-base white/orange spot reacting to turn signals -> paintable part; colourable everywhere (belly, chassis).
OvalKing (NASCAR): remove reverse spotlight; add side mirrors (none present); -1 F -8 R; stiff suspension; no passenger
  interaction; Accent channel listed but nothing uses it; glass see-through inside. Seating perfect.
SprintKart: stuck, can't move, no suspension (even +30 does nothing); dash too high (karts don't really have one -> lower
  or drop); no spotlights at all.
Brooklands30: one seat only; F1-like driving position, player sinks into cushion/back, feet show below the car; wheel
  inner faces; dials bigger to fill their rings; mirrors not working; very stiff suspension; +3 F -4 R; no lights.
StepsidePickup: tailgate cut eats the tail lights -> redo cleanly; reverse light: tail-light rings -> white reverse lamps
  (else none); RWD only; rear-view mirror not working; side mirrors: use the mesh's own (ours are misplaced);
  2 interior lights -> 1; integrate our dash with the car's own; driver + passenger too low; -3 F -6 R.
