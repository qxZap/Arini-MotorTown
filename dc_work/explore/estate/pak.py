"""pak.py: the cooked /Game/DC/Explore/Estate -> lab/ExploreEstate_2_P.pak (test only; a0e9 folds the folder into ExploreEstate_2_P) (only what the import made), checked against the plugin's list."""
import os, re, glob, json, shutil, subprocess
R = "D:/MTLiveMap"; LAB = R + "/dc_work/explore/lab"; C = os.path.expanduser("~/Documents/Unreal Projects/MTMapAddon/Saved/Cooked/Windows/MTMapAddon/Content/DC/Explore/Estate"); T = LAB + "/ExploreEstate_2_P/MotorTown/Content/DC/Explore/Estate"
man = set(json.load(open(R + "/dc_work/explore/estate/work/fbx/manifest.json"))); shutil.rmtree(LAB + "/ExploreEstate_2_P", ignore_errors=True); os.makedirs(T)
for f in glob.glob(C + "/*"):
    b = os.path.basename(f).split(".")[0]
    if b in man or b.startswith(("M_", "T_", "S_EX_")): shutil.copy2(f, T)
have = {os.path.basename(f)[:-7] for f in glob.glob(T + "/*.uasset")}; ref = set(re.findall(r"\.(SM_EX_\w+)\"", open(R + "/mt_loader/plugins/explore_estate.inc").read())); assert ref and not (man | ref) - have, (man | ref) - have
print(subprocess.run([R + "/tools/repak.exe", "pack", LAB + "/ExploreEstate_2_P"], capture_output=True, text=True).stdout.strip(), os.path.getsize(LAB + "/ExploreEstate_2_P.pak"))
