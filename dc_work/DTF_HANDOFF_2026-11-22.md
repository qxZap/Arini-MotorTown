# For the DataTable Framework agent: make RVF and the compats unnecessary (22 Nov 2026)

Nothing here is built. Findings come from an offline replay of the installed paks + Firebird, AusV Tuner, RVF and Slide's two mods.

## Framework changes

1. **Decals:** ship `/Game/DataAsset/Decals` as a composite at the default path: `Decals_Vanilla` (the framework's own copy
   of the 509 vanilla rows), `Decals_BBT`, `Decals_MTCTF`, `Decals_Maja`, `Decals_Slides`, `Decals_TMS`, `Decals_TNG`, the
   32 `ReservedRegistration` slot `DT_Decals`. Expected here: 873 -> 882 rows (Overlord's 9), none lost.
   `/Game/DataTableFramework/Decals/Decals` is referenced by nothing since GameResource left the framework.
   Rebuild the vanilla copy after game updates.
2. **Caravan wheels: withdrawn** (framework agent, 22 Nov). registry.json leaves
   `VehicleParts_ProxyCaravanWheels` out on purpose: its 16 vanilla Wheels rows would put vanilla meshes back on Maja's
   Wheel Works. Not a gap.
3. **Do not ship GameResource:** it would override Arini's map bounds again (18 Nov).

## Why that replaces RVF

- Through RVF's catalogs vs through the framework's default tables: Vehicles 337 = 337, VehicleParts 2964 = 2964, no row
  from another supplier. Decals is the only gap.
- No package in Overlord, Firebird or AusV Tuner references a catalog.
- The framework's DriveGameModeBP already wins and carries the 32 dealer hooks.

## The part the framework cannot do

A single file cannot be merged: while RVF is installed its GameResource (index 1) beats Arini's (index 0). Arini at index 2
(`qxZap_Arini_2_P.pak`) changes exactly that one file's winner in this install. The eight Arini cargo compats are index 0
and share 75 files with Arini, so they must move above 2 in the same release.

## Decals composite: exact parents (read from Slide's compat, replayed on this install)

| # | Parent | Rows here |
|---|---|---|
| 1 | `/Game/DataAsset/Decals_Vanilla` | 509 (values identical in the game, Maja's and Slide's copies) |
| 2 | `/Game/DataAsset/Decals_MTCTF` | not installed |
| 3 | `/Game/DataAsset/Decals_BBT` | not installed |
| 4 | `/Game/DataAsset/Decals_TNG` | not installed |
| 5 | `/Game/DataAsset/Decals_Maja` | 362 |
| 6 | `/Game/DataAsset/Decals_TMS` | not installed |
| 7 | `/Game/DataAsset/Decals_Slides` | 2 |
| 8-39 | `/Game/ReservedRegistration/Slots/Slot01..32/DT_Decals` | 9, all through Slot01 |

873 -> 882, none lost. Slot01's DT_Decals (Overlord's pak) is itself a composite of `/Game/HX8/DecalsR274/DT_HX8_Decals`,
so that table needs no direct parent; adding it gives the same 882.
