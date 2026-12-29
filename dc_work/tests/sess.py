"""Test sessions for island 1228b, character loadtest only (perf_lab: GAME_LOCK, files put back, WM_CLOSE, STOP_PERF watchdog).
    python dc_work/tests/sess.py plan        offline check of coordinates and files
    python dc_work/tests/sess.py A           load, #tp time, Golden Wok, police doors + uniform, Dasa twice, markers, mines
    python dc_work/tests/sess.py B           fps at Tomis towers + police station: traffic normal / 0 / normal, profiles
    python dc_work/tests/sess.py Bnj         the same places without JejuServices, normal traffic only
    python dc_work/tests/sess.py C           rented Stinger into a wall at 60 and 100 km/h; V663001 and VEAE028 only if it takes damage
    python dc_work/tests/sess.py E | Eend    electrician sites forced + game open (the rest by hand, with a takeaway run) | close, ini back
Output: dc_work/tests/out/<session>.txt, pictures eve_*/s_* in the harness' shot folder."""
import contextlib, glob, io, json, os, re, shutil, subprocess, sys, time
W = r"D:\MTLiveMap\dc_work"; WHAT = sys.argv[1] if len(sys.argv) > 1 else "plan"; sys.argv = sys.argv[:1]
sys.path[:0] = [W + r"\perf", r"D:\MTLiveMap\mt_loader\tools", W + r"\police"]
import perf_lab as P, autobench as ab
N = P.N; OUT = W + r"\tests\out"; os.makedirs(OUT, exist_ok=True); LOG = open(f"{OUT}\\{WHAT}_{time.strftime('%H%M')}.txt", "w", encoding="utf8") if WHAT != "plan" else sys.stdout
P.DLL = r"D:\MTLiveMap\mt_loader\out_perfmp\mt_plugin_PerfLab.dll"      # the newest one: WEAR / EQUIP
TOWERS, STATION = "-2096445,-1250681,-21700,45", "-2182082,-1277139,-21750,45"
STINGER, V66, VEA = "35259,-160488,-21800,0", "-2346778,-1194827,-21750,0", "-2154355,-1361417,-21750,0"
WOK = (-2110290, -1270521, -21650)
MINES = dict(nickel=(-1121103, 380448, -934), tin=(-1171503, 454848, 9400), copper=(-1004403, 302948, 789), concentrator=(-1048103, 184448, 1127))
def say(*a): t = time.strftime("%H:%M:%S ") + " ".join(map(str, a)); print(t, flush=True); LOG.write(t + "\n"); LOG.flush()
def do(s, show=None):
    tp = re.match(r"TP (-?[\d.]+),(-?[\d.]+)", s)
    if tp: on_foot()
    f = io.StringIO()
    with contextlib.redirect_stdout(f): P.do(s)
    t = f.getvalue(); LOG.write(t); LOG.flush()
    if tp:
        m = me(); far = m and ((m[1] - float(tp[1])) ** 2 + (m[2] - float(tp[2])) ** 2) ** .5
        if not m or far > 1500: say("TELEPORT FAILED: wanted", tp[0][3:], "is at", m)
    if show:
        for l in t.splitlines():
            if re.search(show, l) and "> " not in l[:12]: print("   ", l[:200], flush=True)
    return t
def shot(tag): ab.focus(ab.game_window()); time.sleep(.6); say("shot", N.shot("s_" + tag))
def me(): m = re.search(r"  me (\S+) (-?\d+),(-?\d+),(-?\d+) .*speed ([\d.]+)", do("WHERE")); return (m[1], *map(float, m.groups()[1:])) if m else None
def on_foot():
    """teleports only work on foot: out of any vehicle first (the save can load him inside one)"""
    for _ in range(4):
        m = me()
        if m and "Character" in m[0]: return
        say("in a vehicle, leaving:", m); do("LEAVE;SLEEP 3")
    raise RuntimeError(f"cannot leave the vehicle: {m}")
