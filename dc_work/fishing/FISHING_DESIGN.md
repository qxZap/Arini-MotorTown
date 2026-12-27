# Fishing nets: design (20 Dec 2026, v5, approved)

Status: approved; assets authored, imported, cooked and staged in **BoaterTown_P** (not packed, not deployed).

## 1. The attachment: a folding three-section net crane
- A free-placed vehicle attachment (Items row `ItemType VehicleAttachment`, `AttachToVehicle`), the system of Maja's bull
  bars and the ambulance lights; saved in the vehicle's `Attachment0..9` slots.
- Interactions on the crane BP's `MTInteractable`: two `ToggleLight` entries, "Net out / in" and "Drop cargo" (21 Dec
  2026: `ChangeLightColor` opened the game's colour picker). Both flip the replicated `MTLightControl.Net_bLightOn`;
  the plugin reads every flip as one press and acts by state (home -> deploy, out -> haul, holding a sack -> drop),
  logging each press and each state change. A whip line (component `Wire`) and the hook block hang plumb from S3's tip. Maja's BP is only
  studied (Timeline off `IsLightOn`), not copied.
- Meshes (`fish_models.py`, closed solids asserted): base for a bulkhead/divider top (0.45 x 0.9 m plate + clamp lugs),
  slewing turret, sections S1/S2/S3 (2.2/2.0/1.6 m) with hose runs and clamps, side hook bracket (the load hangs 0.9 m
  outboard of the arm), hook block, folded net bundle with two straps, net (origin = headline middle at the surface;
  doors, bridles, footrope with discs), float, wire (stretched per frame), sack with ring, bridles and purse band, and
  the catch cargo `SM_BT_FishSack_<Coastal|Reef|Deep>` (the sack with the Sea plugin's fish inside; masked net material
  in game so they show through).
- Mount: the fishing boat's divider between the cargo deck and the engine well (x -3.05 m, y -0.5 m, top 0.98 m): no
  cargo room taken. Generic: socket `FishCraneMount`; needs a 0.45 x 0.9 m top, 3.5 m clear overhead folded, 4.6 m clear
  aft between 1.5 and 3.5 m over the deck, the stern within 3.5 m aft, free deck around it for the released sack to fall onto.
- Boats only: `InteractionTargetActorClasses` = every boat class. Blocker: `Attachment` is in every boat row's
  `NotSupportedPartTypes`; it must come out.

## 2. Shop
- Item `Attachment_BT_NetCrane` (18,000, 450 kg) in our table `Items_BoaterTown` (adopted by the framework).
- Sold at the Biker 02 seller through the framework's merged `ItemSellers_Jeju_World.json`. We never ship that file.

## 3. Plugin (`mt_loader/plugins/fishing.hpp`; out_fish only)
- Net out at trawl speed (3-15 km/h, >= 6 m of water): the net fills (one sack in 300 s, hotspots x2); the catch is
  tallied per region (Coastal < 60 m, Reef in ini circles, Deep >= 60 m); the sack is the majority region.
- Net in: the net winds into one sack at the hook, the crane folds with the sack hanging. "Drop cargo" (>= 25% full),
  in whatever pose the crane is in: the sack is RELEASED from the hook. ONE cargo actor of the row (`Net_CargoKey`,
  `Net_Weight` 150 + 450 x fill kg) spawns where the hanging sack was, with physics on (`Net_bEnableSimulation` +
  `OnRep_EnableSimulation`, the treasure items' way), and falls wherever it is: deck, cargo bed or sea. No automation,
  no placement (user, 20 Dec 2026): handling it is the player's job. (The showreels v4/v5 still show the old lowering
  onto the deck; the next showreel shows the release.)
