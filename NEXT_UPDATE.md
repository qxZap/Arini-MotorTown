# Next update — ideas and findings

Thinking parked for the coming Motor Town update. Everything here gets built against the NEW
engine build, not the current one. Findings are measured; plans are plans.

---

## 1. Cargo pay by straight-line distance

**Want:** pay = cargo's per-ton rate × straight-line distance between the two points, so a job's
value is stable and predictable instead of depending on how the road happens to wind.

**Finding (28 Oct 2026, from the mappings):** the game does NOT use straight-line distance. Every
job carries a replicated `MTNetDelivery` struct with:

| field | meaning |
|---|---|
| `PathDistance` | road route length |
| `PathClimbHeight` | total climb along the route |
| `PathGradeWeightedDistance` | route length inflated by gradient |
| `PathSpeedKPH` | expected speed on that route |

These are computed at runtime from the road path, so **no pak can change the metric**. What a pak
CAN reach: every cargo row's `PaymentPer1Km` / `BasePayment` / `PaymentSqrtRatio` /
`PaymentPer1KmMultiplierByMaxWeight`, `MTCargoBalanceConfig.PaymentMultipliers` (per cargo), and
the global `MTBalanceTable` (per-km rates for trailers, towing, rescue, vehicle delivery). Those
scale pay; they cannot change what "distance" means.

**Without UE4SS:** a single purpose-built proxy DLL (e.g. `version.dll` next to the game exe) that
does one thing — after a job is created, overwrite `PathDistance` and `PathGradeWeightedDistance`
with the straight-line distance between its endpoints. No Lua, no UI, one file to drop in.
- Find fields by **UE reflection name** (`MTNetDelivery.PathDistance`), not by hardcoded offsets
  or code signatures — names survive game updates far better than machine code does.
- **Must run on the dedicated server too.** The server pays; a client-only DLL changes only the
  number the player sees.
- REA ("Reverse Engineer Anything", github.com/morluto/rea) is the analysis side: an MCP server
  that lets the agent drive Ghidra / IDA / Hopper over `MotorTown-Win64-Shipping.exe` to find
  where jobs are built. It finds the spot; it does not change behaviour by itself.

**Before building anything:** take two jobs in game, note the km shown, and compare with the
straight line between the two delivery points. Confirms what is displayed vs what is paid.

---

## 2. Channel framework for composite tables

**Problem:** `VehicleParts` and `Vehicles` are COMPOSITE tables -- a list of parent tables the game
reads rows from. Every mod that adds parts ships its own copy of the composite to add one parent,
only one copy wins, and every pair of such mods needs a compat. That is the merge Vehicle Labs
does by hand today (HX8: 8 parts tables; Firebird: 1 vehicle table).

**Idea:** a framework mod ships each composite ONCE with N pre-listed empty parent slots
(`/Game/Channels/VehicleParts/Ch_001 … Ch_100`, same for `Vehicles`). Each mod claims a channel and
ships only that channel's table -- a path nobody else owns. Three engine mods = three files, zero
compats.

Already proven in practice: the HX8 and the Firebird each add a parent to a composite and the game
reads it. The framework only removes the fighting over who ships the composite.

Requirements:
- **Row-name prefix per channel** (`C042_V8Turbo`) -- two channels defining one row key collide
  inside the composite, last parent wins.
- **Stubs must match the composite's RowStruct** exactly. On a game update the framework
  regenerates its stubs; the mods don't change.
- **Public channel registry** so two authors never take the same number.
- **Migration period**: mods still shipping their own composite copy keep colliding until they move.
- **Not cargo**: `Cargos` / `Cargos_01` are separate tables, not a composite, and rows in both
  crash on load. Channels fit parts and vehicles.
- Slots must be pre-allocated: a composite's parent list is fixed in the asset, nothing can be
  registered at runtime from a pak.

**Prototype plan:** `VehicleParts` with 10 channels, move the HX8's tables into channel 1, confirm
its parts still appear with nothing else changed. Vehicle Labs becomes the first adopter.

