# Arini wildlife (design + prototype, 25 Dec 2026)

Goal: Arini's forests feel alive: wolves, foxes, bears, deer, boar, horses, a rare tiger, and wet spots with reeds and mist.
Status: prototype only. Nothing is cooked, packed, installed or wired into the release.

## Assets: what exists
There is no rigged, animated quadruped anywhere we have.

| Source | Animals found | Usable? |
|---|---|---|
| Vanilla Motor Town (full pak list `dc_work/game_pak_list.txt`) | `SK_Chr_Werewolf_01` (humanoid on the character skeleton), `M_Birds_01` (far-bird FX), `BP_Gull_01` (sound only), `BP_Fish_01`, PolygonPirates `SK_Fish_01_Skeleton`; static props (deer statue, bear mount/rug, stuffed cats, rocking horse) | No quadrupeds. The werewolf is a behaviour stand-in (`Placeholder=1`) |
| User's UE projects (MTMapAddon, sunete, MyProject1-3) | none (only our own `SM_DC_Duck*` sea props) | No |
| Synty packs owned (POLYGON Nature 1.12 unitypackage: 673 entries, Pro Racer, Spy Kit, PolygonNature/Farm/Town content) | none | No |
| `dc_work/packs` | fishpack (animated fish, already used by the sea life) | Fish only |
| Rest of C:/D: (fbx/glb/blend/uasset search) | none | No |

So the animals are built by us: `dc_work/wildlife/animals.py` (Blender, headless), faceted Synty-style low poly, like the swallow
beasts and the reef. Fully ours, no licence question.
- 7 species: Wolf, Fox, Bear, Deer (stag), Horse, Tiger, Boar. 560-700 tris (tiger 1,100 for stripes), 13 bones, vertex colours,
  one material, rigid skinning (each part 100% on one bone, asserted).
- Actions Walk / Run / Idle, in place (Idle grazes for herbivores, legs keyed neutral). Stride matches `walk`/`run` cm/s at rate 1.
- `blender -b -P dc_work/wildlife/animals.py -- fbx` -> `dc_work/wildlife/fbx/SK_WL_<Name>.fbx` + `A_WL_<Name>_<Walk|Run|Idle>.fbx`.
  Metres, facing +X; UE import uniform scale 100 (as the suits).
- Better looks later: Quaternius' CC0 animated animal packs (Poly Pizza) are rigged and animated, but have no bear or tiger and
  would be a download (nothing like it on disk).

Previews (Eevee, forest setting) in `C:\Users\Milea\Downloads`: `wildlife_lineup.png`, `wildlife_forest.png`,
`wildlife_wetland.png`, `wildlife_habitat_map.png`. Re-render: `blender -b -P dc_work/wildlife/animals.py -- render <dir>`.

## Where animals live: `habitat.py`
`python dc_work/wildlife/habitat.py` -> `dc_work/wildlife/arini_wild.bin` (2.2 MB, self-checked) from repo data:
- `dc_work/seabed_v2/survey_arini.json` (25 m first-hit survey, editor cm -> world by MTMI_OFFSET): ground z, slope, and "rough"
  cells (buildings, walls, cliffs: > 2.5 m off the 3x3 median or slope > 0.6).
- `dc_work/farforest/blobs.npz`: every tree/bush per cell, snow vs green from the far-forest colours.
Flags per cell: land, snow forest (2,487 ha), green forest (2,316 ha), meadow (5,004 ha), wet (206 ha), rough (1,224 ha).

**Wet spots barely exist on their own** (no inland basins; only a thin shore strip). Proposal: 6-10 authored marsh patches
(40-120 m) at flat meadow/forest edges, as `Wetland_<Name>` editor markers that habitat.py flags wet; dressing from existing
assets (the vanilla reeds of Mangalia's lake via lake_life.py, PNB Swamp/Marshland meshes, dark-ground meshes, a still water
plane only where the ground dips); mist as one low LocalFogVolume per marsh in `fog_volumes_extra.json` (20 Dec ground-fog
recipe, H 3-5 m). The 32-volumes-per-view cap leaves 1 free (11 + 20 used): fold marsh mist into ForestFog spots or drop some.

