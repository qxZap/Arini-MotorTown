# Boats round 10 (user, tug in game on the round-8b/split pak; round 9 staged, game running)

Liked: deck lamps switch with the headlights, side light, the high beam "stupidly bright, perfect".

TUG
- [x] 1 Water cannon: the roof grows a plinth in the cannon base's own octagon shape up to its foot (no lowering)
- [x] 2 Tablets: round 9 has CabinTablets (staged, not installed yet); also tablets at the crew seats
- [x] 3 Rear deck lamps by the stern winch (like the side ones, switch with the headlights)
- [x] 4 Mast (yellow antenna) red/green beacons: own emissive colours, blinking with the engine on, small real lights, cheap
- [x] 5 White radar antenna: the top spins (RotatingMovement on a split-off mesh)
- [x] 6 Crew seats: the seat bases are see-through from some sides -> closed, rounded
- [x] 7 Built-in cabinet wall (crew room back wall, lots of storage, default, not an upgrade)
- [x] 8 New utility spots aft + amidships ("like the engine") for extra fuel tanks
Deploy: game closed only; renders on Telegram first.

## Status (staged, game running)
- 1 tug_body PLINTH: octagon (apothem 21 cm) from inside the roof to 6 mm under the cannon foot, roof texel
- 3 tug_body LAMPCOPY: side pendant copied to the aft wall (x -4.6, y +-1.88) on arms + GLOBES; QX_DeckLight9/10 aimed aft
- 4 factory/lights/mast_beacons.py: Beacon2/3 glow shells (MI_DC_GlowRed / new MI_DC_GlowGreen) + QX_BeaconLight1-10; d8 blinks (engine)
- 5 tug_body CutRadar -> SM_Tugboat_Radar, component QX_Radar on its spindle; d8 spins
- 6 crew seat pedestals: rounded columns into cushion + floor (top was flush with the cushion = z-fight)
- 2 round 9's CabinTablets not installed yet; check after install whether seat-side tablets are still wanted
- floors: both cabin floors fully on Body_2 Deck (RETEX after-check with slotcam); helm seat pedestals = rounded columns too (normals recalc)
- round 10b (installed by build_boats, game closed): live MTDashboard on tug + ship = car_dash.json Tugboat/ContainerShip
  (nav tablet W_DC_NavTablet port, RPM/Speed/Fuel/Temp + MFD starboard), pinned to hull socket DC_Dash (boat_sockets.py);
  static CabinTablets dropped; BoaterTown ships cooked_ui. Seat columns = each seat's own underside footprint, 6 cm into it.
  Note: measured seat centres are y +-0.58 (helm, model m) vs sitting components at +-47 UE cm -- check sitting in game.
- round 10c (installed): nav cameras tug + ship (factory/boatcams: boatcams.json, boatcams.py rig mesh, editor/import_boatcams.py
  donors -> dc_work/cook_boatcams; QX_BoatCam_Front/Back/RearLeft/RearRight captured by d8's Rear Cam plugin while aboard +
  engine on; screens = slots on BoatCamRig). Crew cabinet wall C0700_BoatCabinetWall (80 slots) default in Utility3 at the aft
  wall; fuel tanks C0700_BoatFuelTankMid 3870 L (Utility7, deckhouse roof) / C0700_BoatFuelTankStern 2250 L (new Utility8,
  stern), upgrades, tug only (factory/steps/boat_storage.py; biceps_parts own_row).
