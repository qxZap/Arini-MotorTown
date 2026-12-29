"""install_fix1.py: mt_loader/out_fix1/mt_plugin_Explore.dll -> lab/round4 (with its hash in set.json) and the game's plugins; only with the game closed and nobody holding GAME_LOCK; the old one stays beside the set"""
import hashlib, json, os, shutil, subprocess, sys
R = r"D:\MTLiveMap"; L = R + r"\dc_work\explore\lab\round4"; N = "mt_plugin_Explore.dll"; NEW = R + r"\mt_loader\out_fix1" + "\\" + N; G = r"D:\SteamLibrary\steamapps\common\Motor Town\MotorTown\Binaries\Win64\plugins" + "\\" + N; LOCK = R + r"\dc_work\GAME_LOCK"
sha = lambda p, h=hashlib.sha256: h(open(p, "rb").read()).hexdigest(); J = json.load(open(L + r"\set.json")); old = J["files"][N]
assert "motortown" not in subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower(), "the game runs"
fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(fd, b"explorer hotfix, seconds only"); os.close(fd)
try:
    assert sha(L + "\\" + N) == old and sha(G) == old, "the installed one is not the sealed one"
    shutil.copy2(L + "\\" + N, R + r"\dc_work\explore\lab\round4_dll_before_fix1.dll"); shutil.copy2(NEW, L + "\\" + N); shutil.copy2(NEW, G); J["files"][N] = sha(NEW); json.dump(J, open(L + r"\set.json", "w"), indent=1); assert sha(G) == sha(L + "\\" + N) == J["files"][N]
    print("installed; md5", sha(G, hashlib.md5), "sha256", sha(G)[:16])
finally: os.remove(LOCK)
