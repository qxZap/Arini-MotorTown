# Explorer: design (27 Dec 2026: searching, not riddles)

The user's direction, 27 Dec: several places to search and roam, small and big, spread over the map, always with real treasure at
the end. Puzzles are off (`explore.ini [General] Puzzles=1` brings the mesa's plates and switch back). Previews of sites 1 and 2:
`Downloads\BT_explore_mine.mp4`, `BT_explore_sub.mp4` and `*_plan.png` (made by `dc_work/explore/sites/`). **Nothing is cooked until
the user approves them.**

## A real entrance (this replaces the "Entrances" verdict further down)

Arini's hills are a few huge hollow meshes of 240-380 triangles, with nothing under them. A hole in ONE of them opens onto
empty space, so the inside of the hill is free. `sites/find_mines.py` ray-tests the exported level: a brown dirt face you can walk
up to, nothing above it, no other surface for 90 m inside and 35 m below, away from placed things and trees. It found 11 brown sites
at least 900 m apart (`sites/mines.json`); the mounds named "Dirt" near the Speedway look snowy, so the map picture decides.
- Our pak ships a copy of that hill mesh with the hole cut in it, plus the interior. In play the plugin finds the level's hill actor
  (mesh name + place), spawns the copy at the same transform, and only then hides the original and its collision.
- To prove first, in one launch: the hill's actor can be hidden and its collision switched off at run time; cars and trees
  on it stay put; on a dedicated server the server must do the same, or players fall through or stand on nothing.
- If hiding fails: the island build can ship the holed hill itself (map side, not self-contained).

## Sites (round 2, 27 Dec 2026: staged; round 1 ran in game once, round 2 not yet)

`dc_work/explore/sites/`: `foliage.py` + `find_doors.py` (door spots clear of every exported plant, `doors.json`) -> `gen.py` (seed = site; rules checked per seed) + `parts.py` (39 shared pieces) + `sub.py` -> `export_sites.py`
(Blender: decimate, body check, FBX) -> `pack.py` (meshes, `explore_sites.inc`) -> `w_import_sites.py` (ue_worker) -> `cook_dirs.py
/Game/DC/Explore/Sites` -> `lab/ExploreSites_P.pak`. `porch.py` = the door building, six styles
(`door=` in `gen.MINES`: timber, boards, arch, fallen, brick, steel; the lane y 0.1 .. 0.9 m is free in all; `door_styles.py` = their sheet; not cooked yet). `door_view.py` = pictures from
eye height and a body walked 17 m in and out. After a new door spot: `explore_items.py --map`. Sheet: `contact.py`.

| id | Hill | What it is |
|---|---|---|
| old | Dirt4 | 426 m on three levels, winding gear, 8 rooms, 8 hiding places |
| quick | Dirt6 | 107 m, 4 rooms on one level |
| wet | Dirt2 | 256 m, rooms under water (longest dive to a hiding place 20 m) |
| ruin | Dirt2 | 345 m, collapses, 3 lamps |
| cavern | MoundD115 | crystal cavern, broken trestle (jumps 2.6-2.7 m) |
| maze | MoundD115 | 453 m of coal workings with loops |
| submarine | - | 99 m deep at game (-13600, 10100) m; the bow's upper deck is dry |

`explore_sites.hpp` builds a place while a player is within 400 m (6 pieces per 100 ms) and removes it beyond 600 m. The hill is swapped
last (copy first, then the original hidden with its collision) and comes back first. A hill that moved more than 1 m or was turned in
the level is left alone and its mines stay closed: rerun gen.py and the rest after editing one. `explore.ini [Sites]` Disabled, Range,
PiecesPerTick, LampCandela. More mines: one more entry in `gen.MINES` (62 of the 68 spots in `doors.json` are free, at least 200 m apart).
Water: the pool and the submarine's air sit in front of the game's two water tests (chained with BoaterTown's detours, `hookWater`),
found by the bytes AFTER the entry: a game update had moved both (round 1 had no air because of that), and the entry may already be a detour.
Door: the hill is cut exactly along the porch's walls; the rock starts at a plane of the grid inside its last wall. No sky light inside:
the rock's and timber's AO pin is 0.03 / 0.06 (the sky light came through the hill and made everything blue); the porch and the hull keep 1.
Atlantis and the temple are not built.

## Expedition codes (coded, `explore_codes.hpp`)

A code is 8 letters (no 0 O 1 I), random, offered by the Expedition Map: K accepts, after the find K offers the next. `#exp CODE` in the
chat takes a friend's. The code alone picks the place (the seven above or the old cave), the hiding place, the treasure (JeweledCrown,
GoldenMask, JadeDragon, MingVase) and 2-4 small finds in other hiding places. A place nobody holds a code for has a daily find (GoldIngot, SilverGoblet,
BrassSextant, MarineChronometer). All under 10 kg, all real deliveries. Only the authority spawns them, by ITS code: on a host the host
must take the same code. `plugins\explore_found.txt` lists what was emptied (one list for every world on the PC). The old cave keeps its own fixed treasure.

Test: `python dc_work/explore/run_places.py check | go | restore`.

## Suits and winches (coded, round 12)

| Suit | Winches | Hook reach | Rope | Item key |
|---|---|---|---|---|
| Simple | left only | 2 m | 12 m | `Costume_EX_ExplorerLite*` (item and model not made yet) |
| Full | left and right | 2 m | 20 m | `Costume_EX_Explorer_*` (today's) |

Q = left hook, E = right hook (again = let go), mouse wheel = reel in / pay out 70 cm a notch at the winch's own speed. The game gets
none of these only while you are on foot in the suit, not typing and with no mouse cursor up; the wheel only with a hook in.
`climb.ini [Winch]` LeftKey, RightKey, ReleaseKey, ReelInKey, ReelOutKey, Wheel, WheelStep, Reach (cm from the chest, 200), RopeSimple, RopeFull. The old RangeSimple / RangeFull
keys are ignored (28 Dec 2026), so an old installed ini cannot bring the 12 / 20 m reach back.

## Multiplayer: who does what

| Thing | Today | For other players to see it |
|---|---|---|
| Your movement on the rope | replicated (the game's own) | nothing to do |
| Rope and hook | drawn only for you | each client with the plugin draws them from a small message; needs the server plugin to pass it on |
| The place itself (hill copy, rooms) | built locally by every player's plugin | every player needs mod + plugin; the server too, for its collision |
| Doors, the safe, finds taken | local | server plugin holds the state |
| Treasure | spawned by the authority, a normal cargo | works for all; on a dedicated server only with the server plugin |

---

# The earlier design (25 Dec 2026, explore3)

Explorer is **self-contained**, because it may never ship. ExploreLab_P (`/Game/DC/Explore`, plus its own `Items_Explore` and
`CharacterBodyParts_Explore` tables) and `mt_plugin_Explore.dll` hold all of it. Nothing of it is in the island or Boater Town paks.

Previews in `C:\Users\Milea\Downloads`:
- `explore3_quest_ui.png`
- `explore3_dungeons.png`
- `explore3_parachute.png`
- `explore3_route_plan.png`
- `explore3_outside_*.png`

## The loop

1. Buy gear at the Explorer merchant.
2. Hold the Expedition Map and accept the expedition. A red search circle shows on the map.
3. Fly in, jump, and open the parachute over the wild.
4. Find the entrance inside the circle (the tracker beeps).
5. Go down into the dark with a flashlight and solve the dungeon's set pieces.
6. Climb out and carry the treasure. Call for a pickup over the CB radio: a helicopter winches you out, or the people-cage
   (the other agent's).
7. Deliver to the Dasa Treasure Office.

Planes and helicopters already haul goods and people, so the pickup is player-to-player. The CB radio is the existing
`mt_plugin_CBRadio`, with no new code.

## The merchant and gear (built)

The merchant is the vanilla Biker 02 stand, byte-renamed whole-path to `/Game/DC/Explore/Merchant/ExplorerStand01` (same
length). The DLL spawns it at Agigea's shop row when you come within 200 m (`[Quest] ShopX/Y/Z/Yaw`). It is no longer a
persistent-level clone, because that would put it in the island's `Jeju_World`. Its stock is the blueprint's SellItems:

| Item (key) | Price | What it does |
|---|---|---|
| Explorer Suit, 4 colours (`Costume_EX_Explorer_*`) | 8,000 | Worn: the two hip climbing winches work (mouse side buttons hook, PageUp reel in, PageDown pay out, B release both). The winches and their 30 m rope are the suit's gear, so there is no separate rope item. |
| Expedition Map (`EX_ExpeditionMap`) | 2,500 | In the hand: the map window with the search circle. F accepts the expedition (this is the quest), X closes. |
| Metal Tracker (`EX_MetalTracker`) | 6,000 | In the hand: signal bars, distance and a beep that quickens toward the target. The target is the way in, then the treasure once you are inside the rock. Range 150 m. |
| Parachute (`EX_Parachute`) | 1,200 | Consumable, one jump. Drop it while falling (the game's drop input) and the canopy opens. |
| Super Flashlight (vanilla row) | vanilla | Required: the caves are pitch dark. |

Shortcuts:
- The map and the tracker use the generic hand actor, which shows the row's mesh.
- The parachute keeps the flare's hand look and icon.
- Own hand actors are CB Radio's recipe, for if this ships.

Two dependencies before the items exist in game:
- **Registration.** The DataTable Framework must list `/Game/DataAsset/Items/Items_Explore` and
  `/Game/DataAsset/CharacterBody/CharacterBodyParts_Explore` in its `registry.json`, then rebuild its pak. That is the
  framework session's job, not done here.
- **Stock path.** Whether a spawned vendor with no baked `ItemSellers` entry sells its blueprint's list is inferred from
  the dive-shop bug (the clones sold the Biker stand's own list). It is unproven for a spawned actor; a two-minute test settles it.

## The quest UI (built, in the DLL)

The window is a canvas drawing on `AHUD.ReceiveDrawHUD`:
- a sepia, six-tone crop of the island map (`plugins\explore\expedition_map.png`, from `static_meshes_parts/map.png`);
- the red circle, with the entrance inside it, 139 m off centre;
- you, as a dot;
- north at the top;
- `[F] accept  [X] close`.

Alt+M opens it any time, which also works before the items table is registered. The state is kept in
`plugins\explore.ini [Quest] State`: 0 offered, 1 accepted, 2 inside, 3 cave opened. On-screen hints come only after
accepting.

## The parachute (prototype built)

The game has nothing to build on: there is no glide, parachute asset, class or animation in 0.7.21.

The plugin flies it:
- **Open.** While falling faster than 6 m/s and more than 15 m above the ground, dropping the item opens the canopy. The
  drop is the consumption: the item leaves the inventory and the dropped pack is removed.
- **Flight.** It sinks at 4.5 m/s and flies 9 m/s forward along its heading. A/D turn at 40°/s, W dives, S flares.
- **Canopy.** `SM_EX_Parachute`, a 9-cell ram-air wing with 18 lines (closed solids, vertex colours), 3.6 m above you.
- **Close.** It closes on ground or water, or with B.

`[Chute] FreeKey=1` gives Alt+P without the item, for testing. Movement is client-authoritative, so it works on clients
too. Others see you sink slowly, but not the canopy.

## Entrances "cut into the terrain": what a cooked game allows

| Option | Verdict |
|---|---|
| A masked material that cuts holes in other surfaces | **No.** A material only draws its own mesh. The terrain's pixels and its collision stay. |
| Landscape holes (visibility layer) | Only on vanilla Jeju's landscape, and only by editing its World Partition landscape cells (holes are baked into the components and their collision). That is an island-level map edit, which conflicts with other paks and is not self-contained. Arini has no landscape at all: its ground is static meshes. |
| Hiding a terrain mesh near the entrance | **No.** Arini's ground pieces are huge (scale-11 ramps): hiding one opens hundreds of metres. |
| Ignoring the terrain's collision near the entrance (`IgnoreActorWhenMoving`) | Collision, yes; looks, no. Its top surface still draws across the hole from above. Only usable where nobody can look down onto the crossing. |
| **Our own rock: a mesa, rim, cliff skin or glacier that stands on the terrain and holds the whole dungeon above terrain level** | **Yes: recommended.** The entrance is a real hole in our own mesh. A talus or apron, sunk 3-4 m, blends it into the ground. The "underground" is underground relative to the rock, not to the terrain. |
| Below sea level, on the coast | **Yes.** A sea cave reaches under the waterline and fills with the sea's own water, so swimming and the underwater view just work. This gives flooded sections for the dive suit. |

**Recommendation.** Every dungeon is our own landform, blending into its biome, with the entrance in it:
- a snowy mesa (built);
- a forest doline rim in forest-floor material, ringed by trees;
- a glacier with ice material;
- a cliff skin on a real mountain face;
- a sea cliff on the coast.

The set pieces are carved inside it. That is the same generator (`cave_sdf.py`) with a layout per dungeon.

## Dungeons (`explore3_dungeons.png`)

Common rules:
- Pitch dark: **no light at all** inside, and a flashlight is required.
- Roomy: passages are at least 2.4 m wide at the floor and at least 3.8 m high. Halls are 15-25 m.
- Every route point is checked for at least 2.35 m of headroom. The game has no crouch or crawl animation, so there are no
  crawl spaces.
- Every pit has a catch floor and a way back up. Falls cost time; there are no teleports.
- Each dungeon has at least one "think" moment.

**A. The Sealed Cave (built, the mesa):**
- a rope descent through a crack;
- a ledge over a sump;
- a crevasse jump (a ramp leads back up from its floor);
- three plates whose order is **chiselled** beside each (1, 2, 3 stones), read by flashlight;
- a pillar chasm with steps back up;
- **the treasure cave has no exit on the floor.** The way out is a shaft in the ceiling: hook its wall about 21 m up and
  reel out. A faint skylight is the clue.

**B. The Sea Cave (coast):**
- the mouth is under the waterline;
- a 35 m flooded passage (dive suit air);
- you surface in an air pocket;
- dark galleries;
- a blowhole to the clifftop, winched up.

**C. The Forest Sinkhole:**
- a 38 m free-hanging rope descent into a cavern the flashlight can't cross;
- a dry river bed and boulder chokes;
- a hidden side passage behind a collapse;
- out through a window in the rim's cliff.

**D. The Ice Cave (snowfield):**
- lower into a crevasse;
- ice bridges with catch ledges;
- blue ice halls;
- a frozen door opened by plates;
- out through a moulin in the ceiling.

**E. The Cliff Hideout:**
- the entrance can't be seen from the valley: only the tracker finds it;
- a winch traverse across the face;
- a squeeze behind a rock fall, at standing height;
- a smugglers' hideout;
- a chimney climb (wall-to-wall winch) to the summit.

**Next build steps:**
- Turn `cave_sdf.py` into a library plus one layout file per dungeon. Shared parts: carving, checks, chunking, the
  plugin include.
- Build per-biome materials: forest floor, ice, sea cliff. Use game triplanar materials where they exist (`MI_Dolharubang_01`
  stone, `M_TriplanarMaster` snow); for ice, a copy in `/Game/DC/Explore`.
- Give the DLL a list of sites, each with its own map circle.
- Find a coastal site with deep water at a cliff for B.

## Built today (untested in game)

- **`mt_plugin_Explore.dll`** (`mt_loader/out_explore3`): the site, the quest window, the tracker, the merchant spawn,
  the parachute, and the climbing winches (moved out of the BoaterTown DLL). The winches now read the costume slot, not
  the suits plugin.
- **ExploreLab_P** (`dc_work/explore/lab/ExploreLab_P.pak`):
  - the dark cave chunks (roomier, no lights, plate marks, the ceiling exit);
  - `SM_EX_Parachute` + `M_EX_VertexColor`;
  - the Explorer suit in `/Game/DC/Explore/Suits` with its own `M_BT_Suit` copy;
  - the merchant class;
  - `Items_Explore` and `CharacterBodyParts_Explore`;
  - nothing references a path outside `/Game/DC/Explore` (checked on the cooked files).
- **Taken out of the other paks:**
  - `suits.py EXPLORER_ON = False`, so Boater Town's tables lose the explorer rows at their next build;
  - the explorer suit files moved out of the `BoaterTown_P` staging;
  - `bp_registry` "ExplorerShop" removed, and `ExplorerStand01` moved out of the `Arini_P` staging;
  - `import_meshes` skips the `BTExplorerShop_Agigea` marker in `Mangalia_Port`.

  The moved files are kept in `dc_work/explore/removed_from_other_paks_2026-12-25/`.
- **Install, when the user wants to test it:**
  - `ExploreLab_P.pak` goes into `Paks/` and gets enabled in CustomPak.ini;
  - `mt_plugin_Explore.dll` and `plugins\explore\expedition_map.png` go next to it;
  - the items need the framework registration.

## Round 3 to 4 (27 Dec 2026, night; nothing below has run in the game yet)

- **Daylight inside** came from the unshadowed sky light and the height fog's glow. `explore_sites.hpp daylight()`: while the camera is in a place
  (`Place.inside`), the sky light is tinted black and hidden, fog max opacity 0, minimum exposure -0.5 (`[Sites] InsideExposure`), rock two-sided with
  AO .03. The game rewrites the sky light's intensity every frame, so colour and visibility are used, not intensity.
- **`hide_check.py`** (Blender): floor, treasure room and standing room at every hiding place against the meshes that ship. `[-- pool]` for the pool.
- **Test sets:** `lab/round3` = mines + submarine with the six doors; `lab/round4` = that + tunnels + pool. `run_places.py` tests `EX_FROM` (round3).
  `sites/after_clear.sh` = retest; `after_clear.sh tun only`, then `after_clear.sh pool` or `tun` = import, cook, pack, test.
- **Mountain tunnels:** `tun_mouths.py` -> `tun.py` (one hollow, 40 sections that meet edge for edge) -> `tun_pack.py` (hills cut, `explore_tunnels.inc`)
  -> `export_sites.py -- tun fbx`. `explore_tunnels.hpp`: a section is a Place of the group "tunnels", built within 320 m; mud and quicksand brake
  only vehicles this machine simulates and let go while a winch pulls; a vehicle that fell under the road is put back. Checked offline: a lorry of
  3.8 x 4.4 m fits everywhere, no missing floor, nothing over 25 %. Open: a client's vanilla winch on a post (the posts are local actors).
- **Another inside for every expedition:** `pool.py` (12 insides x 32 variants) -> `export_sites.py -- pool shells` -> `pool_doors.py` (18 doors)
  -> `pool_pack.py` (`explore_pool.inc`) -> `export_sites.py -- pool fbx`. All insides begin at x = 10 m with the same outline, so any door takes any
  inside its hill has room for (62 of 68 door spots take 7 to 12 of them). A variant = closed passages, one of two furnishings per room, loose
  things, water level, hiding places that count. Chimneys, wells and chasms need a rope (<= 11 m, or up to 17 m for the full suit). Asserted for each
  variant: every hiding place can be reached and left, nobody is trapped. Since 28 Dec every chimney, well and chasm has ledges, so no place needs a rope.
  `explore_pool.hpp` composes door + inside + variant from the code (or the day) before each build. It replaces the six fixed mines (`[Pool] Disabled=1`
  = those). Reusable elsewhere: `Place.compose`. 
  Open: a client with another code than the host sees another inside at the same door.

### Game sessions of 27 Dec, evening (round 3 set)
- Three sessions (22:16, 22:32, 22:44). Passed: all doors open and close, walking in and out, 35 of 37 mine hiding places by standing at them (the last two: the game refused the probe's spot, not the place; the probe now tries the next side), all 9 of the submarine, its deck, stairs, water and way back up. Inside light is the same warm dark at noon, dusk and night.
- Far from the map centre (cavern, maze; 16.5 km) the sun throws no shadow (Crisp Sky), so it lit the mine: `daylight()` now takes the sun away with the sky light beyond 12 km. The submarine's dry air is dark too; its exposure stays BoaterTown's.
- A treasure counts as taken from 4 m on (a kick moved one 1.5 m and it counted).
- The hook on a moving boat is checked by maths only. The game holds dealer boats still; the probe now carries one along itself.
- The third session was spoilt by the probe: "No driver seat available" took every key.
- `sites/pak.py` packs with Oodle (392 -> 107 MB with tunnels and pool), not yet loaded in the game.
- House merged (27 Dec 23:1x): `explore_house.hpp` + `/Game/DC/Explore/House` in `sites/pak.py` SETS; next ghost, estate, wrecks, in that order.

### Room to move, and ways up without a hook (28 Dec 2026, not in the game yet)
- User: hooks at 2 m reach only; "hard to fit a person into" the maze. A body is 0.78 x 1.72 m. Aim: passages >= 1.6 m clear, doorways >= 1.4 m, air >= 2.6 m
  (2.3 m under a timber or lintel).
- `clearance.py <site ...> | all` is the one check for every site: the widest way from the door to every hiding place and room, its narrowest spot, the lowest
  air, and whether every ledge of a way up can be stood on and jumped from. Run it after any change to a generator. It reads up to 15 cm too narrow at doors (voxels).
- With 2 m of reach one hook cannot climb: every way up is on foot. New kit part `Stage` (a wooden ledge, 1.5 x 1.35 m), at most 1.15 m apart, in all chimneys, wells and
  chasms of the 12 insides (`gen.Mine.ledges`, `pool.flight`), in the tunnels' shafts (`tun_pack.py`) and in two pits of the first site.
- First site: its sump and its pillar chasm had NO way back up (the rock steps end under a low roof); two ledges in each. The climb's treasure moved to the back of the plate hall.
- Estates: a fallen vault is crossed with two jumps; the vault under the well is never behind a gate (`explore_cellar.hpp`).
- The mines keep their layouts (`at` in `gen.MINES`); only widths changed (`gen.widen`). The collapsed mine's cracks are now as wide as the others (1.77 m clear).
- Cracks of the insides p08 and p11 are 2.8 m of rock (p08 was 1.35 m clear, now 1.68). Loose barrels, crates, ropes and boulders are no longer put in junctions (`clutter`: still drawn from the dice, so no layout changed). The ghost ship's generator is 0.8 of its size, mid-room.
- `lab/round4` = the set to test and install, sealed with hashes (`set.json`): ExploreSites_P (mines, insides, tunnels, house), ExploreGhost_P, ExploreEstate_P, ExploreWreck_P, ExploreLab_P (since 28 Dec with the crouch clips), the DLL, climb.ini, the paper maps.
  `dc_work/install_28_explorer.py seal | on [--without ghost,estate,wreck] | off | test`: refuses a mix of old and new. The wrecks need the ghost pack (its rooms).
- The DLL asks once at start whether Ghost, Estate and Wreck are installed (`packed()` in explore.cpp), logs it and leaves out the places of a missing one. The number of places decides
  where a map code leads, so players who go together need the same packs.

### Nothing lies across the way, crouch, maps (28 Dec 2026, not in the game yet)
- User: "the player fits and never gets stuck"; a log leaning across the way blocked him. Rule: nothing under 2.3 m crosses a route; it must work STANDING.
  - All leaning logs (`Fallen`, up to 1.9 m high) are gone from every mine and inside. They are still drawn from the dice (`gen.save`, `pool.build` leave them out), so no layout moved.
  - `SetBroken`'s hanging beam sat at 1.4 m in the version played until 28 Dec; it is at 2.3 m or more now.
  - The braces under the ledges (`Stage`) hung to 1.95 m over the mouth of a passage at the foot of a shaft (inside p07: 0.75 m left). They are short now, 2.3 m free.
- `clearance.py` tests the standing body with the furniture of ALL 32 variants (two passes: every even set, every odd set, all loose things), and prints "stuck for good at": places
  a player can fall or slide into and not leave on foot. Reading it: p09's 1.0 m at (21, -0.8) and p10's "past the broken trestle" are the grid, not the game (checked with
  `work/clearance/prof.py`, `rmap.py`: a smooth floor, 2.5 m wide; a 0.4 m gap before the first platform). `mesa`'s "stuck" spot lies outside the hill.
- Two limits of that script: its leg rule (0.5 m high) reads the third step of a steep stair or slope foot as a wall, and its grid must reach 2.5 m over the highest floor or falls go through the roof.
- Crouch on Ctrl: `explore_crouch.hpp` (its own notes). The camera glides (`explore_crouch_cam.hpp`, 29 Dec 2026, 95 % in 0.26 s) in the final view (BlueprintModifyCamera), not on the spring arm; test `build_crouch_test.bat`, DLL `build_set2d.sh`. Never needed for a route.
- Paper maps: `maps/paper_maps.py` draws one sheet per place -> `plugins/explore/maps/<id>.png` + `maps.txt` (id, shown name, world rectangle). The view grows until coast, roads and names
  are in it; the circle is the plugin's own and never near the edge. Run it again when a site moves or the world map picture changes. A place without a sheet gets the old plain map (logged at start).
- World map: the circle with the place's name while you hold or have accepted a map (`circles()` in explore_quest.hpp, `map_mark.hpp`); gone when the place is emptied or the map is thrown away.
- Friends: K on an accepted map writes "<place>: #exp <code>" in the chat. A PC with the Explorer that receives it (`ClientChat` can be watched) draws the same circle, up to 5, until the game
  is closed. The line must be exactly what that PC would write for the code itself, or it is only chat. Typing "#exp <code>" takes the map over.

### The second set: another inside for every code (28 Dec 2026, sealed in `lab/round5`, never run in the game)

The first (sealed) set is `lab/round4`; its sources are `lab/src_round4`. Everything here lives in the live sources and builds with `mt_loader/build_set2.sh` -> `out_set2` (explore_p.cpp with the drawn ghost ship, wrecks and house); `lab/seal_set2.sh` seals a set, `lab/import_set2.sh` imports and cooks.
- **Mines:** `explore_rock.hpp` puts a mine together from 28 rock pieces on 12 x 12 m cells, levels 5.5 m apart, a new one for every code behind each of the 18 doors.
  - Every mouth has one and the same outline, so pieces meet point on point. A collar behind each joint and often a timber set in it hide the seam.
  - Slopes and stepped pits only: no hook is needed, up or down. 18 to 62 cells, 10 hiding places, dead ends first. `rock::wrong()` throws a bad draw away, in the plugin as in the test.
  - `explore_pool.hpp` uses it. `[Pool] OldInsides=1` = the twelve drawn insides again; they stay in the pak until the new mines have been played.
  - Chain after a change in `sites/rock.py`: `bash sites/rock_chain.sh <door>:<code> ...`, then `rock_view.py` (pictures from inside), `rock_out.py`, `export_sites.py -- rock fbx`, `w_import_sites.py` with `TUN='rock'`, cook `/Game/DC/Explore/Rock`, `SET2=1 python pak.py`.
  - A sloping floor must be ONE smooth height field (`rock.ramp`). Segments joined end to end left steps that stopped a body (0.7 m).
- **Silent Submarine:** `sites/sub2.py` + `wreck/wrecks_s2.py` (252 rooms on six decks, eight possible ways in). `sites::noSub` switches the fixed one off once the wrecks module carries it.
- **Pay:** `explore_pay.hpp`, 250k to 2.4M received per mission, most about 300k; the star on the paper map comes from the code. All received sums: Capitalist Economy's OverallMultiplier (0.65) is taken into account.
- **Six richer finds** for the next island build: `treasure2/rich_items.py` (meshes in `treasure2/fbx`), `rich_rows.json` = exact rows and Dasa demand, `python rich_items.py apply` adds them. Only then add them to `kPiece` and raise the top band.
- **Checked:** 27,000 draws; 18 mines, one per door, walked by a standing body: tight, all reached, nowhere stuck, narrowest 1.41 m. At most 7 lamps within 40 m, no shadows, faded out at 40 m.
- **mine49 is closed:** a second hill (SM_DirtMoundD114) lies 1.3 m in front of the one we cut. `sites/ray_doors.py` looks for that at every door; `pool_doors.py` refuses such spots now. `sites::kShut` sends its codes to the next place; never use `off` for one door, it moves every other code.
- **Test in the game:** probe word `mines2` (every open door with a code of its own: walk in, all hiding places, frame rate).

### round5c: payouts up to 5M (28 Dec 2026, sealed, untested in game; replaces round5b, whose map circle was up to 1 km off)
- `lab/round5c` = round5's paks + the DLL of `mt_loader/build_set2b.bat` (`out_set2b`); sealed by `lab/seal_round5c.sh`. It also has `map_mark.hpp` of 16:51.
- The six finds of `treasure2` lie only in the two top bands (0.8-2M and 2-5M received), each at most once in a hoard. The bands' shares, the stars and every hoard under 800k are unchanged.
- `sites::richRows()` looks once a session at the game's own table `Cargos`: all six rows with an actor class, or none of the six is used and every hoard is drawn as in round5. Log: "explore sites: cargo table ...".

## Several players (28 Dec 2026, `mt_loader/out_set2c`, not yet played)

- Shared places, ropes, hooks and parachutes: `SYNC_PLAN.md`. A new place with things that move gives `sum`, `marks`, `set` (explore_reg.hpp) and calls `sites::use()` on F.
- Another player's body: capsule 32 wide while crouched or hanging (the engine only replicates the height), gravity off while he hangs or flies. The log line "hanging players' bodies here" measures what is left.
- Hook reach 4 m (`climb.ini [Winch] Reach=400`; since 29 Dec counted from the stretched hand, and an old ini's 200 is read as 400).
- The plugin's player controller is `btnet::localController()`, asked every tick: a host's PC holds every player's.

## round6: the user's review of mines and caves (29 Dec 2026, `mt_loader/build_review29.sh` -> `out_review29`, not yet played)

- **First cave gone** (a tunnel runs there). `sites::placeOf` skips its number, so its codes go to the next place and every other code leads where it led. `explore.ini [General] FirstCave=1` = back.
- **Mines are dark** (`Place::dark`). Three things to mend, F held 2.5 s: generator near the door, then two switch boxes at 1/3 and 2/3 of the depth (they spark and click once the generator runs).
  Each lights its third of the lamps; all three = the whole mine. Shared through the marks "000".."111". Meshes and sounds are vanilla's; nothing to cook.
- **Light going in and out:** written once a frame after the game's own camera update, glides with 0.6 s; inside, the eye's darkest AND brightest both sit at `InsideExposure`, so it has nothing to hunt for.
- **Nothing floats:** `rock_pack.py` takes the floor and wall that SHIP (`work/review29/floors.py`, `walls.py`); `contact_rock.py`, `contact_tun.py` = the ray scan, run them after any change to rock or props.
- **Ladders:** none in the drawn mines. Tunnels: only the 12 m shafts down keep their ledges (whoever drops in must get out); up to a side room it takes hooks.
- `explore.ini [Pool] OldInsides=1` / `Disabled=1` (the old insides) are dark too, but still have their ladders and were not scanned.

**Light at the way in, second try (29 Dec, `out_review30`):** `explore_light.hpp`. Daylight moves only while the eye stands still, the eye only in the dark. The flash of round6 came from
darkest == brightest exposure: UE then makes the eye JUMP in one frame, with the sun still on. `explore_light_test.cpp` walks it with the engine's formulas.

**`out_review31` (29 Dec):** the first lamp of each third hangs beside its switch box (at most 3.5 m) or in the generator's room, and lights up first. The Explorer shop has four real lights with shadows under its lanterns.
