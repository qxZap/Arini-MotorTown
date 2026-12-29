"""Multiplayer test mode for this PC: python mp_mode.py on | off | status | selftest
on  = only the paks and plugins of the friends' zip are active, with the zip's own files and clean settings (both PCs then hold the same files)
off = everything back as it was, checked by hash. Settings and progress from the test go to dc_work/mp_mode/played_<time>.
Touches only CustomPak.ini and the plugins folder: never saves, Engine.ini or GameUserSettings.ini. Refuses while the game or a test session runs."""
import glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time, zipfile, zlib
W = r"D:\SteamLibrary\steamapps\common\Motor Town\MotorTown"; HERE = os.path.dirname(os.path.abspath(__file__))
C = dict(game=W, ini=os.path.join(os.environ["LOCALAPPDATA"], r"MotorTown\Saved\Config\Windows\CustomPak.ini"), data=HERE + r"\mp_mode", zips=r"C:\Users\Milea\Downloads\Motor Town multiplayer test*.zip")
TOP = "Copy into the game folder/MotorTown/"
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
plug = lambda *a: os.path.join(C["game"], r"Binaries\Win64\plugins", *a)
state = lambda: os.path.join(C["data"], "state.json")
aside = lambda *a: os.path.join(C["data"], "aside", *a)
class No(Exception): pass

def write(p, b):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p + ".tmp", "wb").write(b); os.replace(p + ".tmp", p); assert open(p, "rb").read() == b, p
def save(s): write(state(), json.dumps(s, indent=1).encode())
def load(): return json.load(open(state())) if os.path.exists(state()) else None
def free():
    if "MotorTown-Win64" in subprocess.run(["tasklist"], capture_output=True, text=True, errors="replace").stdout: raise No("The game is running. Close it first, then run this again.")
    for f in ("GAME_LOCK", "perf/eve/state.json"):
        if C["game"] == W and os.path.exists(os.path.join(HERE, f)): raise No(f"A test session is still open ({f}). Wait until it is closed.")
def crc(p):
    c = 0
    with open(p, "rb") as f:
        while b := f.read(1 << 24): c = zlib.crc32(b, c)
    return c
def wanted():
    """{path under MotorTown: (zip, entry)}; a newer zip (the small one with SyncTest) wins"""
    w = {}
    for z in sorted(glob.glob(C["zips"]), key=os.path.getmtime):
        for i in zipfile.ZipFile(z).infolist():
            if i.filename.startswith(TOP) and not i.is_dir(): w[i.filename[len(TOP):].replace("/", "\\")] = (z, i)
    if not (any(k.endswith(".pak") for k in w) and any(k.endswith(".dll") and "plugins" in k for k in w)): raise No("The test zip must be in Downloads. Nothing was changed.")
    return w

def on():
    free(); s = load()
    if s: print("Multiplayer mode is already ON." if s["done"] else "The last ON was interrupted: run OFF first, then ON."); return
    w = wanted(); paks = {os.path.basename(k).lower() for k in w if k.endswith(".pak")}; pre = "Binaries\\Win64\\plugins\\"
    print("comparing the big files with the zip, about a minute ...", flush=True)
    for k, (z, i) in w.items():
        if not k.startswith(pre):      # paks and the loader: only compared, never replaced
            p = os.path.join(C["game"], k)
            if not os.path.exists(p) or os.path.getsize(p) != i.file_size or crc(p) != i.CRC: raise No(f"{os.path.basename(k)} here is not the one in the zip. Nothing was changed.")
    old = open(C["ini"], "rb").read(); txt = old.decode("utf-8"); seen = set()
    m = re.search(r"\[CustomPakBootSentinel\]\s*Count=(\d+)", txt)
    if "IncompleteBootDisabled=True" in txt or (m and int(m[1])): raise No("The game's mod list has a failed start in it. Start the game once and close it, then run this again.")
    for k, v in re.findall(r"^(Pak\d+)\.StableKey=(.*?)\s*$", txt, re.M):
        n = os.path.basename(v).lower(); seen |= {n} & paks
        txt = re.sub(rf"^{k}\.UserEnabled=(True|False)", f"{k}.UserEnabled={n in paks}", txt, flags=re.M)
    if seen != paks: raise No(f"Not in the game's mod list yet: {sorted(paks - seen)}. Start the game once and close it. Nothing was changed.")
    shutil.rmtree(aside(), ignore_errors=True); s = dict(done=False, ini=hashlib.sha256(old).hexdigest(), moved={}, new=[]); write(aside("CustomPak.ini"), old); save(s)
    try:
        mine = {k[len(pre):]: v for k, v in w.items() if k.startswith(pre)}
        for f in sorted(os.listdir(plug())):      # plugins, settings and progress files the friend does not have
            if os.path.isfile(plug(f)) and f not in mine and f.lower().endswith((".dll", ".ini", ".txt", ".json", ".bin", ".csv")): away(s, f)
        for f, (z, i) in mine.items():
            if os.path.exists(plug(f)):
                if crc(plug(f)) == i.CRC: continue
                away(s, f)
            else: s["new"].append(f); save(s)
            write(plug(f), zipfile.ZipFile(z).read(i))
        write(C["ini"], txt.encode("utf-8")); s["done"] = True; save(s)
    except BaseException: print("something went wrong, putting everything back"); off(); raise
    print(f"Multiplayer mode is ON: {len(paks)} mods, {sum(k.endswith('.dll') for k in mine)} plugins, the same files as in the zip. Run OFF afterwards.")
