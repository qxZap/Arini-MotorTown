#!/usr/bin/env python3
"""make_release.py -- zip the deployed paks into per-mod downloads.

One zip per audience, so a player never has to reason about which of six
paks applies to them. Compat zips that have an MTNet variant carry two
folders rather than two zips: same decision, one download.
"""
from __future__ import annotations
import shutil, zipfile
from pathlib import Path
from mt_paths import GAME_PAKDIR, _cfg

OUT = Path.home() / "Downloads" / "Arini"

# The server pak is deployed into the DEDICATED SERVER install, not the game's,
# because the two are separate targets with separate Paks folders.
SERVER_PAKDIR = (Path(_cfg("MT_SERVER_DIR", "") or "") / "MotorTown" / "Content" / "Paks")
BASE = "qxZap_Arini_P.pak"          # 18 Nov 2026 (user): was Arini_P.pak

INSTALL = """HOW TO INSTALL
--------------
1. Find your Motor Town paks folder:
     ...\steamapps\common\Motor Town\MotorTown\Content\Paks
2. Copy the .pak file(s) from this zip into it.
3. That's it. Launch the game.

To uninstall, delete the .pak files you copied.

DO NOT RENAME THE FILES. Unreal decides which pak wins by the digits right
before the _P suffix -- a patch index -- and falls back to filename order only
between paks with the same index. The names are chosen for both:

  qxZap_Arini_P                    the island: index 0 -- every mod it
                                   overlaps has its own compat on top
  zzzz_Arini_z..._P / zzzzz_..._P  the economy compats: sorting after the island
  zzzzzzz_Arini_Atlas_2_P          index 2: above Atlas 8x8's own index-1 copy

Rename one and it silently stops working -- everything loads, nothing errors,
and the changes just are not there.

UPGRADING FROM AN EARLIER DOWNLOAD
The island is now qxZap_Arini_P.pak: DELETE any old Arini_P.pak, or the island
loads twice. Arini_Server_P.pak keeps its name. If you have a zzzz_Arini_P.pak or
zzzz_Arini_Server_P.pak from a test build, delete it -- next to the new file it
loads the island twice.
"""

UPGRADE_WARNING = """

WHY THIS FILE HAS A NUMBER IN ITS NAME
Unreal decides which pak wins by the digits immediately before the _P suffix --
a patch index -- and only falls back to alphabetical order between equal
indices. Atlas 8x8 ships as _1_0_1_P, index 1, so a compat for it has to be
index 2 or higher. That number is not a version. Do not rename this file.
"""