- The net in the water (v5, the Snodo bus's idea: one jointed mesh posed every frame, there its bellows via a
  PoseableMeshComponent + SetBoneTransformByName): `SK_BT_TrawlNet`, a skinned net with bones H0..H12 (headline, floats
  skinned to them), F0..F12 (footrope + weights), D0/D1 (doors), W0 (warp tops at the hook block; each warp skinned
  W0 -> its door), C0..C3 (cod end). On landing the edge spreads into a 7.2 m arc: H bones on `sea::surface`, F bones
  2.3 m under them; the cod end sags with the fill. Added at runtime to the crane actor (AddComponentByClass), draw
  distances cleared and VisibilityBasedAnimTickOption = always (the bus plugin's lessons). Without the asset the plugin
  falls back to a static net mesh + float actors + stretched wire actors.
  The skinned asset is still to be authored (Blender armature from `fish_models.net_grid` + rig, weights per bone).
- Drag: forward drag x (1 + per deployed crane 0.35 + 0.80 x fill), max x3. Several cranes: up to 3, the i-th 0.85^i.
- Hooks (4 lines, `fish_hook.py`): forward decl of `fishing::dragScale`, `fwdDrag *= fishing::dragScale(v);`,
  `#include "fishing.hpp"`, `fishing::tick();`.

## 4. Economy (`fish_config.py chain`)
One sack = one load: FreshFish 1,500 + 260/km, FreshFishReef 2,000 + 300/km, FreshFishDeep 2,600 + 340/km. Ten fishing
docks turn a sack into 20 / 25 / 30 LiveFish_01; buyers on Jeju (Hallim market), Arini and in Mangalia; the North Oil Rig
runs on live fish (or a sack) + fuel for 40-50k crude per 30 s. Storage x10 at runtime.

## 5. Probe list (in game, one change per launch)
1. Does a boat accept the attachment once `Attachment` is out of NotSupportedPartTypes; are non-boats refused
   (InteractionTargetActorClasses)?
2. The two ToggleLight entries: each flips Net_bLightOn once; the log shows "pressed while ..." and the state change.
3. Boom pitch sign (`PitchSign`), the Slew yaw direction.
4. A plugin-spawned cargo with `Net_CargoKey` written and physics switched on: falls, can be picked up/loaded by
   the player, is paid at a dock (and a sack dropped in the sea: floats or sinks?).
5. The Biker 02 seller for a player without Boater Town (the framework lists a row that doesn't exist there).
6. Factory fit on the fisher (`Parts[Attachment0]=DefaultAttachment` + PartValues) spawns the crane on purchase.
7. The PoseableMesh net: bones posed in world space follow the waves; it never culls; cost per frame (26 bones).

## 6. Build chain (what is staged, how to redo it)
1. `blender -b --python dc_work/fishing/fish_export.py -- dc_work/fishing/fbx_game` + `python dc_work/fishing/mask.py
   dc_work/fishing/fbx_game/T_BT_NetMask.png` -> FBX (vertex colours, UVs; SK_BT_TrawlNet with 34 bones).
2. `python dc_work/editor/ue_worker.py -f dc_work/fishing/w_import_fish.py` -> /Game/DC/BoaterTown/Fishing (M_BT_VC,
   M_BT_Net masked two-sided, T_BT_NetMask, 13 static meshes, SK_BT_TrawlNet + skeleton).
3. `MSYS_NO_PATHCONV=1 python dc_work/editor/cook_dirs.py /Game/DC/BoaterTown/Fishing` (scratch -OutputDir, into the
   editor's cooked output; 18 packages, 0 shader errors).
4. `MSYS_NO_PATHCONV=1 python dc_work/fishing/fish_bp.py dc_work/fishing/stage/Content` (BP_BT_NetCrane from vanilla
   LED_Strip_1m, BP_BT_FishSack_* from vanilla MilitarySupplyBox_Empty) and `python dc_work/fishing/fish_items.py
   D:/MTLiveMap/dc_work/fishing/stage/Content` (Items_BoaterTown; never ItemSellers).
5. `python dc_work/fishing/fish_stage.py` -> BoaterTown_P (23 packages, checked). build_boats.sh's restage wipes
   BoaterTown_P/DC and /DataAsset: it must run `python -X utf8 dc_work/fishing/fish_stage.py` after its restage.
6. `python dc_work/fishing/fish_config.py` (catch rows -> BP_BT_FishSack_*; docks, buyers, rig) -> needs an island build
   (clone_bp_actors writes the cargo rows and DP classes).

## 7. Factory fit (the ambulance mechanism: an attachment in an Attachment slot, not a utility part)
Part row key `DefaultAttachment` (vanilla VehicleParts). Per vehicle row:
- `edit-row-map --row <row> --field Parts --set "EMTVehiclePartSlot::Attachment0=DefaultAttachment"`
- `set-row-partvalues --row <row> --slot EMTVehiclePartSlot::Attachment0 --int64s 0,8 --strings Attachment_BT_NetCrane
  --vectors "<x>:<y>:<z>;0:0:0"` (vehicle-space cm, then rotation; Int64Values 0,8 copied from the ambulances)
- C0703_FishingBoat: `-305:-50:98.2` (the divider top, 0.5 m to port)
- C0712_Trawler: `-1728:0:170.2` (its NetMount point; the Utility0 slot is not needed for the crane)

## 8. v6 plugin (21 Dec 2026, after deploy AA: late presses, 9 fps, wrong positions)
- State clock: real time (`now_s`), not a sum of `dt` (clamped to 0.05 s a tick, it ran ~7x slow at 9 fps: deploy took
  40 s instead of 5.6, the haul 28 s instead of 4, log 2026-12-21_11-30).
- Cost: the skinned net is not used (32 bones set every tick, ~7 engine calls each, plus every crane's hook re-hung every
  tick on every boat). Now: one static net actor (SM_BT_TrawlNet) ATTACHED to the crane, floats one instanced component,
  warps two components, the catch a growing sack in the cod end; updates at 5 Hz while fishing, 20 Hz only while the crane
  moves, nothing at home. The plugin logs its own cost every 15 s while a net is active ("fishing: cost ... ms a tick").
- Positions: worked out in crane space and applied as relative transforms of children of the crane (no lag behind a
  moving boat); the hook point is read off S3's real transform (not the forward kinematics + PitchSign guess).
  `python dc_work/fishing/sim_plugin.py` replays the state machine and the positions for both mounts and asserts them.

## 9. Deploy AB fixes (21 Dec 2026)

- **Phantom presses.** The crane's switch is an MTLightControl, so boats.cpp `lightsWithEngine` (ToggleLightComponents on
  engine start/stop) and the game's seat entry flip it too. Log 13:15:50 "engine off, lights off" was followed at 13:15:51
  by "pressed while home", and 13:16:19 "engine on" came with "pressed while fishing" (the self-retract). fishing.hpp now
  ignores a flip within 1.5 s of the boat's engine (`ignitionWas`) or driver changing, and logs it as not a press.
- **Net missing.** `meshActor` set the mobility to 0 = Static; a static actor does not follow its parent, so the net and
  its floats stayed where they spawned. Now 2 = Movable. Also T_BT_NetMask has no mips (at a distance the thin twine averaged
  under the clip and vanished) and M_BT_Net clips at 0.3. A log line says how far the net is from where it should be.
- **Floats** ease toward their wave (tau 0.8 s) and stay within 60 cm of the headline (raw 5 Hz heights jumped ~1 m).
- **Trawler without a crane:** the two save-loaded trawlers never had an attachment to find; the crane appeared on the
  garage respawn (new actor). The factory fit reaches new vehicles only (as with any row Parts), not the plugin's doing.

## 10. Deploy AC fixes (21 Dec 2026, v7)

- **Net invisible:** `meshActor` set the mesh BEFORE making the actor Movable; a Static component refuses SetStaticMesh at
  run time, so the net actor carried no mesh at all (the floats/warps are added components and showed). Order swapped.
  Net mask: thicker twine (mask mean 0.22), 30 cm meshes (cube UV 0.6), mips back on, clip 0.18.
- **Warps under the hull:** compRelXf pitch had a stray -90 deg; the wire mesh runs along its -Z, so P = atan2(horiz, -dz).
- **Net direction:** the arm now slews to the BOAT's stern (`sternSlew`: the boat's forward in crane space) and the net
  actor takes the same yaw, so the net streams astern, mouth toward the boat, whatever way the crane was placed.
- **Floats** stay on the headrope (waves move them +-15 cm only); the warps hang from the hook's throat (kThroat 115 cm).
- **Hook block:** new SM_BT_NetHook, 0.82 m: swivel eye, swivel, round-cheek snatch block, sheave + pin, forged hook + latch.
- **Presses:** ONE interaction entry "Fishing net: out / in / release catch" (two entries opened a choice list on the first
  press and both flipped the same switch, so "Drop cargo" while fishing hauled the net in). Every press is told on screen
  through the game's system message (notice()).
- Check: `sim_plugin.py` ports netUpdate/hangHook/warps through UE's FRotationMatrix and asserts warp ends = hook throat /
  doors, net astern of the stern, centred on the hook, floats on the headline, for crane yaw 0/90/180;
  `render_ac.py` renders the trawler with exactly those transforms (render_ac/sheet_ac.jpg).
- Existing boats: the plugin cannot add an attachment. `ServerSetVehicleParts(Vehicle, Parts, Tag)` on the player
  controller is the only lead (untried). Owners buy the crane at Biker 02 and place it, or buy/spawn a new boat.

## 11. Deploy AD (21 Dec 2026, v8): the towed net

- **Why no net, ever:** meshActor looked up SetStaticMesh/SetCollisionEnabled on StaticMeshActor (they are component
  functions): null, so the net actor never had a mesh. Now on its StaticMeshComponent.
- **Floats without material:** an ISM needs `bUsedWithInstancedStaticMeshes` on its material; set on every fishing material.
- **Self-retract:** log 15:27:39 "pressed while fishing", 15:27:40 "seat probe: driving" -- the game's seat entry flipped
  the switch a second BEFORE the driver change showed. A flip now waits 0.8 s, cancelled by an engine/driver change; two
  flips inside that window are one press.
- **Towed body:** `towUpdate`/`towStep` -- headline middle with a velocity, pulled by a rope (stiffness 8/s, pulls only) from
  the shackle in the hook's throat, quadratic + linear water drag, held to the sea by the floats (7/s), facing its tow point;
  the winch pays the rope out (deploy) and reels it in (haul). The hook block swings toward the net with the tension.
  `tow_sim.py`: straight tow at the rope's length, 3-4.7 m out of line in a 30 m turn, hook swing up to 30 deg.
- **Materials:** M_BT_PaintedSteel (vertex colour paint, chipped to steel by the rust map), M_BT_Galvanised (pins, rods,
  straps), M_BT_Rope (manila, strands; also the whip line and warps); StarterContent metal maps copied into the folder.
  Footrope/headrope/bridles are rope; the otter boards painted. The hook block has a towing shackle the warps hang from.
- **Existing boats:** `fitExisting` puts the crane in the first free attachment slot of a FactoryFit-class boat the local
  player owns, once per vehicle id, through MotorTownPlayerController.ServerSetVehicleParts (the slot_fit.cpp route).
- **Boats only:** Items_BoaterTown's InteractionTargetActorClasses lists the boat classes only (every vanilla attachment
  row lists MTVehicle, so this is the field the game filters on); not verified in game.

## 12. Crane clearance gate (21 Dec 2026)

- **What flickered:** each section's end pin and the next section's heel eye were coaxial solids of nearly the same radius
  (S1 pin 88 mm vs S2 eye 87 mm) ending in the SAME plane, and the base/slew/tip pieces met face to face. Now every eye is
  BORED (Part.tube) for its pin with 8 mm clearance, pins carry a cap 8 mm off the eye, the boxes start clear of the bores,
  rams and hoses stand 8/6 mm off the boxes on welded lugs/clamps, joined pieces sink into each other instead of touching,
  and the hook's eye, bend, shackle and the net's headrope are single sweeps (no faceted joints sharing planes).
- **The gate:** `blender -b --python dc_work/fishing/crane_check.py` -- coplanar overlap inside every part (crane, hook, net,
  bag, float), and for every pair of crane parts not joined by design (S3/whip line, whip line/hook) no interpenetration and
  >= 5 mm, over 507 poses: deploying, fishing with the hook swinging (tow_sim.py tilts), retracting, folding from anywhere,
  a full slew sweep. Pass writes `crane_check.ok` (sha1 of fish_models.py). Closest now: 8 mm (pins in bores).
- **Materials gate:** `w_mat_check.py` (ue_worker) -> `mat_deps.json`: no empty slot, and every package the meshes'
  materials need. `fish_stage.py check` refuses unless crane_check.ok matches fish_models.py AND every one of those
  packages is staged (BoaterTown_P or Arini_P).
- Chain after a geometry change: fish_models -> crane_check.py -> fish_export.py -> w_import_fish.py (re-applies the
  crane materials) -> w_mat_check.py -> cook_dirs.py -> fish_stage.py.

## 13. Deploy AE round (21 Dec 2026, v9)