## Behaviour: `mt_loader/plugins/wildlife.hpp`
The pedestrian crowd's recipe (mang_crowd.hpp): each animal is a local Actor whose root is a SkeletalMeshComponent playing
Walk/Run/Idle as single-node animations at a rate matching its speed; OnlyTickPoseWhenRendered, no collision, cull distance 0.
- Spawn: in groups, out of view (> 70 deg off the camera heading), ring 0.55-1.0 x Radius (220 m), only on the species' own
  habitat; target = MaxAnimals (24) x walkable share round the camera; removed past Radius + 40 m.

| Species | Habitat | Group | Behaviour |
|---|---|---|---|
| Deer | green forest, meadow, wet | herd 3-6 | graze, flee at 50 m |
| Horse | meadow, wet | herd 3-5 | graze, flee at 40 m |
| Boar | green forest, wet | 2-4 | flee at 30 m |
| Fox | snow + green forest, meadow | alone | flee at 25 m |
| Wolf | snow + green forest | pack 3-5 | now and then stalks the nearest herd within 120 m, chases the last 25 m (no kill: the herd bolts); flees a player at 15 m |
| Bear | snow + green forest | alone | stops and faces a player within 20 m, then walks off |
| Tiger | green forest | alone, rare | as the bear |

- Threats: a player on foot inside the flee distance, or a vehicle within 60 m that moved > 2 m in the last second (1 s
  background scan, as the crowd). The whole group runs; its home moves to where it stopped.
- Ground: file z (bilinear), corrected within 90 m by a downward trace every 1.5 s. Never steps onto rough/water/unsurveyed cells.

## Cost limits
MaxAnimals 24 (ini, capped 80) within 220 m; ~0.15-0.3 ms game thread per 48 skeletal meshes by the crowd's measure; logs its
own tick each minute. Transforms every frame within 60 m, every 3rd beyond. Assets ~7 x 50 KB + 21 clips. Upgrade if a forest
costs > 1 fps: VAT on instanced meshes for far animals.

## Single player vs multiplayer
Local decoration on every client, never replicated, off on a dedicated server (exe-name check). Two players see different deer;
fine for ambience. Shared animals (hunting, jobs) need server-spawned replicated actors: out of scope, a separate mod.

## Prototype (nothing installed)
- `mt_loader/build_wild.bat` (CRLF) builds `mt_loader/out_wild/mt_plugin_Wildlife.dll` from `plugins/wildlife_test.cpp` +
  `wildlife.hpp`. Compiles clean; never run in game.
- Staged beside it: `out_wild/plugins/arini_wild.bin` + `wildlife.ini` (`Placeholder=1`, `Debug=1`).
- Test later: DLL into the game's `plugins\` with the two files, fly to an Arini forest. Placeholder=1 = werewolves, testing
  spawn, habitat, flee, packs, ground following without any pak.
- Real animals: import `dc_work/wildlife/fbx` into `/Game/DC/Wildlife` via ue_worker (skeletal, scale 100, material with
  used_with_skeletal_mesh, anims on the mesh's skeleton), cook, lab pak, `Placeholder=0`.
- Release wiring when wanted: `#include "wildlife.hpp"` in boater_town.cpp next to mang_crowd.hpp, call `wildlife::start()`
  (self-contained namespace). By the separate-mods rule it may rather ship as its own mod.

## Open
Untested in game: the whole plugin; whether our own skeleton cooks and plays single-node (the crowd plays vanilla clips);
traces under trees. Night behaviour (GetTimeOfDay), sounds (vanilla has only gulls), hit reactions (no physics asset), and the
authored marsh markers are not done.

## Lab build (25 Dec 2026, after the user approved the images; untested in game)
Chain: `blender -b -P animals.py -- fbx` -> `python dc_work/editor/ue_worker.py -f dc_work/wildlife/w_import_wildlife.py`
-> `MSYS_NO_PATHCONV=1 python dc_work/editor/cook_dirs.py /Game/DC/Wildlife` -> `python dc_work/wildlife/pack_lab.py`
-> `mt_loader/build_wild.bat`.
- `/Game/DC/Wildlife`: 7 x (SK_WL_<N>, its own SK_WL_<N>_Skeleton, A_WL_<N>_Walk/_Run/_Idle) + M_WL_Animal = 36 assets.
  Cook: 0 errors, 0 warnings. Pak `dc_work/wildlife/lab/WildlifeLab_P.pak`: 72 files, 0.9 MB, only `DC/Wildlife/`.
- Import traps: Interchange (the 5.5 default) put every mesh on the first one's skeleton and applied the FBX unit itself;
  the classic importer (`Interchange.FeatureFlags.Import.FBX false`) gives each its own skeleton and needs uniform scale
  100. The FBX takes the SCENE's frame range (Blender's default 1-250 @ 24 fps made 10.4 s clips): animals.py now sets
  30 fps and each action's range. Delete the folder ON DISK before a re-import (deleting a skeleton before its anims
  fails in the worker); nothing outside it references it.
