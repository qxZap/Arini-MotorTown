# Vehicle mounts

Extra rear winches and utility mounts for Motor Town trucks. You only say **where**;
the build works out slots, carriers and table rows.

## Tweak and test (under a minute)

1. Edit `mounts.json` — coordinates only.
2. Close the game, then run `python D:\MTLiveMap\vehicle_mod\build.py`
3. Open the game and look.

**Only what you changed is rebuilt.** The build remembers what each vehicle was built
from, so a run touches just the vehicles whose points moved: one vehicle is a second or
two, nothing changed is well under one, and adding vehicles to the file doesn't make your
next tweak any slower. A game or mod update, or rebuilding the injector, rebuilds
everything by itself -- nothing to remember.

`python build.py --remove` takes the test pak out again. `--fresh` rebuilds every
vehicle from scratch, for when you want to rule the cache out.

## When your installed mods change

The test build reads your installed mods from unpacked copies. After adding,
removing or updating any pak (an island rebuild counts), run these first:

    python D:\MTLiveMap\vehicle_mod\lab_unpack.py
    python D:\MTLiveMap\vehicle_mod\lab_unpack.py --ours

`build.py` refuses to run while any copy is out of date, so you can never test
against a stale picture. To disable a mod, move it OUT of the Paks folder: a
subfolder inside Paks still loads.

## Coordinates

Centimetres in the vehicle's own body space: **X** + forward / − back, **Y** + right / − left, **Z** + up.

- `rear_winches: [x, y, z]` gives **one** winch. For two, give a list:
  `[[x, y, z], [x, y, z]]`. Every point is exactly one winch; nothing you didn't write gets added.
  The most is 3 per vehicle. That's the game's limit: it has four winch slots, and the
  front winch uses one.
- `utility: [[x, y, z], ...]`: one utility mount per point. The game has **10 utility slots**
  (Utility0–Utility9), counting the ones the truck already has. Longhorn Semi and Golima Semi
  already use two, so they take 8 more. So do FL1 and Titan, whose two come from sockets on
  their body mesh; the build reads those from `catalog.json` and never reuses them.
- **Rotation:** any point can be `[x, y, z, pitch, yaw, roll]` (degrees). For a winch, the point
  is where the **winch itself** ends up, rotation included; the build turns the hidden holder so
  its socket lands exactly there.

To find a truck's rear: `catalog.json` → the vehicle → `bounds.x[0]` is the back face of its body (its collision box).
A winch about 20 cm behind that sits just clear of the body.
Exception: an Atlas's body mesh is only its cab, so its `bounds` stop at the cab. Its frame rear is
X -138 (4x2) and -233 (6x2, 6x4).

## Rotation (optional)

Each point may carry an Euler rotation in the vehicle's body space: `[pitch, yaw, roll]`
in degrees. Default is `0, 0, 0` (aligned to the body). Yaw turns the mount about Z.

Three shapes are accepted — the old `[[x, y, z], ...]` form still works:

```jsonc
// position only (unchanged)
"utility": [[300, 0, 370], [170, -65, 128]]

// position + rotation in one flat list
"utility": [
  [300, 0, 370, 0, 90, 0],     // box rotated 90° about Z (yaw)
  [170, -65, 128, 0, 0, 45]    // tilted 45° about X (pitch)
]

// position + optional rotation in a named form
"utility": [
  {"pos": [300, 0, 370], "rot": [0, 90, 0]},
  {"pos": [170, -65, 128]}     // rot omitted -> 0, 0, 0
]
```

The same applies to `rear_winches`. Most mounts want `0, 0, 0`; the typical case
where rotation matters is a side-mounted box whose natural "front" should face
outward (yaw `+90` or `-90`) rather than forward.

## Vehicle names

`catalog.json` lists every vehicle: row key, table, class name, blueprint, body mesh, body bounds,
utility slots it already has, parts fitted at the factory, and which installed mods override it.
Use the row key or the class name as the key in `mounts.json`. Regenerate after a game update:
`python D:\MTLiveMap\vehicle_mod\catalog.py`.