def away(s, f):
    s["moved"][f] = sha(plug(f)); save(s); os.makedirs(os.path.dirname(aside("plugins", f)), exist_ok=True); os.replace(plug(f), aside("plugins", f)) if os.path.splitdrive(plug())[0] == os.path.splitdrive(aside())[0] else shutil.move(plug(f), aside("plugins", f))

SEC = rb"(?ms)^\[(Vehicle\d+)\].*?(?=^\[|\Z)"
def carry(new, old):
    """per-vehicle setups the player saved during the test go into the restored file (28 Dec: a Zino's ECU and exhaust were lost)"""
    for m in re.finditer(SEC, new):
        b = m[0].rstrip() + b"\r\n"; o = next((x for x in re.finditer(SEC, old) if x[1] == m[1]), None)
        x = o and re.search(rb"(?m)^Exhaust=([0-9a-f]{12})", o[0]); h = re.search(rb"(?m)^Past=([0-9a-f,]*)", b)
        if x and h and b"Exhaust=" + x[1] not in b:      # the plugin takes the file's setup only if the car's present one is in Past= (12 at most, newest first)
            b = b[:h.start(1)] + b"".join(i + b"," for i in dict.fromkeys([x[1], *filter(None, h[1].split(b","))][:13]))[:12 * 13] + b[h.end(1):]
        old = old[:o.start()] + b + old[o.end():] if o else old.rstrip() + b"\r\n" + b
    return old

def off():
    free(); s = load()
    if not s: print("Multiplayer mode is already OFF."); return
    played = os.path.join(C["data"], "played_" + time.strftime("%m%d_%H%M%S")); keep = lambda f: (os.makedirs(os.path.dirname(os.path.join(played, f)), exist_ok=True), shutil.move(plug(f), os.path.join(played, f)))
    for f in s["new"]:
        if os.path.exists(plug(f)): keep(f)
    for f in s["moved"]:
        if os.path.exists(aside("plugins", f)):      # not there = already back, or never moved
            if os.path.exists(plug(f)): keep(f)
            shutil.move(aside("plugins", f), plug(f))
    old = open(aside("CustomPak.ini"), "rb").read(); now = open(C["ini"], "rb").read()
    if now != old: write(os.path.join(played, "CustomPak.ini"), now); write(C["ini"], old)
    bad = [f for f, h in s["moved"].items() if not os.path.exists(plug(f)) or sha(plug(f)) != h] + ([] if hashlib.sha256(open(C["ini"], "rb").read()).hexdigest() == s["ini"] else ["CustomPak.ini"])
    if bad: raise No(f"NOT everything is back: {bad}. Nothing is lost, the originals are in {aside()}. Tell Claude.")
    for f in ("ecu_tuning.ini", "exhaust_tuning.ini", "suspension_tuning.ini"):
        if f in s["moved"] and os.path.exists(os.path.join(played, f)):
            a = open(plug(f), "rb").read(); b = carry(open(os.path.join(played, f), "rb").read(), a)
            if b != a: write(plug(f), b); print("kept the vehicle setups saved during the test:", f)
    os.replace(state(), state() + ".last"); print("Multiplayer mode is OFF: everything is back as it was, checked.")

