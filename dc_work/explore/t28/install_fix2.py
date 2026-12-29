"""install_fix2.py: the circle on the world map; the Electrician's rebuilt DLL too: mt_loader/out_fix2/mt_plugin_Explore.dll -> lab/round4 (with its hash in set.json) and the game's plugins; only with the game closed and nobody holding GAME_LOCK; the old one stays beside the set"""
import hashlib, json, os, shutil, subprocess, sys
R = r"D:\MTLiveMap"; L = R + r"\dc_work\explore\lab\round4"; N = "mt_plugin_Explore.dll"; NEW = R + r"\mt_loader\out_fix2" + "\\" + N; G = r"D:\SteamLibrary\steamapps\common\Motor Town\MotorTown\Binaries\Win64\plugins" + "\\" + N; LOCK = R + r"\dc_work\GAME_LOCK"
sha = lambda p, h=hashlib.sha256: h(open(p, "rb").read()).hexdigest(); J = json.load(open(L + r"\set.json")); old = J["files"][N]
assert "motortown" not in subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower(), "the game runs"
fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(fd, b"explorer hotfix, seconds only"); os.close(fd)
try:
    assert sha(L + "\\" + N) == old and sha(G) == old, "the installed one is not the sealed one"
    shutil.copy2(L + "\\" + N, R + r"\dc_work\explore\lab\round4_dll_before_fix2.dll"); shutil.copy2(NEW, L + "\\" + N); shutil.copy2(NEW, G); J["files"][N] = sha(NEW); json.dump(J, open(L + r"\set.json", "w"), indent=1); assert sha(G) == sha(L + "\\" + N) == J["files"][N]
    E = "mt_plugin_Electrician.dll"; ge = os.path.join(os.path.dirname(G), E); ne = R + r"\mt_loader\out_electrician6" + "\\" + E; shutil.copy2(ge, R + r"\dc_work\explore\t28\Electrician_before_map.dll"); shutil.copy2(ne, ge); assert sha(ge) == sha(ne); print("Electrician md5", sha(ge, hashlib.md5))
    print("installed; md5", sha(G, hashlib.md5), "sha256", sha(G)[:16])
finally: os.remove(LOCK)