## Ship

`python build.py --ship` writes two zips into `Downloads\VehicleLabs\`:

| Zip | What is in it |
|---|---|
| `VehicleLabs.zip` | the mod: all 37 mounted vehicles, the nine tanker pumps, the vehicle tables |
| `VehicleLabs_CapEcon.zip` | Capitalist Economy: its tables and the seven boosted bodies |
| `VehicleLabs_Arini.zip` | the Arini island: the three tables rebuilt on the island's copies |
| `VehicleLabs_Arini_ProxyCapEcon.zip` | the island running its Proxy + CapEcon + MTNet compat |

Each compat ships ONLY the files it shares with the mod it is named for, rebuilt on that
mod's copies, at a higher patch index -- so compats stack. An island player with the cargo
boost installs the base, the CapEcon compat and the island compat, in that order of index.

The compat goes **next to** the base, not instead of it: it carries a higher patch
index, so it wins only its 7 files. `INSTALL-WHICH.txt` beside the zips says the same
to whoever downloads them.

`python build.py --ship --install` also puts the base, plus every compat whose mods are
installed on THIS machine, into Paks -- replacing the test pak, so you play the artifact
you are about to hand out.

## What it ships, and what it can conflict with

Two features: mount points (one blueprint per vehicle, plus two small meshes) and the
**tanker fuel pump** on all nine tankers and tanker trailers.

The pump has two halves and needs both: an `MTTankerFuelPumpComponent` on the blueprint
and a `bHasFuelPump` flag on the vehicle's table ROW. Vanilla pairs them on all four of
its own pumped vehicles, and the component alone does nothing. That flag is why this mod
ships `Vehicles_1`, `Vehicles_Truck` and `Vehicles_Trailers`, and the tables are what make
compats necessary -- almost every big mod edits them. Everything else it does is additive:
the only pre-existing blueprint values it overwrites are the construction-script lists.

So a conflict is always "whose copy of this file wins", and our patch index means we win.
`--ship` prints, per variant, exactly which mod a player would lose and on which files.
`--install` refuses to put a shipped variant on a machine it was not built for.

**For your own game, run `python build.py`.** The local build layers every pak you have --
island, Atlas, Capitalist Economy, whatever -- and deploys above all of them. The zips are
for other people.

## Why two drone meshes

A winch only appears where the game finds a socket named `Crane0`–`Crane2`, and it
only honours sockets that were cooked into a mesh — one the injector adds is ignored,
and so is a copy of a mesh saved under a new name. So each extra winch needs an
existing mesh whose existing socket we rename, and that means shipping the mesh.
The Sparrow1 and Falcon1 drone item meshes are the smallest ones in the game carrying
a socket that nothing reads (`Prop_01`, which the drones themselves don't use — they
spin their propellers on a different mesh). Winch 1 needs no mesh at all: Brutus
Wrecker's crane arm already has a socket called `Crane0`.

## Known limits

- **3 rear winches per vehicle at most.** The game has exactly four winch slots: `Winch0`
  (the front winch) and `Crane0`–`Crane2`. No mod can add more, so a fourth rear point makes the
  build stop with an error instead of silently dropping it.
- **How each winch is held:** it hangs from a tiny hidden holder mesh with a single winch socket,
  chosen so nothing else in the game changes.
  - Winch 1: Brutus Wrecker's crane arm, unchanged.
  - Winches 2 and 3: the Sparrow1 and Falcon1 drone items' display meshes, each with one
    propeller socket renamed. No vehicle uses those meshes, and nothing looks those sockets up.
- **Winch fitting:** the build no longer fits a winch part at the factory; you fit winches
  yourself. So it ships no vehicle tables.
- **Utility slot limit:** utility mounts beyond `Utility0`/`Utility1` do not accept the existing
  generic boxes.