- **Net size by the boat** (one item): `NetSize = Class:size;...` in fishing.ini (default `Boat_Trawler_Kd1_C:4`), else the
  mouth (3.8 m at x1) is twice the row's hull beam, 1..4: fishing boat x1.66 (6.3 m mouth), trawler x4 (15.2 m mouth, 4x
  the old net in width and height). Rope x size (trawler 40 m), bundle depth x size, catch rate x size, drag x size per net
  (stacking), tow force x size^2.
- **Factory mounts** (centreline, forward as far as the arm still clears the stern): fishing boat (-78, 0, 17.4) on its
  cargo deck (COM +20), trawler (-1633, 0, 170.2). The plugin's FactoryFit uses these; the vehicle rows (vehicles_boats.json,
  another agent's) need the same PartValues vectors. Cranes already fitted keep their old place.
- **Physics:** the rope tension pulls the boat at the shackle (AddForceAtLocation: kNetMass 120 kg x size^2 x (1 + 2 fill)
  x tension, capped at 25% of the boat's weight) and the crane's weight (CraneMass 450 kg) presses at its base; authority only.
- **Sequence:** unfold with the bundle (the BP's Bag, scaled by size) on the hook -> lowered straight down to kBundleDepth x
  size under the surface (3 s) -> opens (5 s: rope paid out, floats rise, the net spreads astern) -> tow -> haul: closes back
  into the bundle (5 s, from however far it was open) -> reeled up to the hook (3 s) -> the crane folds. Everything moving
  updates every frame (no 20/5 Hz stepping); floats ride every frame while the net is open.
- **Hook:** the latch is gone; the towing ring is linked through the throat with 5 mm clearance (crane_check checks the hook
  body and the ring as two parts); the warps start at the ring's bottom (kShackle 122.5).
- **Release:** the sack comes from the game's own cargo spawner (MilitarySupplyBoxEmptySpawner_01, CargoKey = the row,
  bSetTargetDeliveryPoint) like the seabed treasures, so it gets a destination (a dock demanding the row) and a delivery id;
  weight 600 kg x size^2 x fill (min 40 kg), written with OnRep_Weight. Log: "the ... sack is out: ... destination ...".
- Checks: `tow_sim.py trawler|fisher` (sequence order, bundle under water before it opens, rope length, turn swing, floats,
  force), `crane_check.py` (26 pairs incl. hook/ring, 507 poses), `sim_plugin.py`.

## 14. AF feedback (21 Dec 2026)

- **Rope/net drawn only from some angles:** warps (a 1 m rope stretched up to 40 m), the scaled net, floats, whip line,
  hook and bundle now get SetBoundsScale (4/3/4/4/2/2) so frustum/occlusion tests on their tight boxes no longer drop them;
  floats update every frame (they were still at 10 Hz).
- **Swivel:** the towing ring is bigger (R 75 mm) and a swivel hangs from it: a link round the ring's bottom bar (7 mm
  clear), a delta plate and two eyes 11 cm apart; each warp starts at its eye (kShackle 136.9 = the eyes' depth,
  kWarpSide 5.5 cm along the hook's right axis), read off the hook as drawn that frame, so warps and hook never disagree.
  crane_check checks hook / ring / swivel as three parts (Hook-Ring 5 mm, Ring-Swivel 7, Hook-Swivel 28).
- **Fresh trawlers:** the net size comes from the class name (`NetSize`, `Boat_Trawler_Kd1_C:4`), so a newly bought trawler
  gets the x4 net; its crane comes from the vehicle row's factory fit (the plugin's fit only runs for boats without one).

## 15. AG feedback (21 Dec 2026): the water, the clicks, the unfolding

- **Net only up close = the sea hiding it, not culling.** The AG build already had the enlarged bounds; the log puts the net
  exactly on its body point (0 cm) and the warps, which are mostly above the water, showed from every side. The net was
  under the drawn sea: its top dived from +24 cm at the mouth to -2.5 m at the cod end (x4: -10 m). The netting's top now
  stays 6 cm under the headline the whole length (`fish_models.NET_TOP`), the belly hangs below, footrope at the mouth's
  bottom; floats and headrope ride the surface.
- **Clicks:** the log shows no flip dropped by the 0.8 s filter (no "flipped by the boat's lights" / "second flip" lines),
  so the missed clicks never reached the switch: only the small base plate took the interaction trace. Slew and the three
  arm sections now carry box collision on the same QueryOnly template, so the whole crane can be clicked.
- **Unfolding (user's spec):** unfold with the bundle on the hook -> lowered under the surface -> the net appears as a
  COMPRESSED net (about the bundle's size) and unfolds along its axes (length, then height, then width; `morphScale`)
  only while the boat moves ahead > 0.7 m/s (`kOpenSpeed`; at a standstill it waits and says "drive ahead"); haul: folds
  back the same way into the bundle, reeled up, the crane folds. The net mesh is the only non-uniformly scaled actor; floats,
  warps and the catch ride an unscaled rig actor at the same point (a rotated child under a non-uniform parent distorts).
- tow_sim asserts no unfolding at a standstill; render_ad/trawler_unfold_v10.mp4 shows the sequence.

## 16. v11 review (21 Dec 2026): warps on the boards, a trawler-size crane, the gradual unfold

- **Warps on the otter boards:** the warp end was `kDoor x scale x open` while the board in the morphing mesh is
  `kDoor x scale`, so mid-unfold the rope ended off the board. It now ends on the board exactly, every frame (and slides
  from the bundle's ring to the board over the first quarter, while the bundle still shows).
- **Gradual unfold:** over open 0..0.25 the compressed net grows out of the bundle (15 % -> 100 % of its compressed size,
  `morphScale`) while the bundle shrinks away (`bundleScale`), then the net opens along its axes as before. Both meshes show
  during the blend; nothing snaps.
- **Trawler crane x2.5:** `CraneScale = Class:scale` (default `Boat_Trawler_Kd1_C:2.5`) puts the scale on the attachment actor
  itself (re-asserted every scan), so the factory crane and a bought one both get it; every crane distance in fishing.hpp
  already scales with the actor. The crane's weight force scales with s^2. A player-chosen attachment scale is overridden on
  boats in the table. The bundle's world scale is the net size, never the crane's.
- **Trawler mount moved forward** to (-1250, 0, 165.9) (vehicles_boats.json part_values and the plugin's FactoryFit): the
  x2.5 arm still puts the hook 3.8 m past the stern, and the base sits on clear deck 1.2 m aft of the hold coaming.
  `CC_BOAT=trawler crane_check.py` checks the scaled crane + the x4 bundle against every trawler mesh (deck, hold, hatch lid,
  gangways, stair lid, mast, radar...) over the cycle: closest 208 mm; it writes crane_check_trawler.ok, which fish_stage
  now requires too. The trawling arm's slew sweep covers +-45 deg (it always points astern).

## 17. AH round (21 Dec 2026 night): icon, keep-across-respawn, the distance cull, the load gauge

- **Distance cull, the real cause (proven):** `cull_check.py` decodes vanilla Jeju_World's `CullDistanceVolume_0` (size ->
  cull pairs 10->10 m ... 50000->4 km). UE applies it at actor construction to Static, visible primitives; a plugin-spawned
  StaticMeshActor's component is Static with EMPTY bounds before SetStaticMesh, so it lands in the size-0 bucket: culled at
  10 m-ish, and the later Movable switch never re-evaluates it. Fix: `meshActor` calls `SetCullDistance(0)` after the mesh is
  set and logs `fishing: <name>: draw distance was N cm (cull volume at spawn), now 0 (never culled)` (3 times) -- that
  line in the plugin log is the in-game proof. Warps are Movable added components (no volume cull); they were sub-pixel at
  range, so they now thicken with camera distance (radius max(2.2 cm, d / 1600)).
- **Keep across respawn:** the game recreates a boat's attachments (cold state) once the player is far, with the crane folded
  and the switch reset; the plugin took that for a fold and the next click acted twice. Cranes now keep their state per
  (vehicle id, attachment slot) in `keep`: a recreated crane comes back FISHING (straight to the trawl pose, net open) with
  its catch, so one click always hauls. Orphaned net/sack actors of the vanished crane are removed.
- **The load gauge (user: one needle, no numbers, no text):** a dial on the column's port side, faces fore and aft (both
  sides), green to 70 %, amber to 90 %, red to full; `SM_BT_GaugeNeedle` = BP component `Gauge` (Base, 0,-31,75), roll
  -135 (empty) .. +135 (full), eased 120 deg/s. The host writes fill to the crane's `Net_LightColor` alpha as 10 + fill
  every 5 s (or on a 2 % change); clients read it. The on-screen net notices stay until the gauge is verified in game.
  Stills: render_gauge.py. crane_check sweeps the needle over its range (Base-Gauge closest 20 mm).
- **Item icon:** `icon_netcrane.py` draws `T_BT_NetCraneIcon` (512 x 512, flat vanilla item-icon style; w_icon.py imports it as
  vanilla: DXT5, no mips, UI group); fish_items.py sets `IconTexture` to it.
- **Prices:** COST stays 18000 in fish_items.py; no user change to the crane's price was found in any file.

## 18. AM: every party member can work the crane (21 Dec 2026 night, untested in game)

Live test with a party member: only the owner (also the listen host) could press. From the 0.7.20 binary: the crane is
a non-replicated child actor (parent Actor, like the vanilla LED strip), spawned on every machine by the boat's
`MTVehicleAttachmentPartComponent`. The interaction handler sends `Server_ToggleLight(<the crane actor's MTLightControl>)`;
from a client that object cannot be resolved on the server, which then does nothing. The part component's own
`LightControl` is boat-owned and replicated; the server lets anyone toggle it who may drive the boat (party/everyone per
DriveAllowedPlayers) within 30 m of the boat's origin. fishing.hpp `hookToggle` detours the RPC stub (exe+0x53cb2d0,
bytes checked) and sends every press on a crane's switch for its boat-side switch too; a flip of either switch (or both
in one tick) is one press, so clients' nets now follow presses as well, and the gauge colour rides the replicated switch.
Log lines to look for: `crane presses also go to the boat's attachment switch` at start, `net crane press also sent for
the boat's own attachment switch` on a press. Limit: the server's 30 m reach is measured to the BOAT's origin.