def begin(label, **o):
    import ctypes; li = (ctypes.c_uint * 2)(8, 0)
    while not N.running():      # never over the user's own work: nobody at the PC for a minute
        ctypes.windll.user32.GetLastInputInfo(li); idle = (ctypes.windll.kernel32.GetTickCount() - li[1]) / 1000
        if idle > 60: break
        time.sleep(5)
    P.start(label, **o); subprocess.run([sys.executable, W + r"\perf\eve\clear.py"]); 
    guard(); on_foot(); say("in the world"); return time.time()
def guard():
    h0 = ab.game_window(); ab.game_window = lambda: h0
    def front(h):
        if ab.u32.GetForegroundWindow() != h0: raise RuntimeError("another window is in front of the game: nothing typed, stopping")
        return True
    ab.focus = front; s0 = ab.shot; ab.shot = lambda t: front(0) and s0(t)
def key(k, s=.15):
    ab.focus(ab.game_window()); v = {"ESC": 0x1B, "SHIFT": 0x10, "F2": 0x71, "F3": 0x72, "F4": 0x73}.get(k) or ord(k); c = ab.u32.MapVirtualKeyW(v, 0); ab.u32.keybd_event(v, c, 0, 0); time.sleep(s); ab.u32.keybd_event(v, c, 2, 0)

def tp_time():
    """the player's own chat #tp, then W held in short pushes: seconds until the character really walks"""
    do("TP -1090500,-68500,46500,0;SLEEP 5"); a = me(); ab.focus(ab.game_window()); import chat
    chat.key(0x0D); time.sleep(.6)
    for c in "#tp %d %d %d" % WOK: r = ab.u32.VkKeyScanW(ord(c)); chat.key(r & 0xFF, bool(r & 0x100))
    time.sleep(.3); chat.key(0x0D); t0 = time.time(); last = None; there = None
    while time.time() - t0 < 120:
        key("W", .5); m = me(); t = time.time() - t0
        if m and abs(m[1] - WOK[0]) < 20000 and abs(m[2] - WOK[1]) < 20000:
            there = there or t
            if last and 20 < ((m[1] - last[1]) ** 2 + (m[2] - last[2]) ** 2) ** .5 < 1500 and m[3] > WOK[2] - 600: say(f"#tp from {a[1:4] if a else a}: arrived {there:.0f} s, walks after {t:.0f} s (+-2 s) at {m[1:4]}"); break
            last = m
    else: say("#tp: NOT walking after 120 s", me())
    shot("wok_arrival")

def police():
    """run_police.main in the session that is already open: one ordinary door, both cell doors, the uniform shop; its earlier result file is kept"""
    import run_police as R; S, D = R.plan(); R.check(S, D); o = next(d for d in D if d["kind"][:2] not in ("04", "ga"))
    pick = [o] + [d for d in D if d["kind"].startswith("04")]; f = [R.HERE + "/out/seat_game." + e for e in ("json", "txt")]; old = {p: open(p, "rb").read() for p in f if os.path.exists(p)}
    R.plan, R.check = lambda: ([], pick), lambda *a: None; stop, start = P.stop, P.start; P.start = lambda *a, **k: None; P.stop = lambda: None
    try: R.main(12)
    finally:
        P.start, P.stop = start, stop; shutil.copy2(f[0], OUT + r"\police_1228b.json"); r = json.load(open(f[0]))
        for p, b in old.items(): open(p, "wb").write(b)
    say("ordinary door", o["kind"], [d.get("ok") for d in r["doors"] if d["kind"] == o["kind"]], "| cells", [(d["kind"], d["ok"]) for d in r["doors"] if d["kind"].startswith("04")], "| shop", r.get("shop", {}).get("ok"), r.get("stopped", ""))