- Facing checked in the imported skeleton: head at +X, root at the feet (UE added a harmless extra root bone
  `Armature_<N>` from the Blender armature's name), so the DLL's mesh yaw is 0.
- `mt_loader/out_wild`: mt_plugin_Wildlife.dll + plugins/arini_wild.bin + plugins/wildlife.ini (Placeholder=0, Debug=1).

## Round 2 (25 Dec 2026 evening, after the user's first look: "it works", but no material, stiff gait, meadow in winter)
- **No material:** the meshes' slot was empty. Editing the structs of `get_editor_property("materials")` in place did not
  stick; the import now sets a new `unreal.SkeletalMaterial` per slot and asserts it. The cooked SK_WL_* now import
  M_WL_Animal (it was always cooked and flagged for skeletal meshes). The DLL also sets it at run time (SetMaterial 0).
- **Coats:** flat Synty panels in the vertex colours: darker back saddle, pale lower flank (wolf), white rump (deer), white
  chest (fox), pale muzzles (wolf, deer, fox, tiger, bear), stripes (tiger).
- **Gait:** two-bone IK legs with a duty-factor stance/swing (feet planted, sliding back at exactly the ground speed),
  lateral-sequence walk (duty 0.62), rotary gallop with a flight phase (duty 0.32) and spine flex. Stride = what the legs
  reach with a small crouch; period from TARGET speeds. Clip ground speeds go to `mt_loader/plugins/wildlife_gait.inc`
  (generated); the plugin plays them at rate = actual speed / clip speed (0.5-1.6), eases speed (accel/decel), moves along
  the body's heading (turns are arcs, 70/110 deg/s), slows in sharp turns, and picks the clip from the actual speed.
- **Habitat frame bug (round 1 of this evening):** blobs.npz is in EDITOR coordinates; the forest map had sat 5.1 km off.
  Fixed (+OFF), and cell ground = min(survey, tree ground), the survey's first hit being a crown in ~23% of tree cells.
- **Winter zone:** flag 64 SNOWFIELD = open ground where the snow trees' share round the cell is > 0.5. Meadow/wet only
  outside it; deer/horse/boar never in it; fox/wolf use it. The race circuits (racetrack foliage_exclusion discs + 20 m) are
  rough. Result: snow forest 3,931 ha, green forest 6,498, meadow 20, wet 7, snowfield 81 -- green Arini is nearly all forest,
  so horses use green forest too.

## New models (29 Dec 2026, not imported yet, untested in game)
- `models.py` = the skins, drawn as side silhouettes (`SKIN`: top point, bottom point, half width per ring); animals.py keeps the bones and clips unchanged (`bones_check.py` proves it).
- Look: `model_check.py -- <dir> [cyc] [old] [gaps] [coats Horse]`, then `model_sheet.py` / `before_after.py`. Import, cook, pack: `run_models.sh`; plugin with the horse coats: `mt_loader/build_wildmodels.bat`.
- The old animals are merged into qxZap_BoaterTown_P.pak since 28 Dec: the lab pak only wins as `WildlifeLab_2_P.pak`.

## Shared between players (29 Dec 2026, offline tests passed, not seen in game)

- `mt_loader/plugins/wildlife_core.hpp` = how the animals live + the sharing, no engine code; `wildlife.hpp` = drawing, files, players.
- The host owns the animals round every player who has the plugin; a guest makes none and draws the host's (bt_net channel `WILD`, messages described at the top of the core).
  A dedicated server with the DLL does the same without drawing. No plugin on the host: after 20 s a guest makes his own, as before. Host silent for 10 s: the same.
- Both sides continue an animal along its last known way; the host writes only when that would be wrong. Heights are not sent.
- Test: `wildlife_core_test.cpp` (command in its first lines), two PCs, 100 ms, 0 / 5 / 10 % loss: about 80 bytes/s for 24 animals per guest, over 98 % of the time within 1 m.
- Two logs side by side: every 30 s of the host's clock both write "wildlife at N s (host|guest): #id species coat x y clip".
- There is no "hit" reaction: cars scare animals within 60 m, nothing falls over.