## 19. AN: one state machine, the authority's; the sack where it hangs (22 Dec 2026, untested in game)

MP test (21:59 build): host and client each ran the whole net state machine from their OWN copy of the crane's switch
(the attachment actor is not replicated, so each machine's switch flips separately -- presses, engine/driver light
switching), so players saw different nets. Now only the authority (listen host / server) counts presses and changes
state; it publishes state + catch in the boat-side switch's replicated `Net_LightColor` alpha (16 + 2*state + fill;
RGB untouched). A client never counts a press or makes a transition: it enters each published state as it arrives
(net hidden/rebuilt, fold start, sack dropped, mid-trawl pose for a late joiner) and animates inside it locally; its
catch and gauge read the published fill. Presses from any player reach the authority through the boat-side switch (AM).

The "missing catch": the cargo-spawner route never produced a sack in any session (here 23:37:24, and the swallow's
treasures), and its 8 s fallback spawned the 9.6 t sack where the boat HAD been -- in open water, where it sank. The
sack is now spawned at once at the hook (folded over the deck when holding the catch), with its weight set. It has no
delivery destination (it never had one in practice).

Needs the plugin on the host/server: a dedicated server still running the 16 Nov plugin publishes nothing, so clients'
cranes stay home there.

## 20. AO: sacks get a destination again; trawler mount back at -1633; sacks land in the hold (22 Dec 2026, untested)

- **Why the cargo spawner never made a sack:** its `Configs` are `FMTCargoSpawnerCargoConfig {CargoKey FName,
  SpawnCooltimeSecondsMin, SpawnCooltimeSecondsMax}` (usmap: 3 props, 16 bytes). The plugin wrote CargoKey at +4 and the
  cooldowns at +20/+24 (another struct's layout), so the donor's key index stayed and its NUMBER became our row's index:
  a row name that does not exist. The offsets now come from the struct at run time (logged: `cargo spawner config`), the
  list is cut to that one entry, cooldown 0.1-0.2 s. The cargo then carries the spawner's destination/sender/delivery id
  (logged: `sack is out ... destination X`). Fallback after 4 s: a plain sack at the drop point. swallow.hpp has the same
  wrong offsets (Treasure spawners, "made nothing in 8 s").
- **Trawler mount back at (-1633, 0, 170.2)** (user), crane x2.5 kept: vehicles_boats.json part_values, fishing.hpp
  FactoryFit default, tow_sim/sim_plugin/crane_check. Checks at -1633: crane_check trawler OK (505 poses), the trawler
  agent's lid_check (scratch copy, mount changed) closest crane-to-stair-lid 2.80 m over its 0-90 deg swing. Trawlers
  fitted at -1250 by an earlier build keep that place (the part values are saved with the boat).
- **Drop point:** `[Fishing] DropPoint = Class:x,y,z` (vehicle cm); default `Boat_Trawler_Kd1_C:-372,0,-140`, inside the
  hold's cargo space (Box, floor z -215), so the sack lands on the hold floor and the hold's bFixCargo takes it, whatever
  the crane's pose. Other boats: under the hook. The sack moves with the deck's velocity there (v + w x r) when it appears.

## 21. AP: three nets at the vendor, an instrument gauge, size never flips, presses only (22 Dec 2026, untested)

- **Items** (Biker_Female_01 sells all three, fish_items.py ITEMS): `Attachment_BT_NetCrane` Fishing Net Crane 18,000
  (every boat), `Attachment_BT_NetCraneBig` Big Trawler Net Crane 140,000 (trawler, ships, ferry, yacht, tug; scale 2.5
  fixed, net x4), `Attachment_BT_RollNet` Roll Net 35,000 (fishing boat, tender, speedboat, tug). BPs from fish_bp.py
  KINDS; icons icon_netcrane.py crane|big|roll -> w_icon.py. The trawler's factory fit is the big crane (vehicles_boats
  part_values and FactoryFit `Class:x,y,z:Item`).
- **Roll Net:** SM_BT_RollNetDrum (skid, stands, drum, flanges, motor, fairlead roller, gauge on a post) + the wound net
  SM_BT_RollNetWrap (BP "Bag", hidden while the net is out). The plugin's hook point is the roller (kRollOut 0,80,100,
  drum frame, +Y = the side it pays out over), no arm moves; the tow force acts there, so the pull is to that side and the
  drum's weight lists the boat a little. A released sack goes inboard of the drum (kRollDrop) unless the boat has a
  DropPoint. roll_check.py: drum vs wrap 10 mm, vs needle >= 6 mm.
- **Gauge:** backplate, backlit face (M_BT_Glow: vertex colour, emissive x3) 2.4 cm inside a bezel, green/amber/red arc,
  ticks every 5 % (long at quarters), black needle with a glowing tip and a hub; gauge_angle(fill) = -135 + 270 fill is
  the one law for the scale and the plugin. Stills: render_gauge.py.
- **Size never flips:** the crane scale (big crane by class, old trawler CraneScale kept for small cranes already fitted
  there) is put on every crane actor every tick, so a re-created attachment is at most one frame at x1.
- **Presses only:** Server_ToggleLight_Implementation (exe+0x5700f60) is detoured; a press is a call the game accepts for a
  crane's switch. Light flips alone (engine/driver light switching, re-created attachments) change nothing. Every state
  is kept across a crane re-creation or the boat dropping out of the list (out -> fishing, in -> holding/home).
- **Fishing boat crane back at (-305, -50, 98.2)** (user); its sack goes into its cargo box (DropPoint -117,0,60).

## 22. The control list (23 Dec 2026, Slide's mechanism; untested in game)

- **Why:** log 2026-12-23_18-50: dozens of "net out" clicks on the attachment, not one `a press reached the server` line
  (both hooks were installed). The attachment's ToggleLight never reached Server_ToggleLight at all in 0.7.21.
