# Review round 1 -- what changed overnight (13/14 Nov 2026)

## General rules, applied to every car
- G1 lights: measured lamp position (the lit faces' centre pushed out past the lens) now wins over the old seeded
  sockets; no reverse lamp -> the reverse lights sit in the tail lamps (Grand Tourer's was on the roof).
- G2 interior light: measured per car (factory/cabin.py, rays): one under the roof over the front seats, a second only
  over a real rear row, none on open cars or race cars; removable roof -> on the windshield header.
- G3 rear-view mirror: hangs from the windshield header (measured), not on the glass.
- G4 side mirrors: the car keeps its own mirror; its glass is measured and the game's reflecting quad is laid on it,
  turned and sized to it (kit.py mirror_glass_l/r -> kit_cars mirror_ops).
- G5 glass: every glass face of every body and part has a reversed twin (see-through from inside fixed).
- G6 wheels: closed from both sides for Trail Wagon, Exotic, Brooklands and Vortex wheels (wheels/twin_all.py).
- G7 paint menu: only channels that paint something; window trim is body colour now (no channel).
- G8 parts: shop numbers run 1, 2, 3 per slot after duplicates are dropped (row names unchanged, saves safe).
- G9 aero: every kit part's drag and front/rear downforce computed from its mesh (factory/aero.py, panel model),
  calibrated to vanilla's ranges.
- G10 springs: race cars x1.5, sports cars x1.25.
- G11 race lights: lights a car must not have are removed (they were only hidden, and the game re-showed them).
- G12 single seaters: no passenger interaction (sphere parked away).
- G13 tailgates: the cut keeps 8 cm clear of the tail lamps.
- Filler faces: a slot with nothing in it no longer borrows a real face (that made specks of cars glow as signals).

## Per car
- GravelStorm: AWD only; no interior light; full headlight lamp; seat +4 up / +3 fwd; wheel +3.
- WedgeSupercar: +6 F / +17 R; one centred interior light; dash moved into the car's own dash face.
- ZapSport: seat 8 cm forward; dash turns with the bars; no blinker spotlights.
- LumenLMP: +6 F / -3 R; seat -4; full headlights (the grey spot); no turn signals.
- GrandTourer: -8 F / -7 R; driver 8 cm back from the wheel; headlights only the lenses; no full-bumper high beam;
  the flank marker is a turn signal; reverse light at the back.
- TrailWagon: 4H / 4L / 4L-Lock (no 2WD); front + rear interior lights; seats up; 8-slot cargo box by the tailgate.
- Biceps: seats +3; wheel +3; -2 F / -2 R; no interior light; mirror on the windshield frame.
- Exotic: AWD; -4 F; seats out of the cushion; one interior light on the header; hood 4's white strip is no lamp;
  no dash / window-trim / Body 2 paint.
- VortexFormula: +5 F / +9 R; rain light behind the crash structure (it floated 83 cm behind the car); halo-base specks
  gone; seat -2.
- OvalKing: -1 F / -8 R; no reverse lights; no passenger interaction; no Accent channel.
- SprintKart: 6 cm more ground clearance (it sat on its floor); no lights at all; dash 6 cm lower.
- Brooklands30: single seat; seat +4 up / +4 fwd; +3 F / -4 R; bigger dials; no lights.
- StepsidePickup: RWD only; -3 F / -6 R; seats +4; four round headlights only (grille no longer a high beam);
  white reverse rings round the tail lamps; tailgate cut clear of the lamps; one interior light.
- TrailWagon front bumper: one piece, uncut (user, 14 Nov: "keep it a single front bumper uncut").
- Exotic: a nav tablet on its centre console (measured face, leaning back 26 deg).
- Side mirrors land on 115 kits' own glass (the back-facing plane with the most area; round glasses work).

## Still open (need a decision or a mesh pass)
- 13 Street Racer cars have no paintable faces at all (Exotic, Sedan, Sedan Police, Sun Roadster, Pony Coupe,
  Thunder Coupe, Crew Hauler, Trail Wagon, Stepside, Full-Size SUV, Wedge, Grand Tourer, Hightop Van): their colour is
  in the pack texture. Making them paintable = choosing which texture colours are "body" per car. Their paint menu now
  lists only real channels (seats/dash), so for now no Body channel shows.
- Oval King: no side mirrors in the model at all -> needs mirror meshes added.
- Lumen LMP: rear bumper 1 tail/reverse lamps; a visible exhaust pipe.
- Vortex: belly/chassis paintable.
- Zap Sport: foot pegs, the fork/handlebar on the turning part, headlight lens only.
- Stepside: our dash integrated with the car's own cluster.
- Trail Wagon: roof upgrade's dark hatches + roof cargo space.
- Wedge: "character too big" (the game's character; seat already ok).
- Wheels: only the reviewed cars' wheels were closed from both sides; the rest of the 270 wheels when you confirm these.
