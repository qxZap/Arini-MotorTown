# Big ships: the stairs, the cargo volume, the spawn (25 Nov 2026, agent report)

Files touched: `vehicles_boats.json` only (md5 53badf9b1f9c241b62f38d0c09a4cc3c -> 84fc224304ffe9f2c076ae04b2f0b187).
Backup: `vehicles_boats.json.bak_2026-11-25_boatsstairs`.

---

## 1. The stairs: the brief's cause is WRONG (measured), the real cause is the placement height

### The brief's hypothesis, disproved

`vehicle-mesh-component` sets the position from `--loc` ONLY. `--sample` picks the
template to copy `BodyInstance`/`bGenerateOverlapEvents`/`ComponentTags` from
(MTBPInjector/Program.cs, `VehicleMeshComponent`: `data` is built with
`RelativeLocation = loc`, then only the four "keep" properties are copied from
the sample). No transform is ever copied from the sample.

Checked in the SHIPPED asset (`BoaterTown_P/.../Kuda/Ship_Container01.uasset`,
`inspect-export`): `SternStairs_GEN_VARIABLE` RelativeLocation = (0,0,0),
Rotation 0, and the same for GangwayStbd/Port(+Lower). The meshes carry the
position themselves, authored in hull space.

### The measured hull space (dump-mesh-bounds on the staged assets, cm)

| mesh | x | y | z |
|---|---|---|---|
| SM_ContainerShip_Hull | -7252..+7280 | +-1664 | -887..+2928 |
| SM_ContainerShip_SternStairs | -6181..-6066 | -495..+377 | +1032..+1953 |
| SM_ContainerShip_GangwayStbd | -3370..-3230 | +1644..+2361 | +128..+728 |
| SM_ContainerShip_GangwayStbdLower | -3369..-3230 | +2290..+2975 | -421..+219 |
| SM_Ship_TankerDeck (the deck) | -4400..+4400 | +-1595 | +691..+1110 |

So on the four big ships the stern stairs stand ON the stern deck (deck top
1010-1110, stair foot 1032, top 1953 = the bridge deck at 1844), 6.1 m forward
of the stern (-7252). The gangways are the side ladders: they start at the
hull's side (1664) and reach out to 2361/2975. Nothing is "under the ship".
The container ship's side ramp is the only ramp of the four (the others dropped
it on 16 Nov): hinged at the bulwark (y 1672, z 718), the plate itself lies
inboard at y 320..1527, z 643..677 (under the deck plate, in the hold's mouth).

### The ferry WAS wrong (fixed)

The ferry's four gangway components carried the TUG's mesh
(`SM_Tugboat_Gangway*`, authored in the tug's hull space). On the ferry they
landed at the tug's stern: x -921..-746, y +-497..729 (the ferry's side is
1255 -- inside the hull), z -106..+193 (below the ferry's deck, at the
waterline): buried in the deck, under the hull. The ferry has its own meshes,
authored at its bulwark openings, and they were already in its asset list but
unused:

| mesh | x | y | z |
|---|---|---|---|
| SM_Ferry_GangwayPort | +535..+665 | +989..+1258 | +130..+458 |
| SM_Ferry_GangwayStbd | +535..+665 | +1252..+1520 | +130..+458 |
| SM_Ferry_GangwayPortLower | +535..+665 | +751..+996 | -70..+238 |
| SM_Ferry_GangwayStbdLower | +535..+665 | +1514..+1759 | -70..+238 |

FIX: the four ops now use `SM_Ferry_Gangway{Port,Stbd}{,Lower}`. They stay
static (the r50 round dropped their joints) and are modelled in the DOWN
(stowed) pose, so they hang from the deck edge, the lower half in the water.

NOTE for whoever edits the ferry next: `dc_work/factory/ferry/add_ferry_entry.py`
still writes the ferry's own meshes WITH the folding joints (the 25 Nov 09:43
hand-edit put the tug's mesh in and the 10:19 round dropped the joints). If
that script is ever re-run it will bring the joints back -- the r50 decision
(static gangways) has to be re-applied there too.

### The real cause of "the stairs are under the ship, the bow is in the water"

The ship is placed too LOW when the Sea plugin launches/summons it. The big
ships' origin must float 1297 cm above the sea (their `boat.waterline` is
-1297; every other boat is within 250 cm of the surface):

| boat | hull z | waterline | origin must sit |
|---|---|---|---|
| C0701 ContainerShip | -1882..101 | -1297 | 12.97 m above the surface |
| C0705 OilTanker | -1675..101 | -1297 | 12.97 m above |
| C0706 GrainCarrier | -1672..101 | -1297 | 12.97 m above |
| C0707 OreCarrier | -1709..101 | -1297 | 12.97 m above |
| C0700 Tugboat | -534..330 | -70 | 0.70 m above |
| C0715 CarFerry | -140..360 | 0 | at the surface |
| C0720/21 Coasters | -365..630 | -91 | 0.91 m above |