- **Slide's truck crane** (SlideZone_Attachments_P: BP_TruckCrane.EnsureWatcher, BPC_CR_Rig, BPC_CR_Seat): on the server it
  AddComponentByClass'es onto the VEHICLE four MTVehicleDoorComponents (DoorType 8; slew/boom/jib rotate about Y with
  DoorMaxAngleDegree/DoorAngleSpeed, ext slides: DoorMoveType 1, SlidingVector X, SlidingMaxDistance 300, SlidingSpeed 45),
  a panel mesh, an MTInteractable ("Crane Controls", type 4), an MTSeatComponent (index 26, SeatType 5 ControlPanel,
  position 8, exit 4) and an MTWinchComponent (Net_WinchPartSlot 199, Net_WinchPartKey Winch_Tow_03), each
  SetIsReplicated(true), the doors attached with socket names CR_slew/CR_boom/CR_jib/CR_ext. Every machine finds the doors by
  AttachSocketName (replicated), writes their door settings locally (not replicated) and builds a local seat's Controls:
  MTControlPanelControl {ControlType Door (3), ComponentName = the door's object name, DoorControl +-1, KeyMapping 1..6} plus
  InteractionByActor Crane0_In/Out (51/52) for the winch. His meshes ride on the doors.
- **Ours (fishing.hpp levers):** four invisible sliding doors per crane on the boat, attached to the DRIVER seat (socket
  `BTNET<slot>_A|L|E|D`), 2 cm in 0.02 s (a click or a hold throws them); every machine appends 8 controls per crane to its
  copy of the driver seat's Controls (KeyMapping 0: click; A/D/W/S are the driver's): Net crane extend/retract, Net deploy
  (all steps) / recover (all steps), Net lower / reel in, Net expand / release catch, Net close. Every machine poses the arm
  and the towed net from the four replicated door states (arm over DeploySeconds; bundle down/up over LowerSeconds /
  ReelSeconds; open over OpenSeconds only while moving ahead, closed over CloseSeconds); the authority keeps the catch and
  releases the sack when "expand" is thrown with the net back on the hook. The attachment's ToggleLight entry is only a
  label now ("controls are in the boat's control list"); the Server_ToggleLight hooks are gone.
- **Log lines:** `crane levers ready`, `crane lever BTNET0_A added to ...`, `...'s driver seat DriverSeat: N control(s) of its own
  + 8 for 1 net crane(s)`, `crane ... home -> retracting (levers arm 1 ...)`.
- **Gauge:** the face is M_BT_GaugeFace (flat white, not emissive); M_BT_Glow (arcs, needle tip) lost its emissive.
- **Shop previews:** each item has its own StaticMesh (`preview_meshes.py` -> `w_import_previews.py`): SM_BT_NetCranePreview,
  SM_BT_NetCraneBigPreview (red-orange, x1.6 bundle), SM_BT_RollNetPreview, at StaticMeshScale 0.3 / 0.3 / 0.6.

## 23. The deck control panel (23 Dec 2026 b, after log 20:59; untested in game)

- **Why:** the 20:59 log had the 8 controls in the driver seat's Controls, yet Tab showed nothing: the game draws a control
  list only for a `SeatType ControlPanel` seat, and from that seat's `ControlPanel` object (an `MTControlPanel`), not from
  its Controls array.
- **Slide's setup, copied** (BP_TruckCrane.EnsureWatcher/AddRig, BPC_CR_Rig, BPC_CR_Seat; vanilla GolimaRotator's
  ControlPanel_L -> CraneInteraction_L -> CraneControlPanelSeat_L is the same tree): authority adds to the VEHICLE, replicated:
  panel mesh (`/Game/Cars/Models/Brutus/Wrecker_Control_L`, profile Interaction, tag InteractDeep, socket `BTPANEL_P`) ->
  `MTInteractableComponent` (`BTPANEL_U`, InteractionParams [EnterVehicleChildSeat (4), "Deck Controls"]) -> `MTSeatComponent`
  (`BTPANEL_S`, SeatIndex 40, ControlPanel 5, Standing_FrontGrip 8, exit LastLocation 4, camera 900). Every machine finds them by
  AttachSocketName and writes what does not replicate. The list: each machine adds a LOCAL seat (not replicated) with the
  Controls set before `FinishAddComponent` (BeginPlay builds its ControlPanel, Slide's BPC_CR_Seat trick) and copies that
  ControlPanel into the replicated seat; if none was built, `GameplayStatics.SpawnObject(MTControlPanel)` filled by hand.
- **Shared with the anchor:** `panelWant(veh, auth)` / `panelSet(veh, owner, entries, auth)`; the list is every owner's
  entries ("crane" 8 per crane, "anchor" 2). The panel goes when no owner has entries. Crane levers BTNET<slot>_* and the
  anchor lever BTANC_A are attached to the panel at its box.
- **Placement:** operator beside the first net crane (+Y side, 45 x scale + 70 cm out; roll net: 160 cm inboard), facing it,
  feet on the deck traced under that spot; no crane: 110 cm to starboard of the helm. GolimaRotator's offsets: operator 62 cm
  in front of the box, box centre 159 cm over his feet. `[Fishing] Panel = Class:x,y,z` (vehicle cm, feet) overrides.
  A panel made near the helm (anchor first) stays there when a crane is fitted later.
- **Log lines:** `deck control panel ready`, `deck control panel added to ...: operator at ...`, `...'s deck control panel: N
  control(s), control list the game built it | made by hand (SpawnObject) | MISSING`.
- **Gauge:** M_BT_Glow still had its old x3 emissive input wired (delete_all_material_expressions left it; the saved asset
  still held EmissiveColor). Glow and GaugeFace now drive emissive with an explicit black constant, asserted in the worker.
- **Shop previews:** the shop shows the ATTACHMENT ACTOR (AttachmentPartActorClass), not the row's StaticMesh: the 20:07 pak
  had the distinct preview meshes and the shop still showed the same model. The big crane now has red-orange copies of
  its arm (`SM_BT_NetCrane*Big`, `M_BT_PaintedSteelBig`), in the world too. Also fixed: fish_bp.py wrote the package path
  `/Game/DC/BoaterTown/Fishing/BP_BT_NetCrane` into all three BPs.

## 24. On-screen deck controls, the big crane's own arm (23 Dec 2026 c; untested in game)

- **The deck control panel is gone** (user: "this stupid controller ... no seats available on ALL the ships"). Nothing is
  added to a boat unless the player fitted the attachment that needs it. Levers (BTNET*, BTANC_A, BTAIR_A) hang on the boat's
  root at the helm (`boats.ini [DeckPanel] LeverAt=attachment` puts them at the attachment).
- **deck_ui.hpp** draws the list on the HUD canvas (AHUD.ReceiveDrawHUD watched; sub_dash's canvas helpers). Opens: a press
  on one of our attachments (Server_ToggleLight watched and swallowed) -> that attachment's controls; K at an attachment
  (within 8 m) -> its controls; K anywhere aboard with a Deck Control Unit fitted -> everything. 1-9 or a click runs a row:
  ServerSetDoorControl from the local player controller; 1.2 s later the lever is checked (authority: set directly if the
  game refused, logged; client: told on screen).
- **The big crane** has its own meshes (`crane_big.py`: wider sections in planes 0 / 0.22 / 0.40, stiffener bands, twin rams,
  gusseted pedestal, gauge at y -42) and its BP's Base is x2.5, so the shop shows it big. fishing.hpp `geoOf` takes the Base
  scale into the crane frame and keeps the actor at x1 (an old BP, Base x1, still gets actor x2.5). Item scale (1, 1).
  Gates: `CC_BIG=1` crane_check (+ `CC_BOAT=trawler`) -> crane_check_big[_trawler].ok, required by fish_stage.py.
- **No glow anywhere:** `w_import_deck.py` asserts no slot of any Fishing/DeckGear mesh (sacks aside) ends on an emissive
  material, and puts the printed gauge materials on every Glow* slot.


## 25. Crane visuals and the shop split (24 Dec 2026; untested in game)

- **Rams across the joints.** Each section used to carry its own ram (barrel + galvanised rod on two lugs of the SAME
  box), so nothing bridged a knuckle: the user saw "rods missing, extended aluminium parts". Removed from fish_models
  `_section` and crane_big `section`. fishing.hpp `ramsUpdate` draws one ram per joint (slew->S1, S1->S2, S2->S3) from
  SM_BT_WireRope cylinders (barrel M_BT_PaintedSteel[Big], rod + two lug pins M_BT_Galvanised), each in the free plane
  beside the two boxes it joins. The barrel shortens when the joint folds tight (the range is 20..141 cm). Anchors:
  `kRam` in fishing.hpp = `ram_check.py` (asserts the gaps, lugs on the box faces, hinge clearance at fold and trawl;
  joint 2 passes its pin once mid-sweep). Redrawn only when armK/psi change (attached to the crane, they ride the boat).
- **The rope:** a CableComponent (`addCable`: deferred add, NumSegments 16 / width 4 cm x crane scale set BEFORE
  FinishAddComponent; vanilla M_Rope2) from the tip to the net's point (the bundle's ring, then the headline's middle),
  hidden at home. anchor.hpp's cable now goes through the same helper (it wrote NumSegments after registration).
- **Ship-relative depth:** the bundle's rope length is fixed when the net first goes over (shackle to the sea there +
  BundleDepth x size) and kept (`rLowFix`); it hangs along the crane's own down axis (the ship's tilt), and the hook block's
  rest direction is the crane's down, not world-plumb.