def dasa(tag):
    say("Dasa", tag); do("TGT Boat_|3000;TGT Tugboat|3000;TGT Ferry|3000;TGT Coaster|3000;TGT Ship|3000;TGT VehicleBuyer|3000;TGT Garage|3000", r"match|\d+ [\d.]+ m "); shot("dasa_" + tag)

SYNC, SINI = r"D:\MTLiveMap\mt_loader\out_synctest\mt_plugin_SyncTest.dll", os.path.join(N.PLUG, "sync_test.ini")
def sync_keys():
    """SyncTest's first run in the game: F3 twice, Shift+F3, F2; it records by itself from the world load on"""
    key("F3"); time.sleep(.6); shot("sync_f3"); key("F3"); time.sleep(2); v = 0x10; ab.u32.keybd_event(v, 0x2A, 0, 0); key("F3"); ab.u32.keybd_event(v, 0x2A, 2, 0); time.sleep(2); shot("sync_back"); key("F2"); time.sleep(.6); shot("sync_f2")
def A():
    assert not os.path.exists(SINI), "sync_test.ini is already there: whose?"; begin("a1228b", dll=SYNC); tp_time(); do("LOOK -5,45"); shot("wok_45"); do("LOOK -5,-135"); shot("wok_225"); do("DWELL wok,14", "DWELL.*end")
    x, y, z = dasa_dp(); do(f"TP {x},{y},{z + 200},90;CLOCK 12;SLEEP 5"); dasa("first"); t0 = time.time(); do("DWELL dasa,14", "DWELL.*end"); sync_keys()
    do("LOOK -10,-90"); shot("dasa_back"); time.sleep(max(0, 185 - (time.time() - t0))); dasa("after 3 min")
    for n, (x, y, z) in dict(dorna_pizza=(-1081661, -17282, 46320), palazu_pizza=(-2137714, -1266085, -21866), burger=(-2143009, -1271455, -21864)).items():
        do(f"TP {x - 500},{y},{z + 120},0;CLOCK 12;LOOK -10,0"); shot(n)
    for n, (x, y, z) in MINES.items(): do(f"TP {x},{y + 1300},{z + 500},-90;CLOCK 12;LOOK -8,-90"); shot("mine_" + n)
    do("TP -1858290,-1584160,-21800,-45;SLEEP 30"); shot("airport"); do("DWELL airport,14", "DWELL.*end"); police()      # aircraft and doors for SyncTest

def spot(tag, at): do(f"TP {at};CLOCK 12;WEATHER 0;SLEEP 60")
def measure(tag, prof=True):
    do(f"DWELL {tag},24;TGT AC_Roamer|600;CVAR mh.trafficMultiplier", "DWELL.*end|match|CVAR")
    if prof:
        f = io.StringIO()
        with contextlib.redirect_stdout(f): g = os.path.join(P.EVE, f"{P.st()['label']}_{tag}.json"); subprocess.run([sys.executable, W + r"\perf\gt2.py", "40", g])
        say("profile", g)
def B():
    begin("b1228b"); m = re.search(r"CVAR mh.trafficMultiplier = (\S+)", do("CVAR mh.trafficMultiplier")); was = m[1] if m else "1"; say("trafficMultiplier was", was)
    for tag, at in (("towers", TOWERS), ("police", STATION)):
        spot(tag, at); shot("fps_" + tag); measure(tag + "_n1")
        do("EXEC mh.trafficMultiplier 0;SLEEP 75"); measure(tag + "_low")
        do(f"EXEC mh.trafficMultiplier {was};SLEEP 75"); measure(tag + "_n2", False)
