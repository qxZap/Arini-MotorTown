"""28 Dec 2026: one zip of the user's own installed mods + plugins, no boats/planes/island, no settings, logs or test tools."""
import os, zipfile
W = r"D:\SteamLibrary\steamapps\common\Motor Town\MotorTown"; P, B = W + r"\Content\Paks", W + r"\Binaries\Win64"; OUT = r"C:\Users\Milea\Downloads\My Motor Town mods 28 Dec.zip"
PAKS = """AAAA_DataTableFramework_99_P CrispSky_P StormWeather_P VehicleLabs_1_P Z_HotSwapEngineSound_P Z_SuspensionExpansion_P qxZap_CBRadio_P qxZap_CapitalistEconomy_P qxZap_ECUTuning_P qxZap_ExhaustTuning_P
qxZap_MoreTuning_P qxZap_MoreTuning_xNoLimits_P qxZap_MoreTuning_yCarbon_P qxZap_SmokeFactory_P qxZap_SuspensionVisuals_P qxZap_satigt3_MoreAttachments_P qxZap_satigt3_MoreAttachments_Premium_P""".split()
DLLS = """AttachmentTweaks BigServers BulkModControl CBRadio CapitalistEconomy CompanySizeUnlimited CustomPlates EcuTuning ExhaustTuning FairCameraConfigurations JoinCompat MTNet MotortownConnect PerformanceTown
QuietPopups SearchBox SmokeFactory StormWeather SuspensionTuning TimeKeys VehicleParker WheelSizeUnlimited ZMTLoader""".split()
A, I = "Drop into the game folder", "Only together with the island"; todo = [(rf"{P}\{n}.pak", rf"{A}\MotorTown\Content\Paks\{n}.pak") for n in PAKS]
pl = r"\MotorTown\Binaries\Win64\plugins"; todo += [(rf"{B}\plugins\mt_plugin_{n}.dll", rf"{A}{pl}\mt_plugin_{n}.dll") for n in DLLS] + [(B + r"\version.dll", A + r"\MotorTown\Binaries\Win64\version.dll")]
todo += [(rf"{P}\{n}.pak", rf"{I}\MotorTown\Content\Paks\{n}.pak") for n in ("ElectricianLab_P", "ExploreLab_P", "ExploreSites_P", "WildlifeLab_P")] + [(rf"{B}\plugins\mt_plugin_{n}.dll", rf"{I}{pl}\mt_plugin_{n}.dll") for n in ("Electrician", "Explore", "Wildlife")]
todo.append((rf"{B}\plugins\arini_wild.bin", rf"{I}{pl}\arini_wild.bin"))
for top, to in ((B + r"\mt_net_templates", A + r"\MotorTown\Binaries\Win64\mt_net_templates"), (B + r"\plugins\electrician", I + pl + r"\electrician"), (B + r"\plugins\explore", I + pl + r"\explore")):
    for d, _, fs in os.walk(top): todo += [(os.path.join(d, f), os.path.join(to, os.path.relpath(os.path.join(d, f), top))) for f in fs if ".bak" not in f and f.rsplit(".", 1)[-1] in ("json", "png", "wav", "txt", "bin", "ttf", "ogg", "bmp", "jpg")]
miss = [s for s, _ in todo if not os.path.isfile(s)]; assert not miss, miss
README = f"""My Motor Town mods, 28 December 2026, for game version 0.7.21

HOW TO INSTALL
1. Close the game.
2. Open the folder "{A}" and copy the MotorTown folder inside it into your Motor Town game folder.
3. Start the game and switch the new mods on in the Mods list. The game leaves new ones off at first.

"{I}" holds the Electrician, Explorer and Wildlife mods.
Their places are on the island map, so skip them unless you have it.

NOT IN HERE: the island with its cars and boats, the planes, and mods made by other people.
Every plugin writes its own settings file the first time it runs.
"""
with zipfile.ZipFile(OUT + ".tmp", "w", zipfile.ZIP_STORED) as z:
    z.writestr("READ ME.txt", README.replace("\n", "\r\n"))
    for s, d in todo: z.write(s, d)
with zipfile.ZipFile(OUT + ".tmp") as z: assert z.testzip() is None; print(len(z.namelist()), "files"); print("\n".join(sorted({n for n in z.namelist() if not n.lower().endswith((".pak", ".dll", ".png", ".wav"))})[:40]))
os.replace(OUT + ".tmp", OUT); print(os.path.getsize(OUT) // 2**20, "MB")
