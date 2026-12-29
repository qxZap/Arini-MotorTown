# Two PCs, two Steam accounts, no people (29 Dec 2026; nothing here has run between two PCs yet)

Scripts: `rig/rig.py` (both PCs), `rig/steps.txt` (the checks), `rig/host.py` (main PC only). `python rig.py` prints all commands.

## Once, by a person
1. **Make the two Steam accounts friends.** The main PC's game is set to "friends only"; that keeps strangers out and we do not change it.
2. **Same game build on both.** Main PC: build id 27623177 (menu says Build 1194). Steam already offers hotfix 1195, so PC 2 will probably have
   the newer one: then update the main PC too (our plugins need a look after that), or the join may be refused. `rig.py check` prints the build id.
3. PC 2, first start: make a character (any name), click the notices away, allow the mod files, restart. The PC 2 agent can do this with pictures.

## How PC 2 gets in
| Way | Clicks | State |
|---|---|---|
| **A. World "loadtest" hosted here, joined by Steam address** (`host.py world`, `rig.py join steam.<id>:7777`) | none | first choice; the call is the game's own travel function, this address form is in the game's code; not run yet |
| B. Same world, friends list on the Join screen (`rig.py friend`) | scripted | if A is refused; places on the screen not checked with a friend in the list |
| C. Test server `D:\MTTestServer_BT`, by address (`host.py server`, `rig.py join steam.<id>:7879`) | none | needs `refresh.sh` + `mkstage.py` first (its files are from 27 Dec). A third game on the main PC, and the host is then no player |
| D. Test server through the server list (`rig.py list "BT rig ..."`) | scripted | this way worked on 10 Dec with one account |
| E. MotortownConnect `DirectIP=1`, `join 192.168.1.134:7879` | none | not needed. Both PCs and the server must switch, it is experimental, and it is not how players connect |

- **Two accounts:** needed, and enough. One account cannot be in twice. A to D use Steam's own connection: same home network is fine.
- **Friends:** needed for A and B (friends only). Not for C and D.
- **Password:** the game asks in its own window; a script cannot hand it over in the address. So: none. A is closed by "friends only", C / D by a random
  name and 2 places. While the second place is free, a stranger could still take it from the list.
- **Ports / firewall:** A to D need **no** opening (Steam connects outward; 7777 / 7879 are only numbers inside Steam's connection).
  Only E would need one: inbound, UDP, port 7879, program `D:\MTTestServer_BT\server\MotorTown\Binaries\Win64\MotorTownServer-Win64-Shipping.exe`,
  private networks, from 192.168.1.0/24. Windows holds two "Motor Town" **block** rules for that program (public networks), which win where they apply. Not added.

## Character, money, level
Do **not** copy "loadtest" to PC 2. The game does take copied character files, but two copies in one game are the same person to it; it warns
"copies of the same character save have joined ... may not work as expected". That would spoil every "whose is it" check.
PC 2 uses its own new character; `rig.py money` calls the game's own pay and experience functions on that PC (500 million, all 7 levels). Not run yet: look at its picture.
Whether the game accepts another account's file could not be proven from the code, only that it expects copies. Not needed.

## A session
| | HOST (main PC) | GUEST (PC 2) |
|---|---|---|
| 1 | `python D:\MTLiveMap\dc_work\pc2\rig\host.py world` (prints the address; send it over the bridge) | `python rig.py check` then `python rig.py menu` |
| 2 | | `python rig.py join steam.<id>:7777` then `python rig.py money` |
| 3 | `python rig.py step 1 A 23:10:00` | `python rig.py step 1 B 23:10:00` |
| 4 | same step, roles swapped: `step 1 B ...` with number **101** | `step 101 A ...` |
| 5 | `python rig.py logs` | `python rig.py logs`, then `python bridge.py put <that file>` |
| 6 | `python D:\MTLiveMap\dc_work\tests\sync_compare.py <host file> <guest file>` | |
| 7 | `python host.py stop` | `python rig.py close` |

- Times are the main PC's clock; the guest's script corrects its own by the bridge. Host: only with the user's OK that the PC is free; `dc_work/STOP_PERF` still stops all.
- Every step writes its number, name, role and time into both SyncTest files; the report groups by them and says how far apart the two began. No F2 / F3 needed.
- `say` lines are done by hand with `rig.py do "..."`: look at the picture first. Files close when a player leaves; a new visit is a new file.

## Steps and what they answer
1 connection. **2 first, then** 3 net and crane, 4 catch and sacks, 5 anchor, 6 guest joins while the net is out, 7 owner only (A must own the boat).
8 swallowed, watched. 9 both in one submarine. 10 submarine glass from outside. 11 container ship's ramp and stairs.
12 Explorer doors and racks, 13 the late one. 14 hooks and rope, 15 parachute. 16 plane: out of the seat, guest at the lever. 17 noodle shop. 18 party storage.
Mostly scripted: 1 to 4, 6 to 10, 14, 15. Partly by hand: 5, 11, 12, 13, 16, 17. All by hand: 18.

## Files PC 2 needs beyond the game set
- `mt_loader\out_synctest5\mt_plugin_SyncTest.dll` (md5 e4828236618fd147505301d4f73a7bd2) instead of number 4: number 4 knows neither steps nor join. `host.py` takes it by itself on the main PC.
- `mt_loader\out_cells\mt_plugin_PerfLab.dll` (md5 b8668f3ed7567bd29a850a13fa649ba1), into `plugins\`. publish.py leaves it out on purpose; add it.
- `rig\rig.py` and `rig\steps.txt`, best in a folder `rig` beside `bridge.py` and `bridge.cfg`. Python 3.10+ and `pip install pillow`.
- Not `host.py`. If the game is in an unusual place: its folder in `rig\game.txt`.
