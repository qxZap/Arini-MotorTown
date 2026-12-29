# DC QA tracker (round of 6 Nov 2026, late evening review). Earlier rounds: DC_QA_round1.md

Status: [ ] open, [x] done in the next build, [-] parked, [?] needs the user's eyes

New tools this round (factory/): lampshot.py (slot map, ortho front/rear/side), texshot.py (the pack's own
paint), gateshot.py (tailgate opened 90 deg, backface culled), lampshots/q.py (face table per region),
kit.py KIT_DEBUG=dump -> lampshots/<car>_faces.json.

## General
- [x] Pro Racer scale: LMP/F1 were 3.5 m (my wheel-diameter scale vs the pack's oversized wheels). Now real
      length from refs length_mm: LMP 5.0 m, F1 5.6 m, NASCAR 5.3 m, GT3 5.0 m, kart 2.0 m
- [x] Pop-up chambers flickered dark: walls pierced the closed pod; now 2.5 cm inset, 4 cm under the top
- [x] Tailgates: wall ends opened by the cut are drawn from inside (see-through from the side); hinge on the gate's inner face
- [?] Front slammed / ride height barely moves the front (Crew Hauler +15): cannot simulate MT suspension
      offline. Our springs equal Stinger's scaled by corner load. Proposed in-game A/B probe on one car
- [-] Off-road rims: user says they're all the same: closed

## Per car
- [x] Velocity R: front indicators back (upper white rect, amber); rear white dots = reverse
- [x] Sunrise GT: upper rects = indicators, low bumper lamps = high beam; pop-up hinge on the pod's rear edge
- [x] Shadow Wedge: fixed rounds + low rects = high beam, small amber = indicator; rear tails non-flashing, outer half indicates
- [?] Shadow Wedge pop-up pivot: the fit matches the pack's poses exactly (0.0 cm), hinge already on the rear edge
- [x] Kaiju Turbo: triangles in body colour; the headlight lens is the lamp
- [x] Pony Coupe: inner bulbs high beam, outer low (refs "quad")
- [?] Pony Coupe rear fender ambers: they ARE indicator faces in the final mesh, same texel as the working front markers
- [x] Slate Hammer: stock rear bumper had no lamps in the pack; the P2 bumper (GTX tail panel) is now stock,
      tails red, inner segments reverse; front bumper lenses = indicators
- [x] Cargo Van: rear doors stop under the roof lip and inboard of the tail lamps (lamps stay on the body)
- [x] Cruiser II: middle fender amber dropped; caster = fork rake (all bikes); hand sockets follow the grip; feet +15 cm, knees +8
- [?] Cruiser II: "something underneath when leaning": screenshot needed
- [ ] Dune Runner gate a few cm under the floor (hinge measured at the gate now; verify)

## Later
- See-through finder (factory/gaps.py): needs position welding (packs share no vertices)
- Civilian Police Interceptor; Cruiser II fork onto FrontArmStaticMesh; race truck base

## Next after the cars are usable (user, 6 Nov night: "very important, don't forget")
- [ ] Trucks and trailers: the 9 cleared ones (dc_work/TRUCKS_RESEARCH.md), blueprints recreated, each on its vanilla base
