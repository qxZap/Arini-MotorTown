# Two players on a dedicated server (29 Dec 2026). Nothing here has run yet.

On a dedicated server nobody is the host: both players are guests, the server moves everything nobody drives.
A = main PC, B = second PC. "server log" = `D:\MTTestServer_BT\server\MotorTown\Binaries\Win64\plugins\logs\<plugin>\<newest>.log`.

## Before
1. `dc_work\BUILD_LOCK` gone, merge2.py done, both PCs have the new pak and the 8 DLLs listed in `D:\MTTestServer_BT\refresh.sh` (`DLLS=`).
2. `bash /d/MTTestServer_BT/refresh.sh` (makes the server pak from the merged pak; new script, not run yet).
3. `python dc_work\pc2\rig\host.py server` (prints the address). Server log must show, else stop:
   - `D:\MTTestServer_BT\server\MotorTown\Saved\ServerLog\motortown.log`: "Session created"
   - BoaterTown: "map: island pak found" (not "not found")
   - RealRope: "real rope: on at exe+0x57b290e"
   - no line with "OFF" that a player-hosted session does not have
4. Versions: server B1193, this PC 1194. The game compares only the text "0.7.21", not the build number, so 1193 / 1194 / 1195 should join. Both PCs at the same build is still better.
5. For step 13 set `AnyBoatTest=1` ([Anchor], boats.ini) on the server AND both PCs before the start.

## Order (rig step in brackets; `python rig.py step N A|B HH:MM:SS`)
| # | Do | A must see | B must see | Log that proves it |
|---|---|---|---|---|
| 1 | Nobody on. Leave the server empty 10 min | - | - | server alive; no crash folder in `server\MotorTown\Saved\Crashes`; Wildlife: 0 animals |
| 2 | A joins: `rig.py join steam.<id>:7879` | stands in the world, island there | - | A BoaterTown: "map:" line says the host has the island |
| 3 | A goes to Agigea port | ship garage and sellers there, once | - | server BoaterTown: "the player is in a new world: the harbour is placed there", then the garage count (6) |
| 4 | A at a mine: open a door, start the generator (Explore) | opens, lights | - | server Explore: "explore: a dedicated server: it decides for its players", "explore sync: this server decides" |
| 5 | B joins LATE, goes to the same mine [13] | - | door already open, power on, walks through | B Explore: state received within ~5 s |
| 6 | Both by a trawler, rent, take it out [1, 2] | same boat, same place | same | `sync_compare.py` A file, B file |
| 7 | A works the net, B drives [3, 4], catch out | net fills, sacks on deck | same number, same places | server BoaterTown: "levers: ... pressed through the game", catch lines |
| 8 | A leaves the GAME while the net is out | - | boat, net and depth stay; B can retract | server: no fault; B retracts |
| 9 | A rejoins | net state as it is now | - | A: arm / net numbers = B's |
| 10 | Rough sea: both on the EMPTY trawler (nobody driving), in a storm | boat rides the drawn waves, deck not under | same height | server BoaterTown: "storm sea: a storm at ..." (new today) |
| 11 | ROPE, driver in both: A in a truck hooks B's car, tows 200 m, stops hard | rope taut, no catapult | same | RealRope on A and B: "[two players]" lines |
| 12 | ROPE, nobody in the load: A tows an empty car, then an empty boat behind a boat; then A gets out with the rope tight | load follows calmly, stays calm after A left | same | A RealRope while driving; SERVER RealRope lines after A got out |
| 13 | Anchor: A drops it, both leave the boat [5] | boat stays | boat stays | server BoaterTown: anchor lines; position changes < 20 m in 3 min |
| 14 | A in the sea, Ctrl+Shift+L; B watches [8]. Then swapped | swallowed, gut, out again | creature comes, A gone, A back | server: "swallow: a client's test key L: started". A joined FIRST: before today's fix he got the broken way |
| 15 | Submarine with both inside [9] | both out again, sub there | same | same lines |
| 16 | Helicopter: A flies, gets out of the seat in the air, B aboard | stands in the cabin, it hovers | same, not falling through | server AircraftLab: "the pilot left the seat in the air", "out of a seat of" |
| 17 | Cargo plane: B at the lever [16]; cage on the helicopter's winch | ramp opens on both | same | server AircraftLab |
| 18 | Restaurant: both work [17]; A leaves the game mid-order | paid for own part | goes on; "a cook has left" | server Restaurants |
| 19 | Electrician: both on one job | both paid by share | same | server Electrician; money before / after (`rig.py money` first) |
| 20 | Treasure: A takes it out, B looks for the same one | one treasure, once | not a second one | server Explore: found line; `plugins\explore_found.txt` |
| 21 | Shared animals: both look at one horse group | same animals, same places | same | Wildlife on both |
| 22 | Explorer merchant: A and B each buy a rope | gets it, money goes down | same | UNSURE today: the merchant stands only on each player's own PC |
| 23 | Party storage [18], owner only [7] | refused / allowed as set | same | pictures |
| 24 | Server stop, start, both rejoin | bought boats there, treasure of 20 stays found, doors and power back to start, storms go on | same | server Explore: found list read; StormWeather |

Stop after 13 if the time is short: 1-13 are the cases a player-hosted session never tested.

## Separate, last (may crash the server)
`explore.ini` on the server: `[Sync] ServerFloors=1`, restart, A walks into a mine and leaves a vehicle inside.
Without it the server has no floors in our underground places: an EMPTY vehicle or a dropped treasure in there falls through.
Setting a client-cooked mesh crashed the server on 16 Nov, so it is off. If this passes, it can become the default.

## Known, not a failure
- No creature swallows anybody by itself on a dedicated server (only the test keys): the fish shoals it comes from do not exist there.
- No engine or horn sound data on the server; players hear them as always.
- Net / hook / creature meshes are not set on the server; what they do is worked out without them.

## Results, 29 Dec 13:05-14:25 (dedicated test server, two players)
Passed: helicopter flies and hovers without a pilot; mine generator, door and lamps for both and for a late joiner; net crane whole cycle with a party member at the levers, 3 sacks on deck on server and both PCs with destination and pay; a stranger is refused at the levers; rope holds at 27 km/h.
Fixed, built and installed, NOT yet re-tested: hook on a ship's walkable deck did not tow (RealRope out_rope2); panel said "refused" after a good release (BoaterTown out_ded3_bt); mine lost its power when everyone left, rejoining inside a mine put you below it, map paper opened at the generator (Explore out_ded2_ex).
Open: a player standing on a boat that is taken away lands at the map centre (-1060,250,-3916).
Not run: 8, 9, 10, 13, 14, 15, 17-24, and the last ServerFloors=1 run.
