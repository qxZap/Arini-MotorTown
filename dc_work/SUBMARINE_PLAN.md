# Submarine (requested 20 Nov 2026)

The user's ask: an electric exploration submersible that dives and rises under the player's control, drives on the
seabed on wheels, and carries a winch to pull things up; heavier finds get the bigger boats, with winch lines up to 1 km.

## Done already (20 Nov)
- Every boat winch part (C0700_BoatWinch, tug drums) carries MaxLength 100000 (1 km) -- biceps_parts.py, next Boater Town build.
- Boater Town plugin runs console variables once per world from plugins\boater_town.ini [ConsoleVariables]; the default is
  `mh.winchControllerMaxDistance 100000`, so the winch remote reaches as far as the line. Built, installs when the game is closed.

## Plan
1. **Body**: a 2-seat submersible built in Blender (closed solids): capsule hull, glass dome, 4 wheels, side thrusters,
   two big lamps -- the small-boat recipe (hull + walk mesh + wheel socket + dash), C0711, on an electric base (refs ev:
   Vehicle.EV tag, battery, no gearbox).
2. **Under water** (the Sea plugin, per-class ini like the boats): `Submarine=1` turns the hull's buoyancy into a ballast
   the driver sets -- one key fills (sink), one empties (rise), neutral holds the depth; thrust from the plugin like the
   boats when off the bottom, the wheels' own drive when on it; drag in all three axes so it glides.
3. **Probes first** (one change per launch, probe_pak rule):
   - does the game stall an electric motor under water (the Snorkel socket moves the intake for fuel engines)?
   - do the wheels grip the seabed (foliage-cell collision, now on the long-range cells)?
   - do the vehicle's lights and the cockpit camera work under the water surface?
   - which keys are free while driving (ballast up/down)?
4. **Winch**: the light boat winch in Crane0, 1 km.
5. Then into Boater Town as a buyable boat at the harbour.
