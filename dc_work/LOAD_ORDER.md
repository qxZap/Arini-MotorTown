# Loading order: ground, buildings, props, plants (design, 28 Dec 2026)

Nothing here is built or run. PROVEN = read in the 0.7.21 exe or on our files; SOURCE = UE 5.5 source only; ESTIMATE = a guess to be measured.

## 1. How the game sorts today
One comparison (exe+0x477f8a0, PROVEN, same as `UWorldPartitionRuntimeCellDataSpatialHash::SortCompare`), in this order:
1. priority of the streaming source (the player: all equal);
2. cell size, largest first; with `wp.Runtime.RuntimeSpatialHashSortUsingCellExtent 0` (our plugin sets it) `HierarchicalLevel` instead, highest first;
3. the cell's own `Priority` (int, lowest first; `...SortUsingCellPriority` is 1 by default);
4. distance to the cell's CENTRE, weighted by where the player looks.

- `Priority` exists in the usmap and is compared as main expected, but only THIRD: written into the cells alone it changes order only between cells of equal size / level. It must be paired with neutral levels.
- It is a value per cell. The streaming grid struct has no priority field in 0.7.21 (usmap). The editor's grid Priority is only copied into the cells.
- LOADING: sorted, then 4 at a time (`wp.Runtime.MaxLoadingStreamingCells`, default 4, PROVEN). Loads already under way are not interrupted.
- SHOWING (SOURCE): the waiting cells are sorted by the same comparison every update and given their place in the queue. One order therefore fixes both. Exception: the cell being shown right now is always finished first.
- Showing budget (vanilla ini): 2 ms, 3 components a step, 180 components a frame.

## 2. Classes
Class: 0 ground, 1 buildings and big placed objects, 2 props and vanilla rest, 3 plants and small things.

| Cells (current staging, counted by names in the files, so approximate) | Count | Class |
|---|---|---|
| vanilla with landscape | 306 | 0 |
| vanilla with ground / road / quay / bridge meshes | ~1,040 | 0 |
| other vanilla | ~4,660 | 2 (1 where a mesh is over ~10 m high) |
| ours: seabed floor tiles | ~1,120 | 0 |
| ours: ground or road pieces MIXED with buildings, lamps, trees in one tile | ~420 | 0 now, split later |
| ours: placed objects without ground | ~390 | 1 |
| ours: hidden collision cells | ~2,850 | 1 (you can walk into these) |
| ours: other render cells and short cells | rest | 3 |

- Mangalia's terrain tiles are always loaded; only its street surface streams.
- Rule for vanilla: ground = has landscape, or a colliding mesh whose footprint is over 8 x 8 m and whose name or folder is ground, road, sidewalk, bridge, quay or floor. Vanilla cells are never split or edited.
- **Splitting (stage 2).** Road and surface pieces of the ~420 mixed tiles move into their own cell: about +420 cells on 17,497 (+2.4 %, three small map entries each). `RegisterOneCell` already appends a second cell to the same grid square, so no other grid or level is needed. Also splitting buildings from plants would add up to ~800 more; not proposed until measured.
- Without the split a mixed tile goes first as a whole: ground is early, but it waits for that tile's buildings and trees (median 147 KB, largest 577 KB of level data).

## 3. Why not simply "all ground first"
The ring is up to 4 km. Strict ground-first loads the far landscape before the house beside you: about 100-200 ground cells at the ~8 cells/s seen on 28 Dec would be 12-25 s without buildings (ESTIMATE). So: ground first WITHIN a distance band, near band before far band.

| Rank | What |
|---|---|
| 0 / 1 / 2 / 3 | near band: ground / buildings / props / plants |
| 4 | middle band: ground |
| 5 / 6 / 7 | middle band: buildings / props / plants |
| 8 ... 11 | far: ground / buildings / props / plants |

Near = 150 m + 3 s of travel, middle = 600 m + 10 s of travel, measured to the nearest edge of the cell and round a point 1.5 s ahead of the player. Within a rank the engine's own distance and view direction decide.

## 4. Recommended: class baked into the map, bands from the plugin
**Map (one int per cell).** `Priority` = class * 1000 (vanilla cells and ours). New small injector command `set-cell-priority` with a name -> class list; our cells get theirs from the code that makes them. For the first test it patches the already built map (+ `--only-pack`), later it runs inside `register-cells-batch`.

