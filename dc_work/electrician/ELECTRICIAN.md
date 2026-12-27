# Electrician job (Mangalia) -- 27 Dec 2026. Round 2 played (sewer and roof jobs done). Round 3 built, not played: sewer lamps, water you wade
through (SM_EL_SewerWater, no collision), uprights on the stair rails, the tunnel loaded before you reach the manhole

Its own mod: `ElectricianLab_P.pak` + `mt_plugin_Electrician.dll` + `plugins\electrician\` + `plugins\electrician.ini`. The island needs nothing
from it, and it stays quiet without Mangalia.

## How to play
1. Go to the **electrician's shop** at the Agigea dock (left of the entrance road, across from the Dive and Fishing shops): `#tp -2336690 -1485900 -21700`.
   Buy a stock of fuses, relays and transistors (game's X). You are never told what a job needs.
2. **F** at the counter: the jobs. Name, how hard, pay. Mouse wheel (or up / down) scrolls. Take as many as you like. Jobs are taken only here.
3. Each job you take gets a hatched circle and a marker on your map, on nobody else's. A street cabinet is in the middle of its circle; a
   sewer or a roof is somewhere inside it (200 m / 150 m).
4. **F** at the red cabinet, manhole or roof feeder. Main switch down, burnt parts out, new ones in, cables, then hold the switch up for 2 s.
   Working on it live costs a shock and a fuse. Closing the panel keeps what you did.

## The board
- 4 connections for a few houses, 8 and 12 for big areas and sewers, 16 on a roof. Always one board of four on screen: **Mains** first, they open
  **Branch A-C**. Bigger boards also have 8 or 10 holders and up to 5 burnt parts.
- **Cowboy wiring** (10 % of the easy jobs, 25 % of the others): repeated colours, shapes that do not match. The **Tester** button: click a cable, then ends on the right:
  beep = its end, both get the same number; silent = a cross. A wrong plug zaps and costs a fuse, nothing worse.
  The self-check solves every board with the tester alone: one solution, at most 6 tests.
- The board comes from the job's number: every player has the same one.

## Pay (before Capitalist Economy's own factor)
(1,500 + 450 per km from the shop + 450 per extra burnt part) x size x place. Cowboy wiring pays half as much again, told at the end.

| connections | share of jobs | pay | with cowboy wiring |
|---|---|---|---|
| 4 easy | 44 % | 2,000-4,050 | 3,100-6,100 |
| 8 medium | 20 % | 3,250-6,200 | 4,900-9,250 |
| 12 hard (sewers too) | 24 % | 6,300-15,450 | 9,550-22,900 |
| 16 very hard (roofs) | 12 % | 18,050-26,900 | 27,100-40,300 |

## The ini (`plugins\electrician.ini`, read at start; round 1's [Faults] and [Pay] no longer count)
- `[Jobs] NewEveryMinutes=6, AtOnce=12` (max 14). Everybody needs the same values to see the same jobs.
- `[Reward] Base, PerKm, PerExtraPart, SewerTimes=1.6, RooftopTimes=2, Size8Times=1.4, Size12Times=1.9, Size16Times=2.5, CowboyTimes=1.5, XpPerMoney=0` (0 = the game's rate)
- `[Wiring] CowboyPercent=25`; `[General] StreetLampsOut=1, Marker=...` (empty = circle only)
- **`[Test]`**: `ForceSite=36,39` = these jobs are always on and already taken, and come back after a repair; `ForceSize=4|8|12|16`; `ForceCowboy=1|0` (-1 = by chance).

| place | `#tp` | ForceSite |
|---|---|---|
| Sewer 35 | `-2103836 -1314339 -21700` | 35 |
| Sewer 36 | `-2214645 -1164724 -21700` | 36 |
| Sewer 37 | `-1929190 -1548033 -21700` | 37 |
| Roof 38 (foot of the stairs) | `-2194920 -1294365 -21700` | 38 |
| Roof 39 | `-1992787 -1340192 -21700` | 39 |
| Roof 40 | `-2111450 -1346010 -21700` | 40 |

## Lights out
- Street lamps: real light and lens off inside the circle. Round 1 listed the lamps once, but they stream in with their streets: now listed again every 150 m or 30 s.
- Windows: `MPC_MP_Outage` in the island pak, the nearest four dark areas. The log prints what the game reads back ("windows dark, OutageA = ... reads back ...").
- Not covered: the workshops with their own neon (vanilla materials).

## Good to know
- The "Construction" label on the map was this mod's: the game's own marker, made on your PC only (never replicated). Now it should read the job's name.
- Quitting in the sewer: on the next load the plugin puts you on the street by the manhole.
- A client on somebody else's server can repair but gets no pay. A repair is known only to the PC that did it. In the sewer you vanish for the others.
- The shop's building is put up by the plugin. In Unreal: `dc_work/metropolis/level_merge/level_merge_electric27.json` adds a copy to Mangalia_Port in the folder
  Mangalia/View/Electrician, which is never exported (else it would ship twice). Apply: `set LEVEL_MERGE_JSON=dc_work\metropolis\level_merge\level_merge_electric27.json`, then level_merge_apply.py.

## Install (game closed)
Round 3: `python dc_work\install_27c_electrician.py on` (`off` puts the last version back). By hand:
1. `lab\ElectricianLab_P.pak` -> `Content\Paks\`; CustomPak.ini: LastSeenFingerprint = file size (build_pak.sh prints it).
2. `mt_loader\out_electrician\mt_plugin_Electrician.dll` -> `Binaries\Win64\plugins\`; everything in `lab\plugin_files\electrician\` -> `plugins\electrician\` (all pictures are new).
3. The DataTable Framework must list `/Game/DataAsset/Items/Items_Electrician` (unchanged since round 1).
Remove: take the DLL and pak out, or `[General] Disabled=1`.

## Files
`shop_electric.py` + `w_import_shop.py` (the shop), `meshes.py`, `mesh_blend.py`, `w_import_electric.py` (cabinet, manhole, tunnel, stairs), `positions.py` (places), `ui.py` (pictures, layout, sounds, previews),
`electric_items.py`, `build_pak.sh`, `w_outage.py`; `mt_loader/plugins/electrician.cpp`, `electric_core.hpp` (schedule, pay, boards, self-check), `electric_hud.hpp`, `map_mark.hpp`
(map circles, shared with the Explorer); `mt_loader/build_electrician.bat [test]`.