---

## 3. Compat simplification: unlocks as rules, not copies

**Problem:** many compats in the pack exist only because two mods ship whole copies of the same
table. MoreTuning's "No Limits" is the clearest case: it only makes parts available that were
locked -- a rule -- but ships it as table copies, which collide with everything else.

**Idea:** wherever a mod's change is a RULE (unlock, flag, constant), apply it as a build-time
rule on whatever copy wins instead of shipping a copy. That is what Vehicle Labs did with
Capitalist Economy's VehicleBulk rule (`vehicle-bulk-economy`): the shared tables now agree field
for field, so the collision stopped mattering and a whole compat disappeared.

Candidates: No Limits (part restrictions cleared), any "unlock hidden vehicles", flag-only mods.
`test_absorb.py` is the template for proving an absorbed rule still matches the original.

---

## 4. Per-part transform tuning (fitment)

**Want:** a tuning option to move and resize an installed part -- offset (X/Y/Z), rotation, uniform
scale, and per-axis scale (width / height / depth). Motivation: MoreAttachments turns base-game
meshes (bumpers etc.) into attachments that fit other vehicles, but a part from another body sits
in the wrong place; per-part offset and scale give perfect fitment.

**Why it might work:** the HX8 added NEW tuning categories (exhaust tips, aero, fifth wheels) by
shipping its own parts tables. And the coming update adds resizable wheels as a tuning option, so
the game will have a size parameter on at least one part type.

**To investigate in the new build:**
- How the resizable-wheel option is stored: a part row field, a vehicle-side value, or a save-side
  per-instance value. That decides whether offset/scale can be per installed part.
- Whether part placement is socket-driven only, or has a transform the row can override.
- What the HX8's new categories needed beyond a parts table (slots, UI, part types).

Expect odd-looking results; that is the point -- it unlocks fitment the base game never intended.

---

## 5. Notes for the update itself

- Resizable wheels: our earlier wheel mod shipped multiple wheel versions; with a native size
  option, only the new wheels need changing.
- Sunsetting mods to shrink the compat matrix is the plan -- every mod dropped removes its whole
  row and column of compats.
- Re-extract vanilla, regenerate `catalog.json`, re-run `test_absorb.py` (CapEcon values may move).

## 6. Arrived: Motor Town 0.7.20+T1 (test branch, 28 Oct 2026)

The user is on the test branch. All 29 mod paks were moved to
`Content/_disabled_paks/pre_0.7.20/` (outside `Paks/`, so nothing mounts) -- none are built for
this version. Every mod needs rebuilding on it: re-extract vanilla, new `.usmap` (D:\MT), redo.

- **Wheel size tuning is native now**: wheel radius per axle (front/rear) in the garage. Vanilla
  range is 0.8-1.2; the user wants **0.1-2.0**. This replaces the old multi-size wheel copies
  (ProxyWheelSizeUnlimited). Find where the range lives (a table, the tuning UI, or code) once a
  0.7.20 export exists; if it is code, it is a job for the DLL rather than a pak.
- **Dually tires are missing** in game. Expected: ProxyTech Duallys is one of the disabled paks.
  If they are still missing once it is rebuilt for 0.7.20, the vanilla wheel tables changed
  (the Duro ships its own dual rear wheels) and the Duallys rows need re-pointing.
- **Cargo-related changes** that touch Capitalist Economy:
  - Power Box mass fixed: 5 kg -> 200 kg.
  - "Contract rewards, quantities and deadlines have been rebalanced"; fuel and plank rewards to
    the Gwangjin copper mines raised.
  - Wrecker pay now uses road distance instead of a straight line (towing only; cargo unchanged).
  - Warehouses make 6 pallets per container (was 4); Dasa Harbor holds 40 containers.
  - Concrete factories split Sand / Fine Sand.
- Telemetry over UDP now reports road distance to destination -- a free way to read the road km
  of a job without the job board.