**Plugin (`loading_watch.hpp`, replaces today's "put first").**
- At world load, in the pass over the cells it already makes: read the class, set every `HierarchicalLevel` to 0 in memory.
- Twice a second: work out each cell's rank and write `Priority` only where it changed. ESTIMATE 0.1 ms for 17,500 cells; nothing per frame.
- Why not write rank into `HierarchicalLevel` as FastShow does now: the engine also uses it as cell size when it decides whether slow streaming must FREEZE the game (`GetStreamingPerformanceForCell`). Level 0 can only make that rarer. `Priority` has no other reader.
- `FastLoad=0` in the ini puts the saved levels and priorities back.

Without the plugin the map plays as today. Without the baked map the plugin treats every cell as class 2 and still orders by band.

Rejected: map only (no bands, and the size comparison comes first); a class list beside the DLL (one more file that can go out of step with the map; fine as a throwaway for the first test).

## 5. Letting the player go
- The 28 Dec fall: the game released him while the floor was missing (PROVEN by the log). Suspected: the floor lay in a neighbouring cell; the game asks only for cells whose SQUARE is within 5 m, not cells whose content reaches under him. In SOURCE a cell counts as shown only after its components, with their bodies, are registered, so "shown but not solid" is unlikely.
- The near band now covers the neighbours, so that hole should close by order alone.
- Safety net, folded into BoaterTown (`ground_guard.cpp` becomes a header, no separate DLL): on foot after a jump, no floor within 3 m -> held in place for 2 s, extended up to 10 s only while a class-0 cell within 100 m is still missing. Later floor -> put back on it once.
- No second hook on the game's own check (exe+0x5c0da00): the aircraft plugin already patches those bytes, and two patches there would switch one of them off.
- Vehicles after a teleport: the game's own radius is larger (half length + 10 m). The guard stays on-foot only until a vehicle is seen falling.

## 6. Driving, flying, stutter
- Driving and flying use the same ranks all the time; the look-ahead grows with speed (100 m/s: near 450 m, middle 1.6 km).
- The showing limits are lifted only while the player is held, as now. In motion the budget stays 2 ms, so a different order adds no work per frame.
- One exception to test, not to assume: ground within 150 m missing while moving -> 4 ms instead of 2 until it is in.
- Risk: buildings or trees far ahead may appear later than today, because near and middle ground go before them. The measurement below must show it.
- Raising the 4 parallel loads to 8 while held is a separate switch, tested only after the order works.
- **Client/server parity:** no cell is added, removed or renamed in stage 1, so it cannot change. Stage 2 adds ~420 cells and needs client AND server built together plus the parity check. The server has no load limit (SOURCE), so the order does nothing there.

## 7. Measurement
A log line per teleport from `loading_watch`, times from the jump: (a) every class-0 cell within 100 m shown AND a floor trace hits; (b) player released; (c) all near-band cells shown; (d) whole ring shown; plus worst frame and count over 50 ms.

- Places: Stinger dealer (35259, -160488, -21800) as FIRST teleport after a load; Mangalia (-2110290, -1270521, -21650); Jeju city; an Arini road; Dasa quay. 3 fresh loads each for the Stinger, 3 visits for the others with a far place in between.
- Movement: one fixed drive through Mangalia and one flight coast to city at 300 km/h: seconds with class-0 cells missing within 150 m, frames over 50 ms.
- Same session script on the installed DLL (logging only) and on the new one, same save and View Distance.
- Pass: (a) before (b) every time; (b) and (d) not slower than now (today 2.6-5.1 s to release); no more long frames than before; no falls.

## 8. Order of work, effort, risk
| Step | Work | Needs | Risk |
|---|---|---|---|
| 0. Read the map once: which cell holds the Stinger floor, vanilla `Priority` values, `bBlockOnSlowStreaming` | 15 min | one full map load | none |
| 1. Logging of section 7 on today's build | ~30 min + 1 session | game slot | none |
| 2. Class list, `set-cell-priority`, bands, guard folded in | ~1.5 h | plugin build, map patch, repack | low-medium: wrong class = wrong order, never a missing cell |
| 3. Before / after | 1-2 sessions | game slot | none |
| 4. Split the ~420 mixed tiles, only if step 3 still shows ground waiting inside them | ~1.5 h | full client + server build | medium: cell count, parity |

Open until step 0: whether vanilla already uses `Priority`, and whether any grid blocks on slow streaming.
