"""28 Dec 2026: the multiplayer test zip (whole set + SyncTest + test list) from what is installed. python zip_mptest.py [--dry]. One zip since 19:00 (user): all his mods, ours merged into BoaterTown_P by dc_work/mp_pack/merge.py"""
import hashlib, os, re, sys, zipfile
W = r"D:\SteamLibrary\steamapps\common\Motor Town\MotorTown"; P, B = W + r"\Content\Paks", W + r"\Binaries\Win64"; L = B + r"\plugins"
R = r"D:\MTLiveMap"; OUT = r"C:\Users\Milea\Downloads\Motor Town multiplayer test.zip"
TOP, PL, PK = "Copy into the game folder/MotorTown", "Copy into the game folder/MotorTown/Binaries/Win64/plugins", "Copy into the game folder/MotorTown/Content/Paks"
# everything installed, minus the reserved framework and the six cars that only register through it (their files sit in ReservedRegistration/Slots)
NOT = "ReservedVehicleFramework_1_P Behemoth_9_P Capsule_9_P Colossus_ZMTtest_P MixiXL_9_P RascalHeavyHaul_2_P Snodo19_9_P MotorTown-Windows".split()
LABS = "ElectricianLab_P Restaurants_P ExploreLab_P ExploreSites_P ExploreGhost_P ExploreEstate_P ExploreWreck_P WildlifeLab_P AircraftLab_1_P StormWeather_P".split()   # inside BoaterTown_P now
PAKS = sorted(f[:-4] for f in os.listdir(P) if f.endswith(".pak") and f[:-4] not in NOT); assert not set(PAKS) & set(LABS), "the separate paks are still installed"
DLLS = sorted(f[10:-4] for f in os.listdir(L) if re.fullmatch(r"mt_plugin_\w+\.dll", f) and f != "mt_plugin_Snodo19.dll")
INIS = """aircraft attachment_tweaks big_servers boater_town boatertown_points boats bulk_mod_control capitalist_economy cb_radio climb company_size_unlimited coordinates custom_plates custom_wheel_scale
ecu_tuning electrician exhaust_tuning explore fair_camera_configurations fair_tow_prices fishing jeju_services join_compat more_attachments motortown_connect mt_net performance_town quiet_popups rental_grace
restaurants search_box smoke_factory storm_weather suits suspension_tuning suspension_visuals swim time_keys vehicle_parker water_physics wheel_size_unlimited wildlife""".split()
DATA = "arini_wild.bin mangalia_walk.bin sea_levels.bin sea_shore.bin sealife_species.json".split()
# saved progress and test switches of this PC never travel
DROP = {"explore": {"Quest": "State Code Dropped"}, "electrician": {"State": "*", "Test": "*"}, "boats": {"Flooded": "*"}, "cb_radio": {"Vehicles": "*", "Radio": "MicDevice SpeakerDevice"}}
SET = {"boats": {"DebugKeys": "0", "TestKeys": "1"}, "fishing": {"SharkForce": "0"}, "wildlife": {"Debug": "0"}, "storm_weather": {"Force": "0"}}

def clean(name, txt):
    out, sec = [], ""
    for l in txt.replace("\r", "").split("\n"):
        m = re.match(r"\s*\[(.+?)\]", l)
        if m: sec = m[1]
        if re.match(r"Vehicle\d+$|veh\d+_", sec): continue      # his own cars: their numbers mean other cars elsewhere
        k = l.split("=")[0].strip(); d = DROP.get(name, {}).get(sec, "")
        if d == "*" or k in d.split(): continue
        if "=" in l and k in SET.get(name, {}): l = f"{k}={SET[name][k]}"
        out.append(l)
    return "\r\n".join(out)

t = clean("electrician", "[Pay]\nBase=1\n[State]\nDone=5\n[Test]\nForceSite=x\n[Jobs]\nA=1"); assert t == "[Pay]\r\nBase=1\r\n[Jobs]\r\nA=1", t
t = clean("explore", "[Quest]\nState=2\nShopX=1\nCode=AB"); assert t == "[Quest]\r\nShopX=1", t