- **The net's end:** one more floats instance, a 1.8x cod-end buoy on the surface over the tail (x -7 m x the length
  scale), so the length -- and it growing as the net opens -- shows above water. The catch sack sits IN the cod end now
  (it hung 2 m under the net) and swells 0.25 -> 1.2 with the fill.
- **Shops:** dive shops (DiveShop_* placeholder, bp_registry "DiveShop", class DiveShopStand01_C) sell the 20 suits + the
  dive air compressor; boat shops (placeholder /Game/DC/Actors/BoatShop, bp_registry "BoatShop", BoatShopStand01_C) sell
  the three nets, the anchors S/M/L and the deck control unit. The Biker 02 stand is vanilla again (fish_items no longer
  ships Biker_Female_01). Markers: static_meshes_parts/mp_BTDiveShop_00000.jsonl + mp_BTBoatShop_00000.jsonl (suits.py
  --install-shops). To add a shop: place a StaticMeshActor with mesh /Game/DC/Actors/BoatShop (or DiveShop) in the editor
  level, export, full build. The vendor mesh (standing Costume_Hunter_Female_01) is a placeholder for the shop buildings.
- Chain run: crane_check x4 (OK) -> fish_export -> w_import_fish ONLY=[S1..S3, S1Big..S3Big] -> w_mat_check -> cook_dirs ->
  fish_stage. Plugin: mt_loader/build_shops.bat -> out_shops. tow_sim.py / sim_plugin.py do NOT mirror the new rope /
  depth / buoy yet.

## 26. crane2 round 2: the 24 Dec evening play test (24 Dec 2026; untested in game, plugin in mt_loader/out_crane2)