RELEASES = [
    dict(zip_name="Arini.zip", title="Arini - the island",
         body="""The island itself. This is the only file you need if you do not
run Capitalist Economy or Proxy's Oversized Cargo.

If you DO run either of those, install this AND the matching compatibility
patch from its own download. The compat patches do not contain the island --
they are a few hundred kilobytes of economy data that sits on top of it.""",
         folders={None: [BASE]}),

    dict(zip_name="Arini_CapitalistEconomy_Compat.zip",
         title="Arini - Capitalist Economy compatibility",
         body="""Requires the Arini island and Capitalist Economy.

Arini's cargo is priced against Capitalist Economy's own tables rather than
the vanilla ones, so the two economies agree instead of overwriting each
other.

  Default\    use this one
  MTNet\      use this one INSTEAD if you also run MTNet

The MTNet folder is not a different economy -- it is the same patch, built to
keep MTNet's reverse-proxy endpoints working. MTNet's config file would
otherwise replace ours and switch off the island's fog. Install ONE of the
two, never both.""",
         folders={"Default": ["zzzz_Arini_zCapEcon_P.pak"],
                  "MTNet":   ["zzzzz_Arini_CapEconMTNet_P.pak"]}),

    dict(zip_name="Arini_ProxyOversizedCargo_Compat.zip",
         title="Arini - Proxy's Oversized Cargo compatibility",
         body="""Requires the Arini island and Proxy's Oversized Cargo.

Adds 79 of Proxy's cargos to the island, priced for it, and opens a trade
route in both directions: Jeju's construction sites supply Galati Port, and
Braila Port produces 29 loads that Jeju's sites, mines and farms ask for and
nothing else in the game makes.""",
         folders={None: ["zzzz_Arini_zProxy_P.pak"]}),

    dict(zip_name="Arini_CapEcon_Proxy_Compat.zip",
         title="Arini - Capitalist Economy + Proxy compatibility",
         body="""Requires the Arini island, Capitalist Economy AND Proxy's Oversized
Cargo. Use this INSTEAD of the two single-mod patches, not alongside them.

  Default\    use this one
  MTNet\      use this one INSTEAD if you also run MTNet

Install ONE folder's pak, never both.""",
         folders={"Default": ["zzzz_Arini_zProxyCapEcon_P.pak"],
                  "MTNet":   ["zzzzz_Arini_ProxyCapEconMTNet_P.pak"]}),

    dict(zip_name="Arini_Atlas8x8_Compat.zip",
         title="Arini - Atlas 8x8 Semi compatibility",
         body="""Requires the Arini island and the Atlas 8x8 Semi mod.

Atlas ships its own copy of the truck listing at a higher patch index than the
island, so its copy wins and the island's vehicle changes go missing. This
restores the merge: Atlas's trucks, the island's unlocks and Capitalist
Economy's rows all present at once.

One table, nothing else. If you do not run Atlas 8x8, you do not need this.""",
         folders={None: ["zzzzzzz_Arini_Atlas_2_P.pak"]}),

    dict(zip_name="ProxyWheels_Atlas8x8_Compat.zip",
         title="Proxy's wheels + Atlas 8x8 compatibility",
         body="""Requires the Atlas 8x8 Semi mod and ProxyTech Wheels. It does NOT
require Arini -- this fixes a conflict between two other mods and stands alone.

Motor Town lists vehicle parts through a composite table naming which part
tables exist. Every parts mod ships its own copy of that list and only one can
win, so Atlas's copy -- which does not name ProxyTech's wheel table -- made
those wheels vanish from every vehicle in the game.

This ships the union: Atlas's parts, ProxyTech's wheels and MoreTuning's tables
registered together. It also adds the 8-wheel-drive transfer-case labels, which
vanilla never defined, so the readout stops coming up blank on an 8x8.""",
         folders={None: ["zzzzzzz_ProxyWheels_Atlas_Compat_2_P.pak"]}),

    dict(zip_name="Arini_DedicatedServer.zip",
         title="Arini - dedicated server",
         from_server=True,
         body="""FOR SERVER OWNERS ONLY. This is NOT the pak players install.

A dedicated server and a game client need DIFFERENT builds of the island -- the
game cooks its content twice and the two are not interchangeable. Putting the
player pak on a server produces a server that starts, never appears in any
listing, and never tells you why.

  server  ->  this zip, into the dedicated server install
  players ->  Arini.zip, as normal

Everyone connecting still needs the player pak. Install it as usual.

INSTALL
  1. Copy Arini_Server_P.pak into:
       ...\Motor Town Behind The Wheel - Dedicated Server\MotorTown\Content\Paks
  2. Start the server as you normally do.
  3. In MotorTown\Saved\ServerLog\<timestamp>.log you want to see:
       Session created!
       [Session] URL: steam.<id>:7777
     If the log stops at "Game Tick Started" the server is up but will never
     list -- that is the symptom of a wrong pak, not a crash.

WITH ECONOMY MODS
  Install the mods, then the compat, in filename order (last one wins):
       X_qxZap_CapitalistEconomy*.pak      the mod
       zzProxysOversizeCargoV4-*.pak       the mod
       Arini_Server_P.pak                  the island
       zzzz_Arini_zProxyCapEcon_P.pak      the compat, from its own download
  Use the NON-MTNet compat on a server.

WHAT THIS BUILD LEAVES OUT, DELIBERATELY
  Foliage. A server with nobody connected has no streaming source, so it would
  load every foliage cell at once -- about 17 GB -- and never finish starting.
  Foliage is not replicated, so it costs you nothing: players carry it in their
  own pak and both see and drive into it.

  The 24 vehicle dealership spawn points. Vanilla dealerships are unaffected.""",
         folders={None: ["Arini_Server_P.pak"]}),
]


# Every download says the same thing about upgrading: the old paks were named
# with leading z's, and leaving one behind means the game loads two copies.
for _r in RELEASES:
    if 'Atlas' in _r['zip_name']:
        _r['body'] = _r['body'].rstrip() + UPGRADE_WARNING


def readme(r) -> str:
    return f"{r['title']}\n{'=' * len(r['title'])}\n\n{r['body']}\n\n{INSTALL}"


def locate(pak: str, server: bool) -> Path | None:
    """The deployed pak. Compats for mods not installed here are built, then kept in
    Content/_disabled_paks -- OUTSIDE Paks, because Unreal mounts subfolders of Paks too."""
    roots = [SERVER_PAKDIR] if server else [Path(GAME_PAKDIR), Path(GAME_PAKDIR).parent / "_disabled_paks"]
    return next((r / pak for r in roots if (r / pak).is_file()), None)


def main() -> int:
    plan = []
    for r in RELEASES:
        for folder, paks in r["folders"].items():
            for pak in paks:
                plan.append((r, folder, pak, locate(pak, bool(r.get("from_server")))))
    # Check everything BEFORE touching the old zips: a missing pak used to abort
    # after the download folder had already been wiped.
    if missing := [pak for _, _, pak, src in plan if src is None]:
        print("  MISSING " + ", ".join(missing) + " -- old zips left untouched")
        return 1
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    for r in RELEASES:
        z = OUT / r["zip_name"]
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("README.txt", readme(r))
            for rr, folder, pak, src in plan:
                if rr is r:
                    zf.write(src, f"{folder}/{pak}" if folder else pak)
        mb = z.stat().st_size / 1048576
        inner = ", ".join(f"{k or '.'}/{v[0]}" for k, v in r["folders"].items())
        print(f"  {z.name:<44} {mb:>8.1f} MB   {inner}")
    print()
    print(f"  -> {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