def Bnj():
    names = [os.path.basename(f)[10:-4] for f in glob.glob(N.PLUG + r"\mt_plugin_*.dll")]; assert "JejuServices" in names, "not installed"
    begin("bnj1228b", plugs=",".join(n for n in names if n != "JejuServices"))
    for tag, at in (("towers", TOWERS), ("police", STATION)): spot(tag, at); measure(tag + "_n1")
    spot("cells", "-2184259,-1278416,-21750,16"); shot("fps_cells"); do("TGT Char_|3000", r"match|\d+ [\d.]+ m ")      # inside the station: what of ours costs time
    for n, c in enumerate(("", "HIDE WallLight_03;", "SHOW WallLight_03;", "HIDE Char_;", "SHOW Char_;", "CTICKOFF MTInteractable;", "TICKBACK;", "")): do(f"{c}SLEEP 2;DWELL cells_{n}_{c[:9].strip(' ;').replace(' ', '') or 'normal'},24", r"DWELL.*end|HID|SHOW|TICK|Char_")

def crash(at, cls):
    """rents the nearest one, sits in it, 60 then 100 km/h; True if any part took damage"""
    do(f"TP {at};CLOCK 12;WEATHER 0"); do(f"TGT {cls}|300;BESIDE 0,-2,1,90;MARK;PC ServerEnterVehicle|Vehicle:o=tgt,SeatType:b=1,bSteal:b=1;SLEEP 2;PC ServerRent|Vehicle:o=tgt;SLEEP 3;WHERE", r"match|  me "); ab.click(967, 744); time.sleep(1)
    shot("crash_" + cls); [(key(k), time.sleep(1.5)) for k in "443311"]; hurt = False;      # lights, hazards, left signal on and off, for SyncTest
    L = max(glob.glob(N.PLUG + r"\logs\CrashCheck\*"), key=os.path.getmtime)
    for v in (60, 100):
        n = os.path.getsize(L); open(N.PLUG + r"\crash_check.cmd", "w").write(f"HIT {cls} {v}\n"); t = time.time(); new = ""
        while "BATCH DONE" not in new and time.time() - t < 60: time.sleep(1); new = open(L, errors="replace").read()[n:]
        LOG.write(new); r = re.findall(r"(for sale.*|RESULT.*|game calls seen.*)", new); [say(" ", x) for x in r]; hurt |= bool(re.search(r"->", " ".join(r)))
        do("SLEEP 3;CALL K2_SetActorRotation|NewRotation:v=0 0 0,bTeleportPhysics:b=1")
    shot("crash_after_" + cls); do("LEAVE"); return hurt
def two_doors():
    """an ordinary and a cell door that open clockwise: opened, then a real step towards the open leaf (within ~1.2 m) before the second press; is there a prompt, does it close?"""
    import math, run_police as R; D = {d["kind"]: d for d in R.plan()[1]}
    old = re.search(r"WEAR was (\S+)", do("WEAR Police_01"))[1]
    try:
        for k in ("02 cw", "04 cw"):
            d = D[k]; do("TP %.0f,%.0f,%.0f,%.1f;CLOCK 12" % (d["go"][0], d["go"][1], d["go"][2] + 95, d["go"][3])); say(k)
            for n, at in enumerate((d["at"], d["open"], d["open"])):
                for _ in range(8):
                    m = me(); w = math.degrees(math.atan2(at[1] - m[2], at[0] - m[1])); do("LOOK -10,%.1f" % w); key("W", .12); time.sleep(.5)
                    if math.dist((m[1], m[2]), at[:2]) < 120: break
                shot(f"door_{k[:2]}_press{n + 1}"); key(R.USE); time.sleep(2); t = do("TGT OutDoor|4"); q = R.nearest(t, d["hinge"]); t = do(f"TGT OutDoor|4|{q};GET bOpened:b") if q is not None else ""
                say("  press", n + 1, "from", m[1:4], "%.1f m" % (math.dist((m[1], m[2]), at[:2]) / 100), re.findall(r"bOpened=\d", t))
                if "bOpened=0" in t: break
    finally: do(f"WEAR {old}")