From the log 2026-12-24_20-59 and the user's report.
- **Rams gone**, all of them (`ramsUpdate`, `kRam`, ram_check.py's anchors are dead code now). The sections carry no ram
  either (25), so the arm is plain boxes until a ram design is approved.
- **One line down.** The CableComponent rope is gone from the crane (it vanished toward the bow: its bounds come from its
  particles, and it trailed its own ends). Lines are SM_BT_WireRope cylinders set between two exact points every frame
  (`lineSpan`): the whip (tip -> hook block top; the blueprint's fixed 35 cm `Wire` is hidden) and, while the bundle shows
  (open < 0.25), the load rope (hook shackle -> bundle ring). The old tip -> net cable (the "twin winch" while lowering and
  the "third line" when the net opened) is gone; the open net hangs on the warps alone. Also: hangHook re-placed the Bag
  at the throat AFTER towUpdate had put it at the bundle point, so the lowered bundle showed under the hook while the rope
  went down to nothing; hangHook(c, F, false) in towUpdate now.
- **Pendulum** (`pendulum()`, [Fishing] PendulumDamping 1.2/s): the hook (home, tow) or the bundle (lowered) is a damped
  pendulum from the tip in world gravity, damped relative to the pivot, so it swings with the boat's roll and settles; the
  tow's tension pulls the hook toward the net (same equilibrium as the old `down + u x tension/HookSwing`). After a close the
  bundle is drawn in from astern by the length easing. `pendulum_check.py` mirrors it (asserts).
- **Opens at a standstill** (x1.5 slower): the winch lays it astern; it only catches at 3-15 km/h.
- **Release into the hold:** `holdSpot()` puts the sack on the floor of the boat's largest MTVehicleCargoSpaceComponent
  (grid by Net_Cargos, layers of 150 cm), else DropPoint, else under the hook. The 20:59 session never released: the user
  retracted the arm and the panel locked Release behind "Extend the arm first" (a UI-only rule; the plugin never needed the
  arm). The panel now needs only the net home. The hanging sack under the hook is a no-collision visual, not cargo -- the
  "catch collision only sometimes" report.
- **The attachment's own interaction** (MTInteractableComponent on the crane actor) is destroyed on every machine when the
  scan meets the crane (log "its own interaction removed"). The blueprint still has it (fish_bp.py, no recook).
- `c.cageZ` = the bundle's (net's) height over the sea, m: the panel's "Cage" value, stat and side-view label (they showed
  the mockup's made-up 4.6 .. -12.2 m scale).
- **The net v2** (`net_v2.py`, previews C:\Users\Milea\Downloads\BT_net_*.png, compare = old left / new right): a steel mouth
  frame with bobbins on its bottom arc, a straight funnel, rope hoops, four selvedge ropes, a steel ring at the cod end's
  throat and a tied purse; same origin/axes/doors/float line as SM_BT_TrawlNet, so no plugin change. Waits for approval;
  then it replaces fish_models.net_deployed() and goes through fish_export -> w_import_fish -> cook -> fish_stage.
- **Same evening, round b (user: net v2 approved; "the tow lines go way too deep"; "the tow lines must always show"):**
  - Net v2 shipped: `fish_models.net_deployed()` returns `net_v2.net_v2()` (old one kept as `net_deployed_v1`).
    `_export_net.py` exports just that FBX, `w_net_v2.py` (ue_worker) imports it and dresses its slots with the existing
    materials, `cook_dirs.py /Game/DC/BoaterTown/Fishing/SM_BT_TrawlNet`, fish_stage.py (crane_check x4 re-passed: the gate
    hashes fish_models.py). Note: w_import_fish.py rebuilds M_BT_VC / M_BT_Net / T_BT_NetMask every run (same graph), and the
    worker re-saved 18 Fishing packages it loaded; only the net was re-cooked.
  - **Tow depth** = the net's TOP under the sea. Presets Shallow 0 m / Mid 8 m / Deep 20 m (`kTowDepthM`, baked into the
    panel's button labels, so not ini) on two new levers per crane, BTNET<slot>_P / _Q (Q deep, else P mid, else shallow;
    kLevKey "ALEDPQ", lev[16][6]; the host adds them to existing boats). Limit = min(water under the boat - 2.9 m x net
    size - TowFloorClearance 300 cm, the depth TowRopeMax 2.0 x the net's rope reaches). The winch (`towD`) moves toward the
    target at TowWinchSpeed 150 cm/s and holds; the tow body is held at that depth and the rope paid out to
    hypot(R, shackle height + depth), so the net still trails R astern. Drag x (1 + TowDragPerMeter 0.05 x the net's real
    depth in m). The cod-end buoy stays on the surface over a deep net. The otter boards stay 2 m x size below the net top
    (they are part of the mesh), so at Shallow the tow lines still end ~8 m down on the trawler.
  - Tow lines: every component added through addMeshComp (warps, whip, load rope, catch) now gets SetCullDistance(0) -- a
    runtime-added 1 m wire registers with tiny bounds and Jeju's CullDistanceVolume can cull it at ~10 m, the same trap as
    the spawned mesh actors (AK) -- and the warps' bounds scale is 8.
  - Panel: a "Tow depth" row under Haul (value = target after the limit, status bar = the net's depth against the limit,
    "Net now / deepest here" in glyph style `hint`). deck_ui.html + sprites.py (SPRITES_OUT env = output folder) re-rendered
    into dc_work/deck_ui_design/sprites_crane2 (257 pieces; the crane page is 773 px tall now). The canvas fallback page has
    no depth row.
- **Round 3, same night (after the user's test of round b):**
  - **Hoses gone from the model:** the hose run + clamps along each section (fish_models `_section`) and the column hoses
    (crane_base, crane_big base) were the "straight cables with rectangular/round extensions". Previews
    Downloads\BT_crane_{before,after}[_back].png; `_export_crane.py` -> `w_crane3.py` (ue_worker, existing materials) ->
    cook of S1..S3, Base, BaseBig -> fish_stage (crane_check x4 passed again).
  - **Whip** runs from 12 cm (x size) inside the tip sheave to the hook block's own engine location + 3 cm into its eye.
  - **Hanging catch sack** collides: query + physics, blocking Pawn / Visibility / Camera only (never the boat) (`solidForPeople`).
  - **Release** = onto the deck: under the hook, clamped into the hull box, traced down to the deck (`deckSpot`), one sack per
    4 x size^2 of catch (max 8), each 150 + 450 x fill kg (the row's WeightRange: a hand load, not 9.5 t). No DropPoint
    default any more. The expand lever is turned off after a release (else the next "Lower cage" opened the net by itself).
  - **Why the catch paid 0** (log 22:04): "the spawner made no FreshFish sack in 4 s -- a plain one instead". The plain sack
    has no Net_DestinationActor (the game shows the row at 0,0, pays 0). A runtime spawner is most likely never on
    MTDeliverySystem.CargoSpawners, which is the list the game spawns from. Now the spawner is transient
    (bIsTransient), gets GenerateCargoSpawnerGuid, a simulating/colliding cargo, and is appended to that list in place (spare
    capacity only, never a reallocation; taken off before it is destroyed); it gets 12 s. A plain sack that is still needed
    gets the nearest DeliveryPoints entry whose ProductionConfigs take the row (a fishing dock) as Net_DestinationActor /
    Net_DestinationLocation. Net_Payment is an anti-cheat FMTShadowedInt64 (encoding unknown), so a plain sack may
    still pay 0 -- the log line "the spawner put on the delivery system's list by hand" / "the %s sack is out ... destination"
    tells which path ran.
  - **Net depth** by - / + 2 m: each FLIP of lever P = +2 m, of Q = -2 m, counted by the authority (it never writes them);
    towSet is published to clients in the boat-side switch's Net_LightColor.B (100 + m). Clamped silently to the floor /
    rope limit. Presets and "deepest here" are gone.
  - **Panel rows:** Full deploy / Full retract; Arm [Extend]; Cage [Lower]; Net [Expand][Close]; Bring it in [Raise cage]
    [Retract arm][Release catch]; Net depth [-][+]. Full deploy throws A, L, E on, Full retract A, L, E, D off: the step
    gates run them in order. Lock notes only on rows 2-4 (sprite page combos = bits 2..4). The cage height readouts hide
    while the arm is in.
- **Round 4 (24 Dec night, build only, no game test):** no K. F at a Deck Control Unit (3.5 m) opens the panel, F within
  4.5 m of one of our attachments opens its page; Esc and X close. The overview's hull is drawn by the plugin from the
  row's hull box (stern lo.x, bow hi.x, beam lo.y..hi.y) at one scale, bow right, starboard down: a rounded transom,
  straight sides, the bow drawn in to a point over the front 30 %, a dashed centreline, "BOW" and "L m x B m". The
  sprite base page has no hull any more (deck_ui.html `#hullsk`, hidden by sprites.py); footer reads "Esc / X close".
- **Round 4 b (25 Dec ~01:30, after the user's live test; build only):**
  - **Draw distance, for real:** `SetCullDistance(0)` is a no-op when LDMaxDrawDistance is already 0, so the cull volume's
    CachedMaxDrawDistance (1000 cm) stayed on every plugin-made mesh (the log said "was 1000, now 1000"). `neverCull()`
    writes CachedMaxDrawDistance 0 and flips visibility to rebuild the render state; meshActor and addMeshComp call it.
  - **Crane scale:** `craneF()` takes the crane's scale from its slew component's WORLD scale (GetComponentScale), and the big
    crane's actor is never scaled any more (`bigActorScale` = 1): a failed Base-scale read had put x2.5 on top of the
    blueprint's x2.5 (the giant factory crane) and every tip offset used the wrong scale (the hook gap).
  - **Whip:** one line from 12 cm inside the tip pulley to the throat along the pendulum's direction every frame (through the
    block to where the ring / bundle / sack hangs); the blueprint Wire is also SetHiddenInGame. The stowed bundle's world
    scale is reset to the crane's at home (a tow left it net-sized or shrunk to 5 %: the "cage vanished").
  - **Net on the water:** heading = blend of the tow-point direction and its own velocity (it trails its path); near the
    surface it pitches / rolls with the sea's slope over its length and mouth (eased, max 20 deg).
  - **Release:** staged -- one sack every 0.6 s, 1.8 m apart, set down kinematic 30 cm over the traced deck (over the hull box
    if no deck is found, never inside), simulating only after 0.4 s; the spawner makes a NON-simulating cargo; max 6 sacks.
  - **Strapping:** the game straps only cargo that sits in a vehicle cargo space ("Cargo must be loaded"); on the trawler that is
    the hold box. The release notice now says to carry the sacks into the hold to strap them.
  - Crane parts ignore the Camera channel; the hanging sack blocks Pawn and Visibility only.
  - Catch rate x sqrt(net size) (was x size: the trawler's net filled in ~40 s on the grounds, now ~75 s).
  - The catch sack mesh has eight lengthwise ropes, a belly hoop and a steel base ring (previews Downloads\BT_sack_{before,after}.png;
    `_export_sacks.py` -> `w_sacks5.py` -> cook -> fish_stage; crane_check x4 re-passed).
  - Panel overview: an attachment's label goes above its marker only for a port-side attachment (it flipped every frame on
    the centreline -- the "Net crane top / bottom" flicker).
- **Round 5 (25 Dec ~02:40, build only):**
  - **Ropes as actors:** the whip and the load rope were wire-mesh COMPONENTS added to the crane's attachment actor and never
    showed in game (cause not found; the rig actor's warps and every meshActor did show). Each is now its own StaticMeshActor
    (meshActor, never culled, attached to the crane), placed in world space every frame (`lineSpan(Crane&, Ref&, ...)`).
    Log `fishing: diag crane ...` once a second while the arm is out: scale, tip, pendulum direction, both rope actors
    (alive, hidden, location), the Bag (visible, location), the net.
  - **The cage (Bag) culled when lowered:** every primitive part of the crane gets `neverCull` once (scan); the blueprint parts
    had the cull volume's distance from their small bounds.
  - **Flat materials** (`w_flat_mats.py`): M_BT_PaintedSteel and M_BT_PaintedSteelBig = one matte charcoal (0.035, 0.035, 0.04;
    metallic 0.1, roughness 0.65), M_BT_Galvanised = plain grey (0.40, 0.42, 0.44; 0.3 / 0.6). No textures, no normal map.
    Cooked + staged. The anchors and deck gear use M_BT_Galvanised too.
  - **Factory crane = the shop crane:** the trawler's row fits `Attachment_BT_NetCraneBig` at (-1633, 0, 170.2)
    (vehicles_boats_0721.json part_values, Attachment0); the user's own trawler carries the shop's `Attachment_BT_NetCrane`
    (x2.5 by CraneScale). The plugin's FactoryFit default is now Attachment_BT_NetCrane. The ROW still has to change (not
    this session's file): `"strings": ["Attachment_BT_NetCraneBig"]` -> `["Attachment_BT_NetCrane"]` in
    vehicles_boats_0721.json (line ~52963) and vehicles_boats.json (~51450), then the Boater Town vehicle tables rebuilt.

## 27. crane7: one rope to a ring, the net lines from the ring (25 Dec 2026; plugin mt_loader/out_crane7, untested in game)

From the user's report on their own trawler and the dealer one (log 2026-12-25_11-55).
- **The whip never showed, nor did the hanging sack ("no cage"):** every actor ATTACHED to the crane's attachment actor
  (round 5's rope actors, the sack) never drew, while the free (unattached) net and rig actors always did. All ropes are now
  components of ONE free actor per crane (`lines`: 0 whip, 1/2 net lines), world-placed every frame (`linesReady`,
  `lineSet`); the sack is a free actor too. Nothing of ours is attached to the crane.
- **Net lines out of sync with the eyes:** round 4 pitched and rolled the net (and its rig) on the waves but placed the warps
  by its yaw alone. The lines are now world space: eyes from the gear's own rotator (`gearRot`/`gearW`/`eyeW`), boards =
  kDoor x morph scale under the net's full rotation (`rotAxes`).
- **The new end (user):** tip sheave -> ONE rope -> a ring gear; the hook hangs under the ring; both net lines leave the
  ring's two thimbles. `hook_ring.py` -> SM_BT_NetHookRing (origin = the whip's eye; ring centre -22 cm, thimbles at +-7.66 /
  -28.43 cm, throat -74 cm). fishing.hpp kGeoNew = those numbers; kGeoOld = the AG hook block. The plugin uses the ring as
  soon as the mesh ships (SetStaticMesh on the BP's Hook component), else the old block with the same rope logic. NOT
  imported/cooked yet: waits for the user's OK on Downloads\BT_crane7_end_before_after.png + BT_crane7_poses_sheet.png;
  then w_hook_ring.py (header has the chain).
- **No load rope:** the two net lines lower the bundle (they are the lines that become the warps), so the "3 winches, then 2"
  is gone. The bundle goes down to kBundleDepth 120 x sqrt(size) (2.4 m on the trawler, was 10 m: "a rope dangles too far").
- **The net reversed itself:** (a) lever removal on a crane missing for one scan (the game re-creates attachments) -- the
  levers were re-made OFF and the crane went home: strays now go only after 20 s, and a re-made lever starts where the crane
  is; (b) the net's yaw followed its own velocity, astern when the boat stopped: it now faces its tow point, its path only
  counts while it moves within 60 deg of that.
- **The cod-end buoy is gone** ("a weird floating thing at the net's end").
- **Matte:** `w_matte_mats.py`: PaintedSteel(Big), Galvanised, VC, Net -- roughness 0.95, metallic 0, Specular 0.15 (the
  near-black arm read blue-green from the sky's reflection at specular 0.5). Cooked and staged into BoaterTown_P.
- **Deck Control Unit on the trawler:** vehicles_boats(_0721).json part_values Attachment1 = Attachment_BT_DeckControl at
  (-1440, 250, 167.6) + row_parts Attachment1 = DefaultAttachment (needs the boats vehicle-table build); fishing.hpp FactoryFit
  adds it to the player's existing trawlers (plugins\fishing_fitted.txt keys "vid Item"); deck_ui [DeckPanel] BuiltInUnit
  (default Boat_Trawler_Kd1_C): without a fitted unit the trawler's crane counts as one (rented copies before the rebuild).
- **Sacks / strapping (not changed):** the sacks are hand-carry cargo (a MilitarySupplyBox_Empty copy, bCanPickup), which the
  game does not strap; carried into the trawler's hold (Box space, bFixCargo=1) they are held fixed. Where the game starts
  placing loaded cargo in the hold is the game's own grid inside the trawler's hold box -- needs a look in game.
- `hook_check.py`: 86k simulated frames (fisher x1, trawler x2.5, big crane; old and ring gear; boat roll/pitch/yaw/heave,
  the pendulum, unfold, bundle, open, net riding the waves): every rope end on its mesh attach point (worst 0.005 cm), the
  cylinder mesh's ends = the rope's ends, lines never cross, fishing.hpp constants = hook_ring/fish_models. `render_crane7.py`
  renders its poses.
- **Deck panel rows overflowed** (user screenshot: "Raising...", locked Retract arm, locked Release catch ran past the card):
  each sprite button now has a fixed slot = its widest state, and a row that does not fit between its first button and the
  column's edge (bar tracks' end + 4) is scaled as a whole (same scale in every state). `dc_work/deck_ui_design/layout_check.py`
  checks 8 pages x 6 rows x every state combination (old rule: 368 overflows, new: 0). Sprites unchanged (sprites_crane2).
- **crane7b (25 Dec 21:22 log): the ropes WERE spawned, placed and visible -- at zero scale.** `USceneComponent::SetWorldScale3D`'s
  parameter is `NewScale` (not `NewScale3D`, which is SetRelativeScale3D's / SetActorScale3D's): `off()` returned -1, the scale
  was written one byte before the parameter block and every call got (0,0,0). That hid every world-placed rope (whip, net lines,
  the anchor chain) and the hook's bundle at home ("no fish cage"). `worldScaleOff()` looks it up. Anchor: the windlass's Hawse
  socket is on the deck, so the anchor fell through the hull; the chain now goes over the nearest hull-box edge, 30 cm outboard.
  Trawler hold: one Box to the forward bulkhead (13.99 m, live-fish well removed), bottom 1 cm under the floor (was 15 cm: loaded
  sacks sank through it). Needs the Boater Town vehicle build (vehicles_boats(_0721).json ops patched; trawler.py /
  add_trawler_entry.py / out/trawler_layout.json follow).

## 28. trawl26 (26 Dec 2026, untested in game)
- The static cable beside the whip is the blueprint's `Wire` (SM_BT_HoistWire on S3); it is now found by mesh and its mesh taken off (`clearHoistWires`).
- The raised catch swings plumb once its lift point is out of the water (`Crane.hang`, 1.2 s) and becomes the sack pose for pose (`catch_swing.hpp`; `swing_test.cpp` compiles it).

## 29. The giant shark (26 Dec 2026, untested in game)

- **Who:** the x2.5 arm only (BP_BT_NetCraneBig, or the trawler's own crane, which is the small item at CraneScale 2.5). One roll
  per haul by the authority after half a net caught >= 45 m down over >= 90 m of water, 3 % (`shark_roll.hpp`, `[Fishing] Shark*`;
  `SharkForce=1` = the test switch). The flag rides to clients in the boat-side switch's blue channel (+200). The depth
  control steps 5 m a press past 10 m.
- **Cargo:** `GiantShark`, 3 t, 412 x 195 x 159 cm against the trawler's 432 x 300 cm opening; `shark_model.py` -> `w_import_shark.py`
  (ue_worker) -> cook -> `fish_bp.py` (no bCanPickup) -> `fish_stage.py`. Released across the deck, 3.1 m toward midships of the crane.
- **Chain** (`fish_config.py`): Gapa_East_Pier_Dock 1 -> 200 LiveFish_01 + 20 `SharkMeat`; vanilla Factory_Meat_C keeps Container -> 20
  MeatBox and gains SharkMeat -> 5 MeatBox. `keep_storage` on a `_vanilla_points` entry keeps the class's by-type caps.
- **Checks:** `shark_test.cpp`, `fish_config.py check`; previews `render_shark26.py`. Needs a full island build (rows + points).

## 30. fish9: shallow water, roll net on the fishing boat, silent refusals (27 Dec 2026; plugin mt_loader/out_fish9, untested in game)

- **"Release catch did nothing" = a refusal only the log saw** (2 % full, needs 25 %): messages went to the player at the helm only. They
  now also reach whoever stands within 15 m, and the panel shows a red banner and locks the button with the reason.
- Minimum water: cage 6 m, roll net 2.5 m (`MinDepthRoll`; the net is squashed to stay 0.5 m off the floor). A refused deploy resets its levers.
- `Boat_Fisher_Kd01_C` is factory-fitted with `Attachment_BT_RollNet` at (-310, 0, 97.7), yaw 90, always x0.45 (`kFisherRoll`); one warp
  runs between the outboards to a bridle. Row in vehicles_boats_0721.json; `FactoryFit` takes an optional yaw.
- Anchors' "Black" slot is `M_BT_AnchorIron` (`dc_work/anchor/w_anchor_iron.py`); the panel shows the SET chain length, not the running one.

## 31. fish10: the roll net brings its catch in over the deck (27 Dec 2026; plugin mt_loader/out_fish10, untested in game)

- **The wild swing** was a pendulum 1 cm long: a roll net has no hook block, so `shackleOf` is 0 and the bag spun on it (`retract_sim.cpp`: 160 deg
  off plumb, 6,000 deg/s). A roll net uses no pendulum now (`roll_home.hpp`): winch line aft of the outboards, over roller and drum, down on the
  deck; closed net to deck in 7.1 s, on a clock. Its state also said "retracting" for ever (armK is always 1): it is STOWED / HOLDING at home.
- **The scale fight** was the game's Customize menu writing the attachment's transform every frame. Sizes (CraneScale too) sit on the "Base" component now.
- The fishing boat's drum is its own mesh (`_export_roll_s.py`, `w_roll_s.py`: 1.9 x 1.1 x 1.2 m on a 40 cm foot), put on BP_BT_RollNet by `dressRoll`.
- `w_import_fish.py` ends in `w_crane_mats.py`, which rebuilds the old textured materials: always run `w_matte_mats.py` after it.

## 32. No speed rule, any catch, paid by weight (27 Dec 2026, untested in game)

- Fill rate = FillSeconds rate x speed / 9 km/h, at most x2 (18 km/h). No speed text anywhere; SpeedMin / SpeedMax / MinDropFill are no longer read.
- A full net holds 600 kg x clamp(size^2 / 4, 0.5, 6): roll net ~340 kg, x2 net 600 kg, the trawler's x4 net 2,400 kg. It is released as ceil(kg / 600) equal sacks.
- `payByWeight`: a sack's Net_Payment and Net_SingleCargoPayment x kg / 600, once, base + shadow kept constant.
- The dock's recipe still counts SACKS, so a tiny sack makes as many live fish there as a full one.