files = [(rf"{P}\{n}.pak", f"{PK}/{n}.pak") for n in PAKS] + [(rf"{L}\mt_plugin_{n}.dll", f"{PL}/mt_plugin_{n}.dll") for n in DLLS]
files += [(R + r"\mt_loader\out_synctest2\mt_plugin_SyncTest.dll", f"{PL}/mt_plugin_SyncTest.dll"), (B + r"\version.dll", f"{TOP}/Binaries/Win64/version.dll")]
files += [(rf"{L}\{n}", f"{PL}/{n}") for n in DATA] + [(R + r"\dc_work\tests\TEST WITH TOMMY.txt", "TEST LIST.txt")]
files += [(rf"{B}\mt_net_templates\{f}", f"{TOP}/Binaries/Win64/mt_net_templates/{f}") for f in os.listdir(B + r"\mt_net_templates") if f.endswith(".json")]
for top in ("deck_ui", "electrician", "explore", "restaurants", "jeju_voices"):
    for d, _, fs in os.walk(rf"{L}\{top}"):
        files += [(rf"{d}\{f}", PL + "/" + os.path.relpath(rf"{d}\{f}", L).replace("\\", "/")) for f in fs if ".bak" not in f]
miss = [s for s, _ in files if not os.path.isfile(s)]; assert not miss, miss
text = {f"{PL}/{n}.ini": clean(n, open(rf"{L}\{n}.ini", encoding="utf-8-sig", errors="replace").read()) for n in INIS}
bad = [k for k, v in text.items() if re.search(r"Milea|xxxsk3t|password", v, re.I)]; assert not bad, bad
text["READ ME FIRST.txt"] = """Motor Town multiplayer test, 28 December 2026, for game version 0.7.21

WHAT THIS IS
A test version for friends, not a release. It checks whether all players see the same thing.

INSTALL (both players need the same files)
1. Close the game.
2. If you already use other plugins, move your folder MotorTown\\Binaries\\Win64\\plugins somewhere safe first.
3. Unzip. Copy the MotorTown folder inside "Copy into the game folder" into your Motor Town game folder.
4. Start the game. In the Mods list switch ON the mods from the zip and OFF all others. Restart the game.

PLAY
Open "TEST LIST.txt" and start at the top. Use a new world. Use your normal character: some tests need money and a level (see the top of the list). What you spend or earn stays with that character.
Teleport: stand on foot, press Enter, type the #tp line from the test, press Enter. The Wormhole mod is in there too.
F4 = connection test (test 1).  F3 = next test number.  Shift+F3 = one back.  F2 = "this looks wrong" (it also saves a picture of the game window, chat and names included).

AFTERWARDS
Close the game. Each player zips the whole folder MotorTown\\Binaries\\Win64\\plugins\\logs and puts their name in the file name.

REMOVE
Delete the files you copied, or at least mt_plugin_SyncTest.dll: it is only for this test.
""".replace("\n", "\r\n")
print(len(files) + len(text), "files", sum(os.path.getsize(s) for s, _ in files) >> 20, "MB")
for n in DLLS + ["SyncTest"]:
    s = next(s for s, d in files if d.endswith(f"_{n}.dll")); print(n, hashlib.md5(open(s, "rb").read()).hexdigest())
if "--dry" in sys.argv:
    print("\n".join(d for _, d in files if not d.endswith(".png"))); print(text[f"{PL}/explore.ini"][:500], text[f"{PL}/electrician.ini"]); sys.exit()
with zipfile.ZipFile(OUT + ".tmp", "w", zipfile.ZIP_STORED, allowZip64=True) as z:
    for d, v in text.items(): z.writestr(d, v)
    for s, d in files: z.write(s, d)
with zipfile.ZipFile(OUT + ".tmp") as z: assert z.testzip() is None
os.replace(OUT + ".tmp", OUT); print(OUT, os.path.getsize(OUT) >> 20, "MB")
