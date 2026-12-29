"""One unattended session of the restaurants (under 15 min): the installed game + our staged DLL, pak and pictures, the throwaway character
"loadtest" only, screenshots. A copy of dc_work/explore/run_rest.py.
    python run_rest.py check | go [kitchens, e.g. 0 or 12] | restore
GAME_LOCK (exclusive) -> ours in -> game -> the plugin's test walk (restaurants_probe.txt) -> WM_CLOSE -> ours out, CustomPak.ini back as it was.
The game is never killed and no save is copied. Result: out/<kitchens>/log.txt and *.png."""
import hashlib, os, re, shutil, sys, threading, time
W = r"D:\MTLiveMap\dc_work"; sys.path[:0] = [W, W + r"\update_1222\scaffold", W + r"\perf"]
MODE = sys.argv[1] if len(sys.argv) > 1 else "check"; WORDS = (sys.argv[2:] or ["0"])[0]; sys.argv = sys.argv[:1]
import night as N, who, install_1226m as I, autobench as ab
LAB, OUT, ASIDE = W + r"\restaurants\lab", W + r"\restaurants\out" + "\\" + WORDS, W + r"\restaurants\aside"
LOCK, STOP, MAXMIN = W + r"\GAME_LOCK", W + r"\STOP_PERF", 14
PAK, EX = os.path.join(I.PK, "Restaurants_P.pak"), os.path.join(N.PLUG, "restaurants")
PROBE, PINI = os.path.join(N.PLUG, "restaurants_probe.txt"), os.path.join(N.PLUG, "restaurants.ini")
PICS = os.listdir(LAB + r"\plugin_files\restaurants")
OURS = {os.path.join(N.PLUG, "mt_plugin_Restaurants.dll"): r"D:\MTLiveMap\mt_loader\out_restaurants\mt_plugin_Restaurants.dll", PAK: LAB + r"\Restaurants_P.pak", **{os.path.join(EX, p): LAB + r"\plugin_files\restaurants" + "\\" + p for p in PICS}}
KEEP = list(OURS) + [PROBE, PINI]      # everything this session may change; not there before = gone after
SAVED = os.path.join(os.environ["LOCALAPPDATA"], r"MotorTown\Saved\SaveGames"); W0 = os.path.join(SAVED, r"Worlds\0\Island.world"); C2 = os.path.join(SAVED, r"Characters\2.sav")
VK = {"W": 0x57, "SPACE": 0x20, "S": 0x53, "CTRL": 0x11, "F": 0x46, "ESC": 0x1B}
sha = lambda p: hashlib.sha1(open(p, "rb").read()).hexdigest()
read = lambda p: open(p, errors="ignore").read()
def put():
    os.makedirs(ASIDE); was = [t for t in KEEP if os.path.exists(t)]
    for t in was: c = os.path.join(ASIDE, os.path.basename(t)); shutil.copy2(t, c); assert sha(c) == sha(t)
    shutil.copy2(N.INI, os.path.join(ASIDE, "CustomPak.ini")); open(os.path.join(ASIDE, "complete"), "w").write("\n".join(was))
    for t, s in OURS.items(): os.makedirs(os.path.dirname(t), exist_ok=True); shutil.copy2(s, t)
    open(PROBE, "w").write(WORDS); I.write(N.INI, I.set_ini(open(N.INI, "rb").read(), [PAK]))
def back():
    f = os.path.join(ASIDE, "complete")
    if not os.path.isdir(ASIDE): return
    if os.path.exists(f):
        was = open(f).read().split("\n")
        for t in KEEP:
            if os.path.exists(t): N.remove_retry(t)
            c = os.path.join(ASIDE, os.path.basename(t))
            if t in was: shutil.copy2(c, t); assert sha(c) == sha(t), t
    
        if os.path.isdir(EX) and not os.listdir(EX): os.rmdir(EX)
        I.write(N.INI, open(os.path.join(ASIDE, "CustomPak.ini"), "rb").read())
    shutil.rmtree(ASIDE); print("everything is back as it was", flush=True)