def zipset():
    """the friends' zip set alone: #tp, the shops, a boat afloat, complaints in the logs"""
    tp_time(); do("TP -2114180,-1273279,-21750,-43;CLOCK 12;SLEEP 8;LOOK -5,-43"); shot("zip_wok"); do("LOOK -5,137"); shot("zip_wok_2")
    for n, at in dict(electric=(-2336690, -1485900, -21700), explorer=(-2337218, -1482273, -21700)).items():
        do("TP %d,%d,%d,0;CLOCK 12;SLEEP 25;LOOK -5,-45" % at); shot("zip_" + n); do("LOOK -5,135"); shot("zip_" + n + "_2"); do("TGT Stand|60;TGT Shop|60", r"match|\d+ [\d.]+ m ")
    x, y, z = dasa_dp(); do(f"TP {x},{y},{z + 200},90;CLOCK 12;SLEEP 20"); dasa("zip"); time.sleep(15); do("TGT Boat_|3000;TGT Tugboat|3000", r"match|\d+ [\d.]+ m ")
    t0 = P.st()["t0"]
    for f in glob.glob(N.PLUG + r"\logs\*\*"):
        if os.path.getmtime(f) > t0 and os.path.isfile(f):
            for l in open(f, errors="replace"):
                if re.search(r"missing|not found|not loaded|no such|error|fail|cannot|could not", l, re.I): say("  LOG", os.path.basename(os.path.dirname(f)), l.strip()[:220])
def C():
    dlls = re.search(r'DLLS = "(.*?)"', open(W + r"\zip_mptest.py", encoding="utf8").read())[1].replace(" ", ",")      # the friends' zip set and nothing else
    begin("c1228b", paks="zip", plugs=dlls, dll=r"D:\MTLiveMap\mt_loader\out_crash\mt_plugin_CrashCheck.dll;" + SYNC); say("plugins now:", sorted(os.path.basename(f)[10:-4] for f in glob.glob(N.PLUG + r"\mt_plugin_*.dll"))); zipset(); sync_keys(); two_doors()
    if crash(STINGER, "Stinger"): crash(V66, "V663001"); crash(VEA, "VEAE028")
    else: say("the rented vanilla Stinger takes no damage: the test wall is the suspect, stopped")

def Zip():
    """3-minute load of the zip set alone, with the final DLLs"""
    dlls = re.search(r'DLLS = "(.*?)"', open(W + r"\zip_mptest.py", encoding="utf8").read())[1].replace(" ", ",")
    begin("zip1228b", paks="zip", plugs=dlls, dll=SYNC); say("DLLs", {n: __import__("hashlib").md5(open(N.PLUG + rf"\mt_plugin_{n}.dll", "rb").read()).hexdigest()[:8] for n in dlls.split(",") + ["SyncTest"]}); zipset()

def try_probe(PF):
    try:
        begin("wok"); t0 = P.st()["t0"]; log = lambda: N.text(N.probe_log(t0, "Restaurants")); n = 0
        while "SHOT 0_night" not in log() and time.time() - t0 < 700:
            t = log(); t = t[:t.rfind("\n") + 1]; ev = re.findall(r"\b(SHOT|DO) (\S+) ?([A-Z+]+:[\d.]+)?", t[n:]); n = len(t)
            for k, tag, spec in ev: key(*[f(v) for f, v in zip((str, float), spec.split(":"))]) if k == "DO" else shot("wok_" + tag)
            time.sleep(.2)
        [say("  LOG", l) for l in log().splitlines() if "soft load" not in l]
    finally: os.remove(PF)

def T():
    """one takeaway order by the shop's own test walk, then the game stays open for hand work (hand.py); close with: perf_lab stop"""
    PF = os.path.join(N.PLUG, "restaurants_probe.txt"); assert not os.path.exists(PF); open(PF, "w").write("0")
    global subprocess; keep = subprocess
    class quick: run = staticmethod(lambda *a, **k: None)
    subprocess = quick; on = globals()["on_foot"]; globals()["on_foot"] = lambda: None
    try: try_probe(PF)
    finally: subprocess = keep; globals()["on_foot"] = on
    key("ESC"); time.sleep(1); on_foot(); say("open for hand work")
