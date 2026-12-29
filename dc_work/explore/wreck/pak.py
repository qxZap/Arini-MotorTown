"""pak.py: the cooked /Game/DC/Explore/Wreck -> lab/ExploreWreck_P.pak (test only; a0e9 folds the folder into ExploreWreck_P) (only what the import made), checked against the plugin's list."""
import os, re, glob, json, shutil, subprocess
R = "D:/MTLiveMap"; LAB = R + "/dc_work/explore/lab"; C = os.path.expanduser("~/Documents/Unreal Projects/MTMapAddon/Saved/Cooked/Windows/MTMapAddon/Content/DC/Explore/Wreck"); T = LAB + "/ExploreWreck_P/MotorTown/Content/DC/Explore/Wreck"
man = set(json.load(open(R + "/dc_work/explore/wreck/work/fbx/manifest.json"))) | ({"SM_EX_Wreck_Silent" + q for q in ("Hull", "Deck", "Hall")} if os.environ.get("SET2") else set()); shutil.rmtree(LAB + "/ExploreWreck_P", ignore_errors=True); os.makedirs(T)
for f in glob.glob(C + "/*"):
    b = os.path.basename(f).split(".")[0]
    if b in man or b.startswith(("M_", "T_", "S_EX_")): shutil.copy2(f, T)
have = {os.path.basename(f)[:-7] for f in glob.glob(T + "/*.uasset")}; ref = set(re.findall(r"\.(SM_EX_Wreck_\w+)\"", open(R + "/mt_loader/plugins/explore_wrecks.inc").read())); assert ref and not (man | ref) - have, (man | ref) - have
print(subprocess.run([R + "/tools/repak.exe", "pack", LAB + "/ExploreWreck_P"], capture_output=True, text=True).stdout.strip(), os.path.getsize(LAB + "/ExploreWreck_P.pak"))