def problems():
    r = ["missing: " + s for s in OURS.values() if not os.path.exists(s)]
    if N.running(): r.append("the game is running")
    if os.path.exists(LOCK): r.append("GAME_LOCK is held: " + read(LOCK))
    if os.path.exists(W + r"\BUILD_LOCK") and not open(W + r"\BUILD_LOCK").read().startswith("cars_"): r.append("a build is running")
    if os.path.exists(ASIDE): r.append("a session was cut off: run  python run_rest.py restore")
    if not (os.path.exists(C2) and os.path.getsize(C2) < 200000): r.append("no loadtest character")
    if not os.path.exists(os.path.join(I.PK, "qxZap_BoaterTown_P.pak")): r.append("the island is not installed")
    i = N.text(N.INI)
    if re.search(r"^\[CustomPakBootSentinel\]\s*\r?\nCount=[1-9]", i, re.M) or "IncompleteBootDisabled=True" in i: r.append("CustomPak.ini: a boot is marked incomplete")
    return r
if MODE == "restore":
    if N.running() or os.path.exists(LOCK): sys.exit("close the game first / GAME_LOCK is held")
    back(); sys.exit()
bad = problems(); print("\n".join(bad) or "everything is in place", flush=True)
if MODE != "go" or bad: sys.exit(bool(bad))

mine = f"restaurants | {time.strftime('%H:%M:%S')} | <15 min\n"
fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(fd, mine.encode()); os.close(fd); time.sleep(8)
if read(LOCK) != mine or N.running(): sys.exit("lost the race for GAME_LOCK")
T0 = time.time(); stuck = False; w0 = os.stat(W0).st_mtime_ns; os.makedirs(OUT, exist_ok=True); shots = []
plog = lambda: N.text(N.probe_log(T0, "Restaurants"))
def left():
    if os.path.exists(STOP): raise RuntimeError("STOP_PERF")
    if time.time() - T0 > MAXMIN * 60: raise RuntimeError("time is up")
    if not N.running(): raise RuntimeError("the game is gone")
def hold(spec):
    ks, t = spec.split(":"); vs = [VK[k] for k in ks.split("+")]
    if not ab.focus(ab.game_window()): print("no focus for", spec); return
    try:
        for v in vs: ab.u32.keybd_event(v, ab.u32.MapVirtualKeyW(v, 0), 0, 0)
        time.sleep(float(t))
    finally:
        for v in vs: ab.u32.keybd_event(v, ab.u32.MapVirtualKeyW(v, 0), 2, 0)
try:
    put(); N.cleanup(); time.sleep(30); os.startfile("steam://rungameid/1369670")
    if not N.wait(N.running, 180): raise RuntimeError("no start")
    if not N.wait(lambda: "restaurants ready" in plog() or "FAILED" in plog(), 300): raise RuntimeError("no engine")
    time.sleep(28); left()
    N.click(967, 744); time.sleep(3); N.click(420, 111); time.sleep(5); N.click(176, 283); time.sleep(3); N.click(995, 885); time.sleep(5)
    s = N.shot("rest_character")
    if not s or not who.is_loadtest(s): raise RuntimeError("the menu does not show the loadtest character: not entering")
    N.click(210, 225); time.sleep(6); N.click(967, 731)
    if not N.wait(lambda: "PROBE in the world" in plog(), 240): raise RuntimeError("no world")
    done = 0; ab.u32.SetWindowPos(ab.game_window(), -1, 0, 0, 0, 0, 3)   # on top: another program's window covered some shots of the first test
    while True:
        left(); t = plog(); t = t[:t.rfind("\n") + 1]; ev = re.findall(r"\b(SHOT|DO) (\S+) ?([A-Z+]+:[\d.]+)?", t[done:]); end = "PROBE DONE" in t; done = len(t)
        for kind, tag, spec in ev:
            if kind == "DO": hold(spec)
            else:
                p = N.shot("rest_" + tag)
                if p: shutil.copy2(p, os.path.join(OUT, tag + ".png")); shots.append(tag)
        if end: break
        time.sleep(0.2)
    print("DONE", flush=True)
except Exception as e: print("STOPPED:", e, flush=True)
finally:
    if N.running() and not N.close_gently(): stuck = True
    cr = N.newest_crash(T0)
    if cr: print("CRASH", cr); N.close_crash_reporter()
    f = N.probe_log(T0, "Restaurants")
    if f: shutil.copy2(f, os.path.join(OUT, "log.txt"))
    print("user's world untouched:", os.stat(W0).st_mtime_ns == w0)
    if stuck: print("THE GAME DID NOT CLOSE: lock kept, needs a human; then  python run_rest.py restore")
    else:
        back()
        if os.path.exists(LOCK) and read(LOCK) == mine: os.remove(LOCK)
    if f: print("\n".join(l for l in read(os.path.join(OUT, "log.txt")).splitlines() if "soft load" not in l))
    print(f"{(time.time() - T0) / 60:.1f} min, {len(shots)} shots in {OUT}", flush=True)
