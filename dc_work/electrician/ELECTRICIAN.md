# Electrician job (Mangalia) -- 27 Dec 2026. Rounds 1-3 played. Round 5 built, not played: `dc_work/electrician/lab5`, `mt_loader/out_electrician5`,
install with `python dc_work/install_27e_electrician.py on` (`off` = back). Build: `EL_LAB=lab5 bash dc_work/electrician/build_pak.sh`, `set EL_OUT=out_electrician5` + build_electrician.bat.

Round 5, one job for everybody (`electric_shared.hpp`): the server or host holds the one true state of every job and judges the players' actions in order. A place stands
for all players while at least one holds the job, and never goes while somebody is within 70 m. The holder sees a blue work lamp plus his map marker, the others the plain warm
lamp. Anybody may repair, several may hold one job. A cable is in one hand at a time; whoever is second is told so in the panel. A shock stops only the one who got it.
**Pay:** the job's money once, split by the steps each did (switch down, part out, part in, cable, the last lift), holder or not; no step can be undone, so none counts twice. Did nothing = nothing; the share of
somebody who left before the end is paid to nobody. The panel shows everybody's percentage at the end. No shared game (server without the plugin) = no pay.
On the host and in single player nothing goes through the network code. On a server without the plugin (20 s without an answer): played alone, unpaid, said in the shop's list.
`build_electrician.bat test` plays two and three players against each other. **Not proven between two PCs:** `bt_net.hpp` (messages), pay to a joined player.

Round 4: a job's place (cabinet, open manhole, stairs, their cones and lamp, the map marker) exists only while you hold its job; after the repair it goes once you are
70 m away. The marker stands at the way in. Sewer water is real
(`swim_box.hpp`, the Explorer's method, independent of it): 1.7 m deep in the long channel, wading in the gap and the second tunnel, stairs out at both ends and at the gap.
No system messages and no pay popup: the panel window says what was paid. `signs_check.py` = the cones and lamps stand on free paving at all 40 places.

Its own mod: `ElectricianLab_P.pak` + `mt_plugin_Electrician.dll` + `plugins\electrician\` + `plugins\electrician.ini`. The island needs nothing
from it, and it stays quiet without Mangalia.

## How to play
1. Go to the **electrician's shop** at the Agigea dock (left of the entrance road, across from the Dive and Fishing shops): `#tp -2336690 -1485900 -21700`.
   Buy a stock of fuses, relays and transistors (game's X). You are never told what a job needs.
2. **F** at the counter: the jobs. Name, how hard, pay. Mouse wheel (or up / down) scrolls. Take as many as you like. Jobs are taken only here.
3. Each job you take gets a circle and a marker on your map, on nobody else's, right at the way in: the cabinet, the open manhole (tripod, barrier, ladder)
   or the first step of the stairs (yellow gate with a stair sign).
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
- `[Jobs] NewEveryMinutes=6, AtOnce=12` (max 14). In multiplayer the jobs, pay and wiring values of the server or host count.
- `[Reward] Base, PerKm, PerExtraPart, SewerTimes=1.6, RooftopTimes=2, Size8Times=1.4, Size12Times=1.9, Size16Times=2.5, CowboyTimes=1.5, XpPerMoney=0` (0 = the game's rate)
- `[Wiring] CowboyPercent=25`; `[General] StreetLampsOut=1, Marker=...` (empty = circle only)
- **`[Test]`**: `ForceSite=36,39` = these jobs are always in the shop's list (take them there), and come back after a repair; `ForceSize=4|8|12|16`; `ForceCowboy=1|0` (-1 = by chance).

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
- Each player's PC builds its own copy of the tunnel, at the same spot: two players in one sewer should see each other there (not tried with two PCs).
- No searches through all objects or names on the game thread while playing (28 Dec): lamps are listed by class, a third of a millisecond a frame; names are looked up by a thread. Check: `python lamp_test.py <vcvars64.bat>`.
- The shop goes up right after the world loads, wherever the player is, and stays (28 Dec; before, only within 900 m and once the dock had streamed in, so it was missing on arrival).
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
`electric_items.py`, `build_pak.sh`, `w_outage.py`; `mt_loader/plugins/electrician.cpp`, `electric_core.hpp` (schedule, pay, boards, self-check), `electric_shared.hpp` (the shared job, messages, self-check), `bt_net.hpp` (carries them), `electric_hud.hpp`, `map_mark.hpp`
(map circles, shared with the Explorer); `mt_loader/build_electrician.bat [test]`.
- World map mark (28 Dec): `plugins\electrician\mark.png` (ui.py `mark()`), drawn over the game's icons (ZOrder 50, icons are 0-10), at least 70 map units = 31 px in a 1080p window, name = place without district. Without mark.png the old circle.png is used. Clicks pass through.
- F (29 Dec): only for the one thing he looks at (`electric_look.hpp`: the boxes and a self-check; the rule is `f_look.hpp`): cabinet, manhole, sewer ladder, shop counter or JOBS board. No prompt and no F while any window has the cursor.
