# The Explorer for several players (28 Dec 2026, built after the first two-player test; not yet played)

Code: `mt_loader/plugins/explore_sync_core.hpp` (rules and messages, no engine), `explore_sync.hpp` (the plugin's side), test `explore_sync_test.cpp`
(`mt_loader/build_sync_test.bat`: host and two guests on a net that loses, doubles and delays lines; a late joiner; wrong keys; another version).
Channel `EXPL` version 2 (29 Dec: first cave gone, mine power as marks "000".."111"; another version = every PC for itself; version 1 was the two-PC test) over `bt_net.hpp`, proven between two PCs on 28 Dec. `explore.ini [Sync] Disabled=1` = every PC for itself.

## What 28 Dec showed

- "A different dungeon": both PCs had drawn the SAME cellar (the walked paths of both fit one maze). The gates and racks each had opened only on his own PC differed.
- Different dates or accepted codes would really have given two mazes. The host's key now rules.

## Messages

| Line | From | Says |
|---|---|---|
| `C <code or ->` | guest | the expedition he has accepted, every 5 s |
| `U <place> <key> <thing>` | guest | F at a thing; again after 1 s, three times |
| `L <place> <key> <sum>` | guest | checksum of what he has built |
| `B <flags> <pitch> <bank> <rope> <rope>` | guest | ropes and parachute; on a change (at most 5 a second), else every 5 s |
| `S <place> <key> <sum> <marks> <found> <extra>` | host | whole state of a place near that guest: on a change, else every 5 s |
| `B <player> ...` | host | another player's ropes and parachute |

## Rules

1. The host's key draws and stocks a place for everybody. Of several accepted codes the first to come within 600 m keeps the place until its holder is gone; then the nearest other; else the day's own.
2. A guest builds nothing before the host has named the key (10 s without the plugin at the host = as before, alone). Another key = drawn again at once.
3. F asks; the thing moves on every PC when the host says so (about 0.3 s). The host builds and opens in his own world too.
4. Marks that are on when somebody comes are set without sound or movement.
5. Finds: gone at the host = gone from everybody's list and circle.
6. Both logs name the checksum: "-- the same" or "-- THE LAYOUTS DIFFER". Taps: `explore.<place>.layout/.key/.marks/.things/.found`.
7. The host checks key, thing, and that the sender is near the place (not the exact metre).

Ghost ship: cans and fuses are carried by a player and seen in his hands; berth slot from the host. House: rooms shared, the scares stay each player's own.

Not done: dedicated server (it would have to run this plugin), a message when another code owns the place.