The plugin (`repos/mt-sea/plugins/boats.cpp`) places any boat at
`launch_point + 300` (launch() and onSpawn/onClientSpawn), with NO waterline
correction, and `launch()` additionally shifts by the hull-box centre
`c.z = (zmin+zmax)/2` -- -787 cm for the tanker, -890 cm for the freighter.
So a big ship lands ~10-19 m too low: the bow in the water, the stern deck
(and its stairs, 13-23 m above the origin) under the sea, hitting the seabed
-- exactly the user's words. The correction the plugin can compute from the
row it already reads: rest waterline = hull zmin + (zmax-zmin)/Buoyancy
(-1297 for all four big ships). Add `-waterline` to the placement z and drop
the hull-centre z term.

### The dealer spawn height is ALSO still wrong (not the plugin's fault)

`kit_cars.py`'s HAND_BAYS Z for the three big ships is now -21077 (the float
height: sea -22374 + 1297) -- but it never applies: `bays()` prefers the
EDITOR's arrows (`editor_bays()`), and `static_meshes_parts/sm_00000.jsonl`
has

    BoatBay_C0701_ContainerShip  Z 1624
    BoatBay_C0705_OilTanker       Z 1624
    BoatBay_C0707_OreCarrier      Z 1624      (the small boats: -44..-94)

with MTMI_OFFSET_Z -22180 -> world -20556 for the big ships and -22274 for the
small boats. The Sea log agrees: `Ship_Container01_C at -828265 1159627
-20553` (the small boats at -22271). The ship's origin is 18.2 m above the
surface instead of 12.97 m: the hull's bottom is in the air ("0% under").
FIX (editor side): lower those three arrows to editor Z 1103 (world -21077),
or delete them so HAND_BAYS applies.

## 2. The cargo volume: 357 -> 25,000 (tanker), 30,000 (grain/ore)

The tanker's single space (`MTVehicleCargoSpace_GEN_VARIABLE`, type Tanker)
carried `DumpVolume=357` -- that is 25000/70, the per-bay number of the
split-into-narrow-bays plan (dc_work/factory/cargoship/patch_cargo_bays.py),
which was never applied (no HoldBay components exist). The grain and ore
carriers carried the same 357.

FIX: tanker 25000, grain carrier 30000, ore carrier 30000 (the user's own
16 Nov numbers, `_r27_capacity` / `_r29_capacity`).

What the number means: `DumpVolume` is the space's declared cargo volume in
m3 -- the game's own dump beds carry roughly their box volume (Jemusi 6,
Dumpy 10, Atlas 8x4 17, Tippa 22). The space's box itself is 12.3 x 2.5 x
3.0 m = 92 m3, so 25,000 is what the space ACCEPTS, not what the box holds.
To really carry 25,000 m3 the hold has to be split into narrow bays: the game
refuses to load into a space wider than 3 m (24 Nov research). The script for
that exists (patch_cargo_bays.py: 70 bays x 357 = 25,000 for the tanker,
84 x 357 = 30,000 for the grain/ore carriers) and was never run.

## 3. The spawn: the preview and the spawn point are the SAME place

The bays are injected as `dealerships` entries (kit_cars.py -> MTBPInjector
inject-static) = `MTDealerVehicleSpawnPoint` actors in the bays cell
(CQEVWFV7PXDQKV0TEMMD7GXNJ). The game spawns the seller's preview vehicle AT
that spawn point, so the point is occupied by the preview before the player
ever spawns: the Sea log shows the same class twice, once as `seller ... drive-allowed 0`
(the preview, its position not resolved) and once at the bay position
(-828265 1159627 -20553). The game's own refusal strings are "Space already
occupied" / "Summon vehicle: the cargo space is occupied" -- that is the
"failed to spawn".

There is no data-side way to separate them: the preview and the spawn point
are one actor. The plugin has to move the preview aside (or the player's boat
to a free launch point) -- reported to the plugin agent. The plugin already
moves a summoned boat to the nearest launch point, which is why the spawn is
not refused when a launch point exists: but then the boat lands at
launch+300 with no waterline correction (section 1), which is where the
stairs end up under the ship.

## Build

    python -X utf8 build_boats.sh

(build_vehicles.py --config vehicles_boats.json -> boat_rows.py -> kit_cars.py
bays -> pack). No UAssetGUI was run here.
