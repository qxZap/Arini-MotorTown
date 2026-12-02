# DC: test now (build of 6 Nov, night)

Test on a newly bought car. Tick what works; for anything wrong, write the car and one line.

## Fixed from your review
- [ ] **Wheels: tyres and rim colour**: every car-pack wheel mesh was built inside out (the wheel session found it), so the tyre and rim were invisible on the game's one-sided materials. All 402 rebuilt. Check the Crew Hauler (the rim/tyre clash and white spots were the same fault) and a few Assetsville and Low Poly cars
- [ ] **No brakes on the race wheels**: Apex GT3, Lumen LMP, Vortex Formula and Oval King wheels have a closed inner face, so the game's brake disc no longer shows. Brooklands and karts unchanged
- [ ] **Wheel fit in the arch, all cars**: the wheel mesh's outer face sits 8.5 cm (scaled) outboard of its mount, and the old placement ignored that, so every wheel stuck out 2.5-5.5 cm. Each wheel is now set by its own arch: the body's arch lip is measured and the tyre's outer face sits behind it the way real cars do. Race cars 0.5 cm in, sports 1 cm, saloons 1.5 cm, SUVs/pickups/vans 2 cm, off-roaders flush with their flares
- [ ] **Pop-ups (all seven)**: they open only until the lens clears the bonnet edge in front of it, then stop, instead of turning until the lamp faces dead level
- [ ] **Trail Wagon**: front bumper (bull bar and its two lamps) and rear guards are their own parts; the spare wheel is a part ("Spare Wheel", in the rear window louvers slot). All three plus the roof rack have Uninstall. The bumper winch is gone, and there's a front winch socket where it was. The rack lost its box and jerry can; the frame and its four lamps stay, and the lamps work as high beams

## Still open / need your eyes
- **Front slammed**: still under investigation. Next suspect: bumper parts' own collision reaching the ground
- **6x6 pulls right**: both sides are mirror-identical in the build data (wheel positions, sizes, tyres, rims, drive wiring). Tell me: does it pull on throttle only, on a coast too, or under braking?
- **Pony rear fender ambers**: with the indicator on, or with the lights on?
- **Cruiser II, "something underneath"**: a screenshot when leaning would show me
- **Dune Runner**: tell me if the open gate still sits below the floor
