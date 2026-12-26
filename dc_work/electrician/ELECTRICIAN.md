# Electrician job (Mangalia) -- 26 Dec 2026, built, NOT tested in game

Its own mod: `ElectricianLab_P.pak` + `mt_plugin_Electrician.dll` + `plugins\electrician\` + `plugins\electrician.ini`. The island needs nothing
from it, and it stays quiet without Mangalia. No level edit: the plugin puts everything up near the player and takes it away again.

## The job
- 36 panels: 34 street cabinets, 1 sewer junction, 1 roof feeder (`positions.py`, plan in Downloads/BT_electric26_map.png).
- A new fault every 12 min, three at once. Every 4th is the sewer or the roof in turn. The PC's UTC clock decides, so every player
  with the mod sees the same faults and nothing is replicated.
- Job list: **F** at any healthy cabinet or at the shop (F or Esc closes it). Each job says what broke, where, what to bring, what it pays, and how to get in. Taking one shows distance and direction at the
  top and keeps it from expiring.
- Shop: 56 m from the Market bus depot. Fuse 120, relay 280, transistor 220 (stacks of 5).
- **F** at the panel: main switch down, burnt parts out, new ones in, four cables to the same shape, hold the switch up 2 s. Touching it live gives
  a shock, a 2 s lock and costs one fuse. Closing half way keeps what you did.
- Pay: 1,500 + 450 per km from the shop + 450 for a second part, sewer x3, roof x4. That is 1,500-4,650 / 7,900-9,600 / 12,900-15,750.
  It goes through the game's own reward call with **Wrecker** xp at the game's rate for job income (0.1 if that cannot be read). Capitalist Economy
  scales the money like any other job (x0.65 by default).
- Sewer: the ground cannot be opened and below the street is the sea, so F at the manhole moves you into a tunnel 800 m above it; it exists only while
  you are in it. Quitting inside means the save loads you in the air there (no fall damage in this game).
- Roof: a 132-step stair tower on a windowless wall of a real building. 434 buildings fit it.

## Lights out
- Street lamps: real light and lens off inside the circle, at most 8 lamps a tick, near the player only. Put back after the repair.
- Windows, lens posts and light pools stay lit until the island ships `MPC_MP_Outage`: `w_outage.py` (commands in its header). Tested on copies of all
  nine materials: they cook without errors. Not applied to the real ones.

## Multiplayer, honestly
- Single player and the host: full job. A repair is known only to the PC that did it: the others still see the fault until it expires.
- A client on somebody else's server can repair but gets **no pay** (the window says so). Paying clients needs server code.
- Others do not see your cabinet doors or the tunnel: in the sewer you just vanish.

## For the DataTable Framework session
List this item table: `/Game/DataAsset/Items/Items_Electrician` (3 rows: EL_Fuse, EL_Relay, EL_Transistor). Without it the shop is empty.

## Install (game closed)
1. `lab\ElectricianLab_P.pak` -> `Content\Paks\`; in CustomPak.ini accept and enable it, LastSeenFingerprint = file size (build_pak.sh prints it).
2. `mt_loader\out_electrician\mt_plugin_Electrician.dll` -> `Binaries\Win64\plugins\`; `lab\plugin_files\electrician\` -> `plugins\electrician\`.
3. The framework pak with the table above.
Remove: take the DLL and pak out, or `[General] Disabled=1`.

## Test, in this order (log: plugins\logs\Electrician)
1. Load Mangalia: "electrician ready", "Mangalia is here", a fault message. F at the shop opens the list; the cursor works; Esc closes it without the game menu.
2. Shop at `#tp -2080783 -1514275 -21700`: the stand is on the paving, the seller sells the three spares and they stack.
3. Take a street job: a marker on the map and over the panel? Cabinet on the pavement, red lamp, facing the street.
4. Repair: a live touch costs a fuse; each part takes exactly one spare from the inventory; the money and the Wrecker xp arrive once.
5. At night: lamps in the circle dark, back after the repair, also after driving away and returning.
6. Sewer: `#tp -2103836 -1314339 -21700` (only while its fault is on). Down, dark enough, to the end, back up.
7. Roof: `#tp -2194920 -1294365 -21700`. Climb: no gap at the top, the feeder on the roof.
8. fps with the ini's Disabled 0 / 1, away from any panel.
To test faster: `[Faults] NewEveryMinutes=2` (this changes which faults come).

## Open
- Never seen in game: everything above. Most doubtful: the map marker (locally made ConstructionMarker), the reward popup, the seller's window.
- The offset of the inventory (0x5c0) is the parachute's; a game update can move it -> "NOT readable" in the log and no spares.
- The jobs' order depends on the PC clock: a wrong clock shows other faults.
- More sewer or roof sites: raise the counts in `positions.py`, run it, rebuild the DLL.

## Files
`meshes.py` (shapes + check), `positions.py`, `ui.py`, `mesh_blend.py`, `w_import_electric.py`, `electric_items.py`, `build_pak.sh` (all of the pak), `w_outage.py`;
`mt_loader/plugins/electrician.cpp`, `electric_core.hpp` (schedule, pay, repair + self-check), `electric_hud.hpp`; `mt_loader/build_electrician.bat [test]`.