def selftest():
    global free; free = lambda: None      # a folder of its own: the running game does not matter
    t = tempfile.mkdtemp(); C.update(game=t + r"\MotorTown", ini=t + r"\cfg\CustomPak.ini", data=t + r"\data", zips=t + r"\t*.zip"); P = C["game"] + r"\Content\Paks\\"[:-1]
    ini = "[CustomPakAccepted]\r\nCount=2\r\n[CustomPakStateV2]\r\nPak1.StableKey=d:/x/a_p.pak\r\nPak1.UserEnabled=False\r\nPak10.StableKey=d:/x/other_p.pak\r\nPak10.UserEnabled=True\r\n[CustomPakBootSentinel]\r\nCount=0\r\n".encode()
    base = {P + "a_P.pak": b"pak", P + "other_P.pak": b"o", plug("mt_plugin_A.dll"): b"A", plug("mt_plugin_Other.dll"): b"O", plug("a.ini"): b"mine", plug("done.txt"): b"p", plug("sub", "x.png"): b"x", C["ini"]: ini}
    for p, b in base.items(): write(p, b)
    def mk(n, d):
        with zipfile.ZipFile(t + rf"\t{n}.zip", "w") as z: [z.writestr(TOP + k, v) for k, v in d.items()]
        os.utime(t + rf"\t{n}.zip", (n, n + 10 ** 9))
    pl = "Binaries/Win64/plugins/"; mk(1, {"Content/Paks/a_P.pak": b"pak", pl + "mt_plugin_A.dll": b"A", pl + "a.ini": b"clean", pl + "sub/x.png": b"x", pl + "mt_plugin_S.dll": b"S1"}); mk(2, {pl + "mt_plugin_S.dll": b"S2"})
    snap = lambda: {os.path.join(d, f): open(os.path.join(d, f), "rb").read() for r in (C["game"], t + r"\cfg") for d, _, fs in os.walk(r) for f in fs}; first = snap(); assert first == base
    os.rename(t + r"\t1.zip", t + r"\x"); 
    try: on(); assert 0      # only the plugin zip: refused
    except No: assert snap() == first and not load()
    os.rename(t + r"\x", t + r"\t1.zip")
    off(); on(); on(); s = snap(); now = open(C["ini"]).read()
    assert "Pak1.UserEnabled=True" in now and "Pak10.UserEnabled=False" in now and s[plug("a.ini")] == b"clean" and s[plug("mt_plugin_S.dll")] == b"S2" and plug("mt_plugin_Other.dll") not in s and plug("done.txt") not in s
    write(plug("done.txt"), b"test progress"); write(plug("a.ini"), b"changed"); write(C["ini"], b"[changed by the game]"); off(); off(); assert snap() == first
    on(); st = load(); st["done"] = False; save(st); on(); off(); assert snap() == first      # an interrupted ON
    write(P + "a_P.pak", b"PAK")
    try: on(); assert 0
    except No: assert not load()
    assert carry(b"[General]\nX=9\n[Vehicle2]\nE=new\n[Vehicle7]\nE=7\n", b"[General]\nX=1\n[Vehicle2]\nE=old\n[Vehicle20]\nE=20\n") == b"[General]\nX=1\n[Vehicle2]\nE=new\r\n[Vehicle20]\nE=20\r\n[Vehicle7]\nE=7\r\n"
    A, B, Z = b"a" * 12, b"b" * 12, [b"%012x" % i for i in range(12)]; r = carry(b"[Vehicle2]\nExhaust=" + B + b"\nPast=" + b",".join(Z) + b",\n", b"[Vehicle2]\nExhaust=" + A + b"\nPast=\n")
    assert r == b"[Vehicle2]\nExhaust=" + B + b"\nPast=" + b",".join([A] + Z[:11]) + b",\r\n", r
    shutil.rmtree(t); print("selftest passed")

if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else "status"
    try: {"on": on, "off": off, "selftest": selftest, "status": lambda: print("Multiplayer mode is", "ON" if load() else "OFF")}[a]()
    except No as e: print("STOPPED:", e); sys.exit(1)