def W_():
    """the noodle shop: the plugin's own test walk (one order), then into a waiting customer, across the queue, through the door"""
    import math; PF = os.path.join(N.PLUG, "restaurants_probe.txt"); again = bool(P.st())
    if again: guard(); key("ESC"); time.sleep(1); on_foot()
    else: assert not os.path.exists(PF); open(PF, "w").write("0")
    if not again: try_probe(PF)
    yaw = -43.51; c, q = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); O = (-2114586, -1272893, -21852)
    loc = lambda m: (round((m[1] - O[0]) * c + (m[2] - O[1]) * q), round(-(m[1] - O[0]) * q + (m[2] - O[1]) * c), round(m[3] - O[2]))
    def walk(tag, x, y, face, secs, steps=1):
        do("TP %.0f,%.0f,%.0f,%.1f;CLOCK 12;SLEEP 1;LOOK -12,%.1f" % (O[0] + x * c - y * q, O[1] + x * q + y * c, O[2] + 95, yaw + face, yaw + face)); time.sleep(1.5); a = loc(me()); shot(tag + "_before"); w = [a]
        for i in range(steps):
            key("W", secs / steps); w.append(loc(me()))
            if i == steps // 2: shot(tag + "_mid")
        time.sleep(1); shot(tag + "_after"); w.append(loc(me())); say("WALK", tag, "local", w); return w
    walk("noon_hall", 1050, 420, 215, .01); walk("noon_street", 2600, -700, 165, .01); time.sleep(45)      # guests come
    walk("into_front", 675, 150, -90, 1.2, 4); walk("into_second", 780, 200, -90, 1.6, 4); walk("across_queue", 940, 250, -90, 2.4, 6); walk("along_queue", 1150, -120, 180, 2, 5)
    walk("door_out", 1000, -20, 0, 2.4, 6); walk("door_in", 1800, -120, 180, 2.4, 6); walk("aside", 885, -330, 90, 2, 5); on_foot(); do("TP -2110290,-1270521,-21650,0;SLEEP 3")

def chat_line(t):
    import chat; ab.focus(ab.game_window()); chat.key(0x0D); time.sleep(.6)
    for c in t: r = ab.u32.VkKeyScanW(ord(c)); chat.key(r & 0xFF, bool(r & 0x100))
    time.sleep(.3); chat.key(0x0D)
def f4(tag): key("F4"); time.sleep(.4); shot(tag + "_1s"); time.sleep(12); shot(tag + "_13s")
def S2():
    """SyncTest 2: the connection test on foot, on the map and in a seat, the plugin lines; then the game stays open for the way through the menu by hand"""
    dlls = re.search(r'DLLS = "(.*?)"', open(W + r"\zip_mptest.py", encoding="utf8").read())[1].replace(" ", ",")
    begin("s2", paks="zip", plugs=dlls, dll=r"D:\MTLiveMap\mt_loader\out_synctest2\mt_plugin_SyncTest.dll"); shot("s2_start")
    do(f"TP {STINGER};CLOCK 12;SLEEP 8"); f4("s2_foot"); key("M"); time.sleep(2); shot("s2_map"); key("M"); time.sleep(1)
    chat_line("#exp 9VKCTKUY"); time.sleep(3); shot("s2_exp")
    do("TGT Stinger|300;BESIDE 0,-2,1,90;MARK;PC ServerEnterVehicle|Vehicle:o=tgt,SeatType:b=1,bSteal:b=1;SLEEP 2;PC ServerRent|Vehicle:o=tgt;SLEEP 3;WHERE", r"match|  me "); ab.click(967, 744); time.sleep(1); f4("s2_seat"); on_foot()
    x, y, z = dasa_dp(); do(f"TP {x},{y},{z + 200},90;SLEEP 5"); key("F3"); time.sleep(1); key("F2"); time.sleep(3)
    for n, at in dict(trawler="-327638,-19533,-22080", tender="255959,77135,-22300", sea="-1800000,-1100000,-22300", dealer="-76600,149500,-20750").items(): do(f"TP {at},0;CLOCK 12;SLEEP 4"); shot("s2_" + n); say(n, me()); do("TGT Attachment|15;TGT Trawler|60;TGT Dory|60;TGT Boat_|60", r"match|\d+ [\d.]+ m ")

    say("open for hand work: menu, load again, F4, perf_lab stop")

EI = os.path.join(N.PLUG, "electrician.ini"); EO = os.path.join(OUT, "electrician.ini.orig")
def E():
    assert not os.path.exists(EO), "electrician.ini was not put back: run Eend"; assert not os.path.exists(P.LOCK) and not N.running(), "the game or the lock is taken"
    s = open(EI, encoding="utf8", errors="surrogateescape", newline="").read(); shutil.copy2(EI, EO)
    for k, v in (("ForceSite", "1,36,39"), ("ForceSize", "4"), ("ForceCowboy", "0")): s, n = re.subn(rf"(?m)^;?\s*{k}\s*=.*?(\r?)$", rf"{k}={v}\1", s, count=1); assert n, k
    open(EI, "w", encoding="utf8", errors="surrogateescape", newline="").write(s)
    try: begin("e1228b"); do("TP -2336690,-1485900,-21700,0;CLOCK 12"); shot("electric_shop"); police(); say("open for hand work; then Eend")
    except BaseException: Eend(); raise
def Eend():
    if P.st(): P.stop()
    if os.path.exists(EO): shutil.copy2(EO, EI); os.remove(EO); say("electrician.ini back as it was")

def dasa_dp():
    for g in sorted(glob.glob(r"D:\MTLiveMap\static_meshes_parts\sm*.jsonl")):
        for l in open(g, encoding="utf8"):
            if "Dasa_Treasure" in l: r = json.loads(l); return round(r["X"] - 512003), round(r["Y"] + 123148), round(r["Z"] - 22180)
    raise SystemExit("no Dasa Treasure marker in the export")
def plan():
    import run_police as R; s, d = R.plan(); R.check(s, d); print("police doors", [k["kind"] for k in d]); print("Dasa quay", dasa_dp())
    for f in (P.DLL, r"D:\MTLiveMap\mt_loader\out_crash\mt_plugin_CrashCheck.dll", W + r"\perf\gt2.py"): assert os.path.exists(f), f
    t = open(EI, errors="replace").read(); print("electrician.ini has", {k: bool(re.search(rf"(?m)^;?\s*{k}\s*=", t)) for k in ("ForceSite", "ForceSize", "ForceCowboy")})
    print("plugins", len(glob.glob(N.PLUG + r"\mt_plugin_*.dll")), "JejuServices", os.path.exists(N.PLUG + r"\mt_plugin_JejuServices.dll"), "session open", bool(P.st()), "lock", os.path.exists(P.LOCK))

if __name__ == "__main__":
    F = dict(plan=plan, A=A, B=B, Bnj=Bnj, C=C, Zip=Zip, S2=S2, E=E, Eend=Eend, W=W_, T=T, OP=lambda: (begin('hand'), say('open for hand work')))[WHAT]
    try: F()
    except BaseException as e: say("STOPPED", repr(e)); raise
    finally:
        if WHAT in ("A", "B", "Bnj", "C", "Zip", "W") and P.st(): P.stop(); os.path.exists(SINI) and WHAT in ("A", "C", "Zip") and shutil.move(SINI, OUT + r"\sync_test.ini"); say("closed; crash folder:", (N.newest_crash(time.time() - 1800) or {}).get("hash", "none new"))
